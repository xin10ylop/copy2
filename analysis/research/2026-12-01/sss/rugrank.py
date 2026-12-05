#!/usr/bin/env python3
# rugrank.py (`sss rug rank`; Dec 5): the operators ("ruggers") in rugs.py's coins, and whether sniping them pays, tested the way every
# other search here is: ranked on the days BEFORE each test day only, scored on that day.
#  1. REFERENCE WALLETS (his method 2): wallets that buy coins in their first 15 s, at least MINREF coins, and buy little else (their
#     buys on the whole tape at most 3x their early buys): an operator's pump wallets, not the public snipers (who buy hundreds a day).
#  2. OPERATORS: coins linked when they share a reference wallet or a creator (union-find). Each operator: coins, days, creators (does
#     he change dev wallets), the dev buy and bundle sizes (his fingerprint), and the snipe's result at E0 (block 0) and E1 (a slot late).
#  3. THE ROLLING TEST (an UPPER BOUND for methods 1-2: it assumes we know at the create that a coin is the operator's, which the funding
#     tracking would have to deliver): each day, the operators with MINC+ coins before it, ranked by their coins' mean result before it,
#     the top N traded on every coin they create that day; against as many operators at random and all of them.
#  4. WHAT IS KNOWN AT THE CREATE without funding data: a creator seen before (his dev wallet reused), and the dev buy's size band.
#  5. The reference wallets of the best operators, for a copy replay (his method 3: `sss qqq exit WALLET8:all ...`).
#   python3 -I rugrank.py OUT_DIR [EXIT]      (EXIT = one of rugs.py's exits; default tp2/na150)
import collections, datetime as dt, os, pickle, random, sys
import numpy as np

OUT = sys.argv[1]; EX = sys.argv[2] if len(sys.argv) > 2 else "tp2/na150"
D = pickle.load(open(os.path.join(OUT, "coins.pkl"), "rb")); C = D["coins"]; W = D["wallet"]; NB = D["nbuys"]
# (Dec 5: Mayhem-mode coins have no floor and are not what he trades: left out unless MAYHEM=1; coins saved before the flag: all kept)
# (Dec 5, sss rug sample: the coins rugs.py's reserve test let through as "regular" were Mayhem coins too, on chain (their CreateV2's flag
# set, pump.fun's agent BwWK17cb trading them); the reserve test looked at the price's future, kept the agent's coins that went UP and so
# flattered every regular number. A coin is Mayhem when the agent bought it in its first 15 s (rugs.py's early buyers), whatever the price
# did; and the reserve test's coins stay out too. AGENT=0 turns the agent test off.)
AGENT = "BwWK17cbHxwWBKZkUYvzxLcNQ1YVyaFezduWbtm2de6s"
_aid = {u for u, w in D["wallet"].items() if w == AGENT}
def is_mayhem(c): return bool(c.get("mayhem")) or (os.environ.get("AGENT") != "0" and any(u in _aid for u in c["early"]))
NMAY = sum(1 for c in C if is_mayhem(c))
if os.environ.get("MAYHEM") != "1": C = [c for c in C if not is_mayhem(c)]
MINREF = int(os.environ.get("MINREF", 4)); MINC = int(os.environ.get("MINC", 5)); ST = 0.25
# (Dec 5, the first run: 40 a day and 3x its early buys let public sniper bots through, and they glued 375,240 coins into one
# "operator". His reference wallets buy ~20-30 times a WEEK: at most MAXREF early coins on the whole tape, MAXDAY a day, and nearly
# nothing else, NBX x its early buys)
MAXREF = int(os.environ.get("MAXREF", 60)); MAXDAY = float(os.environ.get("MAXDAY", 10)); NBX = float(os.environ.get("NBX", 1.5))
day = lambda t: int(t // 86400); utc = lambda d: dt.datetime.fromtimestamp(d * 86400, dt.timezone.utc).strftime("%b %d")
for c in C: c["day"] = day(c["ts"])
DAYS = sorted({c["day"] for c in C})
val = lambda c, lab, ex=EX: c[lab]["res"][ex][0] if c.get(lab) else None
print(f"OPERATORS ON THE TAPE (rugs.py's coins: {len(C):,} SOL-priced coins, {utc(DAYS[0])} to {utc(DAYS[-1])}), exit {EX}, 0.25 SOL a copy. "
      f"E0 = bought at the end of the create's slot (block 0), E1 = a slot late. Mayhem-mode coins (no floor) {'kept' if os.environ.get('MAYHEM') == '1' else 'left out'}: {NMAY:,}.")

# 1. reference wallets
EC = collections.defaultdict(list)
CRE = {c["cid"] for c in C}
for i, c in enumerate(C):
    for u, (ds, dt_, m, sol) in c["early"].items(): EC[u].append((i, ds, dt_, m, sol))
REF = {}
for u, L in EC.items():
    if len(L) < MINREF or u in CRE: continue
    nd = len({C[i]["day"] for i, *_ in L}); nb = NB.get(u, len(L))
    if len(L) / nd > MAXDAY or len(L) > MAXREF or nb > NBX * len(L): continue
    ms = np.array([x[3] for x in L]); REF[u] = dict(n=len(L), nb=nb, days=nd, m_med=float(np.median(ms)), m_iqr=float(np.subtract(*np.percentile(ms, [75, 25]))),
                                                     dt_med=float(np.median([x[2] for x in L])), sol_med=float(np.median([x[4] for x in L])))
print(f"\n   1. REFERENCE WALLETS: {len(REF):,} wallets bought {MINREF}-{MAXREF} coins in their first 15 s, at most {MAXDAY:g} a day, and at most {NBX:g}x that in all "
      f"(of {len(EC):,} early buyers).")

# 2. operators. (Dec 5, the second run: reference wallets linked one by one still chained 257,953 coins into one group, A with B, B
# with C. An operator's pump wallets buy his coins TOGETHER: two reference wallets are the same operator's only when they bought MINPAIR+
# coins together in their first 15 s; the wallets joined by such pairs are an operator's wallet set (sets of over MAXSET wallets are
# a sniper network, dropped); a coin is the operator's when 2+ of its early buyers are in his set; and a creator's coins are one.)
import itertools
MINPAIR = int(os.environ.get("MINPAIR", 3)); MAXSET = int(os.environ.get("MAXSET", 200))
PC = collections.Counter()
for c in C:
    rs = sorted(u for u in c["early"] if u in REF)
    if 2 <= len(rs) <= 25: PC.update(itertools.combinations(rs, 2))
wp = {u: u for u in REF}
def wf(a):
    while wp[a] != a: wp[a] = wp[wp[a]]; a = wp[a]
    return a
for (a, b), k in PC.items():
    if k >= MINPAIR: wp[wf(a)] = wf(b)
SETS = collections.defaultdict(set)
for u in REF: SETS[wf(u)].add(u)
SETS = {k: v for k, v in SETS.items() if len(v) >= 2}
big = {k for k, v in SETS.items() if len(v) > MAXSET}
OPW = {u: k for k, v in SETS.items() if k not in big for u in v}
print(f"      wallet pairs that bought {MINPAIR}+ coins together: {sum(1 for k in PC.values() if k >= MINPAIR):,}; operator wallet sets: "
      f"{len(SETS) - len(big):,} (2-{MAXSET} wallets; {len(big)} larger sets dropped as sniper networks, "
      f"{sum(len(SETS[k]) for k in big):,} wallets); the largest kept: {sorted((len(v) for k, v in SETS.items() if k not in big), reverse=True)[:8]}")
par = list(range(len(C)))
def find(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
def union(a, b): par[find(a)] = find(b)
first = {}
for i, c in enumerate(C):
    ops = collections.Counter(OPW[u] for u in c["early"] if u in OPW)
    keys = [("c", c["cid"])] + [("o", k) for k, n in ops.items() if n >= 2]
    for key in keys:
        if key in first: union(i, first[key])
        else: first[key] = i
G = collections.defaultdict(list)
for i in range(len(C)): G[find(i)].append(i)
OPS = [sorted(v, key=lambda i: C[i]["ts"]) for v in G.values() if len(v) >= MINC]
def stat(ix, lab):
    v = [val(C[i], lab) for i in ix]; v = [x for x in v if x is not None]
    return (np.mean(v) if v else float("nan"), len(v), sum(v) * ST)
print(f"\n   2. OPERATORS (coins linked by a reference wallet or a creator; {MINC}+ coins): {len(OPS):,} of {len(G):,} groups. The 25 biggest:")
print(f"      {'coins':>5s} {'days':>4s} {'devs':>5s} {'refs':>4s} | {'dev buy SOL':>11s} {'bundle':>6s} | {'E0 % a copy':>11s} {'SOL':>6s} | {'E1 % a copy':>11s} {'SOL':>6s} | {'2x+ after E1':>12s}")
for ix in sorted(OPS, key=len, reverse=True)[:25]:
    cs = [C[i] for i in ix]; e0 = stat(ix, "E0"); e1 = stat(ix, "E1")
    refs = {u for c in cs for u in c["early"] if u in OPW}
    print(f"      {len(ix):5d} {len({c['day'] for c in cs}):4d} {len({c['cid'] for c in cs}):5d} {len(refs):4d} | {np.median([c['dev_sol'] for c in cs]):11.2f} "
          f"{np.median([c['b0_n'] for c in cs]):6.0f} | {e0[0] * 100:+10.1f}% {e0[2]:+6.2f} | {e1[0] * 100:+10.1f}% {e1[2]:+6.2f} | "
          f"{np.mean([c['E1']['ath'] >= 2 for c in cs if c.get('E1')]) * 100:11.0f}%")
allv = {lab: stat([i for ix in OPS for i in ix], lab) for lab in ("E0", "E1")}
print(f"      all operators' coins: E0 {allv['E0'][0] * 100:+.1f}% a copy on {allv['E0'][1]:,} ({allv['E0'][2]:+.2f} SOL), "
      f"E1 {allv['E1'][0] * 100:+.1f}% ({allv['E1'][2]:+.2f} SOL)")

# 3. the rolling test
print(f"\n   3. THE ROLLING TEST (upper bound: the operator of each coin known at its create), each day the operators with {MINC}+ coins before "
      f"it, ranked by their coins' mean before it (the same entry), the top N trade every coin they create that day. SOL at 0.25 a copy, by day:")
OPI = {}
for k, ix in enumerate(OPS):
    for i in ix: OPI[i] = k
random.seed(7)
for lab in ("E0", "E1"):
    BYDAY = collections.defaultdict(lambda: collections.defaultdict(list))
    for i, k in OPI.items():
        v = val(C[i], lab)
        if v is not None: BYDAY[C[i]["day"]][k].append(v)
    for N in (5, 10, 20, "all", "random 10"):
        tot = 0.0; up = 0; nd = 0; ncp = 0; per = []; past = collections.defaultdict(list)
        for d in DAYS:
            today = BYDAY.get(d, {})
            if d >= DAYS[3]:
                elig = [k for k, v in past.items() if len(v) >= MINC]
                if N == "all": pick = elig
                elif N == "random 10": pick = random.sample(elig, min(10, len(elig)))
                else: pick = sorted(elig, key=lambda k: -np.mean(past[k]))[:N]
                s_ = sum(sum(today.get(k, [])) for k in pick) * ST; n_ = sum(len(today.get(k, [])) for k in pick)
                tot += s_; up += s_ > 0; nd += 1; ncp += n_; per.append(s_)
            for k, v in today.items(): past[k] += v
        print(f"      {lab} top {str(N):9s}: {tot:+8.2f} SOL on {ncp:5d} copies, {up} of {nd} days up; by day " + " ".join(f"{x:+.2f}" for x in per))

# 3b. the fingerprint AT THE CREATE (his "empreinte"; the first run showed one: 30-100 coins a day with a dev buy of exactly 1.40 / 1.43
# SOL and 2 bundle buys): coins grouped by the dev buy to FP SOL and the create slot's other buys (capped at 5). Our bot sees both in
# the create transaction itself, so no upper bound here: each day the groups with MINC+ coins before it, ranked by their mean before
# it, the top N traded on every coin of that group that day.
FP = float(os.environ.get("FP", 0.01))
fkey = lambda c: (round(c["dev_sol"] / FP) * FP, min(c["b0_n"], 5))
print(f"\n   3b. THE FINGERPRINT AT THE CREATE: coins grouped by the dev buy (to {FP:g} SOL) and the create slot's other buys (capped at 5); "
      f"each day the groups with {MINC}+ coins before it, ranked by their mean before it, the top N trade every coin of theirs that day:")
for lab in ("E0", "E1"):
    BYD = collections.defaultdict(lambda: collections.defaultdict(list))
    for c in C:
        v = val(c, lab)
        if v is not None and c["dev_sol"] > 0.05: BYD[c["day"]][fkey(c)].append(v)
    for N in (5, 10, 20, "random 10"):
        tot = 0.0; up = 0; nd = 0; ncp = 0; per = []; past = collections.defaultdict(list); used = collections.Counter()
        for d in DAYS:
            today = BYD.get(d, {})
            if d >= DAYS[3]:
                elig = [k for k, v in past.items() if len(v) >= MINC]
                pick = random.sample(elig, min(10, len(elig))) if N == "random 10" else sorted(elig, key=lambda k: -np.mean(past[k]))[:N]
                s_ = sum(sum(today.get(k, [])) for k in pick) * ST; n_ = sum(len(today.get(k, [])) for k in pick)
                for k in pick: used[k] += len(today.get(k, []))
                tot += s_; up += s_ > 0; nd += 1; ncp += n_; per.append(s_)
            for k, v in today.items(): past[k] += v
        top = ", ".join(f"{k[0]:g} SOL/{k[1]} ({n})" for k, n in used.most_common(4) if n)
        print(f"      {lab} top {str(N):9s}: {tot:+8.2f} SOL on {ncp:5d} copies, {up} of {nd} days up; by day " + " ".join(f"{x:+.2f}" for x in per)
              + (f"   most traded: {top}" if top and N != "random 10" else ""))
BIG = collections.defaultdict(list)
for c in C:
    if c["dev_sol"] > 0.05: BIG[fkey(c)].append(c)
print("      the busiest fingerprints on all days (dev buy SOL / bundle buys: coins, days, E0 | E1 % a copy, 2x+ after E1):")
for k, cs in sorted(BIG.items(), key=lambda kv: -len(kv[1]))[:15]:
    e0 = [val(c, "E0") for c in cs if c.get("E0")]; e1 = [val(c, "E1") for c in cs if c.get("E1")]
    print(f"         {k[0]:6.2f} / {k[1]}: {len(cs):6,} coins, {len({c['day'] for c in cs}):2d} days, {np.mean(e0) * 100:+6.1f} | {np.mean(e1) * 100:+6.1f}%, "
          f"{np.mean([c['E1']['ath'] >= 2 for c in cs if c.get('E1')]) * 100:4.0f}%")

# 3c. HIS OPERATORS (Dec 5, the third run: the groups were still led by creators who reuse one dev wallet for thousands of coins, the kind
# he filters out with "Dev Per Created 10 max", and a 26,829-coin chain through creators and wallet sets together): only coins whose dev
# wallet created at most DEVMAX coins on the tape, linked ONLY by an operator's wallet set (2+ of its early buyers in the set, pairs
# of 3+ shared coins), no creator links. And the exit HE would set: each operator's own, the best of rugs.py's exits on its coins before
# each day (walk-forward), against the fixed tp2/na150.
DEVMAX = int(os.environ.get("DEVMAX", 10))
NDEV = collections.Counter(c["cid"] for c in C)
HOP = {}
for i, c in enumerate(C):
    if NDEV[c["cid"]] > DEVMAX: continue
    ops = collections.Counter(OPW[u] for u in c["early"] if u in OPW)
    if ops:
        k, n = ops.most_common(1)[0]
        if n >= 2: HOP[i] = k
HG = collections.defaultdict(list)
for i, k in HOP.items(): HG[k].append(i)
print(f"\n   3c. HIS OPERATORS: coins whose dev wallet made at most {DEVMAX} coins, grouped only by the operator's wallet set: {len(HOP):,} coins in "
      f"{len(HG):,} operators; the biggest {sorted((len(v) for v in HG.values()), reverse=True)[:8]} coins; each day the operators with {MINC}+ coins before it:")
EXN = D.get("exits") or sorted(C[0]["E1"]["res"]) if C and C[0].get("E1") else []
for lab in ("E0", "E1"):
    for mode in ("fixed " + EX, "its own exit"):
        for N in (5, 10, 20, "random 10"):
            tot = 0.0; up = 0; nd = 0; ncp = 0; per = []
            for d in DAYS[3:]:
                past = collections.defaultdict(list); today = collections.defaultdict(list)
                for k, ix in HG.items():
                    for i in ix:
                        c = C[i]
                        if not c.get(lab): continue
                        (past if c["day"] < d else today if c["day"] == d else {}).setdefault(k, []).append(c[lab]["res"]) if c["day"] <= d else None
                elig = [k for k, v in past.items() if len(v) >= MINC]
                best = {k: (EX if mode.startswith("fixed") else max(EXN, key=lambda e: np.mean([r[e][0] for r in past[k]]))) for k in elig}
                score = {k: np.mean([r[best[k]][0] for r in past[k]]) for k in elig}
                pick = random.sample(elig, min(10, len(elig))) if N == "random 10" else sorted(elig, key=lambda k: -score[k])[:N]
                s_ = sum(r[best[k]][0] for k in pick for r in today.get(k, [])) * ST; n_ = sum(len(today.get(k, [])) for k in pick)
                tot += s_; up += s_ > 0; nd += 1; ncp += n_; per.append(s_)
            print(f"      {lab} {mode:16s} top {str(N):9s}: {tot:+8.2f} SOL on {ncp:5d} copies, {up} of {nd} days up; by day " + " ".join(f"{x:+.2f}" for x in per))

# 4. known at the create
print(f"\n   4. KNOWN AT THE CREATE, no funding data:")
seen = collections.defaultdict(list)
for c in sorted(C, key=lambda c: c["ts"]):
    c["prior"] = list(seen[c["cid"]]); seen[c["cid"]].append(val(c, "E1"))
for k in (1, 2, 5):
    X = [c for c in C if len(c["prior"]) >= k]
    for lab in ("E0", "E1"):
        v = [val(c, lab) for c in X]; v = [x for x in v if x is not None]
        good = [val(c, lab) for c in X if np.mean([p for p in c["prior"] if p is not None] or [-1]) > 0]; good = [x for x in good if x is not None]
        print(f"      its creator made {k}+ coins before: {len(v):6,} coins, {lab} {np.mean(v) * 100 if v else float('nan'):+6.1f}% a copy; "
              f"of them, creators whose earlier coins averaged positive: {len(good):5,} coins {np.mean(good) * 100 if good else float('nan'):+6.1f}% ({sum(good) * ST:+.2f} SOL)")
bands = [(0, 0.5), (0.5, 1), (1, 2), (2, 3), (3, 5), (5, 10), (10, 1e9)]
print("      by the dev buy's size (SOL), every coin:  " + "   ".join(
    f"{lo:g}-{hi:g}: {len(v):,} {np.mean(v) * 100:+.1f}%" if hi < 1e8 else f"{lo:g}+: {len(v):,} {np.mean(v) * 100:+.1f}%"
    for lo, hi in bands for v in [[x for x in (val(c, 'E1') for c in C if lo <= c['dev_sol'] < hi) if x is not None]] if v) + "  (E1)")

# 5. the best operators' reference wallets
print(f"\n   5. THE BEST OPERATORS on all days (E1 mean, {MINC}+ coins), their reference wallets (copy test: sss qqq exit WALLET8:all):")
for ix in sorted(OPS, key=lambda ix: -stat(ix, "E1")[0])[:10]:
    cs = [C[i] for i in ix]; refs = collections.Counter(u for c in cs for u in c["early"] if u in OPW)
    e1 = stat(ix, "E1")
    print(f"      {len(ix):4d} coins, {len({c['day'] for c in cs})} days, E1 {e1[0] * 100:+.1f}% a copy ({e1[2]:+.2f} SOL), dev buy {np.median([c['dev_sol'] for c in cs]):.2f} SOL: "
          + ", ".join(f"{W[u][:8]} ({n} coins, {REF[u]['nb']} buys on the tape, entry {REF[u]['m_med']:.2f}x the dev's)" for u, n in refs.most_common(3)))
print("\n   READ IT: section 3 is the whole question. If the top operators of the days before make money on the next day at E1 (where our bot "
      "lands), finding them at the create is worth building (funding tracking with Helius, his methods 1-2); if only at E0, it needs "
      "block-0 landing first; if not even at E0, the method does not pay on this tape.")
