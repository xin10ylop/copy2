#!/usr/bin/env python3
# merge.py: the wide screen's parts joined (Dec 2; the owner: "how to screen all"). Every part_k/compact.pkl (each a share of
# the kept wallets, split by address, screened with the main run's exit) into one copies.pkl in the form proof.py reads: per
# copy its wallet, coin, time, day, size, coin kind, refused, and its results with the picked exit, the standard and qqq's.
#   python3 -I merge.py WIDE_DIR [PARTS_DIR]     (the parts of one wide run: a dated folder in WIDE_DIR)
import glob, os, pickle, shutil, sys, time

W = sys.argv[1]; PD = sys.argv[2] if len(sys.argv) > 2 else W; rows = {}; parts = sorted(glob.glob(os.path.join(PD, "part_*", "compact.pkl"))); V = stake = floor = None
for f in parts:
    with open(f, "rb") as fh: S = pickle.load(fh)
    V, stake, floor = S["V"], S["stake"], S["floor"]
    for r in S["rows"]: rows.setdefault((r[0], r[1]), r)   # (our units' wallets are in every part: once each)
if not rows: print("no part finished"); sys.exit(1)
R = sorted(rows.values(), key=lambda r: r[2])
cop = [dict(wallet=r[0], mint=r[1], t=r[2], day=r[3], sol=r[4], solcoin=r[5], refused=r[6], std=r[9], w4x=r[10]) for r in R]
with open(os.path.join(W, "copies.pkl"), "wb") as fh:
    pickle.dump(dict(V=V, stake=stake, floor=floor, fl=[r[7] for r in R], O_best=[r[8] for r in R], copies=cop), fh, protocol=pickle.HIGHEST_PROTOCOL)
for n in ("prices.json",):
    src = os.path.join(PD, "part_0", n)
    if os.path.exists(src): shutil.copy(src, os.path.join(W, n))
nw = len({r[0] for r in R if r[7]})
msg = (f"THE WIDE SCREEN of {time.strftime('%b %d %H:%M', time.gmtime())} UTC: {len(parts)} parts joined, {nw:,} wallets screened, "
       f"{len(R):,} copies (the main run's exit: {V}). Next: sss proof wide, sss floats wide. Done in {len(parts)} parts.")
print(msg); open(os.path.join(W, "sss.txt"), "w").write(msg + "\n")
