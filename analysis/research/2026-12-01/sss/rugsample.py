#!/usr/bin/env python3
# rugsample.py (`sss rug sample`; Dec 5): the regular coins' results were too good to take on trust (creators re-making hundreds of coins
# at +40-90% a copy, 12 of 12 days): print coins to read ON CHAIN, the best of the busiest winning creators and of the 0.05-0.2 SOL dev
# buy / empty bundle band, at random within each, with what the replay says of them. Checked by hand with Helius: the create's Mayhem flag
# (a Mayhem coin whose agent only bought would pass rugs.py's filter) and whether the reserves follow the tape's trades (a gap on the
# tape would credit us a price no trade made).
#   python3 -I rugsample.py OUT_DIR [EXIT]
import collections, os, pickle, random, sys
import numpy as np

OUT = sys.argv[1]; EX = sys.argv[2] if len(sys.argv) > 2 else "tp2/na150"
D = pickle.load(open(os.path.join(OUT, "coins.pkl"), "rb"))
# (Dec 5, sss rug sample: the coins rugs.py's reserve test let through as "regular" were Mayhem coins too, on chain (their CreateV2's flag
# set, pump.fun's agent BwWK17cb trading them); the reserve test looked at the price's future, kept the agent's coins that went UP and so
# flattered every regular number. A coin is Mayhem when the agent bought it in its first 15 s (rugs.py's early buyers), whatever the price
# did; and the reserve test's coins stay out too. AGENT=0 turns the agent test off.)
AGENT = "BwWK17cbHxwWBKZkUYvzxLcNQ1YVyaFezduWbtm2de6s"
_aid = {u for u, w in D["wallet"].items() if w == AGENT}
def is_mayhem(c): return bool(c.get("mayhem")) or (os.environ.get("AGENT") != "0" and any(u in _aid for u in c["early"]))
C = [c for c in D["coins"] if not is_mayhem(c) and c.get("E1")]
random.seed(11)
by = collections.defaultdict(list)
for c in C: by[c["creator"]].append(c)
top = sorted((v for v in by.values() if len(v) >= 100), key=lambda v: -np.mean([c["E1"]["res"][EX][0] for c in v]))[:5]
print(f"THE BUSIEST CREATORS (100+ regular coins), the best 5 by E1 mean, {EX}; three coins of each at random:")
for v in top:
    r = np.array([c["E1"]["res"][EX][0] for c in v])
    print(f"   creator {v[0]['creator']}: {len(v)} coins, E1 {r.mean() * 100:+.1f}% a copy, won {np.mean(r > 0) * 100:.0f}%, dev buy {np.median([c['dev_sol'] for c in v]):.2f} SOL")
    for c in random.sample(v, 3):
        e = c["E1"]; x = e["res"][EX]
        print(f"      {c['mint']}  E1 {x[0] * 100:+6.1f}% ({x[1]} at {x[2]:.0f} s)  peak {e['ath']:.2f}x  low {e.get('low', float('nan')):.2f}x  trades {c['ntr']}")
band = [c for c in C if 0.05 <= c["dev_sol"] < 0.2 and c["b0_n"] == 0]
print(f"\nDEV BUY 0.05-0.2 SOL, EMPTY BUNDLE: {len(band):,} coins; ten winners and five losers at random (E1, {EX}):")
for c in random.sample([c for c in band if c["E1"]["res"][EX][0] > 0], 10) + random.sample([c for c in band if c["E1"]["res"][EX][0] <= 0], 5):
    e = c["E1"]; x = e["res"][EX]
    print(f"      {c['mint']}  E1 {x[0] * 100:+6.1f}% ({x[1]} at {x[2]:.0f} s)  peak {e['ath']:.2f}x  low {e.get('low', float('nan')):.2f}x  trades {c['ntr']}  creator {c['creator'][:8]}")
