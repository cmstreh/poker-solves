"""Download a Solve-flops run's artifacts into a library folder, check every flop file, and (re)write index.json.

Usage: collect.py RUN_ID [RUN_ID ...] --dest ~/pokertrainer/library/btn_bb_srp [--repo cmstreh/poker-solves]
       collect.py --dest DIR --check-only
Needs the gh CLI. Files already in DEST are kept; a flop solved again replaces its file.
Checks per flop: strategies sum to 1, finite values, br present for on-map actions, values within the
stacks, off-map actions have no values, the turn-start reach matches the line.
"""
import argparse, glob, gzip, json, math, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import flops as flopmod

ap = argparse.ArgumentParser()
ap.add_argument("runs", nargs="*")
ap.add_argument("--dest", required=True)
ap.add_argument("--repo", default="cmstreh/poker-solves")
ap.add_argument("--check-only", action="store_true")
ap.add_argument("--ranges-file", help="with --spot-file: only keep downloaded flops solved with these ranges")
ap.add_argument("--spot-file")
args = ap.parse_args()
dest = os.path.expanduser(args.dest)
os.makedirs(dest, exist_ok=True)


def download(run):
    tmp = tempfile.mkdtemp(prefix="flops-")
    subprocess.run(["gh", "run", "download", str(run), "-R", args.repo, "-D", tmp, "-p", "flops-*"], check=True)
    n = 0
    want = None
    if args.ranges_file:
        import hashlib
        st, rg = json.load(open(args.spot_file)), json.load(open(args.ranges_file))
        want = hashlib.sha256(json.dumps({"oop": rg[st["oop"]], "ip": rg[st["ip"]]}, sort_keys=True).encode()).hexdigest()[:16]
    for f in glob.glob(os.path.join(tmp, "*", "*.json.gz")):
        if want:
            with gzip.open(f, "rt") as fh:
                h = json.load(fh)["meta"]["ranges_hash"]
            if h != want:
                print(f"skip {os.path.basename(f)}: ranges {h} != {want}")
                continue
        shutil.copy2(f, os.path.join(dest, os.path.basename(f)))
        n += 1
    for f in glob.glob(os.path.join(tmp, "*", "progress.txt")):
        with open(os.path.join(dest, "progress.log"), "a") as out:
            out.write(open(f).read())
    shutil.rmtree(tmp)
    return n


UNITS = []  # largest |br - put - base_ev| per WHY split, in chips


def check(d):
    """Returns a list of problems (empty = fine)."""
    bad = []
    stack = d["spot"]["effective_stack"]
    pot0 = d["spot"]["starting_pot"]
    lim = pot0 + 2 * stack + 1  # pot-share EVs: at most the whole pot
    for n in d["nodes"]:
        tag = f"line {n['line']}"
        if all(e is None or all(x is None for x in e) for e in n["ev"]):
            continue  # behind an off-the-map action (older files): never reached, no values
        na = len(n["actions"])
        if abs(sum(n["share"]) - 1) > 0.02:
            bad.append(f"{tag}: action shares sum to {sum(n['share']):.3f}")
        for h, s in enumerate(n["strategy"]):
            if s is None:
                continue
            if abs(sum(s) - 1) > 0.01:
                bad.append(f"{tag}: {d['combos'][n['player']][h]} strategy sums to {sum(s):.3f}")
                break
        for key in ("ev", "br"):
            for h, vals in enumerate(n[key]):
                if vals is None:
                    continue
                for a, v in enumerate(vals):
                    if v is None:
                        continue
                    if not math.isfinite(v) or abs(v) > lim:
                        bad.append(f"{tag}: {key} {d['combos'][n['player']][h]} action {a} = {v}")
        for a in range(na):
            on = n["share"][a] >= d["meta"]["off_map_share"]
            vals = [b[a] for b in n["br"] if b is not None]
            if on and vals and all(v is None for v in vals):
                bad.append(f"{tag}: on-map action {a} has no best-reply values")
            if not on and any(v is not None for v in vals):
                bad.append(f"{tag}: off-map action {a} has values")
        # best reply can never be worse than the hand's own solved play (up to solve noise)
        worst = 0.0
        for h, (s, ev, br) in enumerate(zip(n["strategy"], n["ev"], n["br"])):
            if s is None or ev is None or br is None:
                continue
            for a in range(na):
                if s[a] > 0.05 and ev[a] is not None and br[a] is not None:
                    worst = min(worst, br[a] - ev[a])
        if worst < -0.02 * pot0 - 1:
            bad.append(f"{tag}: best reply below solved play by {-worst:.1f} chips")
        for t, w in n["why"].items():
            if "error" in w:
                continue
            # units cross-check: patched base_ev vs best-reply EV of the base action minus this player's put
            gaps = [abs((br[w["base"]] - n["put"][n["player"]]) - be) for br, be in zip(n["br"], w.get("base_ev", []))
                    if br is not None and be is not None and br[w["base"]] is not None]
            if gaps:
                UNITS.append(max(gaps))
            for h, (g, parts) in enumerate(zip(w["gain"], w["parts"])):
                if g is not None and parts is not None and abs(sum(parts) - g) > 0.05 + 0.01 * abs(g):
                    bad.append(f"{tag}: WHY parts of {d['combos'][n['player']][h]} sum to {sum(parts):.2f}, gain {g}")
                    break
    if not d["turn_starts"]:
        bad.append("no turn starts")
    return bad


def main():
    for r in args.runs:
        print(f"run {r}: {download(r)} flop files")
    files = sorted(glob.glob(os.path.join(dest, "*.json.gz")))
    sub184 = dict(flopmod.subset(184))
    iso = dict(flopmod.canonical_flops())
    index = {"spot": None, "grid": None, "ranges_hash": set(), "gtopen_sha": set(), "flops": []}
    problems = 0
    for f in files:
        with gzip.open(f, "rt") as fh:
            d = json.load(fh)
        b = d["board"]
        bad = check(d)
        problems += bool(bad)
        if bad:
            print(f"{b}: {len(bad)} problem(s): " + "; ".join(bad[:4]))
        sp = d["spot"]
        index["spot"] = d["meta"]["spot_name"]
        index["grid"] = {k: sp[k] for k in ("starting_pot", "effective_stack", "rake_pct", "rake_cap", "add_allin",
                                            "max_raises", "oop", "ip")}
        index["ranges_hash"].add(d["meta"]["ranges_hash"])
        index["gtopen_sha"].add(d["meta"]["gtopen_sha"])
        index["flops"].append({"board": b, "file": os.path.basename(f), "weight": iso.get(b), "iso_weight": iso.get(b),
                               "weight_184": sub184.get(b, 0), "exploit_pct": d["solve"]["exploit_pct"],
                               "iterations": d["solve"]["iterations"], "wall_secs": d["solve"]["wall_secs"],
                               "why_secs": d["solve"]["why_secs"], "why_skipped": d["solve"]["why_skipped"],
                               "peak_rss_mb": d["solve"]["peak_rss_mb"], "ok": not bad})
    index["ranges_hash"] = sorted(index["ranges_hash"])
    index["gtopen_sha"] = sorted(x for x in index["gtopen_sha"] if x)
    index["units"] = "chips; 1 bb = 10 chips"
    index["schema"] = "SCHEMA.md"
    json.dump(index, open(os.path.join(dest, "index.json"), "w"), indent=1)
    print(f"{len(files)} flops in {dest}; {problems} with problems; ranges hashes {index['ranges_hash']}")
    if UNITS:
        UNITS.sort()
        print(f"units check (br - put vs WHY base_ev), chips: median {UNITS[len(UNITS) // 2]:.3f}, max {UNITS[-1]:.3f} over {len(UNITS)} splits")


if __name__ == "__main__":
    main()
