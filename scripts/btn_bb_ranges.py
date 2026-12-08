"""Build the Button-vs-Big-Blind single-raised-pot ranges from a 6-max preflop crawl (pf_solve.py output).

BTN = per-class RAISE frequency (kind "raise" only, not jam) at the Button's first-in node (UTG, HJ, CO folded).
BB  = per-class CALL frequency at the Big Blind facing that Button open with the Small Blind folded.
Writes {"btn": "<GTOpen range string>", "bb": "...", "source": {...}}.
Usage: btn_bb_ranges.py sixmax_nolimp.json out.json [--open 2.5]
"""
import argparse, json

ap = argparse.ArgumentParser()
ap.add_argument("crawl")
ap.add_argument("out")
ap.add_argument("--open", type=float, default=2.5)
args = ap.parse_args()
d = json.load(open(args.crawl))


def kinds(line):
    return [(s.split(":")[0], s.split(":")[1].split()[0]) for s in line]


def find(pred):
    hits = [n for n in d["nodes"] if pred(n)]
    if len(hits) != 1:
        raise SystemExit(f"expected one node, found {len(hits)}")
    return hits[0]


btn = find(lambda n: n["actor"] == "BTN" and kinds(n["line"]) == [("UTG", "fold"), ("HJ", "fold"), ("CO", "fold")])
bb = find(lambda n: n["actor"] == "BB" and kinds(n["line"]) == [("UTG", "fold"), ("HJ", "fold"), ("CO", "fold"),
                                                                ("BTN", "raise"), ("SB", "fold")])
opens = [a for a in btn["actions"] if a["kind"] == "raise"]
assert len(opens) == 1 and abs(opens[0]["to"] - args.open) < 1e-6, opens
assert f"BTN:raise {opens[0]['to']}" in bb["line"] or any(s.startswith("BTN:raise") for s in bb["line"])


def weights(node, kind):
    idx = [i for i, a in enumerate(node["actions"]) if a["kind"] == kind]
    assert len(idx) == 1, (kind, node["actions"])
    return {c: s[idx[0]] for c, s in node["strategy"].items()}


def range_string(w):
    parts = []
    for c, x in sorted(w.items(), key=lambda kv: -kv[1]):
        x = round(x, 3)
        if x < 0.005:
            continue
        parts.append(c if x >= 0.995 else f"{c}:{x:g}")
    return ",".join(parts)


def combos(c):
    return 6 if len(c) == 2 else 4 if c.endswith("s") else 12


wb, wbb = weights(btn, "raise"), weights(bb, "call")
out = {
    "btn": range_string(wb),
    "bb": range_string(wbb),
    "source": {
        "crawl": args.crawl.split("/")[-1], "config": d["config"], "status": {k: d["status"].get(k) for k in
                                                                              ("iteration", "gap_total", "stop_reason")},
        "btn_node": btn["line"], "bb_node": bb["line"],
        "btn_open_pct": round(100 * sum(combos(c) * x for c, x in wb.items()) / 1326, 1),
        "bb_call_pct": round(100 * sum(combos(c) * x for c, x in wbb.items()) / 1326, 1),
        "note": "class weights = solver frequency of BTN raise (not jam) first-in / BB call vs that open, SB folded",
    },
}
json.dump(out, open(args.out, "w"), indent=1)
print(json.dumps(out["source"], indent=1)[:800])
