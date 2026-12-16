#!/usr/bin/env python3
# rep16.py (Dec 16; the owner: "since our last check how much did qqq make"): wallet 4's token coins of 1.3+ SOL, Dec 12 00:38 UTC -> Dec 16,
# replayed by qqqfast.py at 0.5 SOL a copy: qqq's frozen exit (tp 4x), the fast rule now in the box's config (2x, held for 4x when 2x came
# within 30 s), and tp 2x; buyable = paid with a float of the new box's config (WBTC, PUMP, hSOL) or a token with a PumpSwap pool.
#   python3 -I poolchk.py LAND0_DIR LAND1_DIR   (pools.json, on chain), then STAKE=S python3 -I -W ignore rep16.py LAND0_DIR LAND1_DIR (the replay run at STAKE=S)
import pickle, json, collections, sys, os, datetime as dt
import numpy as np
VN = ["tp2", "tp2.5", "tp3", "tp4", "tp5", "none"]
FASTT = [3, 5, 10, 20, 30, 60]; DS = [0.15, 0.2, 0.25, 0.3, 0.4]
VN += [f"fast{T}->4x" for T in FASTT] + [f"fast{T}->none" for T in FASTT] + [f"fast{T}->tr0.25" for T in FASTT]
VN += [f"none+tr2/{d}" for d in DS] + [f"tp4+tr2/{d}" for d in DS] + [f"none+tr3/{d}" for d in DS] + ["tp2+floor"]
W4 = "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"; ST = float(os.environ.get("STAKE", 0.5))   # (the replay must be run at this stake: it moves the curve)
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
NEW = {"3NZ9JMVB": "WBTC", "pumpCmXq": "PUMP", "he1iusmf": "hSOL"}
for LAND, d in ((1, sys.argv[2]), (0, sys.argv[1])):
    POOLS = json.load(open(os.path.join(d, "pools.json"))) if os.path.exists(os.path.join(d, "pools.json")) else {}
    B = pickle.load(open(os.path.join(d, "qqqexit.pkl"), "rb"))
    X = sorted({(x[5], round(x[0], 1)): x for w, v in B.items() if w == W4 for x in v if x[1] and x[2] >= 1.3}.values(), key=lambda x: x[0])
    def route(q): return "SOL" if q in (SOLQ, WSOL) else NEW[q[:8]] if q[:8] in NEW else "SPCX" if q[:8] == "SPCXxcqX" else "pool" if POOLS.get(q) else "none"
    R = collections.Counter(route(x[4]) for x in X)
    print(f"\n#### {'A FULL SLOT LATE' if LAND else 'IN ITS OWN SLOT'}: {len(X)} of its token buys of 1.3+ replayed (by route: {dict(R)}) ####")
    S = [x for x in X if route(x[4]) not in ("none", "SPCX")]
    days = sorted({dt.datetime.fromtimestamp(x[0], dt.timezone.utc).strftime("%b %d") for x in S}, key=lambda s: dt.datetime.strptime(s, "%b %d"))
    print(f"  {'exit':22s} {'copies':>6s} {'SOL':>7s} {'-best2':>7s} {'-best5':>7s} {'won':>5s} {'maxDD':>6s} {'low':>6s}  " + " ".join(f"{d:>7s}" for d in days))
    for lab in ("tp4", "fast30->4x", "tp2"):
        i = VN.index(lab); v = np.array([x[3][i] * ST for x in S]); s = np.sort(v)
        byd = collections.defaultdict(float)
        for x, r in zip(S, v): byd[dt.datetime.fromtimestamp(x[0], dt.timezone.utc).strftime("%b %d")] += r
        name = {"tp4": "qqq's exit (tp 4x)", "fast30->4x": "fast rule (new box)", "tp2": "tp 2x"}[lab]
        print(f"  {name:22s} {len(v):6d} {v.sum():+7.2f} {s[:-2].sum():+7.2f} {s[:-5].sum():+7.2f} {int((v > 0).sum()):5d} {float(np.max(np.maximum.accumulate(np.maximum(np.cumsum(v), 0)) - np.cumsum(v))):6.2f} {min(0.0, float(np.cumsum(v).min())):+6.2f}  " + " ".join(f"{byd[d]:+7.2f}" for d in days))
    sp = [x for x in X if route(x[4]) == "SPCX"]
    if sp: print(f"  (SPCX-paid, no longer held: {len(sp)} copies, qqq's exit {sum(x[3][VN.index('tp4')] * ST for x in sp):+.2f} SOL)")
    if LAND:
        print("  copies, qqq's exit, a slot late: time UTC, coin, its SOL, paid with, net SOL")
        for x in S: print(f"    {dt.datetime.fromtimestamp(x[0], dt.timezone.utc):%b %d %H:%M}  {x[5][:8]}  {x[2]:5.2f}  {route(x[4]):5s}  {x[3][VN.index('tp4')] * ST:+.3f}  fast {x[3][VN.index('fast30->4x')] * ST:+.3f}")
