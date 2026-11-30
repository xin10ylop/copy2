#!/usr/bin/env python3
# d2_learn.py: let a model look for what nobody thought of (Nov 30; the owner: "even stuff that arent here, maybe it can
# discover stuff we never ever thought of"). Reads the matrix `sss features` saves (features.npz: ~115 measurements of each
# sampled copy at the wallet's buy, from the tape before it, and the copy's result under today's standard exit).
#
# The model (gradient-boosted trees, scikit-learn's HistGradientBoostingRegressor) is free to combine any measurements in
# any way: thresholds, interactions, patterns we never named. It is taught on HALF 1 of the tape only, and judged on HALF 2,
# which it never saw:
#   1. does its score on half 2 sort the copies? the half-2 copies in five groups by the score: each group's result, raw and
#      within the wallet (the copy's result minus its wallet's mean in half 2: better coins of the same wallet)
#   2. the same model taught on SHUFFLED results (no pattern can be real): the spread it shows is the noise level
#   3. what it uses: the measurements whose shuffling on half 2 hurts its sorting most (permutation importance), each with
#      its half-2 groups, so a person can read what it found
#   4. the money question: skip the copies it scores in the bottom fifth (edges from half 1) on half 2: on every copy and on
#      our running units' slices (each with its own exit)
# It is taught on the result within the wallet (minus the wallet's half-1 mean), so it learns about coins, not wallets.
#   python3 d2_learn.py features.npz
import sys
import numpy as np

try:
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.inspection import permutation_importance
except ImportError:
    sys.exit("scikit-learn is missing: sss discover installs it in its own environment (/opt/rugsnipe/rvenv)")

d = np.load(sys.argv[1], allow_pickle=False)
X, names, t, mid = d["X"].astype(np.float32), list(d["names"]), d["t"], float(d["mid"])
y = np.clip(d["y_std"], -100, 300).astype(np.float64); w = d["wallet"]; unit = d["unit"]; units = list(d["units"]); yu = d["y_unit"]
h2 = t >= mid
print(f"the model's search: {len(y):,} copies x {X.shape[1]} measurements; half 1 {int((~h2).sum()):,}, half 2 {int(h2.sum()):,} "
      f"(the halves split at the screen's middle); result = today's standard exit, % of the stake, clipped at -100 / +300")


def within(yv, mask):
    """the result minus its wallet's mean, inside the mask"""
    out = np.full(len(yv), np.nan); idx = np.flatnonzero(mask)
    s = np.bincount(w[idx], yv[idx], minlength=w.max() + 1); n = np.bincount(w[idx], minlength=w.max() + 1)
    out[idx] = yv[idx] - s[w[idx]] / np.maximum(n[w[idx]], 1)
    return out


yw = np.where(h2, within(y, h2), within(y, ~h2))
tr = np.flatnonzero(~h2); te = np.flatnonzero(h2)


def fit(target):
    m = HistGradientBoostingRegressor(max_iter=400, learning_rate=0.04, max_leaf_nodes=31, min_samples_leaf=300,
                                      l2_regularization=1.0, early_stopping=True, validation_fraction=0.2, random_state=1)
    m.fit(X[tr], target[tr])
    return m


def groups(score, mask, edges, val):
    g = np.searchsorted(edges, score, side="right")
    return [(float(np.nanmean(val[mask & (g == k)])) if (mask & (g == k)).sum() else float("nan"), int((mask & (g == k)).sum())) for k in range(5)]


model = fit(yw)
s1, s2 = model.predict(X[tr]), model.predict(X[te])
sc = np.full(len(y), np.nan); sc[tr] = s1; sc[te] = s2
edges = np.quantile(s1, [.2, .4, .6, .8])
print(f"\n1. the half-2 copies by the model's score (five groups, edges from half 1), lowest score first")
for lab, val in (("within the wallet", yw), ("raw", y)):
    gs = groups(sc, h2, edges, val)
    print(f"   {lab:18s} " + "  ".join(f"{m_:+6.1f} ({n})" for m_, n in gs) + f"   top - bottom {gs[4][0] - gs[0][0]:+.1f} points")
rho = np.corrcoef(np.argsort(np.argsort(s2)), np.argsort(np.argsort(yw[te])))[0, 1]
print(f"   rank correlation of the score with the result within the wallet on half 2: {rho:+.3f}")

rng = np.random.default_rng(7); ysh = yw.copy(); ysh[tr] = rng.permutation(yw[tr])
ms = fit(ysh); s2s = ms.predict(X[te]); es = np.quantile(ms.predict(X[tr]), [.2, .4, .6, .8])
scs = np.full(len(y), np.nan); scs[te] = s2s; gs = groups(scs, h2, es, yw)
print(f"\n2. the noise level: the same model taught on shuffled results: top - bottom {gs[4][0] - gs[0][0]:+.1f} points within the "
      f"wallet on half 2 (the real model's spread must be well above this)")

sub = te if len(te) <= 60000 else rng.choice(te, 60000, replace=False)
pi = permutation_importance(model, X[sub], yw[sub], n_repeats=3, random_state=3, scoring="r2")
order = np.argsort(-pi.importances_mean)
print("\n3. what it uses (shuffling the measurement on half 2 costs its fit this much; the top 20), with that measurement's "
      "five groups on half 2 (edges from half 1), within the wallet:")
for j in order[:20]:
    col = X[:, j]; ok = ~np.isnan(col)
    if ok[tr].sum() < 200: continue
    e = np.unique(np.quantile(col[tr][ok[tr]], [.2, .4, .6, .8]))
    g = np.searchsorted(e, col, side="right")
    cells = [f"{np.nanmean(yw[h2 & ok & (g == k)]):+5.1f}" if (h2 & ok & (g == k)).sum() >= 50 else "    -" for k in range(len(e) + 1)]
    print(f"   {names[j]:28s} {pi.importances_mean[j]:+.4f}   edges {'/'.join(f'{v:.3g}' for v in e):>34s}   " + " ".join(cells))

print("\n4. skip the copies it scores in its bottom fifth (edge from half 1), on half 2:")
cut = edges[0]; keep = sc > cut
v = y[h2]; k = keep[h2]
print(f"   every copy: plain {v.mean():+.1f}% a copy on {len(v)}, kept {v[k].mean():+.1f}% on {int(k.sum())}, skipped {v[~k].mean():+.1f}% on "
      f"{int((~k).sum())}; total {v.sum() / 100:+.1f} stakes against {v[k].sum() / 100:+.1f}")
for i, u in enumerate(units):
    mk = h2 & (unit == i) & ~np.isnan(yu)
    if mk.sum() < 10: continue
    vu = yu[mk]; ku = keep[mk]
    print(f"   {u:4s} {int(mk.sum()):4d} copies: plain {vu.mean():+6.1f}%, kept {vu[ku].mean() if ku.any() else float('nan'):+6.1f}% on {int(ku.sum())}, "
          f"skipped {vu[~ku].mean() if (~ku).any() else float('nan'):+6.1f}% on {int((~ku).sum())}; total {vu.sum() / 100:+.2f} stakes against {vu[ku].sum() / 100:+.2f}")
mk = h2 & (unit >= 0) & ~np.isnan(yu)
if mk.sum():
    vu = yu[mk]; ku = keep[mk]
    print(f"   our units together: {vu.sum() / 100:+.2f} stakes plain, {vu[ku].sum() / 100:+.2f} skipping its bottom fifth "
          f"({int((~ku).sum())} copies skipped, {vu[~ku].mean() if (~ku).any() else float('nan'):+.1f}% a copy)")
print("\nREAD IT: the model found something only if (1) its groups rise on half 2, (2) far above the shuffled spread, and (4) "
      "skipping its bottom fifth adds to our units' total on half 2. Then the next step is the usual: walk-forward by day, "
      "then log-only in the bot.")
