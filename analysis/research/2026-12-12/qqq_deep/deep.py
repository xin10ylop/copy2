# deep.py (Dec 12; the owner: "do a very deep search on qqq"). Wallet 4's own buys, Nov 14 - Dec 12 (4 weeks, from Helius), replayed by
# qqqdeep.py at 0.5 SOL a copy: LAND 0 = bought at the end of its own slot, LAND 1 = a full slot late. Every table by WEEK (W1 Nov 14-21,
# W2 Nov 21-28, W3 Nov 28 - Dec 5, W4 Dec 5-12): a slice or an exit is believed only when it holds week by week and without its best copies.
#   python3 -I deep.py LAND0_PICKLE,... LAND1_PICKLE,...      (comma lists: the periods' pickles for each landing)
import pickle, json, itertools, collections, datetime as dt, sys, os
import numpy as np
TPS = [2, 2.5, 3, 3.5, 4, 5, 6, None]; TMS = [300, 600, 1200]
GRID = list(itertools.product(range(len(TPS)), range(3), range(2), range(2), range(2), range(2))); QI = GRID.index((TPS.index(4), 1, 1, 1, 1, 1))
W4 = "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"; ST = 0.5
WK = [1794614400, 1795219200, 1795824000, 1796428800, 1797035880]
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
POOLS = {}
for f in ("q2/w4old/pools.json", "q2/w4sol/pools.json", "dec12/out05/pools.json"):
    if os.path.exists(f): POOLS.update(json.load(open(f)))
HELD = {"3NZ9JMVB": "WBTC", "pumpCmXq": "PUMP", "SPCXxcqX": "SPCX", "he1iusmf": "hSOL"}
def route(q): return "SOL" if q in (SOLQ, WSOL) else "float" if q[:8] in HELD else "pool" if POOLS.get(q) else "none"
name = lambda g: (f"tp {TPS[g[0]]}x" if TPS[g[0]] else "no tp") + f" / {TMS[g[1]]} s" + (" / stall" if g[2] else "") + (" / pressure" if g[3] else "") + (" / trail" if g[4] else "") + (" / its sale" if g[5] else "")

def load(paths):
    out = {}
    for p in paths.split(","):
        for w, v in pickle.load(open(p, "rb")).items():
            if w == W4:
                for x in v: out[(x[5], round(x[0], 1))] = x   # one copy per (coin, its buy time): the periods do not overlap, this only guards
    return sorted(out.values(), key=lambda x: x[0])
L = {0: load(sys.argv[1]), 1: load(sys.argv[2])}
def week(t): return next((k for k in range(4) if WK[k] <= t < WK[k + 1]), None)

def line(lab, X, i=QI, show=True):
    if not X: return None
    v = np.array([x[3][i] * ST for x in X]); s = np.sort(v); w = np.zeros(4); n = np.zeros(4, int)
    for x, r in zip(X, v):
        k = week(x[0])
        if k is not None: w[k] += r; n[k] += 1
    d = collections.defaultdict(float)
    for x, r in zip(X, v): d[int(x[0] // 86400)] += r
    dd = np.minimum.accumulate(np.cumsum(v)).min()
    res = (len(v), v.sum(), v.mean() / ST * 100, s[:-2].sum(), s[:-5].sum(), int((w > 0).sum()), sum(1 for k in range(4) if n[k]), w, sum(1 for a in d.values() if a > 0), len(d), dd)
    if show:
        print(f"  {lab:34s} {res[0]:5d} {res[1]:+7.2f} {res[2]:+6.1f}% {res[3]:+7.2f} {res[4]:+7.2f}  {res[5]}/{res[6]}  " + " ".join(f"{a:+6.2f}" for a in w)
              + f"  {res[8]:2d}/{res[9]:<2d} {dd:+6.2f}")
    return res
HDR = f"  {'slice':34s} {'copies':>5s} {'SOL':>7s} {'a copy':>7s} {'-best2':>7s} {'-best5':>7s}  weeks+  {'W1':>6s} {'W2':>6s} {'W3':>6s} {'W4':>6s}  days+  {'lowest':>6s}"

for LAND in (1, 0):
    X = L[LAND]; lab = "A FULL SLOT LATE" if LAND else "AT THE END OF ITS OWN SLOT (the best a bot in its slot gets)"
    print(f"\n######## {lab}: {len(X)} of wallet 4's buys replayed, qqq's exit unless named, 0.5 SOL a copy ########")
    tok = lambda x: x[1]; sz = lambda x: x[2]; buy = lambda x: route(x[4]) != "none"
    print("\n1. WHAT TO COPY: coin kind x its buy size (buyable: SOL, the four floats, a pool)" + "\n" + HDR)
    line("AS IT RUNS: token coins 1.3+", [x for x in X if tok(x) and sz(x) >= 1.3 and buy(x)])
    for a, b in ((0.1, 0.5), (0.5, 1.0), (1.0, 1.3), (1.3, 2.0), (2.0, 99)):
        line(f"token coins {a}-{b}", [x for x in X if tok(x) and a <= sz(x) < b and buy(x)])
    for a, b in ((1.0, 1.3), (1.3, 2.0), (2.0, 99)):
        line(f"SOL coins {a}-{b}", [x for x in X if not tok(x) and a <= sz(x) < b])
    line("SOL coins 1.3+", [x for x in X if not tok(x) and sz(x) >= 1.3])
    line("token coins 1.0+", [x for x in X if tok(x) and sz(x) >= 1.0 and buy(x)])
    line("token 1.3+ AND SOL 1.3+", [x for x in X if sz(x) >= 1.3 and buy(x)])
    print("\n2. ITS TOKEN COINS 1.3+ BY THE TOKEN PAID WITH (every copy, buyable or not)" + "\n" + HDR)
    T = [x for x in X if tok(x) and sz(x) >= 1.3]; cq = collections.Counter(x[4] for x in T)
    for q, n in cq.most_common(14):
        line(f"{HELD.get(q[:8], q[:8])} ({route(q)})", [x for x in T if x[4] == q])
    line("the rest, no route", [x for x in T if route(x[4]) == "none" and cq[x[4]] < cq.most_common(14)[-1][1]])
    line("every token, buyable or not", T)
    print("\n3. THE SLICE AS IT RUNS (token 1.3+, buyable) BY WHAT IS KNOWN AT ITS BUY" + "\n" + HDR)
    S = [x for x in X if tok(x) and sz(x) >= 1.3 and buy(x)]
    pk = "p1" if LAND else "p0"
    for a, b in ((0, 1.05), (1.05, 1.15), (1.15, 1.3), (1.3, 1.5)): line(f"our price {a}-{b}x its", [x for x in S if a <= x[6][pk] < b])
    for a, b in ((0, 1), (1, 2), (2, 99)): line(f"its buy {a}-{b} slots after the first trade", [x for x in S if a <= x[6]["off"] < b])
    for a, b in ((0, 1), (1, 3), (3, 6), (6, 999)): line(f"others' buys before it {a}-{b - 1}", [x for x in S if a <= x[6]["before"] < b])
    for a, b in ((0, 0.5), (0.5, 2), (2, 5), (5, 999)): line(f"first trade (dev buy) {a}-{b} SOL", [x for x in S if a <= x[6]["dev"] < b])
    for a, b in ((0, 6), (6, 12), (12, 18), (18, 24)): line(f"hour UTC {a}-{b}", [x for x in S if a <= dt.datetime.fromtimestamp(x[0], dt.UTC).hour < b])
    print("\n4. HOW TO SELL, on the slice as it runs: qqq's exit, one setting changed at a time" + "\n" + HDR)
    line("AS IT RUNS: " + name(GRID[QI]), S)
    Q = GRID[QI]
    for dim, vals in ((0, TPS), (1, TMS), (2, [0, 1]), (3, [0, 1]), (4, [0, 1]), (5, [0, 1])):
        for k in range(len(vals)):
            if k == Q[dim]: continue
            g = list(Q); g[dim] = k; line("  " + name(tuple(g)), S, GRID.index(tuple(g)))
    A = np.array([x[3] for x in S]) * ST; wk = np.array([week(x[0]) for x in S])
    tot = A.sum(0); rk = int((tot > tot[QI]).sum()) + 1
    print(f"  qqq's exit ranks {rk} of {len(GRID)} over the 4 weeks; the 5 best: " + "; ".join(f"{name(GRID[i])} {tot[i]:+.2f}" for i in np.argsort(-tot)[:5]))
    print("  WALK FORWARD: the best exit of the weeks before, scored on the next week, against qqq's exit that week")
    gain = 0
    for k in (1, 2, 3):
        past = A[wk < k].sum(0); b = int(np.argmax(past)); nx = A[wk == k]
        print(f"    picked on W1-W{k}: {name(GRID[b]):48s} W{k + 1} {nx[:, b].sum():+6.2f} against qqq's {nx[:, QI].sum():+6.2f}")
        gain += nx[:, b].sum() - nx[:, QI].sum()
    print(f"    the picks against qqq's exit on the weeks they did not see: {gain:+.2f} SOL")
    print("  EACH SETTING, its share of weeks better than qqq's exit (all the other settings as qqq's):")
    for dim, vals, lb in ((0, TPS, "take profit"), (1, TMS, "timer"), (2, [0, 1], "stall"), (3, [0, 1], "sell pressure"), (4, [0, 1], "trail"), (5, [0, 1], "its early sale")):
        cells = []
        for k in range(len(vals)):
            g = list(Q); g[dim] = k; i = GRID.index(tuple(g)); bw = sum(1 for j in range(4) if A[wk == j][:, i].sum() > A[wk == j][:, QI].sum() + 1e-9)
            cells.append(f"{vals[k]}: {tot[i]:+.2f} ({bw}/4 better)" if dim < 2 else f"{'on' if k else 'off'}: {tot[i]:+.2f} ({bw}/4 better)")
        print(f"    {lb:15s} " + " | ".join(cells))
print("\n5. LANDING: the slice as it runs, its slot against a full slot late, the same buys")
k0 = {(x[5], round(x[0], 1)): x for x in L[0]}; k1 = {(x[5], round(x[0], 1)): x for x in L[1]}
S1 = [x for x in L[1] if x[1] and x[2] >= 1.3 and route(x[4]) != "none"]; both = [(k0[(x[5], round(x[0], 1))], x) for x in S1 if (x[5], round(x[0], 1)) in k0]
a0 = sum(a[3][QI] for a, _ in both) * ST; a1 = sum(b[3][QI] for _, b in both) * ST
print(f"   {len(both)} buys: at the end of its slot {a0:+.2f} SOL, a full slot late {a1:+.2f} SOL")
