#!/usr/bin/env python3
# enter.py: WAIT, THEN ENTER? (`sss enter`; Dec 1, the owner: "maybe we can now with the data we have pick the coins we enter to,
# safely ... catch coins that will go up"; "why dont we make it seperate it is completely different"). Picking at the buy failed
# on Nov 30 (../../2026-11-30/features/: 541,759 copies, 115 measurements). Not tested before: wait D s after the wallet's buy,
# ask the run-or-dump model at that moment, and buy (a slot later, at that price) only if P(dump) - P(run) is under T; the exit
# `sss` picked from there. A skipped buy counts 0 (% a wallet buy). Against buying every one at once (what the bots do) and
# waiting and buying every one (T = 9: what the wait alone costs). D and T picked on the first half of the days, judged on the
# second; BETTER only if both the mean and the mean without the best 2% beat buying at once.
# It reads the copies the last `sss` saved (OUT/copies.pkl: the same walk-forward scores, nothing re-taught), a few minutes.
# The later price is approximated by scaling our tokens (our fill over the later price).
#   python3 -I enter.py OUT_DIR
import os, pickle, sys
import numpy as np

OUT = sys.argv[1]
with open(os.path.join(OUT, "copies.pkl"), "rb") as f: S = pickle.load(f)
V, half, STAKE, COST, PMAX = S["V"], S["half"], S["stake"], S["cost"], S["pmax"]
C, fl, OB = S["copies"], np.array(S["fl"]), np.array(S["O_best"])
BIG = 10 ** 9
DELAYS, ENT_T = (2, 5, 10, 20), (-0.5, -0.25, 0.0, 0.25, 9.0)


def first(mask):
    i = np.flatnonzero(mask); return int(i[0]) if len(i) else None


def exec_(c, i, ds=1):
    if i is None: return BIG
    k_ = first(c["slr"][i + 1:] >= c["slr"][i] + ds); return c["nr"] - 1 if k_ is None else i + 1 + k_


def wo(v, frac=0.02):
    v = np.sort(np.asarray(v)); k_ = max(1, round(frac * len(v))); return float(v[:-k_].mean()) if len(v) > k_ else float("nan")


def delayed(c, D):
    """(the model's score D+ s after its buy, our % with the picked exit from a buy one slot later) or None (no moment, refused)"""
    if c["refused"]: return None
    si, ar, pr_, vr = c["si"], c["ar"], c["pr"], c["vr"]
    ks = np.flatnonzero(ar[si] >= D) if len(si) else np.zeros(0, int)
    if not len(ks): return None
    k = int(ks[0]); ei = exec_(c, int(si[k]))
    if ei >= c["nr"] - 2 or not (pr_[ei] > 0) or pr_[ei] > PMAX: return None
    scale = c["prem"] / float(pr_[ei])
    val2 = lambda i: ((float(vr[i]) + STAKE + COST) * scale - STAKE - COST) / STAKE * 100
    mc, tp, tr = V; rest = pr_[ei:]; pk2 = np.maximum.accumulate(rest); end = c["nr"] - 1; cut = BIG
    if mc is not None:
        for k2 in range(k + 1, len(si)):
            s_ = int(si[k2])
            if s_ <= ei: continue
            if pk2[s_ - ei] / rest[0] >= mc[1]: break
            if c["sc"][k2] > mc[0]: cut = exec_(c, s_); break
    f_ = first(rest[1:] >= tp) if tp else None
    tpi = BIG if f_ is None else exec_(c, ei + 1 + f_)
    g_ = first((pk2 >= tr[0]) & (rest <= (1 - tr[1]) * pk2)) if tr else None
    tri = BIG if g_ is None else exec_(c, ei + g_)
    return float(c["sc"][k]), val2(min(cut, tpi, tri, end))


day = np.array([c["day"] for c in C])
iA = list(np.flatnonzero((day < half) & fl)); iB = list(np.flatnonzero((day >= half) & fl))
DL = {D: [delayed(c, D) for c in C] for D in DELAYS}
per_buy = lambda ii, D, T: np.array([(DL[D][i][1] if DL[D][i] is not None and DL[D][i][0] < T else 0.0) for i in ii])
bought = lambda ii, D, T: float(np.mean([DL[D][i] is not None and DL[D][i][0] < T for i in ii])) if ii else float("nan")
bD, bT = max(((D, T) for D in DELAYS for T in ENT_T), key=lambda g_: per_buy(iA, *g_).mean())
print(f"WAIT, THEN ENTER? on the copies of the last sss ({len(iA):,} first-half and {len(iB):,} second-half wallet buys); the model asked "
      f"D s after its buy, we buy a slot later only if P(dump) - P(run) is under T; a skipped buy counts 0; % a wallet buy, "
      f"first half | second half:")
print(f"   buy every one at once (today):            {OB[iA].mean():+6.1f} | {OB[iB].mean():+6.1f}")
for D in DELAYS:
    print(f"   wait {D:2d} s, buy every one:                {per_buy(iA, D, 9.0).mean():+6.1f} | {per_buy(iB, D, 9.0).mean():+6.1f}")
    for T in ENT_T[:-1]:
        print(f"      and only under {T:+.2f}:                {per_buy(iA, D, T).mean():+6.1f} | {per_buy(iB, D, T).mean():+6.1f}   ({bought(iB, D, T):.0%} bought)")
pb, ob = per_buy(iB, bD, bT), OB[iB]
# (Dec 1, the first box run: "BETTER" on 1% bought: skipping nearly every buy beat a universe that loses -2.0% a copy, which
# says nothing about picking; BETTER now also needs 20%+ bought and the bought copies' own mean over buying every one)
bb = [DL[bD][i][1] for i in iB if DL[bD][i] is not None and DL[bD][i][0] < bT]
ok = pb.mean() > ob.mean() and wo(pb) > wo(ob) and bought(iB, bD, bT) >= 0.2 and bool(bb) and np.mean(bb) > ob.mean()
print(f"PICKED on the first half: wait {bD} s, buy only under {bT:+.2f}: second half {pb.mean():+.1f} (without the best 2% {wo(pb):+.1f}) "
      f"against buying every one at once {ob.mean():+.1f} ({wo(ob):+.1f}); it buys {bought(iB, bD, bT):.0%}: {'BETTER' if ok else 'NOT BETTER'}")
