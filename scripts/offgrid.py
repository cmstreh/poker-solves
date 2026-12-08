"""Grade one off-grid flop bet/raise: re-solve the flop with the extra size added to one player's flop sizes,
then extract the decision node where that size is used.

Usage: offgrid.py JOB_JSON --out DIR [--server URL] [--target 0.3] [--max-iter 2000]
JOB_JSON: {"id", "spot", "board", "player": 0|1, "add": {"bet": "40"} | {"raise": "2.5x"},
           "line": [{"kind", "amount"}, ...]}  (flop actions from the root up to and including the hero's action)
Writes DIR/result.json (schema: docs/SCHEMA.md, "Off-grid result").
"""
import argparse, json, os, time, urllib.error, urllib.request

OFF_MAP = 0.01
ap = argparse.ArgumentParser()
ap.add_argument("job")
ap.add_argument("--out", required=True)
ap.add_argument("--server", default="http://127.0.0.1:3737")
ap.add_argument("--target", type=float, default=0.3)
ap.add_argument("--max-iter", type=int, default=2000)
args = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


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


def r4(x):
    return None if x is None else round(x, 4)


def r2(x):
    return None if x is None else round(x, 2)


def match(actions, step):
    """Index of the node action matching step: same kind, nearest amount (an all-in may stand for a bet/raise)."""
    same = [i for i, a in enumerate(actions) if a["kind"] == step["kind"]]
    if not same and step["kind"] in ("bet", "raise"):
        same = [i for i, a in enumerate(actions) if a["kind"] == "allin"]
    if not same:
        raise RuntimeError(f"no {step['kind']} among {[a['label'] for a in actions]}")
    return min(same, key=lambda i: abs(actions[i]["amount"] - float(step.get("amount", 0))))


def main():
    job = json.loads(args.job)
    os.makedirs(args.out, exist_ok=True)
    result = {"job": job, "ok": False}
    try:
        spot_t = json.load(open(os.path.join(ROOT, "spots", job["spot"] + ".json")))
        rng = json.load(open(os.path.join(ROOT, "ranges", job["spot"] + ".json")))
        spot = json.loads(json.dumps(spot_t["spot"]))
        spot["board"] = job["board"]
        spot["range_oop"], spot["range_ip"] = rng[spot_t["oop"]], rng[spot_t["ip"]]
        side = "oop" if job["player"] == 0 else "ip"
        for k, v in job["add"].items():
            assert k in ("bet", "raise"), k
            cur = [x for x in spot[side][0][k].split(",") if x]
            if str(v) not in cur:
                cur.append(str(v))
            spot[side][0][k] = ",".join(cur)
        t0 = time.time()
        built = post("/api/spot", spot)
        post("/api/solve", {"max_iterations": args.max_iter, "target_exploit_pct": args.target})
        time.sleep(0.5)
        while (st := get("/api/status"))["state"] in ("running", "solving", "building", "queued"):
            time.sleep(2)
        if st["state"] != "done":
            raise RuntimeError(f"solve ended {st['state']!r}: {st.get('error')}")
        result["solve"] = {"iterations": st["iteration"], "exploit_pct": st["exploit_pct"],
                           "solver_secs": st["elapsed_secs"], "wall_secs": round(time.time() - t0, 1),
                           "tree": {k: v for k, v in built.items() if k != "ok"}}
        result["spot"] = {k: v for k, v in spot.items() if not k.startswith("range")}

        path = []
        for step in job["line"][:-1]:
            n = post("/api/node", {"path": [act(i) for i in path]})
            path.append(match(n["actions"], step))
        n = post("/api/node", {"path": [act(i) for i in path]})
        if n["node_type"] != "action" or n["player"] != job["player"]:
            raise RuntimeError(f"line ends at a {n['node_type']} node for player {n.get('player')}, not the hero's decision")
        hero_idx = match(n["actions"], job["line"][-1])
        p = n["player"]
        hands = n["players"][p]["hands"]
        na = len(n["actions"])
        tot = sum(h["reach"] for h in hands) or 1.0
        share = [sum(h["reach"] * h["strategy"][a] for h in hands) / tot for a in range(na)]
        on_map = [s >= OFF_MAP for s in share]
        ex = post("/api/exploit", {"path": [act(i) for i in path], "exploiter": p})
        assert [h["combo"] for h in ex["hands"]] == [h["combo"] for h in hands]
        combos = [h["combo"] for h in hands]
        node = {
            "line": path, "player": p, "pot": n["pot"], "put": n["put"],
            "actions": [{"label": a["label"], "kind": a["kind"], "amount": a["amount"]} for a in n["actions"]],
            "hero_action": hero_idx, "hero_amount_asked": job["line"][-1].get("amount"),
            "share": [r4(s) for s in share],
            "combos": combos,
            "reach": [r4(h["reach"]) for h in hands],
            "strategy": [None if h["reach"] <= 0 else [r4(x) for x in h["strategy"]] for h in hands],
            "ev": [None if h["reach"] <= 0 or h["evs"] is None else [r2(x) for x in h["evs"]] for h in hands],
            "br": [None if h["reach"] <= 0 or h["evs"] is None else
                   [r2(x) if on_map[a] else None for a, x in enumerate(h["evs"])] for h in ex["hands"]],
            "why": {},
        }
        kinds = [a["kind"] for a in n["actions"]]
        base = next((i for i, k in enumerate(kinds) if k in ("check", "call")), None)
        if kinds[hero_idx] in ("bet", "raise", "allin") and base is not None and on_map[hero_idx] and on_map[base]:
            w0 = time.time()
            w = post("/api/why", {"path": [act(i) for i in path], "base": base, "target": hero_idx,
                                  "groups": [0] * len(n["players"][1 - p]["hands"])})
            byc = {h["combo"]: h for h in w["hands"]}
            node["why"][str(hero_idx)] = {
                "base": base, "aside": w.get("aside"), "secs": round(time.time() - w0, 1),
                "base_ev": [r2(byc[c].get("base_ev")) if c in byc else None for c in combos],
                "target_ev": [r2(byc[c].get("target_ev")) if c in byc else None for c in combos],
                "gain": [r2(byc[c]["gain"]) if c in byc else None for c in combos],
                "parts": [[r2(x) for x in byc[c]["parts"]] if c in byc else None for c in combos],
            }
        elif not on_map[hero_idx]:
            node["why_note"] = "hero's action is off the map (< 1% of the range): no per-hand values"
        result["node"] = node
        result["ok"] = True
    except Exception as e:
        result["error"] = str(e)[:1000]
    json.dump(result, open(os.path.join(args.out, "result.json"), "w"), separators=(",", ":"))
    print("ok" if result["ok"] else "ERROR " + result.get("error", ""), json.dumps(result.get("solve", {}))[:300])


if __name__ == "__main__":
    main()
