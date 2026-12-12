# holdsim.py (Dec 12): does copying wallet 4's token buys of 0.5-1.0 SOL as well as its 1.3+ help when the bot holds at most
# max_open coins (a buy is skipped while max_open are open, or while the coin is held)? qqqhold.py's copies (each copy's hold time
# kept), 0.5 SOL a copy, the take profit as qqq runs (4x) and the fast rule.
import pickle, json, collections, os, sys
import numpy as np
FASTT = [3, 5, 10, 20, 30, 60]; DS = [0.15, 0.2, 0.25, 0.3, 0.4]
VN = ["tp2", "tp2.5", "tp3", "tp4", "tp5", "none"] + [f"fast{T}->4x" for T in FASTT] + [f"fast{T}->none" for T in FASTT] + [f"fast{T}->tr0.25" for T in FASTT]
VN += [f"none+tr2/{d}" for d in DS] + [f"tp4+tr2/{d}" for d in DS] + [f"none+tr3/{d}" for d in DS] + ["tp2+floor"]
D0 = len(VN); H4, HF = D0 + 6, D0 + 7
W4 = "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"; ST = 0.5
WK = [1794614400, 1795219200, 1795824000, 1796428800, 1797035880]
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
POOLS = {}
for f in ("q2/w4old/pools.json", "q2/w4sol/pools.json", "dec12/out05/pools.json"):
    if os.path.exists(f): POOLS.update(json.load(open(f)))
HELD = {"3NZ9JMVB", "pumpCmXq", "SPCXxcqX", "he1iusmf"}
def buyable(q): return q in (SOLQ, WSOL) or q[:8] in HELD or bool(POOLS.get(q))
def load(paths):
    out = {}
    for p in paths.split(","):
        for x in pickle.load(open(p, "rb")).get(W4, []):
            if x[1] and buyable(x[4]): out[(x[5], round(x[0], 1))] = x
    return sorted(out.values(), key=lambda x: x[0])
def week(t): return next((k for k in range(4) if WK[k] <= t < WK[k + 1]), None)
def sim(X, K, vi, hi):
    open_ = []; took = []
    for x in X:
        t = x[0]; open_ = [(e, m) for e, m in open_ if e > t]
        if any(m == x[5] for _, m in open_) or len(open_) >= K: continue
        open_.append((t + x[3][hi], x[5])); took.append(x)
    v = np.array([x[3][vi] * ST for x in took]); w = np.zeros(4)
    for x, r in zip(took, v): w[week(x[0])] += r
    c = np.cumsum(v); dd = float(np.max(np.maximum.accumulate(np.maximum(c, 0)) - c)) if len(c) else 0.0
    return len(took), v.sum(), np.sort(v)[:-5].sum(), w, dd
for LAND in (1, 0):
    X = load(f"q2/h_old_L{LAND}/qqqexit.pkl,q2/h_new_L{LAND}/qqqexit.pkl")
    print(f"\n######## {'A FULL SLOT LATE' if LAND else 'IN ITS OWN SLOT'}: wallet 4's token coins, buyable, Nov 14 - Dec 12, 0.5 SOL a copy ########")
    print(f"  {'what is copied':24s} {'exit':10s} {'max open':>8s} {'copies':>6s} {'SOL':>7s} {'-best5':>7s}  {'W1':>6s} {'W2':>6s} {'W3':>6s} {'W4':>6s}  wk+  drawdown")
    SL = [("1.3+ (as it runs)", lambda s: s >= 1.3), ("1.3+ and 0.5-1.0", lambda s: s >= 1.3 or 0.5 <= s < 1.0), ("0.5+ (1.0-1.3 too)", lambda s: s >= 0.5), ("0.5-1.0 alone", lambda s: 0.5 <= s < 1.0)]
    for nm, f in SL:
        Y = [x for x in X if f(x[2])]
        for en, vi, hi in (("tp 4x", VN.index("tp4"), H4), ("fast rule", VN.index("fast30->4x"), HF)):
            for K in (1, 2, 3, 99):
                n, s, s5, w, dd = sim(Y, K, vi, hi)
                print(f"  {nm:24s} {en:10s} {('all' if K == 99 else K):>8} {n:6d} {s:+7.2f} {s5:+7.2f}  " + " ".join(f"{a:+6.2f}" for a in w) + f"  {int((w > 0).sum())}/4  {-dd:+7.2f}")
        print()
