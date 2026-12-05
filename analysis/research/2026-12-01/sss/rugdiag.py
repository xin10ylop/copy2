#!/usr/bin/env python3
# rugdiag.py (`sss rug diag`; Dec 5, the owner: "you're not knowing where to look ... focus"). His math rests on the NATURAL FLOOR: bought
# at block 0 right after a small dev buy, the price can only fall under our entry if the wallets that bought BEFORE us sell (the dev and
# the create slot's other buyers): a dead coin should cost us the fees, about -4%, and a pump pays +100%+. The replay (checked on a
# clean coin: up and back down = -3.8%) says the tape's losers lose far more. This shows how much more, by the dev buy and the bundle, and
# names coins with a SMALL dev buy, no bundle and a big loss, to read on chain who sold under our entry.
#   python3 -I rugdiag.py OUT_DIR [EXIT]
import collections, os, pickle, sys
import numpy as np

OUT = sys.argv[1]; EX = sys.argv[2] if len(sys.argv) > 2 else "tp2/na150"
D = pickle.load(open(os.path.join(OUT, "coins.pkl"), "rb")); C = D["coins"]
# (Dec 5, sss rug sample: the coins rugs.py's reserve test let through as "regular" were Mayhem coins too, on chain (their CreateV2's flag
# set, pump.fun's agent BwWK17cb trading them); the reserve test looked at the price's future, kept the agent's coins that went UP and so
# flattered every regular number. A coin is Mayhem when the agent bought it in its first 15 s (rugs.py's early buyers), whatever the price
# did; and the reserve test's coins stay out too. AGENT=0 turns the agent test off.)
AGENT = "BwWK17cbHxwWBKZkUYvzxLcNQ1YVyaFezduWbtm2de6s"
_aid = {u for u, w in D["wallet"].items() if w == AGENT}
def is_mayhem(c): return bool(c.get("mayhem")) or (os.environ.get("AGENT") != "0" and any(u in _aid for u in c["early"]))
print(f"Mayhem-mode coins (the agent in its first 15 s, or the reserve test): {sum(is_mayhem(c) for c in C):,} of {len(C):,}; the table is the REGULAR coins (MAYHEM=1: the Mayhem coins only).")
C = [c for c in C if is_mayhem(c) == (os.environ.get("MAYHEM") == "1")]
print(f"THE FLOOR AT BLOCK 0 (E0, the end of the create slot), exit {EX}, every SOL-priced coin with a trade after it. If the floor held, a coin "
      f"that does not reach the take profit would cost about the fees (-4%).")
print(f"   {'dev buy SOL':>12s} {'bundle':>6s} | {'coins':>7s} | {'mean':>6s} {'won':>5s} {'tp hit':>6s} | {'losers: median':>14s} {'< -10%':>7s} {'< -30%':>7s} {'< -60%':>7s} | {'reached 2x':>10s}")
bands = [(0, 0.05), (0.05, 0.2), (0.2, 0.5), (0.5, 1), (1, 3), (3, 1e9)]
for lo, hi in bands:
    for b0 in ("0", "1-2", "3+"):
        X = [c for c in C if c.get("E0") and lo <= c["dev_sol"] < hi and (c["b0_n"] == 0 if b0 == "0" else 1 <= c["b0_n"] <= 2 if b0 == "1-2" else c["b0_n"] >= 3)]
        if len(X) < 50: continue
        v = np.array([c["E0"]["res"][EX][0] for c in X]); how = [c["E0"]["res"][EX][1] for c in X]; L = v[v <= 0]
        print(f"   {lo:5.2f}-{hi if hi < 1e8 else 99:<6.2f} {b0:>6s} | {len(X):7,d} | {v.mean() * 100:+5.1f}% {np.mean(v > 0) * 100:4.0f}% {np.mean([h == 'tp' for h in how]) * 100:5.0f}% | "
              f"{np.median(L) * 100 if len(L) else float('nan'):+13.1f}% {np.mean(v < -0.1) * 100:6.0f}% {np.mean(v < -0.3) * 100:6.0f}% {np.mean(v < -0.6) * 100:6.0f}% | "
              f"{np.mean([c['E0']['ath'] >= 2 for c in X]) * 100:9.0f}%" + (f"   price low after entry: median {np.median([c['E0']['low'] for c in X]):.2f}x" if X and "low" in X[0]["E0"] else ""))
X = [c for c in C if c.get("E0") and c["dev_sol"] < 0.2 and c["b0_n"] == 0 and c["E0"]["res"][EX][0] < -0.5]
X.sort(key=lambda c: c["E0"]["res"][EX][0])
print(f"\n   {len(X):,} coins with a dev buy under 0.2 SOL, nobody else in the create slot, and a loss over 50% at E0. Twenty of them, to read on chain:")
for c in X[:: max(1, len(X) // 20)][:20]:
    r = c["E0"]["res"][EX]
    print(f"      {c['mint']}  dev buy {c['dev_sol']:.3f} SOL  {r[0] * 100:+6.1f}% ({r[1]} at {r[2]:.0f} s)  peak {c['E0']['ath']:.2f}x  trades {c['ntr']}  creator {c['creator'][:8]}")
