# dd.py (Dec 12; the owner: "each week made how much? and at one sol, what is the max drawdown?"): qqq's slice (token coins of
# 1.3+, buyable), at 0.5 and 1.0 SOL a copy (each replayed at its own stake: the buy's impact grows with it), by week, the max
# drawdown (the deepest fall of the running total from its high, every copy counted in the order of its buy), the worst day.
import pickle, json, collections, os, sys, datetime as dt
import numpy as np
sys.argv = ["fastrep.py", "x", "x"]
exec(open("q2/bin/fastrep.py").read().split("HDR =")[0])   # VN, load(), week()
IX = [("tp 2x", VN.index("tp2")), ("tp 4x (now)", VN.index("tp4")), ("fast rule", VN.index("fast30->4x"))]
for LAND in (1, 0):
    print(f"\n######## {'A FULL SLOT LATE' if LAND else 'IN ITS OWN SLOT'} ########")
    for ST_, pre in ((0.5, "f"), (1.0, "f1")):
        X = load(f"q2/{pre}_old_L{LAND}/qqqexit.pkl,q2/{pre}_new_L{LAND}/qqqexit.pkl")
        print(f"\n  {ST_:g} SOL a copy, {len(X)} copies, Nov 14 - Dec 12")
        print(f"  {'exit':12s} {'W1':>7s} {'W2':>7s} {'W3':>7s} {'W4':>7s} {'total':>8s} {'max drawdown':>13s} {'worst day':>10s} {'lowest':>7s}")
        for nm, i in IX:
            v = np.array([x[3][i] * ST_ for x in X]); w = np.zeros(4); d = collections.defaultdict(float)
            for x, r in zip(X, v): w[week(x[0])] += r; d[int(x[0] // 86400)] += r
            c = np.cumsum(v); dd = float(np.max(np.maximum.accumulate(np.maximum(c, 0)) - c))
            print(f"  {nm:12s} " + " ".join(f"{a:+7.2f}" for a in w) + f" {v.sum():+8.2f} {-dd:13.2f} {min(d.values()):+10.2f} {min(0, c.min()):+7.2f}")
