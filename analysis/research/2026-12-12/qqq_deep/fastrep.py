# fastrep.py (Dec 12; the owner: "if coins jump really rapidly to more than 2x can we catch more?"). qqq's frozen exit with its take
# profit swapped (qqqfast.py): tp 2x / 4x / none, "fast" rules (2x reached within T s of its buy -> hold for 4x / no tp / a 25% trail,
# else sell at 2x), and trails armed at 2x or 3x. Wallet 4's token coins of 1.3+ SOL, buyable, Nov 14 - Dec 12, 0.5 SOL a copy, by week.
#   python3 -I fastrep.py LAND0_PICKLE,... LAND1_PICKLE,...
import pickle, json, collections, sys, os
import numpy as np
FASTT = [3, 5, 10, 20, 30, 60]; DS = [0.15, 0.2, 0.25, 0.3, 0.4]
VN = ["tp2", "tp2.5", "tp3", "tp4", "tp5", "none"]
VN += [f"fast{T}->4x" for T in FASTT] + [f"fast{T}->none" for T in FASTT] + [f"fast{T}->tr0.25" for T in FASTT]
VN += [f"none+tr2/{d}" for d in DS] + [f"tp4+tr2/{d}" for d in DS] + [f"none+tr3/{d}" for d in DS] + ["tp2+floor"]
DN = ["t2", "t4", "peak600", "peakall", "v_tp2_px", "tpeak"]; D0 = len(VN)
W4 = "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"; ST = 0.5
WK = [1794614400, 1795219200, 1795824000, 1796428800, 1797035880]
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
POOLS = {}
for f in ("q2/w4old/pools.json", "q2/w4sol/pools.json", "dec12/out05/pools.json"):
    if os.path.exists(f): POOLS.update(json.load(open(f)))
HELD = {"3NZ9JMVB": "WBTC", "pumpCmXq": "PUMP", "SPCXxcqX": "SPCX", "he1iusmf": "hSOL"}
def route(q): return "SOL" if q in (SOLQ, WSOL) else "float" if q[:8] in HELD else "pool" if POOLS.get(q) else "none"
def load(paths):
    out = {}
    for p in paths.split(","):
        for w, v in pickle.load(open(p, "rb")).items():
            if w == W4:
                for x in v:
                    if x[1] and x[2] >= 1.3 and route(x[4]) != "none": out[(x[5], round(x[0], 1))] = x
    return sorted(out.values(), key=lambda x: x[0])
def week(t): return next((k for k in range(4) if WK[k] <= t < WK[k + 1]), None)
def line(lab, X, i):
    v = np.array([x[3][i] * ST for x in X]); s = np.sort(v); w = np.zeros(4)
    for x, r in zip(X, v):
        k = week(x[0]); w[k] += r
    d = collections.defaultdict(float)
    for x, r in zip(X, v): d[int(x[0] // 86400)] += r
    print(f"  {lab:20s} {len(v):4d} {v.sum():+7.2f} {s[:-3].sum():+7.2f} {s[:-5].sum():+7.2f}  {int((w > 0).sum())}/4  " + " ".join(f"{a:+6.2f}" for a in w)
          + f"  {sum(1 for a in d.values() if a > 0):2d}/{len(d):<2d} {min(d.values()):+6.2f}")
    return v.sum()
HDR = f"  {'exit (rest as qqq)':20s} {'n':>4s} {'SOL':>7s} {'-best3':>7s} {'-best5':>7s}  wk+  {'W1':>6s} {'W2':>6s} {'W3':>6s} {'W4':>6s}  days+ worst day"
for LAND, P in ((1, sys.argv[2]), (0, sys.argv[1])):
    X = load(P)
    print(f"\n######## {'A FULL SLOT LATE' if LAND else 'AT THE END OF ITS OWN SLOT'}: {len(X)} copies (token coins 1.3+, buyable), 0.5 SOL ########")
    D = np.array([x[3][D0:] for x in X]); t2, t4, pk6, pka, v2, tpk = D.T
    r2 = np.isfinite(t2); print(f"\n  reached 2x its price: {r2.sum()} of {len(X)}; of them reached 4x: {np.isfinite(t4[r2]).sum()}")
    print(f"  {'time to 2x after its buy':26s} {'n':>4s} {'4x+ by 600s':>11s} {'peak by 600s':>12s} {'median peak':>11s} {'net at 2x sale':>14s} {'tp2 SOL':>8s} {'tp4 SOL':>8s} {'none SOL':>8s}")
    for a, b in ((0, 3), (3, 10), (10, 30), (30, 60), (60, 180), (180, 1e9)):
        m = r2 & (t2 >= a) & (t2 < b)
        if not m.any(): continue
        sel = [x for x, k in zip(X, m) if k]
        print(f"  {a:>5g} - {b:<6g} s              {m.sum():4d} {int((pk6[m] >= 4).sum()):6d} ({(pk6[m] >= 4).mean() * 100:3.0f}%) {np.mean(pk6[m]):10.2f}x {np.median(pk6[m]):10.2f}x "
              f"{np.nanmedian(v2[m]) * 100:+10.0f}% "
              f"{sum(x[3][0] for x in sel) * ST:+8.2f} {sum(x[3][3] for x in sel) * ST:+8.2f} {sum(x[3][5] for x in sel) * ST:+8.2f}")
    print("\n" + HDR)
    for i, nm in enumerate(VN[:-1]): line(nm, X, i)
