"""Solve one heads-up postflop spot per flop with a running gto-server and extract a compact study file.

Usage: solve_flop.py --spot spots/btn_bb_srp.json --ranges ranges/btn_bb_srp.json --out OUT BOARD [BOARD ...]
       [--server http://127.0.0.1:3737] [--target 0.3] [--max-iter 2000] [--why] [--why-who]

For every flop decision node on the flop (BFS from the root, all flop action nodes) it writes:
  strategy, node EV per action, and best-reply EV per action (/api/exploit: each action valued with the
  acting player best-replying afterwards) for each combo of the acting player; plus, with --why, the
  WHY split (8 parts) of every bet/raise vs the check/call at that node.
Actions the acting range takes < 1% of the time are "off the map": their best-reply values and WHY are
null (the opponent's play after them was never trained). Turn-start ranges are written for every flop
line that reaches the turn card. Schema: docs/SCHEMA.md.
"""
import argparse, gzip, hashlib, json, os, sys, time, urllib.error, urllib.request

PARTS = ["value", "denial", "bluff", "draw", "lost", "pays", "bloat", "raised"]
OFF_MAP = 0.01
RANKS = "23456789TJQKA"

ap = argparse.ArgumentParser()
ap.add_argument("boards", nargs="+")
ap.add_argument("--spot", required=True)
ap.add_argument("--ranges", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--server", default="http://127.0.0.1:3737")
ap.add_argument("--target", type=float, default=0.3, help="target exploitability, %% of pot")
ap.add_argument("--max-iter", type=int, default=2000)
ap.add_argument("--why", action="store_true", help="also store the WHY split per bet/raise")
ap.add_argument("--why-who", action="store_true", help="with --why: keep the per-part opponent-group breakdown")
ap.add_argument("--why-budget", type=float, default=0, help="stop WHY work on a flop after this many seconds (0 = none)")
ap.add_argument("--deadline", type=float, default=0, help="don't start a flop that likely won't finish within this many seconds of start (0 = none)")
ap.add_argument("--est", type=float, default=8400, help="assumed seconds per flop before one has finished")
args = ap.parse_args()


def post(path, body, timeout=7200):
    req = urllib.request.Request(args.server + path, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=timeout))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{path} -> {e.code}: {e.read().decode()[:500]}") from None


def get(path):
    return json.load(urllib.request.urlopen(args.server + path, timeout=120))


def act(i):
    return {"type": "action", "index": i}


def rss_mb():
    """Peak resident memory of the gto-server process (VmHWM), if we can find it."""
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            if open(f"/proc/{pid}/comm").read().strip() == "gto-server":
                for line in open(f"/proc/{pid}/status"):
                    if line.startswith(("VmHWM", "VmRSS")):
                        k, v = line.split(":")
                        yield k, int(v.split()[0]) / 1024
        except OSError:
            pass


def hand_group(c1, c2, board):
    """Coarse class of a combo on the flop, for naming who is behind each WHY part.
    0 sets, two pair, straights, flushes; 1 top pair or overpair; 2 second pair; 3 weaker pairs;
    4 straight draws; 5 flush draws; 6 nothing. Cards are GTOpen ints (rank*4+suit)."""
    br = [c >> 2 for c in board]
    bs = [c & 3 for c in board]
    hr = [c1 >> 2, c2 >> 2]
    hs = [c1 & 3, c2 & 3]
    ranks = set(hr + br) | ({-1} if 12 in hr + br else set())
    flush = hs[0] == hs[1] and bs.count(hs[0]) == 3
    straight = any(len(ranks & set(range(lo, lo + 5))) == 5 for lo in range(-1, 9))
    on = [h for h in hr if h in br]
    pocket = hr[0] == hr[1]
    if flush or straight or (pocket and hr[0] in br) or len(set(on)) == 2:
        return 0
    ranked = sorted(set(br), reverse=True)
    if on:
        return 1 if on[0] == ranked[0] else 2 if len(ranked) > 1 and on[0] == ranked[1] else 3
    if pocket:
        return 1 if hr[0] > ranked[0] else 3
    for s in set(hs):
        if hs.count(s) + bs.count(s) == 4:
            return 5
    if any(len(ranks & set(range(lo, lo + 5))) >= 4 for lo in range(-1, 9)):
        return 4
    return 6


def r4(x):
    return None if x is None else round(x, 4)


def r2(x):
    return None if x is None else round(x, 2)


def solve_board(board, spot_t, ranges):
    spot = dict(spot_t["spot"])
    spot["board"] = board
    spot["range_oop"], spot["range_ip"] = ranges["oop"], ranges["ip"]
    t0 = time.time()
    built = post("/api/spot", spot)
    post("/api/solve", {"max_iterations": args.max_iter, "target_exploit_pct": args.target})
    time.sleep(0.5)
    last = 0
    while (st := get("/api/status"))["state"] in ("running", "solving", "building", "queued"):
        if time.time() - last > 120:
            last = time.time()
            print(f"  {board} [{(time.time() - t0) / 60:.1f} min] iter {st.get('iteration')} exploit {st.get('exploit_pct'):.3f}%", flush=True)
        time.sleep(2)
    if st["state"] != "done":
        raise RuntimeError(f"solve ended {st['state']!r}: {st.get('error')}")
    solve_secs = time.time() - t0
    print(f"  {board} solved in {solve_secs:.0f}s: iter {st.get('iteration')} exploit {st.get('exploit_pct'):.3f}%", flush=True)
    mem = dict(rss_mb())

    root = post("/api/node", {"path": []})
    board_cards = [h for h in root["board"]]
    combos = [[h["combo"] for h in root["players"][p]["hands"]] for p in (0, 1)]
    cards = [[(h["c1"], h["c2"]) for h in root["players"][p]["hands"]] for p in (0, 1)]
    weight = [[r4(h["weight"]) for h in root["players"][p]["hands"]] for p in (0, 1)]
    bint = [RANKS.index(c[0]) * 4 + "cdhs".index(c[1]) for c in board_cards]
    groups = [[hand_group(a, b, bint) for a, b in cards[p]] for p in (0, 1)]

    nodes, turn_starts, why_secs, why_skipped = [], [], 0.0, 0
    queue = [[]]
    while queue:
        path = queue.pop(0)
        n = root if not path else post("/api/node", {"path": [act(i) for i in path]})
        if n["node_type"] == "chance":
            turn_starts.append({
                "line": path, "pot": n["pot"], "put": n["put"],
                "reach": [[r4(h["reach"]) for h in n["players"][p]["hands"]] for p in (0, 1)],
            })
            continue
        if n["node_type"] != "action" or n["street"] != 0:
            continue
        p = n["player"]
        hands = n["players"][p]["hands"]
        assert [h["combo"] for h in hands] == combos[p], "hand order changed between nodes"
        na = len(n["actions"])
        tot = sum(h["reach"] for h in hands) or 1.0
        share = [sum(h["reach"] * h["strategy"][a] for h in hands) / tot for a in range(na)]
        ex = post("/api/exploit", {"path": [act(i) for i in path], "exploiter": p})
        exh = ex["hands"]
        assert [h["combo"] for h in exh] == combos[p]
        on_map = [s >= OFF_MAP for s in share]
        node = {
            "line": path, "player": p, "pot": n["pot"], "put": n["put"],
            "actions": [{"label": a["label"], "kind": a["kind"], "amount": a["amount"]} for a in n["actions"]],
            "share": [r4(s) for s in share],
            "reach": [r4(h["reach"]) for h in hands],
            "strategy": [None if h["reach"] <= 0 else [r4(x) for x in h["strategy"]] for h in hands],
            "ev": [None if h["reach"] <= 0 or h["evs"] is None else [r2(x) for x in h["evs"]] for h in hands],
            "br": [None if h["reach"] <= 0 or h["evs"] is None else
                   [r2(x) if on_map[a] else None for a, x in enumerate(h["evs"])] for h in exh],
            "why": {},
        }
        if args.why:
            kinds = [a["kind"] for a in n["actions"]]
            base = next((i for i, k in enumerate(kinds) if k in ("check", "call")), None)
            budget_left = not args.why_budget or why_secs < args.why_budget
            aggressive = [t for t, k in enumerate(kinds) if k in ("bet", "raise", "allin")]
            if base is None:
                node["why_note"] = "no check or call here: WHY needs one as its base"
            elif not aggressive:
                node["why_note"] = "no bet or raise here: WHY needs one as its target; use br for the base"
            elif not any(on_map[t] for t in aggressive) or not on_map[base]:
                node["why_note"] = "no bet/raise the range plays >= 1%: WHY not run; use br (best-reply EV per action)"
            for t, k in enumerate(kinds):
                if base is None or k not in ("bet", "raise", "allin") or not on_map[t] or not on_map[base]:
                    continue
                if not budget_left:
                    why_skipped += 1
                    continue
                w0 = time.time()
                try:
                    w = post("/api/why", {"path": [act(i) for i in path], "base": base, "target": t,
                                          "groups": groups[1 - p]})
                except RuntimeError as e:
                    node["why"][str(t)] = {"error": str(e)[:300]}
                    continue
                why_secs += time.time() - w0
                print(f"  {board} WHY line {path} target {t}: {time.time() - w0:.0f}s aside={w.get('aside')}", flush=True)
                assert [h["combo"] for h in w["hands"]] == combos[p] or len(w["hands"]) <= len(combos[p])
                byc = {h["combo"]: h for h in w["hands"]}
                node["why"][str(t)] = {
                    "base": base, "aside": w.get("aside"), "base_solved": w.get("base_solved"),
                    "target_solved": w.get("target_solved"),
                    "base_ev": [r2(byc[c].get("base_ev")) if c in byc else None for c in combos[p]],
                    "target_ev": [r2(byc[c].get("target_ev")) if c in byc else None for c in combos[p]],
                    "gain": [r2(byc[c]["gain"]) if c in byc else None for c in combos[p]],
                    "parts": [[r2(x) for x in byc[c]["parts"]] if c in byc else None for c in combos[p]],
                    **({"who": [[[[g, r2(v)] for g, v in part if abs(v) >= 0.05] for part in byc[c]["who"]]
                                 if c in byc else None for c in combos[p]]} if args.why_who else {}),
                }
        nodes.append(node)
        for i in range(na):
            if on_map[i]:  # nothing behind an action the range ~never takes is trained or needed
                queue.append(path + [i])

    st = get("/api/status")
    return {
        "board": board, "spot": {k: v for k, v in spot.items() if not k.startswith("range")},
        "solve": {"iterations": st.get("iteration"), "exploit_pct": st.get("exploit_pct"),
                  "solver_secs": st.get("elapsed_secs"), "wall_secs": round(solve_secs, 1),
                  "why_secs": round(why_secs, 1), "why_skipped": why_skipped,
                  "peak_rss_mb": round(mem.get("VmHWM", 0)), "tree": {k: v for k, v in built.items() if k != "ok"}},
        "combos": combos, "weight": weight, "groups": groups,
        "nodes": nodes, "turn_starts": turn_starts,
    }


def main():
    spot_t = json.load(open(args.spot))
    rng = json.load(open(args.ranges))
    ranges = {"oop": rng[spot_t["oop"]], "ip": rng[spot_t["ip"]]}
    rhash = hashlib.sha256(json.dumps(ranges, sort_keys=True).encode()).hexdigest()[:16]
    os.makedirs(args.out, exist_ok=True)
    prog = open(os.path.join(args.out, "progress.txt"), "a")
    start, longest = time.time(), 0.0
    for board in args.boards:
        dst = os.path.join(args.out, board + ".json.gz")
        if os.path.exists(dst):
            continue
        need = 1.1 * (longest or args.est)
        if args.deadline and time.time() - start + need > args.deadline:
            print(f"deadline: not starting {board} (needs ~{need:.0f}s)", flush=True)
            prog.write(f"{board} NOT_STARTED deadline\n"); prog.flush()
            continue
        t0 = time.time()
        try:
            res = solve_board(board, spot_t, ranges)
        except Exception as e:  # one bad flop must not kill the shard
            print(f"{board} FAILED: {e}", flush=True)
            prog.write(f"{board} FAILED {e}\n"); prog.flush()
            continue
        res["meta"] = {"spot_name": spot_t["name"], "ranges_hash": rhash, "gtopen_sha": os.environ.get("GTOPEN_SHA"),
                       "units": "chips; 1 bb = 10 chips", "positions": [spot_t["oop"], spot_t["ip"]],
                       "off_map_share": OFF_MAP}
        with gzip.open(dst + ".tmp", "wt") as f:
            json.dump(res, f, separators=(",", ":"))
        os.replace(dst + ".tmp", dst)
        s = res["solve"]
        line = (f"{board} ok total={time.time() - t0:.0f}s solve={s['wall_secs']}s why={s['why_secs']}s "
                f"iters={s['iterations']} exploit={s['exploit_pct']:.3f}% rss={s['peak_rss_mb']}MB "
                f"nodes={len(res['nodes'])} turns={len(res['turn_starts'])} size={os.path.getsize(dst) // 1024}KB")
        print(line, flush=True)
        longest = max(longest, time.time() - t0)
        prog.write(line + "\n"); prog.flush()


if __name__ == "__main__":
    main()
