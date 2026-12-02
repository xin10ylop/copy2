#!/usr/bin/env python3
# trades.py: sss section 8 trade by trade, to check it (Dec 1; the owner: "isnt it based on logic? should work on all of them
# something is wrong ... are you sure the numbers are correct?"). For one unit: every real closed trade the last `sss` could
# match to its copy on the tape, what the bot did and what the hybrid as it runs now would have done (that day's walk-forward
# score, cut at THR while the peak since our fill is under CAP, the sale a slot later), the biggest changes first, and the
# coin's best price after the hybrid's cut (a runner it would have sold early). Reads the copies the last sss saved.
# With EXIT (Dec 3; before qqq's exit changes on `sss search`): the WHOLE exit replaced, not the hybrid added: each real trade's copy
# sold where that exit would have sold it, against where the bot sold, e.g.
#   EXIT="thr=0.65,cap=1.5,tp=none,trail=3/0.4,timer=300,stall=240,press=off,follow=never"   (follow: never / always / early /
#   60s / after60 / under1.5; press: off / 5/60; cap 99 = always)
#   sudo /opt/rugsnipe/rvenv/bin/python -I trades.py /var/lib/rugsnipe-screen/sss /etc/rugsnipe/long.toml [N]
import datetime as dt, json, os, pickle, sys, tomllib
import numpy as np

OUT, CFG = sys.argv[1], sys.argv[2]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 20
THR, CAP = float(os.environ.get("THR", 0.65)), float(os.environ.get("CAP", 3.0))
with open(os.path.join(OUT, "copies.pkl"), "rb") as f: S = pickle.load(f)
STAKE = S["stake"]; BIG = 10 ** 9
c_ = tomllib.load(open(CFG, "rb")); W = c_["copy_wallet"]; SD = c_.get("state_dir")
cop = {(c["wallet"], c["mint"]): c for c in S["copies"] if c.get("mint") and not c["refused"] and "sc" in c}


def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None


def exec_(c, i):
    if i is None: return BIG
    k = first(c["slr"][i + 1:] >= c["slr"][i] + 1); return c["nr"] - 1 if k is None else i + 1 + k


EX = dict(x.split("=", 1) for x in os.environ.get("EXIT", "").split(",") if "=" in x)
if EX and EX.get("thr", "none") != "none": THR, CAP = float(EX["thr"]), float(EX.get("cap", CAP))


def ex_(c, i):
    if i is None: return BIG
    return min(int(np.searchsorted(c["slr"], c["slr"][i] + 1, "left")), c["nr"] - 1)


def whole(c):
    """the sale index of the EXIT given, every part of it (as search.py)"""
    pr, ar = c["pr"], c["ar"]; prem = float(c["prem"]); pk = np.maximum.accumulate(pr); d_ = c.get("dec") or {}
    newhi = np.concatenate([[True], pk[1:] > pk[:-1]]); lasthi = np.maximum.accumulate(np.where(newhi, ar, -1e9))
    ix = [cut(c) if EX.get("thr", "none") != "none" else BIG, c["nr"] - 1]
    if EX.get("tp", "none") != "none": ix.append(ex_(c, first(pr >= float(EX["tp"]))))
    if EX.get("trail", "none") != "none":
        a_, d_r = (float(x) for x in EX["trail"].split("/")); ix.append(ex_(c, first((pk >= a_) & (pr <= (1 - d_r) * pk))))
    if EX.get("timer", "none") != "none": ix.append(ex_(c, first(ar >= float(EX["timer"]))))
    if EX.get("stall", "none") != "none": ix.append(ex_(c, first((pk >= prem) & (ar - lasthi >= float(EX["stall"])))))
    if EX.get("press", "off") != "off": ix.append(ex_(c, d_.get("press")))
    fo, fi = EX.get("follow", "never"), d_.get("its")
    if fi is not None and (fo == "always" or (fo == "early" and 30 <= ar[fi] < 290 and pr[fi] < 1.5) or (fo == "60s" and ar[fi] < 60)
                           or (fo == "after60" and ar[fi] >= 60) or (fo == "under1.5" and pr[fi] < 1.5)): ix.append(ex_(c, fi))
    return min(ix)


def cut(c):
    pk = np.maximum.accumulate(c["pr"]) / c["prem"]
    for k, i in enumerate(c["si"]):
        if pk[int(i)] >= CAP: return BIG
        if c["sc"][k] > THR: return exec_(c, int(i))
    return BIG


rows = [json.loads(l) for l in open(os.path.join(SD, "closed.jsonl")) if l.strip()]
real = [p for p in rows if not p.get("paper") and not p.get("dropped") and p.get("closed_ms")]
out = []; unmatched = []
for p in real:
    c = cop.get((W, p.get("mint")))
    if c is None: unmatched.append(p); continue
    net = (p.get("net_lamports") or 0) / 1e9; stake = (p.get("stake_lamports") or 0) / 1e9 or STAKE
    te = (p.get("sell_sent_ms") or p["closed_ms"]) / 1000
    ie = first(c["t"] + c["ar"] >= te); ie = c["nr"] - 1 if ie is None else ie
    ic = whole(c) if EX else cut(c); d = 0.0; after = None
    if EX and ic != ie:
        d = (float(c["vr"][ic]) - float(c["vr"][ie])) / STAKE * stake
        after = float(np.max(c["pr"][ic:])) / c["prem"]
    elif ic < ie and str(p.get("reason") or "").lower() != "hybrid":
        d = (float(c["vr"][ic]) - float(c["vr"][ie])) / STAKE * stake
        after = float(np.max(c["pr"][ic:])) / c["prem"]
    out.append(dict(t=c["t"], mint=p["mint"], reason=p.get("reason"), net=net, stake=stake, d=d, te=te - c["t"],
                    tc=(float(c["ar"][ic]) if ic < BIG and ic < c["nr"] else None), vc=float(c["vr"][min(ic, c["nr"] - 1)]) / STAKE * 100,
                    ve=float(c["vr"][ie]) / STAKE * 100, after=after))
ch = [o for o in out if o["d"] != 0]
print(f"{CFG}: {len(real)} real trades, {len(out)} matched to the tape's copy (the rest: before the scored days, after the tape's "
      f"end, or a coin with too few trades after our buy), {len(ch)} {'the EXIT given would have sold elsewhere' if EX else 'the hybrid would have sold sooner'}")
print(f"   live {sum(o['net'] for o in out):+.4f} SOL, {'with the EXIT given' if EX else 'with the hybrid'} {sum(o['net'] + o['d'] for o in out):+.4f}; "
      f"unmatched {len(unmatched)} trades {sum((p.get('net_lamports') or 0) / 1e9 for p in unmatched):+.4f} SOL")
print(f"   the {min(N, len(ch))} biggest changes (UTC; seconds after its buy; the tape's value of our copy, % of the stake):")
print(f"   {'bought':11s} {'coin':8s} {'bot exit':13s} {'live SOL':>9s} | {'bot sold':>8s} {'at':>7s} | {'hybrid':>6s} {'at':>7s} | {'change':>8s} | best after the cut")
for o in sorted(ch, key=lambda o: -abs(o["d"]))[:N]:
    print(f"   {dt.datetime.fromtimestamp(o['t'], dt.timezone.utc):%m-%d %H:%M} {o['mint'][:8]} {str(o['reason'])[:13]:13s} {o['net']:+9.4f} | "
          f"{o['te']:7.0f}s {o['ve']:+6.1f}% | {o['tc']:5.0f}s {o['vc']:+6.1f}% | {o['d']:+8.4f} | {o['after']:.2f}x our fill")
