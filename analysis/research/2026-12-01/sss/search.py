#!/usr/bin/env python3
# search.py (`sss search`): the exit search on the copies the last sss SAVED, without building them again (Dec 2 night; the owner:
# "it should test all combinations ... why dont we get the data then run the tests on it? why everytime redo and reget the data").
# sss builds every copy's path once (our buy at the end of its slot, every trade after it to 30 min, the model's score at each of
# its moments) and saves them in copies.pkl; any exit is then a scan of those paths: minutes, not a new run.
# The grid (131,040 exits; 524,160 with the sell pressure choices): the model (none, or its threshold 0.5 / 0.65 / 0.8 x its cap 1.5x / 2x / 3x / always) x take profit
# (1.5x, 2x, 2.5x, 3x, 4x, 5x, none; on the price over its price, as the bot) x trailing stop (none, armed at 1.5x / 2x / 3x, 30% or
# 40% under the high) x a hold timer (none = the 30 min cap, 120, 300, 420, 600 s) x stall (none, 60, 180, 240 s without a new high
# once back at our fill) x sell pressure (off, or n sales over buys in w s from 30 s: 5/60 as qqq, 3/60, 8/60, 10/60, 5/120, 10/120,
# 5/30; only off / 5/60 on copies saved before Dec 2 night, which lack each trade's side) x its sale
# followed (never, always, early: 30-290 s after its buy under 1.5x as qqq, within 60 s, after 60 s, under 1.5x at any time).
# Every sale lands a slot after its decision. Picked on the FIRST half of the scored days, judged on the second, without the best
# 2% too. For the screen's wallets (all coins, token coins, SOL coins) and for each running unit's own slice, with its live exit
# computed from its config as it runs (the hybrid from /etc/rugsnipe/hybrid-units at 0.65 under 3x). A unit's exit changes only when
# another wins on BOTH halves and on the second half without its best 2%. Many exits are tried on few copies: the second half is
# the only fair number.
#   sudo /opt/rugsnipe/rvenv/bin/python -I search.py /var/lib/rugsnipe-screen/sss [/etc/rugsnipe]
import glob, os, pickle, subprocess, sys, time, tomllib
import numpy as np

OUT = sys.argv[1]; ETC = sys.argv[2] if len(sys.argv) > 2 else "/etc/rugsnipe"; T0 = time.time(); BIG = 10 ** 9


def say(s): print(s, flush=True)


with open(os.path.join(OUT, "copies.pkl"), "rb") as f: S = pickle.load(f)
C = S["copies"]; STAKE = S["stake"]; FLM = np.array(S["fl"], bool)
days = sorted({c["day"] for c in C}); half = S.get("half") or days[len(days) // 2]
say(f"progress {(time.time() - T0) / 60:.1f} min: {len(C):,} copies loaded")

MODELS = [None] + [(th, A) for th in (0.5, 0.65, 0.8) for A in (1.5, 2.0, 3.0, 99.0)]
if not os.environ.get("USE_MODEL") or not any(len(c.get("sc", ())) for c in C[:20000] if "pr" in c):
    MODELS = [None]   # (Dec 3, the owner: "forget about the model": no model options unless USE_MODEL=1 and the copies carry scores)
TPS = (1.5, 2.0, 2.5, 3.0, 4.0, 5.0, None)
TRAILS = (None, (1.5, 0.3), (1.5, 0.4), (2.0, 0.3), (2.0, 0.4), (3.0, 0.4))
TIMERS = (None, 120, 300, 420, 600)
STALLS = (None, 60, 180, 240)
# sell pressure [n, w, from] (the bot's key: the other traders' sales outnumber their buys by n or more over the last w s, from
# `from` s after its buy): several when the copies carry each trade's side (sss from Dec 2 night saves it), else qqq's 5/60/30 only
HAS_OD = any("od" in c for c in C[:5000] if "pr" in c)
PRESS = (None, (5, 60, 30), (3, 60, 30), (8, 60, 30), (10, 60, 30), (5, 120, 30), (10, 120, 30), (5, 30, 30)) if HAS_OD else (None, (5, 60, 30))
# (Dec 3: copies saved before sss recorded sell pressure, Dec 2 20:46 UTC, carry neither each trade's side nor its decision: every
# exit with sell pressure was scored as if it never fired, qqq's own among them. Refuse them instead of a wrong answer.)
if not HAS_OD and not any("press" in (c.get("dec") or {}) for c in C[:20000] if "pr" in c):
    sys.exit("these copies were saved before sss recorded sell pressure (Dec 2 20:46 UTC): any exit with it would be scored as if it "
             "never fired. Run sss first (it saves each trade's side), then this again.")
FOLLOW = ("never", "always", "early", "60s", "after60", "under1.5")
DIMS = (MODELS, TPS, TRAILS, TIMERS, STALLS, PRESS, FOLLOW); SHAPE = tuple(len(d) for d in DIMS); NV = int(np.prod(SHAPE))
DNAME = ("model", "take profit", "trail", "timer", "stall", "sell pressure", "its sale followed")


def lab(dim, x):
    if dim == 0: return "none" if x is None else f"{x[0]} " + ("always" if x[1] >= 99 else f"under {x[1]:g}x")
    if dim == 1: return "none" if x is None else f"{x:g}x"
    if dim == 2: return "none" if x is None else f"{x[0]:g}x/{int(x[1] * 100)}%"
    if dim in (3, 4): return "none" if x is None else f"{x} s"
    if dim == 5: return "off" if x is None else f"{x[0]} in {x[1]} s"
    return {"never": "never", "always": "always", "early": "early (30-290 s, <1.5x)", "60s": "within 60 s", "after60": "after 60 s",
            "under1.5": "under 1.5x"}[x]


def vname(vi):
    ix = np.unravel_index(vi, SHAPE)
    return "; ".join(f"{DNAME[k]} {lab(k, DIMS[k][ix[k]])}" for k in range(7))


def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None


# ---- the running units: slice and live exit from their configs
HYB = {}   # unit -> (threshold, cap): the helper's 0.65 under 3x unless its line gives its own
try:
    for l in open(os.path.join(ETC, "hybrid-units")):
        f_ = l.split("#")[0].split()
        if f_: HYB[f_[0]] = (float(f_[1]) if len(f_) > 1 else 0.65, float(f_[2]) if len(f_) > 2 else 3.0)
except OSError: pass
if MODELS == [None]: HYB = {}   # (sss units: no scores, the hybrid units replayed without it)
UNITS = []
for f in sorted(glob.glob(os.path.join(ETC, "long*.toml"))):
    try: cf = tomllib.load(open(f, "rb"))
    except Exception: continue
    n = os.path.basename(f)[:-5]
    if cf.get("copy_wallet") and (os.environ.get("ALL_UNITS") or subprocess.run(["systemctl", "is-active", "--quiet", "rugsnipe-" + n]).returncode == 0):
        UNITS.append(dict(name=n, wallet=cf["copy_wallet"], floor=float(cf.get("min_sol", 0.5)), sol=bool(cf.get("copy_sol_coins", False)),
                          token=bool(cf.get("copy_token_coins", True)), cf=cf, hyb=HYB.get(n)))


def live_exit(cf, hyb, solcoin):
    """the unit's exit as it runs: (model, tp, trail, timer, stall, pressure, follow: None / 'always' / (lo, hi, below)), approximate
    where the saved paths cannot say (sell pressure other than 5/60 is read as 5/60)"""
    se = solcoin and cf.get("sol_exits", False); g = lambda k, d: cf.get(("sol_" + k) if se else k, cf.get(k, d))
    tp = float(g("take_profit", 99.0)); tp = None if tp >= 50 else tp
    tm = int(g("max_hold_s", 1790)); tm = None if tm >= 1790 else tm
    st = int(g("stall_s", 0)) or None
    sp = list(g("sell_pressure", []) or []); ps = (tuple(int(x) for x in sp) + (5, 60, 30)[len(sp):]) if sp else None
    if ps is not None and not HAS_OD: ps = (5, 60, 30)
    tr = cf.get("trail") or None; tr = tuple(tr) if tr else None
    fo = "always" if cf.get("follow_its_sell") else ((cf["follow_early_s"][0], cf["follow_early_s"][1], float(cf.get("follow_early_below", 1.5)))
                                                       if cf.get("follow_early_s") else None)
    return (hyb, tp, tr, tm, st, ps, fo)


def ldesc(L):
    m, tp, tr, tm, st, ps, fo = L
    fo_ = "never" if fo is None else fo if isinstance(fo, str) else f"{fo[0]}-{fo[1]} s under {fo[2]:g}x"
    return (f"model {lab(0, m)}; take profit {lab(1, tp)}; trail {lab(2, tr)}; timer {'none' if tm is None else f'{tm} s'}; stall "
            f"{'none' if st is None else f'{st} s'}; sell pressure {lab(5, ps)}; its sale followed {fo_}")


# ---- the groups: the screen's wallets (all, token coins, SOL coins), each unit's slice
GN = ["the screen's wallets, all coins", "the screen's wallets, token coins", "the screen's wallets, SOL coins"] + [u["name"] for u in UNITS]
NG = len(GN); SA = np.zeros((NG, NV)); SB = np.zeros((NG, NV)); NA = np.zeros(NG, int); NB = np.zeros(NG, int)
MEM = {}   # copy index -> (its seven choice arrays, end); kept for the second look at the chosen exits
LIVE = {}  # (unit index, copy index) -> % a copy with the unit's live exit


def prims(c):
    pr, ar, slr, nr, d_ = c["pr"], c["ar"], c["slr"], c["nr"], c.get("dec") or {}; end = nr - 1; prem = float(c.get("prem") or 1.0)

    def ex(i):
        if i is None: return BIG
        return min(int(np.searchsorted(slr, slr[i] + 1, "left")), end)
    pk = np.maximum.accumulate(pr); newhi = np.concatenate([[True], pk[1:] > pk[:-1]]); lasthi = np.maximum.accumulate(np.where(newhi, ar, -1e9))
    si = np.asarray(c.get("si", []), np.int64); sc = np.asarray(c.get("sc", []), float)
    pkf = pk[si] / prem if len(si) and len(sc) == len(si) else np.zeros(0)

    def mcut(th, A):
        if not len(pkf): return BIG
        ka = first(pkf >= A); kb = first(sc > th)
        return ex(int(si[kb])) if kb is not None and (ka is None or kb < ka) else BIG
    od = c.get("od")
    if od is not None and len(od) == nr:
        net = np.concatenate([[0], np.cumsum(od < 0) - np.cumsum(od > 0)])

    def pcut(x):
        if x is None: return BIG
        if od is None or len(od) != nr: return ex(d_.get("press"))   # (qqq's 5/60/30, all a copy without the sides carries)
        lo = np.searchsorted(ar, ar - x[1], side="left")
        return ex(first((net[1:] - net[lo] >= x[0]) & (ar >= x[2])))
    fi = d_.get("its")
    fo = {"never": BIG, "always": ex(fi)}
    fo["early"] = ex(fi) if fi is not None and 30 <= ar[fi] < 290 and pr[fi] < 1.5 else BIG
    fo["60s"] = ex(fi) if fi is not None and ar[fi] < 60 else BIG
    fo["after60"] = ex(fi) if fi is not None and ar[fi] >= 60 else BIG
    fo["under1.5"] = ex(fi) if fi is not None and pr[fi] < 1.5 else BIG
    g = [np.array([BIG if m is None else mcut(*m) for m in MODELS], np.int64),
         np.array([BIG if x is None else ex(first(pr >= x)) for x in TPS], np.int64),
         np.array([BIG if x is None else ex(first((pk >= x[0]) & (pr <= (1 - x[1]) * pk))) for x in TRAILS], np.int64),
         np.array([BIG if x is None else ex(first(ar >= x)) for x in TIMERS], np.int64),
         np.array([BIG if x is None else ex(first((pk >= prem) & (ar - lasthi >= x))) for x in STALLS], np.int64),
         np.array([pcut(x) for x in PRESS], np.int64),
         np.array([fo[x] for x in FOLLOW], np.int64)]

    def live(L):
        m, tp, tr, tm, st, ps, fl_ = L
        if fl_ is None: fx = BIG
        elif fl_ == "always": fx = fo["always"]
        else: fx = ex(fi) if fi is not None and fl_[0] <= ar[fi] < fl_[1] and pr[fi] < fl_[2] else BIG
        i = min(BIG if m is None else mcut(*m), BIG if tp is None else ex(first(pr >= tp)),
                BIG if tr is None else ex(first((pk >= tr[0]) & (pr <= (1 - tr[1]) * pk))), BIG if tm is None else ex(first(ar >= tm)),
                BIG if st is None else ex(first((pk >= prem) & (ar - lasthi >= st))), pcut(ps), fx, end)
        return float(c["vr"][i]) / STAKE * 100
    return g, end, live


REF = -0.0004 / STAKE * 100
for ci, c in enumerate(C):
    if ci and ci % 20000 == 0: say(f"progress {(time.time() - T0) / 60:.1f} min: {ci:,} of {len(C):,} copies")
    sc_ = c.get("solcoin")
    grp = []
    if FLM[ci]: grp += [0, 2 if sc_ else 1]
    for ui, u in enumerate(UNITS):
        if c.get("wallet") == u["wallet"] and c["sol"] >= u["floor"] - 1e-9 and (u["sol"] if sc_ else u["token"]): grp.append(3 + ui)
    if not grp: continue
    A_ = c["day"] < half
    if c.get("refused") or "pr" not in c:
        v = None
        for gi in grp:
            (SA if A_ else SB)[gi] += REF; (NA if A_ else NB)[gi] += 1
            if gi >= 3: LIVE[(gi - 3, ci)] = REF
        MEM[ci] = None; continue
    g, end, live = prims(c)
    m_ = np.ix_(*g); idx = m_[0]
    for k in range(1, 7): idx = np.minimum(idx, m_[k])
    v = c["vr"][np.minimum(idx.ravel(), end)].astype(np.float64) / STAKE * 100
    for gi in grp:
        (SA if A_ else SB)[gi] += v; (NA if A_ else NB)[gi] += 1
        if gi >= 3: u = UNITS[gi - 3]; LIVE[(gi - 3, ci)] = live(live_exit(u["cf"], u["hyb"], bool(sc_)))
    MEM[ci] = (g, end)
say(f"progress {(time.time() - T0) / 60:.1f} min: every copy scanned with {NV:,} exits")


def vals(ci, vi):
    if MEM.get(ci) is None: return REF
    g, end = MEM[ci]; ix = np.unravel_index(vi, SHAPE)
    return float(C[ci]["vr"][min(min(int(g[k][ix[k]]) for k in range(7)), end)]) / STAKE * 100


def wo(v):
    v = np.sort(np.asarray(v, float)); k = max(1, round(0.02 * len(v))); return float(v[:-k].mean()) if len(v) > k else float("nan")


def members(gi):
    out = []
    for ci in MEM:
        c = C[ci]; sc_ = c.get("solcoin")
        if gi < 3:
            if FLM[ci] and (gi == 0 or (gi == 2) == bool(sc_)): out.append(ci)
        else:
            u = UNITS[gi - 3]
            if c.get("wallet") == u["wallet"] and c["sol"] >= u["floor"] - 1e-9 and (u["sol"] if sc_ else u["token"]): out.append(ci)
    return out


def ab(ms, f):
    a = [f(ci) for ci in ms if C[ci]["day"] < half]; b = [f(ci) for ci in ms if C[ci]["day"] >= half]
    return (np.mean(a) if a else float("nan"), np.mean(b) if b else float("nan"), wo(b) if len(b) > 1 else float("nan"), len(a), len(b))


def fmt(r): return f"{r[0]:+6.1f} | {r[1]:+6.1f} (w/o best 2% {r[2]:+6.1f}; {r[3]}|{r[4]})"


say(f"THE EXIT SEARCH on the copies of the last sss ({OUT}; first half before day {half}, second from it): {NV:,} exits on each copy, "
    f"% a copy after every cost, first half | second half; picked on the first half only")
PICK = {}
for gi in range(3):
    if NA[gi] < 30 or NB[gi] < 30: say(f"\n{GN[gi]}: too few copies ({NA[gi]}|{NB[gi]})"); continue
    MA, MB = SA[gi] / NA[gi], SB[gi] / NB[gi]; best = int(np.argmax(MA)); PICK[gi] = best
    say(f"\n{GN[gi]} ({NA[gi]:,} | {NB[gi]:,} copies): the 8 best on the first half, and how each did on the second")
    for vi in np.argsort(-MA)[:8]: say(f"   {MA[vi]:+6.1f} | {MB[vi]:+6.1f}   {vname(vi)}")
    nm = int(np.argmax(np.where(np.arange(NV) < NV // len(MODELS), MA, -1e9)))   # (the first block of the grid: no model)
    say(f"   the best without the model: {MA[nm]:+6.1f} | {MB[nm]:+6.1f}   {vname(nm)}")
    say(f"   PICKED: {vname(best)}")
    say("   one choice at a time, the rest as picked (first | second half):")
    ix = np.unravel_index(best, SHAPE)
    for k in range(7):
        row = []
        for j, x in enumerate(DIMS[k]):
            jx = list(ix); jx[k] = j; vi = int(np.ravel_multi_index(jx, SHAPE))
            row.append(f"{lab(k, x)} {MA[vi]:+.1f}|{MB[vi]:+.1f}" + (" *" if j == ix[k] else ""))
        say(f"      {DNAME[k]:18s}: " + ",  ".join(row))

say("\nEACH RUNNING UNIT: its live exit, the screen's pick for its coin kind, its own pick (its first half), on its slice; "
    "SWITCH when another wins on both halves and on the second without its best 2%")
for ui, u in enumerate(UNITS):
    gi = 3 + ui; ms = members(gi)
    if NA[gi] < 10 or NB[gi] < 10: say(f"\n   {u['name']}: too few copies on the tape ({NA[gi]}|{NB[gi]}): keep its live exit"); continue
    MA = SA[gi] / NA[gi]; own = int(np.argmax(MA))
    sh = PICK.get(0 if (u["sol"] and u["token"]) else 2 if u["sol"] else 1)
    L = ab(ms, lambda ci: LIVE[(ui, ci)])
    say(f"\n   {u['name']} ({u['wallet'][:8]}, {u['floor']}+ SOL, {'all' if u['sol'] and u['token'] else 'SOL' if u['sol'] else 'token'} coins)")
    say(f"      live      {fmt(L)}   {ldesc(live_exit(u['cf'], u['hyb'], False))}")
    cand = []
    for nm_, vi in (("screen's", sh), ("its own", own)):
        if vi is None: continue
        R = ab(ms, lambda ci, vi=vi: vals(ci, vi))
        ok = R[0] > L[0] and R[1] > L[1] and R[2] > L[2]
        say(f"      {nm_:9s} {fmt(R)}   {vname(vi)}{'   WINS' if ok else ''}")
        if ok: cand.append((R[1], nm_, vi))
    if cand:
        b_ = max(cand); say(f"      -> SWITCH to {b_[1]}: {vname(b_[2])}")
    else: say("      -> KEEP its live exit")
say(f"\nDone in {(time.time() - T0) / 60:.0f} min.")
