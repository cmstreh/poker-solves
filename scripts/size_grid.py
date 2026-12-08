"""Report GTOpen tree memory for grid variants without solving: a tree over the cap is refused with its size;
one that fits is built and its build info printed. Usage: size_grid.py spots/X.json ranges/Y.json BOARD"""
import json, re, sys, urllib.request, urllib.error
spot_t, rng, board = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), sys.argv[3]
F = "25,33,50,75,100,150"
VARIANTS = {  # name: (ip flop, oop flop raise, turn, river, max_raises)
    "plan":            (F, "3x", "50,75,125", "50,75,125", 3),
    "tr2_mr3":         (F, "3x", "50,100", "50,100", 3),
    "tr2_mr2":         (F, "3x", "50,100", "50,100", 2),
    "tr1_mr3":         (F, "3x", "75", "75", 3),
    "tr3_mr2":         (F, "3x", "50,75,125", "50,75,125", 2),
    "t2r1_mr3":        (F, "3x", "50,100", "75", 3),
    "t3r2_mr2":        (F, "3x", "50,75,125", "50,100", 2),
    "flop5_tr2_mr3":   ("25,33,50,75,125", "3x", "50,100", "50,100", 3),
}
for name, (ipf, xr, t, r, mr) in VARIANTS.items():
    s = dict(spot_t["spot"], board=board, range_oop=rng[spot_t["oop"]], range_ip=rng[spot_t["ip"]], max_raises=mr)
    s["ip"] = [{"bet": ipf, "raise": "3x", "donk": ""}, {"bet": t, "raise": "3x", "donk": ""}, {"bet": r, "raise": "3x", "donk": ""}]
    s["oop"] = [{"bet": "", "raise": xr, "donk": ""}, {"bet": t, "raise": "3x", "donk": ""}, {"bet": r, "raise": "3x", "donk": ""}]
    req = urllib.request.Request("http://127.0.0.1:3737/api/spot", data=json.dumps(s).encode(), headers={"Content-Type": "application/json"})
    try:
        out = urllib.request.urlopen(req, timeout=600).read().decode()
    except urllib.error.HTTPError as e:
        out = e.read().decode()[:300]
    m = re.search(r"\((\d+) MB of solver data \+ (\d+) MB of tree", out)
    if m:
        print(f"{name:16s} TOO BIG: solver {m.group(1)} MB + tree {m.group(2)} MB", flush=True)
    else:
        try:
            info = json.loads(out if out.startswith("{") else "{}")
        except ValueError:
            info = {}
        print(f"{name:16s} FITS: " + (json.dumps(info)[:260] if info else out), flush=True)
