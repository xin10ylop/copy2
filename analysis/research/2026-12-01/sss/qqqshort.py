#!/usr/bin/env python3
# qqqshort.py (`sss qqq short`; Dec 5): the wallets of sss qqq find's list, the one question the list cannot answer: CAN WE GET THE
# PRICE? The list buys every copy at the end of the wallet's slot. That is where qqq really fills on wallet 4's coins (1.044x live
# against 1.048x), and one slot later qqq's +6.06 SOL becomes +0.80. For another wallet the same entry may not exist: 5Y5nsbGf is on
# the list and its live slot (p14, Dec 4) filled 17 of 17 buys at 1.28-1.59x its price. So for each listed wallet, qqq's rules again
# (qqqfind.py's replay, unchanged) with the copy bought at three places:
#   end   = the end of its slot (the list's entry);
#   land1 = after the first trade of the next slot that trades;
#   next  = after the last trade of that slot (a full slot late);
# refused over 1.5x its price at the place we buy, our tokens fewer by what we pay more. Also: what the next slot costs (the jump),
# how many of its buys are already over 1.15x at the end of its slot, which listed wallets buy the same coins (one trader), and its
# buys in the tape's last 3 days. Reads sss find clean's copies for those wallets only, a few minutes.
#   sudo /opt/rugsnipe/rvenv/bin/python -I qqqshort.py /var/lib/rugsnipe-screen/findclean [LIST.txt = FC/qqqfind.txt]
import collections, datetime as dt, glob, os, pickle, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from qqqfind import replay, PMAX, RUN, W4

FC = sys.argv[1]; LIST = sys.argv[2] if len(sys.argv) > 2 else os.path.join(FC, "qqqfind.txt"); COST = 0.0064
want = collections.OrderedDict(); sec = 0
for l in open(LIST):
    if l.startswith("3. THE LIST"): sec = 3
    elif l.startswith("4. THE HIGHEST"): sec = 4
    m = re.match(r"\s+([1-9A-HJ-NP-Za-km-z]{8})\s+(tok|sol|all) \|", l)
    if m and sec == 3: want.setdefault(m.group(1), []).append(m.group(2))
want.setdefault(W4[:8], ["tok"])
if len(want) < 2: sys.exit(f"no list in {LIST}: sss qqq find first")


def at(c, j, st):
    """the copy bought after row j instead of at the end of its slot"""
    pm = float(c.get("prem") or 1.0); ent = float(c["pr"][j])
    if not ent == ent or ent <= 0 or c["nr"] - j - 1 < 1: return None
    n = dict(c); s = slice(j + 1, None); fi = (c.get("dec") or {}).get("its")
    n.update(prem=ent, pr=c["pr"][s], ar=c["ar"][s], slr=c["slr"][s], nr=c["nr"] - j - 1, vr=(np.asarray(c["vr"], float)[s] + st + COST) * pm / ent - st - COST,
             od=(c["od"][s] if c.get("od") is not None and len(c["od"]) == c["nr"] else None), dec=dict(its=(fi - j - 1) if fi is not None and fi > j else None))
    return n


C = collections.defaultdict(list); parts = sorted(glob.glob(os.path.join(FC, "part_*")))
for pi, d in enumerate(parts):
    try:
        with open(os.path.join(d, "copies.pkl"), "rb") as fh: S = pickle.load(fh)
    except Exception: continue
    st = S["stake"]
    for c in S["copies"]:
        if c["wallet"][:8] not in want or c.get("solcoin") is None or c.get("sol", 0) < 0.5 - 1e-9: continue
        if c.get("refused") or "pr" not in c or c["nr"] < 2: C[c["wallet"]].append(dict(t=float(c["t"]), tok=not c["solcoin"], sol=float(c["sol"]), mint=c["mint"], over=True)); continue
        pm = float(c.get("prem") or 1.0); ks = int(np.searchsorted(c["slr"], c["slr"][0], "right")) - 1; r = {}
        for lab, cc in (("end", c), ("land1", at(c, 0, st)), ("next", at(c, ks, st))):
            if cc is None or float(cc["prem"]) > PMAX or cc["nr"] < 1: r[lab] = None
            else: r[lab] = float(cc["vr"][replay(cc)]) / st
        C[c["wallet"]].append(dict(t=float(c["t"]), tok=not c["solcoin"], sol=float(c["sol"]), mint=c["mint"], over=False, prem=pm, j1=float(c["pr"][0]) / pm, js=float(c["pr"][ks]) / pm, **r))
    print(f"   {pi + 1} of {len(parts)} parts", file=sys.stderr, flush=True)

ts = [x["t"] for v in C.values() for x in v]; T1 = max(ts); days = sorted({int(t // 86400) for t in ts}); TM = days[len(days) // 2] * 86400.0
# one trader: two listed wallets with most of their coins in common
M = {w: {x["mint"] for x in v} for w, v in C.items()}; G = {}
for a in sorted(M, key=lambda w: -len(M[w])):
    for b in G:
        if G[b] == b and len(M[a] & M[b]) >= 0.5 * min(len(M[a]), len(M[b])): G[a] = b; break
    else: G[a] = a
NG = {g: i + 1 for i, g in enumerate(sorted({g for g in G.values()}, key=lambda g: -len(M[g])))}


def cell(L, k):
    a = np.array([x[k] for x in L if not x["over"] and x.get(k) is not None])
    if not len(a): return "   0     n/a   n/a"
    return f"{len(a):4d} {a.mean() * 100:+6.1f}% {np.mean(a >= RUN) * 100:4.1f}%"


print(f"CAN WE GET THE PRICE? The {len(C)} wallets of sss qqq find's list (and wallet 4), qqq's rules, the copy bought at the END of its slot (the list's "
      f"entry), after the next slot's FIRST trade (land1), after its LAST (next: a full slot late); refused over 1.5x its price where we buy. Each cell: "
      f"copies, mean % of the stake after fees, runners (+100% or more). Half 1 before {dt.datetime.fromtimestamp(TM, dt.timezone.utc):%b %d}, half 2 from it.")
print(f"\n   {'wallet':9s} {'':3s} {'trader':>6s} | {'buys':>4s} {'>1.15x':>6s} {'>1.5x':>5s} {'jump1':>6s} {'jump':>6s} | {'END h1':>17s} | {'END h2':>17s} | {'LAND1 h1':>17s} | {'LAND1 h2':>17s} | "
      f"{'NEXT h1':>17s} | {'NEXT h2':>17s} | {'3 days':>6s} | verdict")
ROWS = []
for w, v in C.items():
    for kind in want.get(w[:8], ["all"]):
        L = [x for x in v if kind == "all" or x["tok"] == (kind == "tok")]
        if w == W4: L = [x for x in L if x["sol"] >= 1.3 - 1e-9]
        if not L: continue
        ok = [x for x in L if not x["over"]]; h1 = [x for x in L if x["t"] < TM]; h2 = [x for x in L if x["t"] >= TM]
        o15 = np.mean([x["over"] or x["prem"] > 1.15 for x in L]); o5 = np.mean([x["over"] or x["prem"] > 1.5 for x in L])
        j1 = float(np.median([x["j1"] for x in ok])) if ok else float("nan"); js = float(np.median([x["js"] for x in ok])) if ok else float("nan")
        mn = lambda H, k: (lambda a: float(np.mean(a)) if len(a) >= 15 else None)([x[k] for x in H if not x["over"] and x.get(k) is not None])
        n1, n2, l1, l2 = mn(h1, "next"), mn(h2, "next"), mn(h1, "land1"), mn(h2, "land1")
        verdict = ("HOLDS a slot late" if None not in (n1, n2) and n1 > 0 and n2 > 0 else "holds at land1 only" if None not in (l1, l2) and l1 > 0 and l2 > 0
                   else "too few copies a slot late" if None in (n1, n2, l1, l2) else "gone a slot late")
        last3 = sum(x["t"] >= T1 - 3 * 86400 for x in L)
        ROWS.append((0 if verdict.startswith("HOLDS") else 1 if verdict.startswith("holds") else 2, -(min(n1 or -9, n2 or -9)),
                     f"   {w[:8]:9s} {kind:3s} {'#' + str(NG[G[w]]):>6s} | {len(L):4d} {o15 * 100:5.0f}% {o5 * 100:4.0f}% {j1:6.3f} {js:6.3f} | {cell(h1, 'end')} | {cell(h2, 'end')} | "
                     f"{cell(h1, 'land1')} | {cell(h2, 'land1')} | {cell(h1, 'next')} | {cell(h2, 'next')} | {last3:6d} | {verdict}" + ("   <- wallet 4 as qqq copies it" if w == W4 else "")))
for _, _, s in sorted(ROWS): print(s)
print("\n   trader = listed wallets with half or more of their coins in common carry the same number (one trader: copy one of them). >1.15x / >1.5x = its buys "
      "already that far over its price at the end of its slot. jump1 / jump = the median price after the next slot's first / last trade over the price at the "
      "end of its slot. 3 days = its buys in the tape's last 3 days. verdict: HOLDS a slot late = positive in both halves bought a full slot late (15+ copies each).")
print("   READ IT: wallet 4's own line is the ruler again (qqq, real: +6.06 SOL at the end of its slot, +0.80 a slot later). A wallet whose line dies at land1 / next "
      "is one we would have to beat the snipers for, as the slots' wallets; one that HOLDS a slot late in both halves is the kind a late bot can copy.")
