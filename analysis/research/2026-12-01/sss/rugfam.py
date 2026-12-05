#!/usr/bin/env python3
# rugfam.py (`sss rug fam`; Dec 5, the last test of the rug sniper's method). On regular coins the floor holds, but the coins that pump
# are the bundled ones and the bundle dumps under a block-0 entry. One family came out near even on tp2/na150: a dev buy of 3.36-3.49 SOL
# with 5+ other buys in the create slot (about 5,600 coins, 24-29% reach 2x). Does selling BEFORE the dump pay? Every exit of rugs.py on
# that family, day by day, at E0 and E1, both halves of the days; and the walk-forward pick: each day the exit with the best mean on the
# family's coins BEFORE it, scored that day. FAM: DEVLO / DEVHI / B0MIN (default 3.3 / 3.6 / 5).
#   python3 -I rugfam.py OUT_DIR
import collections, datetime as dt, os, pickle, sys
import numpy as np

OUT = sys.argv[1]; ST = 0.25
LO, HI, B0 = float(os.environ.get("DEVLO", 3.3)), float(os.environ.get("DEVHI", 3.6)), int(os.environ.get("B0MIN", 5))
D = pickle.load(open(os.path.join(OUT, "coins.pkl"), "rb")); AGENT = "BwWK17cbHxwWBKZkUYvzxLcNQ1YVyaFezduWbtm2de6s"
_aid = {u for u, w in D["wallet"].items() if w == AGENT}
C = [c for c in D["coins"] if not c.get("mayhem") and not any(u in _aid for u in c["early"]) and LO <= c["dev_sol"] < HI and c["b0_n"] >= B0]
EXN = D.get("exits") or []
for c in C: c["day"] = int(c["ts"] // 86400)
DAYS = sorted({c["day"] for c in C}); TM = DAYS[len(DAYS) // 2] if DAYS else 0
utc = lambda d: dt.datetime.fromtimestamp(d * 86400, dt.timezone.utc).strftime("%b %d")
print(f"THE FAMILY: regular coins with a dev buy of {LO:g}-{HI:g} SOL and {B0}+ other buys in the create slot: {len(C):,} coins, {utc(DAYS[0])} to {utc(DAYS[-1])} "
      f"({len({c['creator'] for c in C}):,} creators), 0.25 SOL a copy. Every exit, half 1 | half 2 (split {utc(TM)}), SOL and % a copy, days up:")
for lab in ("E0", "E1"):
    X = [c for c in C if c.get(lab)]
    print(f"\n   {lab} ({len(X):,} coins; reached 2x after the entry {np.mean([c[lab]['ath'] >= 2 for c in X]) * 100:.0f}%, median time to its peak {np.median([c[lab]['t_ath'] for c in X]):.0f} s):")
    rows = []
    for e in EXN:
        v = np.array([c[lab]["res"][e][0] for c in X if e in c[lab]["res"]])
        if not len(v): continue
        d = np.array([c["day"] for c in X if e in c[lab]["res"]]); h1 = v[d < TM]; h2 = v[d >= TM]
        byd = collections.defaultdict(float)
        for dd, vv in zip(d, v): byd[dd] += vv * ST
        rows.append((e, v, h1, h2, byd))
    for e, v, h1, h2, byd in sorted(rows, key=lambda r: -r[1].mean()):
        print(f"      {e:12s} {v.mean() * 100:+6.1f}% a copy ({v.sum() * ST:+7.2f} SOL), won {np.mean(v > 0) * 100:3.0f}% | half 1 {h1.mean() * 100:+6.1f}% half 2 {h2.mean() * 100:+6.1f}% | "
              f"{sum(1 for x in byd.values() if x > 0)} of {len(byd)} days up")
    # walk-forward: each day the exit with the best mean on the family's coins before it
    tot = 0.0; up = 0; per = []; picks = collections.Counter()
    for d in DAYS[3:]:
        past = [c for c in X if c["day"] < d]; today = [c for c in X if c["day"] == d]
        if not past or not today: continue
        best = max((e for e in EXN if e in past[0][lab]["res"]), key=lambda e: np.mean([c[lab]["res"][e][0] for c in past]))
        s_ = sum(c[lab]["res"][best][0] for c in today) * ST; tot += s_; up += s_ > 0; per.append(s_); picks[best] += 1
    print(f"      WALK-FORWARD (each day the exit best on the days before): {tot:+.2f} SOL on {len(per)} days, {up} up; by day " + " ".join(f"{x:+.2f}" for x in per)
          + f"; exits picked: {dict(picks)}")
