#!/usr/bin/env python3
# qqqlike.py (`sss qqq`; Dec 5, the owner: "you failed to find another qqq, it was the only thing that worked ... are you sure the live
# trades of qqq are the same on the tape? ... see how he trades to be able to find similar wallets. We have the tape.")
# Every search so far asked each wallet to pass a fixed bar (positive in both halves without its best 2% / 5, +5% a copy ...), and the
# forward tests found wallet 4 itself would fail it: the bar cannot find another qqq. Here wallet 4 is the ruler instead:
#   1. WALLET 4 ON THIS TAPE: its buys as qqq copies them (token coins of 1.3+ SOL, our price at most 1.5x its, one at a time, qqq's
#      exit: tp 4x, trail [1.5, 0.4], 600 s, stall 180, sell pressure [5, 60, 30], its sale followed 30-290 s under 1.5x), at the end of
#      its slot and where our buy lands (land1), by half: what qqq looks like on the same ruler as every other wallet.
#   2. HOW WALLET 4 TRADES (its buys of 0.5+ SOL): coin kind, buy size, how long it holds, how often it sells within 10 s, how far its
#      coins run after its buy (peak 2x / 4x its price within 30 min), what the next slot costs us, buys a day, its own SOL on its coins.
#   3. THE WALLETS THAT TRADE MOST LIKE IT (the distance on those measures, each scaled across all wallets), each with qqq's exit at
#      land1 on its coins (all, and token coins only), by half, against wallet 4's own line.
#   4. THE WALLETS WHOSE COPIES SCORE LIKE WALLET 4'S on qqq's exit at land1 (both halves at least half of wallet 4's % a copy, 20+
#      copies each), whatever their style, with their distance.
# Reads sss find clean's saved copies (every copyable wallet's buys of 0.5+ SOL, raw, no setup fitted), no tape read, minutes; writes
# the part holding wallet 4 to FC/w4part.txt (sss qqq then runs land.py there: qqq's every live trade against the tape).
#   sudo /opt/rugsnipe/rvenv/bin/python -I qqqlike.py /var/lib/rugsnipe-screen/findclean [/etc/rugsnipe]
import collections, glob, math, os, pickle, sys
import numpy as np

FC = sys.argv[1]; ETC = sys.argv[2] if len(sys.argv) > 2 else "/etc/rugsnipe"
W4 = "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"; BIG = 10 ** 9; COST = 0.0064; ST = 0.25
QQQ = (4.0, (1.5, 0.4), 600, 180, (5, 60, 30), "early", None)


def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None


def sale(c, x):   # (rolling.py's sale(), verbatim in effect: the trade our sale fills on, a slot after the decision)
    tp, tr, tm, st, ps, fo, sl = x
    pr, ar, slr, nr, d_ = c["pr"], c["ar"], c["slr"], c["nr"], c.get("dec") or {}; end = nr - 1; prem = float(c.get("prem") or 1.0)

    def ex(i):
        return BIG if i is None else min(int(np.searchsorted(slr, slr[i] + 1, "left")), end)
    pk = np.maximum.accumulate(pr); newhi = np.concatenate([[True], pk[1:] > pk[:-1]]); lasthi = np.maximum.accumulate(np.where(newhi, ar, -1e9))
    od = c.get("od"); fx = BIG; pc = BIG
    if ps is not None and od is not None and len(od) == nr:
        net = np.concatenate([[0], np.cumsum(od < 0) - np.cumsum(od > 0)]); lo = np.searchsorted(ar, ar - ps[1], side="left")
        pc = ex(first((net[1:] - net[lo] >= ps[0]) & (ar >= ps[2])))
    fi = d_.get("its")
    if fi is not None and (fo == "always" or (fo == "early" and 30 <= ar[fi] < 290 and pr[fi] < 1.5)): fx = ex(fi)
    return min(BIG if tp is None else ex(first(pr >= tp)), BIG if tr is None else ex(first((pk >= tr[0]) & (pr <= (1 - tr[1]) * pk))),
               BIG if sl is None else ex(first(pr <= sl)), BIG if tm is None else ex(first(ar >= tm)),
               BIG if st is None else ex(first((pk >= prem) & (ar - lasthi >= st))), pc, fx, end)


def landed(c, stake):   # (rolling.py's landed(c, "land1"): our buy after the first trade of the next slot)
    pr = c["pr"]
    if c["nr"] < 2: return None
    ent = float(pr[0]); pm = float(c.get("prem") or 1.0)
    if not ent == ent or ent <= 0: return None
    f = pm / ent; nc = dict(c); vr = (np.asarray(c["vr"], float) + stake + COST) * f - stake - COST
    nc.update(prem=ent, pr=pr[1:], ar=c["ar"][1:], slr=c["slr"][1:], nr=c["nr"] - 1, vr=vr[1:],
              od=(c["od"][1:] if c.get("od") is not None and len(c["od"]) == c["nr"] else c.get("od")))
    fi = (c.get("dec") or {}).get("its"); nc["dec"] = dict(its=(fi - 1) if fi is not None and fi > 0 else None)
    return nc


F = collections.defaultdict(lambda: dict(n=0, tok=0, sol=[], hold=[], fast=0, p2=0, p4=0, jump=[], days=set(), sp=0.0, bk=0.0))
CP = collections.defaultdict(list)   # wallet -> (t, day, token, sol, its own sale s, % end, SOL end, SOL land1 or None)
w4part = None
parts = sorted(glob.glob(os.path.join(FC, "part_*")))
for pi, d in enumerate(parts):
    try:
        with open(os.path.join(d, "copies.pkl"), "rb") as fh: S = pickle.load(fh)
    except Exception: continue
    stake = S["stake"]; sc = lambda v: float(v) / stake * ST - COST * (1 - ST / stake)   # (a copy's SOL at 0.25 SOL, the full round trip)
    for c in S["copies"]:
        if c.get("refused") or "pr" not in c or c.get("solcoin") is None or c.get("sol", 0) < 0.5 - 1e-9 or c["nr"] < 3: continue
        w = c["wallet"]; f = F[w]; tok = not c["solcoin"]
        if w == W4: w4part = d
        pr = c["pr"]; ar = c["ar"]; fi = (c.get("dec") or {}).get("its"); pm = float(c.get("prem") or 1.0)
        f["n"] += 1; f["tok"] += tok; f["sol"].append(c["sol"]); f["days"].add(c["day"])
        h = float(ar[fi]) if fi is not None else 1800.0; f["hold"].append(h); f["fast"] += h <= 10
        pk = float(np.nanmax(pr)) if len(pr) else 0.0; f["p2"] += pk >= 2.0; f["p4"] += pk >= 4.0
        if pm > 0 and pr[0] == pr[0]: f["jump"].append(float(pr[0]) / pm)
        rw = c.get("raw")
        if rw:
            m1 = rw["who"] == 1; bb = rw["buy"] == 1; f["sp"] += c["sol"] + float(rw["sol"][m1 & bb].sum()); f["bk"] += float(rw["sol"][m1 & ~bb].sum())
        if pm > 1.5: continue
        i = sale(c, QQQ); e_ = (sc(c["vr"][i]), float(ar[i]))
        L = landed(c, stake); l_ = None
        if L is not None and float(L["prem"]) <= 1.5 and L["nr"] >= 2: j = sale(L, QQQ); l_ = (sc(L["vr"][j]), float(L["ar"][j]))
        CP[w].append((float(c["t"]), int(c["day"]), tok, float(c["sol"]), h, e_, l_))
    print(f"   read {os.path.basename(d)} ({pi + 1} of {len(parts)})", file=sys.stderr, flush=True)
if w4part:
    try: open(os.path.join(FC, "w4part.txt"), "w").write(w4part + "\n")
    except OSError: pass

DAYS = sorted({x[1] for v in CP.values() for x in v}); mid = len(DAYS) // 2; H1 = set(DAYS[:mid]); H2 = set(DAYS[mid:])
dn = lambda d: __import__("datetime").datetime.fromtimestamp(d * 86400, __import__("datetime").timezone.utc).strftime("%b %d")


def run(w, kind="all", minsol=0.5, col=6):
    """one copy at a time (a buy while ours is held is missed), qqq's exit; per half: copies, SOL, SOL without the best 5, % a copy"""
    held = 0.0; out = {1: [], 2: []}
    for t, day, tok, sol, h, e_, l_ in sorted(CP.get(w, [])):
        if (kind == "tok" and not tok) or sol < minsol - 1e-9 or t < held: continue
        v = l_ if col == 6 else e_
        if v is None: continue
        held = t + max(v[1], 1.0)   # (our sale's moment, seconds after its buy)
        out[1 if day in H1 else 2].append(v[0])
    r = {}
    for k, L in out.items():
        s = sorted(L); r[k] = (len(L), sum(L), sum(s[:-5]) if len(s) > 5 else 0.0, (sum(L) / len(L) / ST * 100) if L else 0.0)
    return r


def fmt(r):
    return "  ".join(f"{r[k][0]:4d} {r[k][1]:+6.2f} {r[k][2]:+6.2f} {r[k][3]:+6.1f}%" for k in (1, 2))


def feats(w):
    f = F[w]
    if f["n"] < 30: return None
    nd = max(1, len(f["days"]))
    return dict(tok=f["tok"] / f["n"], size=math.log(np.median(f["sol"])), hold=math.log(1 + np.median(f["hold"])), fast=f["fast"] / f["n"],
                p2=f["p2"] / f["n"], p4=f["p4"] / f["n"], cpd=math.log(f["n"] / nd), jump=float(np.median(f["jump"])) if f["jump"] else 1.0,
                own=(f["bk"] - f["sp"]) / f["sp"] if f["sp"] > 0 else 0.0)


FE = {w: x for w in F if (x := feats(w)) is not None}
if W4 not in FE: sys.exit(f"wallet 4 is not in {FC}'s copies (30+ buys of 0.5+ SOL needed): nothing to compare against")
KS = ("tok", "size", "hold", "fast", "p2", "p4", "cpd")   # (style only: the result columns are not in the distance)
M = {k: float(np.median([x[k] for x in FE.values()])) for k in KS}
SD = {k: float(np.median([abs(x[k] - M[k]) for x in FE.values()])) * 1.4826 or 1.0 for k in KS}
dist = lambda w: math.sqrt(sum(((FE[w][k] - FE[W4][k]) / SD[k]) ** 2 for k in KS))
w4 = FE[W4]; hdr = f"{'h1: copies  SOL  w/o5  %/copy':>30s}  {'h2: copies  SOL  w/o5  %/copy':>30s}"

print(f"ANOTHER QQQ: wallet 4 as the ruler. {len(FE):,} wallets with 30+ buys of 0.5+ SOL (sss find clean's raw copies), {len(DAYS)} days: "
      f"half 1 {dn(DAYS[0])}-{dn(DAYS[mid - 1])}, half 2 {dn(DAYS[mid])}-{dn(DAYS[-1])}. Every copy at {ST:g} SOL, one at a time, the full round "
      f"trip charged, our price at most 1.5x its, QQQ'S OWN EXIT (tp 4x, trail [1.5, 0.4], 600 s, stall 180, sell pressure [5, 60, 30], "
      f"its sale followed 30-290 s under 1.5x). 'end' = our buy at the end of its slot (what the tests paid); 'land1' = after the next "
      f"slot's first trade (where a late bot lands). w/o5 = without the copy's 5 best in that half.")
print(f"\n1. WALLET 4 ON THIS TAPE{'':38s}{hdr}")
for lab, kind, ms, col in (("qqq as it runs (token 1.3+ SOL), end", "tok", 1.3, 5), ("qqq as it runs (token 1.3+ SOL), land1", "tok", 1.3, 6),
                           ("its token coins of 0.5+, land1", "tok", 0.5, 6), ("all its coins of 0.5+ (SOL coins too), land1", "all", 0.5, 6)):
    print(f"   {lab:58s} {fmt(run(W4, kind, ms, col))}")
ref = run(W4, "tok", 1.3, 6); refpc = min(ref[1][3], ref[2][3])
print(f"   (the live check of the same trades: sss qqq's second part, land.py on qqq's real closed trades)")
f4 = F[W4]
print(f"\n2. HOW WALLET 4 TRADES (its {f4['n']:,} buys of 0.5+ SOL; the median wallet in brackets):")
print(f"   token coins {w4['tok'] * 100:.0f}% ({M['tok'] * 100:.0f}%) | median buy {math.exp(w4['size']):.2f} SOL ({math.exp(M['size']):.2f}) | "
      f"median hold to its first sale {math.exp(w4['hold']) - 1:.0f} s ({math.exp(M['hold']) - 1:.0f}; 1800 = not sold within 30 min) | "
      f"sold within 10 s {w4['fast'] * 100:.0f}% ({M['fast'] * 100:.0f}%) | its coin peaks 2x+ its price {w4['p2'] * 100:.0f}% ({M['p2'] * 100:.0f}%), "
      f"4x+ {w4['p4'] * 100:.0f}% ({M['p4'] * 100:.1f}%) | buys a day {math.exp(w4['cpd']):.1f} ({math.exp(M['cpd']):.1f}) | the next slot costs "
      f"{(w4['jump'] - 1) * 100:+.1f}% | its own SOL on its coins {w4['own'] * 100:+.1f}% of what it spent")

cols = f"{'wallet':10s} {'dist':>5s} {'tok%':>4s} {'buy':>5s} {'hold s':>6s} {'<10s':>4s} {'2x%':>4s} {'4x%':>4s} {'a day':>5s} {'own%':>6s} |"


def line(w):
    x = FE[w]
    return (f"{w[:8]:10s} {dist(w):5.1f} {x['tok'] * 100:4.0f} {math.exp(x['size']):5.2f} {math.exp(x['hold']) - 1:6.0f} {x['fast'] * 100:4.0f} "
            f"{x['p2'] * 100:4.0f} {x['p4'] * 100:4.1f} {math.exp(x['cpd']):5.1f} {x['own'] * 100:+6.1f} |")


near = sorted((w for w in FE if w != W4), key=dist)[:40]
print(f"\n3. THE 40 WALLETS THAT TRADE MOST LIKE WALLET 4 (distance on the style measures above, each scaled across all wallets), qqq's exit "
      f"at land1:\n   {cols} {'ALL ITS COINS: ' + hdr:>66s} | {'TOKEN COINS ONLY: ' + hdr}")
print(f"   {line(W4)} {fmt(run(W4, 'all'))} | {fmt(run(W4, 'tok'))}   <- wallet 4")
for w in near: print(f"   {line(w)} {fmt(run(w, 'all'))} | {fmt(run(w, 'tok'))}")

print(f"\n4. THE WALLETS WHOSE COPIES SCORE LIKE WALLET 4'S at land1 with qqq's exit (each half at least half of wallet 4's worst half, "
      f"{refpc:+.1f}% a copy -> {refpc / 2:+.1f}%, positive without its best 5, 20+ copies each), all coins or token coins, any style:")
good = []
for w in FE:
    if w == W4: continue
    for kind in ("all", "tok"):
        r = run(w, kind)
        if all(r[k][0] >= 20 and r[k][2] > 0 and r[k][3] >= refpc / 2 for k in (1, 2)): good.append((w, kind, r))
good.sort(key=lambda g: -min(g[2][1][3], g[2][2][3]))
print(f"   {cols} {'coins':5s} {hdr}")
for w, kind, r in good[:40]: print(f"   {line(w)} {kind:5s} {fmt(r)}")
print(f"   {len(good)} wallet x coin-kind lines pass" + ("" if good else ": none scores like wallet 4 on its own coins at the landing price"))
print("\n   READ IT: part 1 is the ruler. If wallet 4 itself is positive at land1 in both halves, the tape sees qqq's edge and part 4 is "
      "the list to check (sss recent 24, then live at 0.25 SOL with qqq's exact settings); part 3 says whether wallets that TRADE like "
      "it also score like it (if they do not, style is not the edge and only part 4 counts). If wallet 4 is not positive at land1, the "
      "tape undervalues qqq (as the Dec 3 calibration found for its sell-pressure exits) and the live check below says by how much.")
