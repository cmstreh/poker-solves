"""Solve a preflop game with the local GTOpen server and save every node we train on,
with per-hand-class strategy AND per-action values (bb) from /api/preflop/action-evs.

Walk logic adapted from RangeLab's solver/preflop/crawl.py (MIT, Raz Hadas).
Usage: pf_solve.py <name> [--players UTG,HJ,CO,BTN,SB,BB] [--no-limp] [--iterations N] [--max-raises 4]
Writes data/preflop/<name>.json (or --out DIR/<name>.json)
"""
import argparse, json, os, sys, time, urllib.request, urllib.error

RANKS = "23456789TJQKA"


def class_label(idx):
    r, c = divmod(idx, 13)
    if r == c:
        return RANKS[r] * 2
    return RANKS[r] + RANKS[c] + "s" if r > c else RANKS[c] + RANKS[r] + "o"


LABELS = [class_label(i) for i in range(169)]
ap = argparse.ArgumentParser()
ap.add_argument("name")
ap.add_argument("--server", default="http://127.0.0.1:3737")
ap.add_argument("--players", default="UTG,HJ,CO,BTN,SB,BB")
ap.add_argument("--no-limp", action="store_true")
ap.add_argument("--max-raises", type=int, default=4)
ap.add_argument("--walk-raises", type=int, default=3)
ap.add_argument("--iterations", type=int, default=2000)
ap.add_argument("--target-gap", type=float, default=0.005)
ap.add_argument("--timeout-min", type=float, default=240)
ap.add_argument("--max-nodes", type=int, default=900)
ap.add_argument("--attach", action="store_true")
ap.add_argument("--out", default=None, help="output folder (default: ../data/preflop next to this script)")
args = ap.parse_args()


def call(method, path, body=None, timeout=600):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(args.server + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{method} {path} -> {e.code}: {e.read().decode()[:2000]}")


seats = args.players.split(",")
config = {"positions": seats, "stack": 100.0, "posts": [0] * (len(seats) - 2) + [0.5, 1],
          "limp": not args.no_limp, "open_raises": [2.5], "raise_mults": [3.0], "raise_mults_oop": [4.0],
          "fourbet_mults": [2.3], "max_raises": args.max_raises, "add_allin": True,
          "rake_pct": 5.0, "rake_cap": 3.0, "realization": "leafnet", "leaf_net": "v4", "card_removal": True}
# the Preflop Lab's own defaults for a new cash game: learned flop values (net v4) + blockers
t0 = time.time()
est = call("POST", "/api/preflop/estimate", config)
print("estimate MB:", est["plan"]["ram_mb"], flush=True)
if not args.attach:
    call("POST", "/api/preflop/spot", config)
    call("POST", "/api/preflop/solve", {"iterations": args.iterations, "target_gap": args.target_gap})
last = None
while True:
    st = call("GET", "/api/preflop/status")
    brief = {k: st.get(k) for k in ("state", "iteration", "gap_total", "stop_reason")}
    if brief != last:
        print(f"[{(time.time() - t0) / 60:5.1f} min] {brief}", flush=True)
        last = brief
    if st.get("state") not in ("running", "building"):
        break
    if time.time() - t0 > args.timeout_min * 60:
        call("POST", "/api/preflop/stop", {})
        time.sleep(5)
        st = call("GET", "/api/preflop/status")
        break
    time.sleep(15)


def summary(step):
    a = step["actions"][step["chosen"]]
    return f'{step.get("actor_pos")}:{a["kind"]}' + (f' {a.get("to")}' if a.get("to") is not None else "")


nodes, queue = [], [[]]
while queue and len(nodes) < args.max_nodes:
    path = queue.pop(0)
    v = call("POST", "/api/preflop/node", {"path": path})
    if v.get("kind") != "action" or not v.get("strategy"):
        continue
    kinds = [h["actions"][h["chosen"]]["kind"] for h in v["history"] if h.get("chosen") is not None]
    raises = sum(k in ("raise", "jam") for k in kinds)
    limps = sum(1 for i, k in enumerate(kinds) if k == "call" and not any(x in ("raise", "jam") for x in kinds[:i]))
    calls = sum(1 for i, k in enumerate(kinds) if k == "call" and any(x in ("raise", "jam") for x in kinds[:i]))
    if raises > args.walk_raises or limps > 1 or calls > 1 or (raises > 2 and (limps or calls)):
        continue
    na = len(v["actions"])
    strat = v["strategy"]
    reach = v.get("reach") or [1.0] * 169
    evs = call("POST", "/api/preflop/action-evs", {"path": path})["evs"]
    keep = [c for c in range(169) if reach[c] > 0.001]
    nodes.append({
        "path": path,
        "line": [summary(h) for h in v["history"] if h.get("chosen") is not None],
        "actor": v["actor_pos"], "pot": v["pot"], "invested": v["invested"],
        "actions": [{"label": a["label"], "kind": a["kind"], "to": a["to"], "freq": round(a["freq"], 4)}
                    for a in v["actions"]],
        "strategy": {LABELS[c]: [round(strat[a * 169 + c], 4) for a in range(na)] for c in keep},
        "evs": {LABELS[c]: [round(evs[a * 169 + c], 4) for a in range(na)] for c in keep},
        "reach": {LABELS[c]: round(reach[c], 4) for c in keep},
        "low_reach": v.get("low_reach", False),
    })
    for i in range(na):
        queue.append(path + [i])

out = args.out or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "preflop")
os.makedirs(out, exist_ok=True)
dst = os.path.join(out, args.name + ".json")
json.dump({"config": config, "status": st, "seconds": round(time.time() - t0), "nodes": nodes},
          open(dst, "w"), separators=(",", ":"))
print(f"{len(nodes)} nodes -> {dst} ({os.path.getsize(dst) // 1024} KB) in {(time.time() - t0) / 60:.1f} min")
