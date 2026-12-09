"""Keep a flop batch going: collect every finished Solve-flops run into the library, and if no run is in
progress and flops are still missing, dispatch the next run for exactly those flops. Safe to run from cron.

Usage: continue_batch.py --dest ~/pokertrainer/library/btn_bb_srp [--spot btn_bb_srp] [--ranges btn_bb_srp]
                         [--flops 184] [--repo cmstreh/poker-solves] [--dry-run]
"""
import argparse, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import flops as flopmod

ap = argparse.ArgumentParser()
ap.add_argument("--dest", required=True)
ap.add_argument("--spot", default="btn_bb_srp")
ap.add_argument("--ranges", default="btn_bb_srp")
ap.add_argument("--flops", type=int, default=184)
ap.add_argument("--repo", default="cmstreh/poker-solves")
ap.add_argument("--dry-run", action="store_true")
args = ap.parse_args()
dest = os.path.expanduser(args.dest)
os.makedirs(dest, exist_ok=True)
seen_path = os.path.join(dest, ".collected_runs")
seen = set(open(seen_path).read().split()) if os.path.exists(seen_path) else set()
ROOT = os.path.dirname(HERE)
RANGES = os.path.join(ROOT, "ranges", args.ranges + ".json")
SPOT = os.path.join(ROOT, "spots", args.spot + ".json")


def gh(*a):
    return subprocess.run(["gh", *a, "-R", args.repo], check=True, capture_output=True, text=True).stdout


runs = json.loads(gh("run", "list", "--workflow", "solve.yml", "--limit", "50", "--json",
                     "databaseId,status,conclusion,displayTitle,createdAt"))
mine = runs
running = [r for r in mine if r["status"] != "completed"]
new_done = [r for r in mine if r["status"] == "completed" and str(r["databaseId"]) not in seen]
for r in new_done:
    arts = json.loads(subprocess.run(["gh", "api", f"repos/{args.repo}/actions/runs/{r['databaseId']}/artifacts"],
                                     check=True, capture_output=True, text=True).stdout)
    if not any(a["name"].startswith(f"flops-{args.spot}-") for a in arts.get("artifacts", [])):
        seen.add(str(r["databaseId"]))
        continue
    if args.dry_run:
        print("would collect", r["databaseId"])
        continue
    subprocess.run([sys.executable, os.path.join(HERE, "collect.py"), str(r["databaseId"]), "--dest", dest,
                    "--repo", args.repo, "--ranges-file", RANGES, "--spot-file", SPOT], check=True)
    seen.add(str(r["databaseId"]))
if not args.dry_run:
    open(seen_path, "w").write("\n".join(sorted(seen)) + "\n")

have = {f[:-len(".json.gz")] for f in os.listdir(dest) if f.endswith(".json.gz")}
want = [b for b, _ in flopmod.subset(args.flops)]
todo = [b for b in want if b not in have]
print(f"{len(want) - len(todo)}/{len(want)} flops in {dest}; {len(running)} run(s) in progress")
if todo and not running:
    cmd = ["workflow", "run", "solve.yml", "-f", f"spot={args.spot}", "-f", f"ranges={args.ranges}",
           "-f", f"todo={' '.join(todo)}", "-f", "shards=18", "-f", "why=yes", "-f", "why_budget=1200"]
    if args.dry_run:
        print("would dispatch", len(todo), "flops")
    else:
        gh(*cmd)
        print("dispatched", len(todo), "flops")
