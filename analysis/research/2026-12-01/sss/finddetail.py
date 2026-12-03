#!/usr/bin/env python3
# finddetail.py (`sss find detail [N]`): the top N (20) PASS wallets of the last sss find again, with the risk of their tested setup,
# one copy at a time at 0.25 SOL: the worst fall from a high (max drawdown, SOL), the average, shortest and median hold (its buy to
# our sale, s). Reads each part's detail.json, written by slices.py (ONLYW = these wallets only, FIND_JSON = detail.json).
#   python3 -I finddetail.py FIND_DIR prep N   (writes top.json, each part's wanted list)      python3 -I finddetail.py FIND_DIR show
import glob, json, os, sys

F, MODE = sys.argv[1], sys.argv[2]
if MODE == "prep":
    N = int(sys.argv[3]) if len(sys.argv) > 3 else 20; R = []
    for f in sorted(glob.glob(os.path.join(F, "part_*", "find.json"))):
        try: R += [dict(r, part=os.path.dirname(f)) for r in json.load(open(f)) if r["ok"]]
        except Exception: pass
    R.sort(key=lambda r: -r["wo2"]); top = R[:N]
    json.dump([r["wallet"] for r in top], open(os.path.join(F, "top.json"), "w"))
    for d in sorted({r["part"] for r in top}):
        json.dump([r["wallet"] for r in top if r["part"] == d], open(os.path.join(d, "only.json"), "w"))
    print("\n".join(sorted({r["part"] for r in top})))
else:
    top = json.load(open(os.path.join(F, "top.json"))); D = {}
    for f in glob.glob(os.path.join(F, "part_*", "detail.json")):
        for r in json.load(open(f)): D[r["wallet"]] = r
    print("THE TOP PASS WALLETS OF THE LAST SSS FIND, their tested setup one copy at a time at 0.25 SOL: SOL half 1 | half 2 and in all, the "
          "worst fall from a high (max drawdown), and how long a copy is held (its buy to our sale)")
    print(f"   {'#':>3s} {'wallet':10s} {'half 1':>7s} {'half 2':>7s} {'total':>7s} | {'max drawdown':>12s} | {'hold avg':>8s} {'min':>5s} {'median':>6s} | copies")
    for k, w in enumerate(top):
        r = D.get(w)
        if not r: print(f"   {k + 1:3d} {w[:8]:10s} (not recomputed)"); continue
        print(f"   {k + 1:3d} {w[:8]:10s} {r['h1']:+7.2f} {r['h2']:+7.2f} {r['h1'] + r['h2']:+7.2f} | {-r['dd']:12.2f} | {r['havg']:7.0f}s {r['hmin']:4.0f}s {r['hmed']:5.0f}s | "
              f"{r['n1']}|{r['n2']}")
