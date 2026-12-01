#!/usr/bin/env python3
# d5_train.py: the hybrid exit's live model (Dec 1; the owner: "BUILD IT LIVE, now no paper"). The settings that passed
# (`sss paths hybrid`: walk-forward 8 of 8 days, +5.4% a copy against +2.7% on half 2): outcomes 1.5x up / 0.8x down, the
# model taught on EVERY good wallet's copy of the tape now (both halves: the settings were fixed on half 1 and judged on half
# 2; the live model may learn from all of it), the same trees as d4_paths.py's fit(). Saved with what the helper needs.
#   python3 d5_train.py paths.npz OUT.pkl
import os, pickle, sys, time
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
import sklearn
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hyb_feats as H

BARRIER_I = 1          # BARRIERS = ((2.0, 0.7), (1.5, 0.8)) in d4_paths.py: the one half 1 chose
A_CAP, THRESHOLD = 2.0, 0.65
d = np.load(sys.argv[1], allow_pickle=False)
with open(sys.argv[1].replace(".npz", "_built.pkl"), "rb") as f:
    ver, CD = pickle.load(f)
good = set(d["good"].tolist()) | set(d["known"].tolist())
cs = [c for c, x in enumerate(CD) if x is not None and int(d["c_wallet"][c]) in good]
X = np.vstack([CD[c]["X"] for c in cs]); y = np.concatenate([CD[c]["Y"][BARRIER_I] for c in cs])
if len(y) > 1_200_000:
    k_ = np.random.default_rng(3).choice(len(y), 1_200_000, replace=False); X, y = X[k_], y[k_]
X = X.copy(); zero = []
for j in range(X.shape[1]):   # (as d4_paths.py: a measurement empty or constant here is zeros, never split on)
    v_ = X[:, j][~np.isnan(X[:, j])]
    if v_.size == 0 or np.unique(v_).size < 2: X[:, j] = 0.0; zero.append(j)
t0 = time.time()
m = HistGradientBoostingClassifier(max_iter=250, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=200, l2_regularization=1.0,
                                   early_stopping=True, validation_fraction=0.15, random_state=1).fit(X, y)
meta = dict(model=m, names=list(H.NAMES), a_cap=A_CAP, threshold=THRESHOLD, barrier=(1.5, 0.8), classes=list(m.classes_),
            zero_cols=zero, trained_on=len(cs), rows=len(y), sklearn=sklearn.__version__, built=time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()))
os.makedirs(os.path.dirname(os.path.abspath(sys.argv[2])), exist_ok=True)
with open(sys.argv[2], "wb") as f: pickle.dump(meta, f, protocol=pickle.HIGHEST_PROTOCOL)
print(f"the hybrid model: {len(cs):,} good wallets' copies, {len(y):,} snapshots, {m.n_iter_} trees in {time.time() - t0:.0f} s; "
      f"cuts a copy under {A_CAP}x our fill when P(dump) - P(run) > {THRESHOLD}; saved to {sys.argv[2]}")
