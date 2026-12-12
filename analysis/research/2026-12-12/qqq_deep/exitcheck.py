# qqq's exit, one setting changed at a time, on its buyable copies (planned floats), by half and by day; and where qqq's exit ranks of all
import pickle, json, itertools, collections, datetime as dt, sys
TPS = [2, 2.5, 3, 3.5, 4, 5, 6, None]; TMS = [300, 600, 1200]
GRID = list(itertools.product(range(len(TPS)), range(3), range(2), range(2), range(2), range(2))); Q = (TPS.index(4), 1, 1, 1, 1, 1)
POOLS = json.load(open("dec12/out05/pools.json")); HELD = {"3NZ9JMVB", "pumpCmXq", "SPCXxcqX", "he1iusmf"}
ok = lambda q: q[:8] in HELD or POOLS.get(q)
H = [[], []]
for h, f in enumerate(sys.argv[1:]):
    for w, v in pickle.load(open(f, "rb")).items():
        if w.startswith("H9kuqGKN"): H[min(h, 1)] += [(x[0], x[3]) for x in v if x[1] and x[2] >= 1.3 - 1e-9 and ok(x[4])]
import numpy as np
A = [np.array([e for _, e in H[k]]) * 0.5 for k in (0, 1)]; T = [t for t, _ in H[0] + H[1]]; AL = np.vstack(A)
days = np.array([dt.datetime.fromtimestamp(t, dt.UTC).strftime("%m-%d") for t in T])
def stat(g):
    i = GRID.index(g); v = np.sort(AL[:, i]); dd = np.minimum.accumulate(np.cumsum(AL[:, i])).min()
    du = sum(1 for d in set(days) if AL[days == d, i].sum() > 0)
    return A[0][:, i].sum(), A[1][:, i].sum(), v.sum(), v[:-2].sum(), v[:-5].sum(), du, dd
name = lambda g: (f"tp {TPS[g[0]]}x" if TPS[g[0]] else "no tp") + f" / {TMS[g[1]]} s" + (" / stall" if g[2] else "") + (" / pressure" if g[3] else "") + (" / trail" if g[4] else "") + (" / its sale" if g[5] else "")
print(f"qqq's buyable copies: {len(A[0])} in half 1 (Dec 5-8), {len(A[1])} in half 2 (Dec 8-12), 0.5 SOL a copy")
print(f"{'exit':55s} {'half 1':>7s} {'half 2':>7s} {'all':>7s} {'w/o best2':>9s} {'w/o best5':>9s} {'days up':>7s} {'lowest':>7s}")
def row(g, lab=""):
    s = stat(g); print(f"{(lab + name(g)):55s} {s[0]:+7.2f} {s[1]:+7.2f} {s[2]:+7.2f} {s[3]:+9.2f} {s[4]:+9.2f} {s[5]:4d}/7 {s[6]:+7.2f}")
row(Q, "AS IT RUNS: ")
for dim, vals in ((0, TPS), (1, TMS), (2, [0, 1]), (3, [0, 1]), (4, [0, 1]), (5, [0, 1])):
    for k in range(len(vals)):
        if k == Q[dim]: continue
        g = list(Q); g[dim] = k; row(tuple(g), "  ")
allx = sorted(range(len(GRID)), key=lambda i: -AL[:, i].sum()); r = allx.index(GRID.index(Q))
print(f"qqq's exit ranks {r + 1} of {len(GRID)} on all copies; the best on all: " + "; ".join(f"{name(GRID[i])} {AL[:, i].sum():+.2f}" for i in allx[:3]))
for k in (0, 1):
    b = int(np.argmax(A[k].sum(0))); o = 1 - k
    print(f"best of half {k + 1}: {name(GRID[b])} {A[k][:, b].sum():+.2f} -> on half {o + 1} {A[o][:, b].sum():+.2f} against qqq's {A[o][:, GRID.index(Q)].sum():+.2f}")
