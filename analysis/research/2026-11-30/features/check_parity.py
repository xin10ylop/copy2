#!/usr/bin/env python3
# check_parity.py: the live helper's measurements (hyb_feats.py) against the ones the model was taught on (d4_paths.py's
# snapshots, saved in paths_built.pkl): they must be the same numbers. By default on 1,500 copies of our units' wallets and
# 1,500 others, drawn at random (a few minutes; every copy, 36,793 on Dec 1, took over 40 min): the code is the same for
# every copy, so a difference shows on a sample. ALL=1 checks every copy.
#   python3 check_parity.py paths.npz [paths_built.pkl]
import os, pickle, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hyb_feats as H

d = np.load(sys.argv[1], allow_pickle=False)
with open(sys.argv[2] if len(sys.argv) > 2 else sys.argv[1].replace(".npz", "_built.pkl"), "rb") as f:
    ver, CD = pickle.load(f)
SLOT, AGE, UID, ISB, SOL, TOK, PXI, VAL, FRESH, KF = (d[k] for k in ("slot", "age", "uid", "isb", "sol", "tok", "pxi", "val", "fresh", "kf"))
cs_all = [c for c, x in enumerate(CD) if x is not None]
if os.environ.get("ALL") != "1":
    known = set(d["known"].tolist()); rng = np.random.default_rng(5)
    mine = [c for c in cs_all if int(d["c_wallet"][c]) in known]; rest = [c for c in cs_all if int(d["c_wallet"][c]) not in known]
    pick = lambda xs: rng.choice(xs, min(1500, len(xs)), replace=False).tolist() if xs else []
    mine, rest = pick(mine), pick(rest); cs_all = sorted(mine + rest)
    print(f"parity: {len(mine):,} copies of our units' wallets and {len(rest):,} others, drawn at random (ALL=1: every copy)", flush=True)
checked = bad = 0; worst = 0.0; t0 = time.time()
for c in cs_all:
    x = CD[c]
    o, n, e = int(d["c_off"][c]), int(d["c_n"][c]), int(d["c_entry"][c])
    a, u, b, q, tk, p, v, fr, kf = (z[o:o + n] for z in (AGE, UID, ISB, SOL, TOK, PXI, VAL, FRESH, KF)); b = b.astype(bool)
    ho, hn = int(d["h_off"][c]), int(d["h_n"][c]); bal0 = dict(zip(d["ct_u"][ho:ho + hn].tolist(), d["ct_t"][ho:ho + hn].tolist()))
    bund = set(d["bu"][int(d["b_off"][c]):int(d["b_off"][c]) + int(d["b_n"][c])].tolist())
    rp = H.replay(u, b, tk, e, bal0, bund, int(d["c_dev"][c]), int(d["c_wallet"][c]))
    cs_ = H.prepare(a, b, q, p, fr, kf, e, rp)
    X = np.array([H.row_at(int(i) + e, a, q, p, v, e, float(d["c_prem"][c]), rp, cs_) for i in x["snap"]], np.float32)
    same = np.isclose(X, x["X"], rtol=1e-5, atol=1e-6, equal_nan=True)
    checked += 1
    if checked % 500 == 0: print(f"  {checked:,} of {len(cs_all):,} checked, {bad} differ, {time.time() - t0:.0f} s", flush=True)
    if not same.all():
        bad += 1; diff = np.nanmax(np.abs(np.where(same, 0, X - x["X"])))
        worst = max(worst, float(diff))
        if bad <= 3: print(f"copy {c}: {int((~same).sum())} numbers differ, columns {sorted(set(np.flatnonzero(~same.all(0)).tolist()))[:8]}")
print(f"parity: {checked:,} copies checked, {bad} differ (largest difference {worst:.3g})")
sys.exit(1 if bad else 0)
