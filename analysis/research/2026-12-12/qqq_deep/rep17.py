#!/usr/bin/env python3
# rep17.py LAND0_DIR LAND1_DIR HP_JSON SOL_CG_JSON (STAKE=S, the replay run at S): rep16.py with "its buys of 1.3+ SOL" drawn at the price
# of each buy's hour (hpcore.py), as the bot draws it live; and the result from the stop (Dec 5 00:00 UTC) to now, by week and by day.
import pickle, json, collections, sys, os, datetime as dt
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import hpcore
VN = ["tp2", "tp2.5", "tp3", "tp4", "tp5", "none"]
FASTT = [3, 5, 10, 20, 30, 60]; DS = [0.15, 0.2, 0.25, 0.3, 0.4]
VN += [f"fast{T}->4x" for T in FASTT] + [f"fast{T}->none" for T in FASTT] + [f"fast{T}->tr0.25" for T in FASTT]
VN += [f"none+tr2/{d}" for d in DS] + [f"tp4+tr2/{d}" for d in DS] + [f"none+tr3/{d}" for d in DS] + ["tp2+floor"]
W4 = "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"; ST = float(os.environ.get("STAKE", 0.5))
NEW = {"3NZ9JMVB": "WBTC", "pumpCmXq": "PUMP", "he1iusmf": "hSOL"}
CUT = [("Dec 5-11", 1796428800, 1797033600), ("Dec 12-18", 1797033600, 9e9)]
for LAND, d in ((1, sys.argv[2]), (0, sys.argv[1])):
    PJ = os.path.join(d, "prices.json") if os.path.exists(os.path.join(d, "prices.json")) else os.environ["PRICES"]
    ratio = hpcore.load(sys.argv[3], sys.argv[4], PJ)
    POOLS = json.load(open(os.path.join(d, "pools.json")))
    B = pickle.load(open(os.path.join(d, "qqqexit.pkl"), "rb"))
    A = sorted({(x[5], round(x[0], 1)): x for w, v in B.items() if w == W4 for x in v if x[1]}.values(), key=lambda x: x[0])
    def route(q): return NEW[q[:8]] if q[:8] in NEW else "SPCX" if q[:8] == "SPCXxcqX" else "pool" if POOLS.get(q) else "none"
    nohist = [x for x in A if route(x[4]) != "none" and ratio(x[4], x[0]) is None and x[2] >= 0.65]
    X = [x for x in A if x[2] * (ratio(x[4], x[0]) or 1.0) >= 1.3]
    S = [x for x in X if route(x[4]) not in ("none", "SPCX")]
    print(f"\n#### {'A FULL SLOT LATE' if LAND else 'IN ITS OWN SLOT'}, {ST:g} SOL a copy: {len(X)} token buys of 1.3+ SOL at the price of their hour "
          f"(by route {dict(collections.Counter(route(x[4]) for x in X))}); buyable {len(S)}" + (f"; {len(nohist)} buyable buys of 0.65+ without a price history, sized at today's" if nohist else "") + " ####")
    days = sorted({dt.datetime.fromtimestamp(x[0], dt.timezone.utc).date() for x in S})
    print(f"  {'exit':20s} {'copies':>6s} {'SOL':>7s} {'-best2':>7s} {'-best5':>7s} {'won':>4s} {'maxDD':>6s} {'low':>6s} " + " ".join(f"{a:>9s}" for a, _, _ in CUT) + "  by day " + " ".join(f"{d_:%d}" .rjust(6) for d_ in days))
    for lab, name in (("tp4", "qqq's exit (tp 4x)"), ("fast30->4x", "fast rule (box)"), ("tp2", "tp 2x")):
        i = VN.index(lab); v = np.array([x[3][i] * ST for x in S]); s = np.sort(v); cum = np.cumsum(v)
        byd = collections.defaultdict(float)
        for x, r in zip(S, v): byd[dt.datetime.fromtimestamp(x[0], dt.timezone.utc).date()] += r
        cut = [sum(r for x, r in zip(S, v) if lo <= x[0] < hi) for _, lo, hi in CUT]
        print(f"  {name:20s} {len(v):6d} {v.sum():+7.2f} {s[:-2].sum():+7.2f} {s[:-5].sum():+7.2f} {int((v > 0).sum()):4d} {float(np.max(np.maximum.accumulate(np.maximum(cum, 0)) - cum)):6.2f} {min(0.0, float(cum.min())):+6.2f} "
              + " ".join(f"{c:+9.2f}" for c in cut) + "         " + " ".join(f"{byd[d_]:+6.2f}" for d_ in days))
    sp = [x for x in X if route(x[4]) == "SPCX"]
    if sp: print(f"  (SPCX-paid, not held now: {len(sp)} copies, qqq's exit {sum(x[3][VN.index('tp4')] * ST for x in sp):+.2f})")
    SID = {id(x) for x in S}; flip_in = [x for x in S if x[2] < 1.3]; flip_out = [x for x in A if route(x[4]) not in ("none", "SPCX") and x[2] >= 1.3 and id(x) not in SID]
    print(f"  against today's price: {len(flip_in)} buyable copies 1.3+ only at their hour ({sum(x[3][3] * ST for x in flip_in):+.2f} on qqq's exit), "
          f"{len(flip_out)} 1.3+ only at today's price ({sum(x[3][3] * ST for x in flip_out):+.2f})")
