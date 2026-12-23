#!/usr/bin/env python3
# rep18.py LAND0_DIR LAND1_DIR SIZE_JSON HIST_JSON (STAKE=S, the replay run at S with SIZES=SIZE_JSON): qqq since the stop, each buy sized
# at the price of its minute (jupsize.py). Prints the totals, the days, the split at the last check, the buys not replayed, the edge.
import collections, datetime as dt, json, os, pickle, sys
import numpy as np
IX = {"tp4": 3, "fast30->4x": 10, "tp2": 0}; ST = float(os.environ.get("STAKE", 0.5)); FLO = {"3NZ9JMVB": "WBTC", "pumpCmXq": "PUMP", "he1iusmf": "hSOL"}
SP = float(os.environ.get("SPLIT", 1797620280)); U = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc)
Z = json.load(open(sys.argv[3])); S, R = Z["size"], Z["route"]
H = [r for r in json.load(open(sys.argv[4])) if r["buy"] and R.get(r["quote"], "none") != "none" and S[f"{r['m']}|{r['slot']}"] >= 1.3]
for LAND, d in ((1, sys.argv[2]), (0, sys.argv[1])):
    B = [x for v in pickle.load(open(os.path.join(d, "qqqexit.pkl"), "rb")).values() for x in v if x[1] and R.get(x[4], "none") != "none"]
    X = sorted((x for x in B if x[2] >= 1.3), key=lambda x: x[0]); got = {x[5] for x in X}; miss = [r for r in H if r["m"] not in got]
    kind = collections.Counter(FLO.get(x[4][:8], "pool") for x in X); T = [x[0] for x in X]
    print(f"\n#### {'A FULL SLOT LATE' if LAND else 'IN ITS OWN SLOT'}, {ST:g} SOL a copy: {len(H)} buys of 1.3+ qqq could route, {len(X)} copied {dict(kind)}, {len(miss)} not (our price over 1.5x its, or no trade after); "
          f"most opened within 600 s: {max(sum(1 for u in T if t - 600 < u <= t) for t in T)} ####")
    for lab, name in (("tp4", "qqq's exit (tp 4x)"), ("fast30->4x", "fast rule (box)"), ("tp2", "tp 2x")):
        v = np.array([x[3][IX[lab]] * ST for x in X]); c = np.cumsum(v); s = np.sort(v)
        new = [r for x, r in zip(X, v) if x[0] >= SP]
        print(f"  {name:19s} {v.sum():+7.2f} | since the last check {sum(new):+6.2f} on {len(new)} ({sum(r > 0 for r in new)} won) | without best 2 {s[:-2].sum():+6.2f}, best 5 {s[:-5].sum():+6.2f} | {int((v > 0).sum())} won | max drawdown {np.max(np.maximum.accumulate(np.maximum(c, 0)) - c):.2f}")
        if lab == "tp4":
            D = collections.defaultdict(lambda: [0.0, 0])
            for x, r in zip(X, v): D[U(x[0]).date()][0] += r; D[U(x[0]).date()][1] += 1
            print("     by day (UTC): " + ", ".join(f"{k:%d} {a:+.2f} ({n})" for k, (a, n) in sorted(D.items())))
            print("     by token: " + ", ".join(f"{k} {sum(r for x, r in zip(X, v) if FLO.get(x[4][:8], 'pool') == k):+.2f} ({n})" for k, n in kind.items()))
    if LAND and ST == 0.5:
        E = [x for x in B if 1.26 <= x[2] < 1.34]
        print("  on the line (1.26-1.34 SOL), qqq's exit: " + ", ".join(f"{x[5][:8]} {x[2]:.4f} {x[3][3] * ST:+.2f}" for x in sorted(E, key=lambda x: x[2])))
        print("  not copied: " + ", ".join(f"{r['m'][:8]} {U(r['t']):%m-%d %H:%M}" for r in miss))
        print("  biggest: " + ", ".join(f"{x[5][:8]} {U(x[0]):%m-%d} {FLO.get(x[4][:8], 'pool')} {x[3][3] * ST:+.2f}" for x in sorted(X, key=lambda x: -x[3][3])[:7]))
        print("  since the last check:"); [print(f"    {U(x[0]):%b %d %H:%M}  {x[5][:8]}  {x[2]:5.2f}  {FLO.get(x[4][:8], 'pool'):5s} {x[3][3] * ST:+.3f}  fast {x[3][10] * ST:+.3f}") for x in X if x[0] >= SP]
