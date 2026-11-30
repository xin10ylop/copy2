#!/usr/bin/env python3
# d3_exit.py: the features that say WHEN TO SELL, and only if they are not luck (Nov 30; the owner: "NO WE DONT WANT LUCK,
# we need the features that let us know when to exit"). Reads exits.npz, saved by `sss features`: for each sampled copy a
# checkpoint every 10 s of the hold (to 900 s) with ~30 measurements of the coin at that moment (its flow, buys and sales
# over 10-120 s, the price against our fill and its peak, time since the peak, sales by its creator / its top holders / our
# screened wallets / the copied wallet, big sales, bot-like identical sizes, the trade rate), and what waiting 60 s more did
# to the copy's value against selling at once.
#
# The model (gradient-boosted trees) learns on HALF 1 only to predict "what waiting 60 s more does". Its exit: hold, and
# sell at the first checkpoint where it predicts waiting loses more than a threshold; tp 3x stays; nothing else (no timer,
# no stall). The threshold is picked inside half 1 (taught on its first 70%, picked on its last 30%). Then, on HALF 2, which
# nothing above saw:
#   1. its exit against today's standard and wallet 4's exits on the same copies: % a copy, without the best 2%, by day
#   2. LUCK CHECK: the same procedure taught on shuffled outcomes; its exit must lose to the real model's by far
#   3. WALK-FORWARD: for each day of half 2, a model taught on every day before it only, scored on that day
#   4. the features it uses (permutation importance on half 2), each with what waiting 60 s did on half 2 by its level
#   5. our running units' copies on half 2: its exit against each unit's own
#   python3 d3_exit.py exits.npz
import datetime as dt, sys
import numpy as np

try:
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.inspection import permutation_importance
except ImportError:
    sys.exit("scikit-learn is missing: sss discover installs it in its own environment (/opt/rugsnipe/rvenv)")

d = np.load(sys.argv[1], allow_pickle=False)
X, names, y, sell, age, cp = d["X"], list(d["names"]), np.clip(d["y"], -100, 100), d["sell"], d["age"], d["copy"]
ct, tp3a, tp3v, cstd, cw4, cu, cuv, units, mid = (d["c_t"], d["c_tp3_age"], d["c_tp3_val"], d["c_std"], d["c_w4"], d["c_unit"],
                                                 d["c_unitval"], list(d["units"]), float(d["mid"]))
NC = len(ct); h2c = ct >= mid; h2r = h2c[cp]
day = np.array([dt.datetime.fromtimestamp(v, dt.timezone.utc).strftime("%m-%d") for v in ct])
starts = np.searchsorted(cp, np.arange(NC), side="left"); ends = np.searchsorted(cp, np.arange(NC), side="right")
print(f"the exit model: {NC:,} copies, {len(y):,} checkpoints ({int((~h2c).sum()):,} copies in half 1, {int(h2c.sum()):,} in half 2); "
      f"target = what waiting 60 s more did to the copy's value, % of the stake")


def fit(rows, target):
    m = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=400,
                                      l2_regularization=1.0, early_stopping=True, validation_fraction=0.2, random_state=1)
    m.fit(X[rows], target[rows]); return m


def run(pred, copies, thr):
    """the model's exit on these copies: sell at the first checkpoint (before tp 3x) predicted to lose more than thr"""
    out = np.empty(len(copies))
    for k, c in enumerate(copies):
        r = out[k] = tp3v[c]
        for i in range(starts[c], ends[c]):
            if age[i] >= tp3a[c]: break
            if pred[i] < -thr: out[k] = sell[i]; break
    return out


def wo(a):
    a = np.sort(a); k = max(1, round(0.02 * len(a))); return a[:-k].mean() if len(a) > k else float("nan")


THRS = (0.0, 1.0, 2.5, 5.0, 10.0, 20.0)


def procedure(target):
    """teach on half 1's first 70%, pick the threshold on its last 30%, teach again on all of half 1"""
    c1 = np.flatnonzero(~h2c); cut = np.quantile(ct[c1], 0.7)
    ra = np.flatnonzero(~h2r & (ct[cp] < cut)); cb_ = c1[ct[c1] >= cut]
    ma = fit(ra, target); pa = np.full(len(y), np.nan); rb = np.flatnonzero(np.isin(cp, cb_)); pa[rb] = ma.predict(X[rb])
    best = max(THRS, key=lambda th: run(pa, cb_, th).mean())
    m = fit(np.flatnonzero(~h2r), target)
    return m, best


m, thr = procedure(y)
pred = np.full(len(y), np.nan); r2 = np.flatnonzero(h2r); pred[r2] = m.predict(X[r2])
c2 = np.flatnonzero(h2c); mine = run(pred, c2, thr)
print(f"\n1. HALF 2 (never seen; threshold {thr} picked inside half 1), {len(c2):,} copies, % a copy (without the best 2%):")
for lab, v in (("the model's exit (no timer, no stall, tp 3x)", mine), ("today's standard (tp 3x, 420 s, stall 240)", cstd[c2]),
               ("wallet 4's (tp 4x, 600 s, sell pressure, stall 180)", cw4[c2]), ("hold to tp 3x or ~30 min (nothing else)", tp3v[c2])):
    print(f"   {lab:52s} {v.mean():+7.1f}  ({wo(v):+7.1f})")
days = sorted(set(day[c2]))
print("   by day (model / standard / wallet 4's): " + "  ".join(
    f"{dd} {mine[day[c2] == dd].mean():+.0f}/{cstd[c2][day[c2] == dd].mean():+.0f}/{cw4[c2][day[c2] == dd].mean():+.0f} ({int((day[c2] == dd).sum())})" for dd in days))
win = sum(1 for dd in days if mine[day[c2] == dd].mean() > max(cstd[c2][day[c2] == dd].mean(), cw4[c2][day[c2] == dd].mean()))
print(f"   the model beats both of today's exits on {win} of {len(days)} days")

rng = np.random.default_rng(11); ys = y.copy(); ys[~h2r] = rng.permutation(y[~h2r])
ms, ths = procedure(ys); ps = np.full(len(y), np.nan); ps[r2] = ms.predict(X[r2]); sh = run(ps, c2, ths)
print(f"\n2. LUCK CHECK: the same procedure taught on SHUFFLED outcomes: {sh.mean():+.1f}% a copy ({wo(sh):+.1f}) on half 2 "
      f"(threshold {ths}); the real model {mine.mean() - sh.mean():+.1f} points over it")

print("\n3. WALK-FORWARD by day (each day scored by a model taught only on the days before it, threshold as above):")
alld = sorted(set(day)); wf = []
for dd in alld[2:]:
    tr_ = np.flatnonzero(day[cp] < dd); te_c = np.flatnonzero(day == dd)
    if len(tr_) < 5000 or len(te_c) < 30: continue
    mm = fit(tr_, y); rr = np.flatnonzero(np.isin(cp, te_c)); pp = np.full(len(y), np.nan); pp[rr] = mm.predict(X[rr])
    v = run(pp, te_c, thr); wf.append((dd, v.mean(), cstd[te_c].mean(), cw4[te_c].mean(), len(te_c)))
    print(f"   {dd}: model {v.mean():+6.1f}  standard {cstd[te_c].mean():+6.1f}  wallet 4's {cw4[te_c].mean():+6.1f}  ({len(te_c)} copies)")
if wf:
    print(f"   the model beats both on {sum(1 for r in wf if r[1] > max(r[2], r[3]))} of {len(wf)} days")

sub = r2 if len(r2) <= 80000 else rng.choice(r2, 80000, replace=False)
pi = permutation_importance(m, X[sub], y[sub], n_repeats=3, random_state=5, scoring="r2")
print("\n4. WHAT TELLS WHEN TO SELL (the features the model leans on, half 2), with what waiting 60 s did on half 2 at each level "
      "(five groups, edges from half 1; negative = waiting lost, sell):")
for j in np.argsort(-pi.importances_mean)[:15]:
    col = X[:, j]; ok = ~np.isnan(col); e = np.unique(np.quantile(col[~h2r & ok], [.2, .4, .6, .8]))
    g = np.searchsorted(e, col, side="right")
    cells = [f"{y[h2r & ok & (g == k)].mean():+5.1f}" if (h2r & ok & (g == k)).sum() >= 100 else "    -" for k in range(len(e) + 1)]
    print(f"   {names[j]:20s} {pi.importances_mean[j]:+.4f}   edges {'/'.join(f'{v:.3g}' for v in e):>30s}   " + " ".join(cells))

print("\n5. our running units' copies on half 2: the model's exit against each unit's own exit")
for i, u in enumerate(units):
    cc = c2[cu[c2] == i]
    if len(cc) < 5: continue
    v = run(pred, cc, thr)
    print(f"   {u:4s} {len(cc):4d} copies: the model {v.mean():+6.1f}% (w/o 2% {wo(v):+6.1f}), its own {np.nanmean(cuv[cc]):+6.1f}% (w/o 2% {wo(cuv[cc]):+6.1f})")
print("\nREAD IT: an exit worth building beats today's on half 2 AND without the best 2%, on most days, in the walk-forward, "
      "and far above the shuffled run. Anything less is luck, and we leave it.")
