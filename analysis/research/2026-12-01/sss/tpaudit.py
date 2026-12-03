#!/usr/bin/env python3
# tpaudit.py (`sss find rolling tp`; Dec 4, the owner: "please do an audit on which tp to choose, got super messy": the slots went
# 1.5x -> 1.3x -> 1.2x in one evening, each time from one row of rollrank's table). What was wrong with reading those rows:
#   - the take profit was chosen on the same 9 test days it was scored on (unseen for the wallet ranking, not for this choice);
#   - "kept 3 days" re-ranks on test days 1, 4, 7 only: another start gives another number;
#   - each row ranks the wallets on its own exit, so two rows differ in the take profit AND in the wallets picked.
# This reads every part's rolling.json (no tape, no rolling.py) and answers the one question four ways, exit tX/120+p (the slots'):
#   1. EVERY WALLET, no picking: the average eligible wallet's SOL a day on each take profit (about a thousand wallets a day);
#   2. THE SAME WALLETS on each take profit: ranked on one fixed exit, traded on each (the take profit alone);
#   3. AS WE RUN IT: ranked and traded on the same take profit, 2 rankings x top 10 / 20 x kept 1 / 3 days (every start of the 3 days),
#      each take profit's place among the others, and its days against 1.3x, day by day;
#   4. CHOSEN BLIND: each test day the take profit that had made the most on the test days before it, traded that day.
#   python3 -I tpaudit.py FIND_DIR [TIMER]      (TIMER: 120+p by default; 120 = without sell pressure)
import datetime as dt, glob, json, math, os, sys

F = sys.argv[1]; TM = sys.argv[2] if len(sys.argv) > 2 else "120+p"; W = {}; STAKE = 0.25
for f in sorted(glob.glob(os.path.join(F, "part_*", "rolling.json"))):
    try: d = json.load(open(f)); W.update(d["wallets"]); STAKE = d.get("stake", STAKE)
    except Exception: pass
if not W: sys.exit("no part has rolling.json yet: sss find rolling")
START, MINC, REF = 4, 20, 1.3
days = sorted({int(d) for r in W.values() for D in r["ex"].values() for d in D}); test = days[START:]; nT = len(test)
day = lambda d: dt.datetime.fromtimestamp(d * 86400, dt.timezone.utc).strftime("%b %d")
K_ = lambda tp: f"t{tp:g}/{TM}"
have = {k for r in W.values() for k in r["ex"]}
TPS = [tp for tp in (1.1, 1.15, 1.2, 1.25, 1.3, 1.4, 1.5, 2.0, 2.5, 3.0) if K_(tp) in have]
if REF not in TPS: sys.exit(f"no {K_(REF)} in rolling.json: run sss find rolling first")
FC = {}


def feats(k, D):
    """each wallet's past on exit k before day D (rollrank's: 20+ copies; SOL without its best 5; share of its days up, 3+ days)"""
    if (k, D) not in FC:
        o = {}
        for w, r in W.items():
            ex = r["ex"].get(k) or {}
            vals = [v for d, L in ex.items() if int(d) < D for v in L]
            if len(vals) < MINC: continue
            s = sorted(vals); per = [sum(L) for d, L in ex.items() if int(d) < D and L]
            o[w] = (sum(s[:-5]), sum(x > 0 for x in per) / len(per) if len(per) >= 3 else None)
        FC[(k, D)] = o
    return FC[(k, D)]


def picks(k, D, rank, n):
    f = feats(k, D)
    if rank == "dup": c = sorted((w for w in f if f[w][1] is not None), key=lambda w: (f[w][1], f[w][0]), reverse=True)
    else: c = sorted(f, key=lambda w: f[w][0], reverse=True)
    return c[:n]


def sol(ws, k, D):
    return sum(sum(W[w]["ex"].get(k, {}).get(str(D), [])) for w in ws)


def series(rk, tk, rank, n, K, ph=0):
    """SOL on each test day: ranked on exit rk before the day the list was made, traded on exit tk, the list kept K days (re-made on
    the test days whose index is ph modulo K, and on the first)"""
    out = []; p = []
    for i, D in enumerate(test):
        if i == 0 or i % K == ph % K: p = picks(rk, D, rank, n)
        out.append(sol(p, tk, D))
    return out


def kept(rk, tk, rank, n, K):
    """the same, averaged over every start of the K days: a day's SOL is the mean of the K lists that could be running"""
    S = [series(rk, tk, rank, n, K, ph) for ph in range(K)]
    return [sum(s[i] for s in S) / K for i in range(nT)]


def paired(a, b):
    """a against b day by day: the mean difference a day, its standard error, the days a made more"""
    d = [x - y for x, y in zip(a, b)]; m = sum(d) / len(d)
    sd = math.sqrt(sum((x - m) ** 2 for x in d) / max(1, len(d) - 1)); return m, sd / math.sqrt(len(d)), sum(x > 0 for x in d)


hdr = "  ".join(f"{tp:>7g}x" for tp in TPS)
print(f"THE TAKE PROFIT AUDIT (exit tX/{TM}: take profit X over its price, out at {TM.replace('+p', ' s, with sell pressure')}{'' if '+p' in TM else ' s'}; "
      f"{len(W)} wallets, test days {day(test[0])} to {day(test[-1])} ({nT}), {STAKE:g} SOL a copy, one copy at a time, the full round trip charged). "
      f"A difference is real only if it shows in all four parts; \"+-\" is one standard error over the {nT} days (under 2 of them = noise).")

# ---- 1. every wallet, no picking
print(f"\n1. EVERY WALLET, NO PICKING: the average eligible wallet (20+ copies before the day), SOL a wallet a day. No ranking, no list, "
      f"about a thousand wallets a day: the take profit's own effect on these wallets' coins.")
ALL = {}
for tp in TPS:
    k = K_(tp); a = []
    for D in test:
        f = feats(k, D); a.append(sol(f, k, D) / len(f) if f else 0.0)
    ALL[tp] = a
print(f"   {'take profit':28s} {hdr}")
print(f"   {'SOL a wallet a day':28s} " + "  ".join(f"{sum(ALL[tp]) / nT:+8.4f}" for tp in TPS))
print(f"   {'days it beat ' + f'{REF:g}x (of {nT})':28s} " + "  ".join(f"{paired(ALL[tp], ALL[REF])[2]:8d}" if tp != REF else f"{'-':>8s}" for tp in TPS))
print(f"   {'a day against ' + f'{REF:g}x, in SE':28s} " + "  ".join(
    (f"{(lambda m, se, _: m / se if se else 0.0)(*paired(ALL[tp], ALL[REF])):+8.1f}" if tp != REF else f"{'-':>8s}") for tp in TPS))

# ---- 2. the same wallets on each take profit
print(f"\n2. THE SAME WALLETS ON EACH TAKE PROFIT: the top 20 by days up, ranked on ONE exit (the row), traded on each take profit (the "
      f"column). SOL over the {nT} test days, the list kept 3 days (every start averaged). The wallets do not change along a row.")
print(f"   {'ranked on':28s} {hdr}")
for rtp in [x for x in (1.2, 1.3, 1.5) if x in TPS]:
    print(f"   {K_(rtp):28s} " + "  ".join(f"{sum(kept(K_(rtp), K_(tp), 'dup', 20, 3)):+8.2f}" for tp in TPS))

# ---- 3. as we run it
print(f"\n3. AS WE RUN IT: ranked and traded on the same take profit. SOL over the {nT} test days.")
SET = [(rank, n, K) for rank in ("dup", "wo5") for n in (20, 10) for K in (1, 3)]
RL = {"dup": "days up", "wo5": "w/o best 5"}; RES = {}
print(f"   {'ranking, top N, list kept':28s} {hdr}")
for rank, n, K in SET:
    for tp in TPS: RES[(rank, n, K, tp)] = kept(K_(tp), K_(tp), rank, n, K)
    print(f"   {RL[rank] + f', top {n}, {K} day' + ('s' if K > 1 else ''):28s} " + "  ".join(f"{sum(RES[(rank, n, K, tp)]):+8.2f}" for tp in TPS))
place = {tp: [] for tp in TPS}
for st in SET:
    o = sorted(TPS, key=lambda tp: -sum(RES[st + (tp,)]))
    for i, tp in enumerate(o): place[tp].append(i + 1)
print(f"   {'average place in the 8 rows':28s} " + "  ".join(f"{sum(place[tp]) / len(place[tp]):8.1f}" for tp in TPS))
print(f"   {'rows it is best / in top 3':28s} " + "  ".join(f"{sum(x == 1 for x in place[tp]):>4d}/{sum(x <= 3 for x in place[tp]):<3d}" for tp in TPS))
LIVE = ("dup", 20, 3)
print(f"   the slots' own row (days up, top 20, kept 3 days), each take profit against {REF:g}x day by day:")
print(f"   {'SOL a day more than ' + f'{REF:g}x':28s} " + "  ".join(
    (f"{paired(RES[LIVE + (tp,)], RES[LIVE + (REF,)])[0]:+8.2f}" if tp != REF else f"{'-':>8s}") for tp in TPS))
print(f"   {'+- (one standard error)':28s} " + "  ".join(
    (f"{paired(RES[LIVE + (tp,)], RES[LIVE + (REF,)])[1]:8.2f}" if tp != REF else f"{'-':>8s}") for tp in TPS))
print(f"   {'days it beat ' + f'{REF:g}x (of {nT})':28s} " + "  ".join(
    (f"{paired(RES[LIVE + (tp,)], RES[LIVE + (REF,)])[2]:8d}" if tp != REF else f"{'-':>8s}") for tp in TPS))
print(f"   {'its own days up (of ' + str(nT) + ')':28s} " + "  ".join(f"{sum(x > 0 for x in RES[LIVE + (tp,)]):8d}" for tp in TPS))

# ---- 4. chosen blind
print(f"\n4. CHOSEN BLIND: each test day from the 4th on, the take profit that had made the most on the test days BEFORE it (the slots' row, "
      f"re-ranked daily) is the one traded that day. The only number here where the take profit itself never saw its day.")
D1 = {tp: RES[("dup", 20, 1, tp)] for tp in TPS}; tot = 0.0; ch = []
for i in range(3, nT):
    b = max(TPS, key=lambda tp: sum(D1[tp][:i])); tot += D1[b][i]; ch.append(f"{day(test[i])} {b:g}x")
print(f"   chosen: " + ", ".join(ch))
print(f"   {'those ' + str(nT - 3) + ' days: blind ' + f'{tot:+.2f}':28s} " + "  ".join(f"{sum(D1[tp][3:]):+8.2f}" for tp in TPS) + "   (each fixed take profit on the same days)")
print(f"\n   HOW TO READ IT: part 1 has the most data and no luck of the list in it; part 2 holds the wallets fixed; part 3 is what the slots "
      f"do, with its noise shown; part 4 is the honest size of the gain from choosing. Change the slots' take profit only for one that wins "
      f"parts 1 and 2 clearly and is not behind in 3 and 4; then leave it until its own live trades judge it (WHATIF_TP=... sss live).")
