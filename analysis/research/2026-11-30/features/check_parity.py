#!/usr/bin/env python3
# check_parity.py: the live helper's measurements (hyb_feats.py) against the ones the model was taught on (d4_paths.py's
# snapshots, saved in paths_built.pkl), on every saved copy: they must be the same numbers.
#   python3 check_parity.py paths.npz [paths_built.pkl]
import os, pickle, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hyb_feats as H

d = np.load(sys.argv[1], allow_pickle=False)
with open(sys.argv[2] if len(sys.argv) > 2 else sys.argv[1].replace(".npz", "_built.pkl"), "rb") as f:
    ver, CD = pickle.load(f)
SLOT, AGE, UID, ISB, SOL, TOK, PXI, VAL, FRESH, KF = (d[k] for k in ("slot", "age", "uid", "isb", "sol", "tok", "pxi", "val", "fresh", "kf"))
checked = bad = 0; worst = 0.0
for c, x in enumerate(CD):
    if x is None: continue
    o, n, e = int(d["c_off"][c]), int(d["c_n"][c]), int(d["c_entry"][c])
    a, u, b, q, tk, p, v, fr, kf = (z[o:o + n] for z in (AGE, UID, ISB, SOL, TOK, PXI, VAL, FRESH, KF)); b = b.astype(bool)
    ho, hn = int(d["h_off"][c]), int(d["h_n"][c]); bal0 = dict(zip(d["ct_u"][ho:ho + hn].tolist(), d["ct_t"][ho:ho + hn].tolist()))
    bund = set(d["bu"][int(d["b_off"][c]):int(d["b_off"][c]) + int(d["b_n"][c])].tolist())
    rp = H.replay(u, b, tk, e, bal0, bund, int(d["c_dev"][c]), int(d["c_wallet"][c]))
    cs_ = H.prepare(a, b, q, p, fr, kf, e, rp)
    X = np.array([H.row_at(int(i) + e, a, q, p, v, e, float(d["c_prem"][c]), rp, cs_) for i in x["snap"]], np.float32)
    same = np.isclose(X, x["X"], rtol=1e-5, atol=1e-6, equal_nan=True)
    checked += 1
    if not same.all():
        bad += 1; diff = np.nanmax(np.abs(np.where(same, 0, X - x["X"])))
        worst = max(worst, float(diff))
        if bad <= 3: print(f"copy {c}: {int((~same).sum())} numbers differ, columns {sorted(set(np.flatnonzero(~same.all(0)).tolist()))[:8]}")
print(f"parity: {checked:,} copies checked, {bad} differ (largest difference {worst:.3g})")
sys.exit(1 if bad else 0)
