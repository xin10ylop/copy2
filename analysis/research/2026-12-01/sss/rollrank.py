#!/usr/bin/env python3
# rollrank.py (the end of `sss find rolling`): every part's rolling.json added up, then, for EACH day of the tape after the first 4:
# rank the wallets on the days BEFORE it only, take the top 5 / 10 / 20, and count what their copies made ON that day (a fixed exit,
# the same for all, one copy at a time at 0.25 SOL, each wallet its own bot). Every test day is unseen by the pick that day; the days
# add up to the test. Against: the same number of wallets at random (the average eligible wallet that day), and wallet 4.
#   python3 -I rollrank.py FIND_DIR
import datetime as dt, glob, json, os, sys

F = sys.argv[1]; W = {}; STAKE = 0.25
for f in sorted(glob.glob(os.path.join(F, "part_*", "rolling.json"))):
    try: d = json.load(open(f)); W.update(d["wallets"]); STAKE = d.get("stake", STAKE)
    except Exception: pass
if not W: sys.exit("no part has rolling.json yet: sss find rolling")
W4 = "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"; START, MINC = 4, 20
days = sorted({int(d) for r in W.values() for D in r["ex"].values() for d in D})
test = days[START:]
day = lambda d: dt.datetime.fromtimestamp(d * 86400, dt.timezone.utc).strftime("%b %d")
EX = ["qqq", "std", "run", "quick"]
EXN = {"qqq": "wallet 4's live exit (tp 4x, trail 1.5x/40%, 600 s, stall 180, pressure 5/60, its early sale)",
       "std": "the old standard (tp 3x, 420 s, stall 240)", "run": "let it run (no tp, trail from 2x at 40%, 30 min)",
       "quick": "quick (tp 1.5x, 120 s)"}
print(f"SSS FIND ROLLING: no setup fitted to any wallet. {len(W)} wallets from sss find's saved coins, their buys of 0.5+ SOL in coins our "
      f"routes buy, each on a FIXED exit, one copy at a time at {STAKE:g} SOL. Each test day ({day(test[0])} to {day(test[-1])}, {len(test)} "
      f"days) the wallets are ranked on the days BEFORE it only (20+ copies there), the top N copied that day. SOL summed over the test days.")


def feats(r, k, D):
    vals = [v for d, L in r["ex"].get(k, {}).items() if int(d) < D for v in L]
    if len(vals) < MINC: return None
    s = sorted(vals); per = [sum(L) for d, L in r["ex"][k].items() if int(d) < D and L]
    ow = [r["own"][d] for d in r["own"] if int(d) < D]; sp = sum(x[1] for x in ow)
    fz = [r["fast"][d] for d in r["fast"] if int(d) < D]; nf = sum(x[1] for x in fz)
    cd = [r["coins"][d] for d in r["coins"] if int(d) < D]
    return dict(tot=sum(vals), wo5=sum(s[:-5]), dup=(sum(x > 0 for x in per) / len(per) if len(per) >= 3 else None),
                own=(sum(x[0] for x in ow) / sp if sp > 0 else None), fast=(sum(x[0] for x in fz) / nf if nf else None),
                cpd=(sum(cd) / len(cd) if cd else 1e9))


RANK = [
    ("copy SOL so far (as sss find)", lambda f: True, lambda f: f["tot"]),
    ("without its best 5 coins", lambda f: True, lambda f: f["wo5"]),
    ("days up (3+ days traded)", lambda f: f["dup"] is not None, lambda f: (f["dup"], f["wo5"])),
    ("the wallet itself", lambda f: f["own"] is not None and f["own"] >= 0.10 and f["fast"] is not None and f["fast"] <= 0.18
     and f["cpd"] <= 40, lambda f: f["own"]),
    ("all of them together", lambda f: f["wo5"] > 0 and f["dup"] is not None and f["dup"] >= 0.6 and f["own"] is not None
     and f["own"] >= 0.10 and f["fast"] is not None and f["fast"] <= 0.18 and f["cpd"] <= 40, lambda f: f["wo5"]),
]
NS = (5, 10, 20)
for k in EX:
    acc = {(lab, n): [0.0, 0, 0, 0] for lab, _, _ in RANK for n in NS}   # (SOL, days up, days with any pick, wallet-days)
    rnd = {n: [0.0, 0, 0] for n in NS}; q = [0.0, 0]; ql = [0.0, 0]; elig = []
    for D in test:
        sD = str(D); F_ = {}
        for w, r in W.items():
            f = feats(r, k, D)
            if f: F_[w] = f
        elig.append(len(F_))
        if not F_: continue
        today = {w: sum(W[w]["ex"][k].get(sD, [])) for w in F_}
        avg = sum(today.values()) / len(today)
        for n in NS: m = min(n, len(today)); rnd[n][0] += avg * m; rnd[n][1] += avg > 0; rnd[n][2] += m
        for lab, ok, key in RANK:
            C_ = sorted((w for w, f in F_.items() if ok(f)), key=lambda w: key(F_[w]), reverse=True)
            for n in NS:
                p = C_[:n]
                if not p: continue
                s = sum(today[w] for w in p); a = acc[(lab, n)]; a[0] += s; a[1] += s > 0; a[2] += 1; a[3] += len(p)
        if W4 in W:
            q[0] += sum(W[W4]["ex"][k].get(sD, [])); q[1] += sum(W[W4]["ex"][k].get(sD, [])) > 0
            if k == "qqq": ql[0] += sum(W[W4]["ex"].get("qqq live", {}).get(sD, [])); ql[1] += sum(W[W4]["ex"].get("qqq live", {}).get(sD, [])) > 0
    print(f"\n   EXIT: {EXN[k]}  (wallets eligible a day: {min(elig)}-{max(elig)})")
    print(f"   {'how the wallets are ranked':32s} | " + " | ".join(f"{'top ' + str(n) + ': SOL | a wallet a day | days up':>38s}" for n in NS))
    for lab, _, _ in RANK:
        cells = []
        for n in NS:
            a = acc[(lab, n)]
            cells.append("no wallet passed" if not a[2] else
                         f"{a[0]:+8.2f} | {a[0] / max(1, a[3]):+7.3f} | {a[1]:2d} of {len(test):<2d}" + (f" ({a[3] // a[2]})" if a[3] // a[2] < n else "     "))
        print(f"   {lab:32s} | " + " | ".join(f"{c:>38s}" for c in cells))
    print(f"   {'the same number at random':32s} | " + " | ".join(
        f"{rnd[n][0]:+8.2f} | {rnd[n][0] / max(1, rnd[n][2]):+7.3f} | {rnd[n][1]:2d} of {len(test):<2d}     " for n in NS))
    if W4 in W:
        print(f"   wallet 4 on this exit, all its 0.5+ SOL buys: {q[0]:+.2f} SOL, {q[1]} of {len(test)} days up"
              + (f"; as qqq copies it (its token coins of 1.3+ SOL): {ql[0]:+.2f} SOL, {ql[1]} days up" if k == "qqq" else ""))
print(f"\n   (A number in brackets: fewer wallets passed that ranking than N, on average a day: compare \"a wallet a day\" then. SOL is each "
      f"pick's copies on the day it was picked for, at {STAKE:g} SOL a copy; at 0.5 SOL double it. A ranking works only if its picks make "
      f"more a wallet a day than random ones, day after day, and end positive.)")

# ---- (Dec 4, the owner: "has it tried 2x for example ... we should copy no? and change the portfolio?"): the quick exit's neighbours
# (take profit 1.5x / 2x / 2.5x / 3x x out at 60 / 120 / 300 s), and the list KEPT: ranked on the days before one test day, then copied
# unchanged for K days (1 = re-ranked daily, 3, 7), as we would run it. Two rankings (without its best 5 coins; days up), top 10 and 20.
FC = {}


def feats_c(k, D):
    if (k, D) not in FC: FC[(k, D)] = {w: f for w, f in ((w, feats(r, k, D)) for w, r in W.items()) if f}
    return FC[(k, D)]


def kept(k, K, ok, key, n, trade=None):
    """trade = another exit key to score the picks on (Dec 4: ranked on all coins, traded on SOL coins only)"""
    s = 0.0; up = 0; wd = 0; picks = []
    for i, D in enumerate(test):
        if i % K == 0:
            F_ = feats_c(k, D); picks = sorted((w for w, f in F_.items() if ok(f)), key=lambda w: key(F_[w]), reverse=True)[:n]
        t = sum(sum(W[w]["ex"].get(trade or k, {}).get(str(D), [])) for w in picks); s += t; up += t > 0; wd += len(picks)
    return s, up, wd


def kkey(k):
    k, _, kd = k.partition("|"); tp_, rest = k[1:].split("/"); tm_ = rest.replace("+p", "")
    return (float(tp_), 10 ** 6 if tm_ == "none" else int(tm_), "+p" in rest, kd)


KEX = sorted((k for k in {k for r in W.values() for k in r["ex"]} if k.startswith("t")), key=kkey) + ["qqq", "run"]
R2 = [("without its best 5 coins", RANK[1][1], RANK[1][2]), ("days up (3+ days traded)", RANK[2][1], RANK[2][2])]
print(f"\nTHE QUICK EXIT'S NEIGHBOURS, AND THE LIST KEPT FOR K DAYS (ranked on the days before, then copied unchanged K days): SOL over the "
      f"{len(test)} test days at {STAKE:g} a copy, and days up. Exit tX/T = take profit X, out at T s (none = no timer, 30 min); +p = with "
      f"wallet 4's sell pressure (5 more sales than buys in 60 s, from 30 s); |sol / |tok = the same exit on the wallets' SOL coins only / "
      f"token coins only")
for lab, ok, key in R2:
    for n in (10, 20):
        print(f"\n   ranked by {lab}, top {n}:")
        print(f"   {'exit':20s} | " + " | ".join(f"{'kept ' + str(K) + ' day' + ('s' if K > 1 else '') + ': SOL, up':>22s}" for K in (1, 3, 7))
              + f" | {'random ' + str(n) + ': SOL, up':>20s}")
        for k in KEX:
            cells = []
            for K in (1, 3, 7):
                s, up, wd = kept(k, K, ok, key, n); cells.append(f"{s:+9.2f} {up:2d} of {len(test):<2d}" if wd else "no wallet")
            rs = 0.0; ru = 0
            for D in test:
                F_ = feats_c(k, D)
                if not F_: continue
                a = sum(sum(W[w]["ex"][k].get(str(D), [])) for w in F_) / len(F_); rs += a * min(n, len(F_)); ru += a > 0
            print(f"   {k:20s} | " + " | ".join(f"{c:>22s}" for c in cells) + f" | {rs:+9.2f} {ru:2d} of {len(test):<2d}")

# (Dec 4, the owner on the pick slots: the exact question for the running bots: the wallets RANKED on all their coins, as sss pick ranks
# them, then copying only their SOL coins, or only their token coins)
print(f"\nTHE PICK SLOTS' QUESTION: ranked on ALL coins (as sss pick), traded on one kind only; exit t1.5/120+p; SOL over the {len(test)} test days, up")
for lab, ok, key in R2:
    for n in (10, 20):
        cells = []
        for tr in (None, "t1.5/120+p|sol", "t1.5/120+p|tok"):
            r = [kept("t1.5/120+p", K, ok, key, n, tr) for K in (1, 3)]
            cells.append(" / ".join(f"{x[0]:+7.2f} {x[1]}of{len(test)}" for x in r))
        print(f"   {lab:26s} top {n:2d} | all coins (kept 1 / 3 days): {cells[0]} | SOL coins only: {cells[1]} | token coins only: {cells[2]}")

# (Dec 4, the owner: "if we exclude for example the ones less than 50% isnt it better?": the share of a wallet's copies its take profit
# sold, on the days BEFORE each test day only, as a filter on the same rankings; scored on the test day as always)
def tpshare(w, D):
    wd = W[w].get("whyd") or {}; c = [v for d, v in wd.items() if int(d) < D]
    n = sum(sum(v.values()) for v in c); return (sum(v.get("take profit", 0) for v in c) / n) if n else None


FT = {}
def feats_t(D):
    if D not in FT:
        F_ = dict(feats_c("t1.5/120+p", D))
        for w in F_: F_[w] = dict(F_[w], tps=tpshare(w, D))
        FT[D] = F_
    return FT[D]


def kept_t(K, ok, key, n, mn):
    s = 0.0; up = 0; wd = 0; picks = []
    for i, D in enumerate(test):
        if i % K == 0:
            F_ = feats_t(D)
            picks = sorted((w for w, f in F_.items() if ok(f) and (f["tps"] or 0) >= mn), key=lambda w: key(F_[w]), reverse=True)[:n]
        t = sum(sum(W[w]["ex"]["t1.5/120+p"].get(str(D), [])) for w in picks); s += t; up += t > 0; wd += len(picks)
    return s, up, wd


if any(r.get("whyd") for r in W.values()):
    print(f"\nTHE TAKE PROFIT SHARE AS A FILTER (exit t1.5/120+p): only wallets whose take profit sold at least X of their copies on the days "
          f"before; SOL over the {len(test)} test days, days up, and the wallets a day (kept 1 / 3 days)")
    for lab, ok, key in R2:
        for n in (10, 20):
            cells = []
            for mn in (0.0, 0.3, 0.5, 0.7):
                r = [kept_t(K, ok, key, n, mn) for K in (1, 3)]
                cells.append(f"{int(mn * 100):2d}%+: " + " / ".join(f"{x[0]:+7.2f} {x[1]}of{len(test)} ({x[2] // len(test)})" for x in r))
            print(f"   {lab:26s} top {n:2d} | " + " | ".join(cells))
