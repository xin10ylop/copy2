#!/usr/bin/env python3
# slices.py (`sss what`): WHAT each running unit should copy, and how to sell it, by the SOL it makes (Dec 3; the owner: "also should know
# what to copy, buy size, tokens only or both ... exactly like we did on qqq"). On the tape's copies of the unit's wallet (the last sss;
# every buy of 0.5+ SOL, or the unit's floor if lower), only coins our routes can BUY (SOL coins, and token coins priced in a token one
# of our units has traded through or holds as a float):
#   the slice: its buy size from 0.5 / 0.75 / 1 / 1.3 / 2 / 3 / 5 SOL x token coins / SOL coins / both x our price at most 1.1x /
#              1.25x / 1.5x its price (the bot's max_premium 0.1 / 0.25 / 0.5)
#   the exit:  search.py's grid (131,040: the model, take profit, trail, timer, stall, sell pressure, its sale followed)
# Each counted in SOL at the unit's stake, ONE AT A TIME as the bot buys (its max_open: a buy while it holds max_open coins is missed).
# Picked on the first half of the days, judged on the second, against the live slice and exit:
#   a) the live slice, the live exit   b) the best slice, the live exit   c) the best slice with its best exit
# A unit switches to b or c only when it makes more SOL than a on BOTH halves (the second half is the fair one).
#   sudo /opt/rugsnipe/rvenv/bin/python -I slices.py /var/lib/rugsnipe-screen/sss [/etc/rugsnipe] [/var/lib/rugsnipe-tape]
import collections, datetime as dt, glob, gzip, json, os, pickle, subprocess, sys, time, tomllib
import numpy as np

ONEDIM = os.environ.get("ONEDIM") or ""; EXITS = bool(os.environ.get("EXITS")); HOURS = bool(os.environ.get("HOURS")); DAYS = bool(os.environ.get("DAYS")); CANDS = os.environ.get("CANDS"); ONLYW = set(json.load(open(os.environ["ONLYW"]))) if os.environ.get("ONLYW") else None; MAXOPEN = [int(x) for x in os.environ.get("MAXOPEN", "").split(",") if x]; UNREACH = os.environ.get("UNREACH") or ""; REACH = UNREACH == "reach"; OUT = sys.argv[1]; ETC = sys.argv[2] if len(sys.argv) > 2 else "/etc/rugsnipe"; TAPE = sys.argv[3] if len(sys.argv) > 3 else "/var/lib/rugsnipe-tape"
T0 = time.time(); BIG = 10 ** 9; SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"


def say(s): print(s, flush=True)


with open(os.path.join(OUT, "copies.pkl"), "rb") as f: S = pickle.load(f)
C = S["copies"]; STAKE = S["stake"]
days = sorted({c["day"] for c in C}); half = S.get("half") or days[len(days) // 2]
say(f"progress {(time.time() - T0) / 60:.1f} min: {len(C):,} copies loaded")

MODELS = [None] + [(th, A) for th in (0.5, 0.65, 0.8) for A in (1.5, 2.0, 3.0, 99.0)]
if not os.environ.get("USE_MODEL") or not any(len(c.get("sc", ())) for c in C[:20000] if "pr" in c):
    MODELS = [None]   # (Dec 3, the owner: "forget about the model": no model options unless USE_MODEL=1 and the copies carry scores)
TPS = (1.5, 2.0, 2.5, 3.0, 4.0, 5.0, None)
TRAILS = (None, (1.5, 0.3), (1.5, 0.4), (2.0, 0.3), (2.0, 0.4), (3.0, 0.4))
TIMERS = (None, 120, 300, 420, 600)
STALLS = (None, 60, 180, 240)
HAS_OD = any("od" in c for c in C[:5000] if "pr" in c)
PRESS = (None, (5, 60, 30), (3, 60, 30), (8, 60, 30), (10, 60, 30), (5, 120, 30), (10, 120, 30), (5, 30, 30)) if HAS_OD else (None, (5, 60, 30))
# (Dec 3: copies saved before sss recorded sell pressure, Dec 2 20:46 UTC, carry neither each trade's side nor its decision: every
# exit with sell pressure was scored as if it never fired, qqq's own among them. Refuse them instead of a wrong answer.)
if not HAS_OD and not any("press" in (c.get("dec") or {}) for c in C[:20000] if "pr" in c):
    sys.exit("these copies were saved before sss recorded sell pressure (Dec 2 20:46 UTC): any exit with it would be scored as if it "
             "never fired. Run sss first (it saves each trade's side), then this again.")
FOLLOW = ("never", "always", "early", "60s", "after60", "under1.5")
# (Dec 4, the owner: "should we add stoploss as a variable to test in the combinations too?": the bot's `stop`, a sale when the price
# falls to this multiple of the price its buy left; none or 0.8x / 0.7x / 0.6x / 0.5x)
STOPS = (None, 0.8, 0.7, 0.6, 0.5)
DIMS = (MODELS, TPS, TRAILS, TIMERS, STALLS, PRESS, FOLLOW, STOPS); SHAPE = tuple(len(d) for d in DIMS); NV = int(np.prod(SHAPE))
DNAME = ("model", "take profit", "trail", "timer", "stall", "sell pressure", "its sale followed", "stop loss")
FLOORS = (0.5, 0.75, 1.0, 1.3, 2.0, 3.0, 5.0); KINDS = ("token", "SOL", "both"); CAPS = (1.1, 1.25, 1.5)


def lab(dim, x):
    if dim == 0: return "none" if x is None else f"{x[0]} " + ("always" if x[1] >= 99 else f"under {x[1]:g}x")
    if dim == 1: return "none" if x is None else f"{x:g}x"
    if dim == 2: return "none" if x is None else f"{x[0]:g}x/{int(x[1] * 100)}%"
    if dim in (3, 4): return "none" if x is None else f"{x} s"
    if dim == 5: return "off" if x is None else f"{x[0]} in {x[1]} s"
    if dim == 7: return "none" if x is None else f"{x:g}x"
    return {"never": "never", "always": "always", "early": "early (30-290 s, <1.5x)", "60s": "within 60 s", "after60": "after 60 s",
            "under1.5": "under 1.5x"}[x]


def vname(vi):
    ix = np.unravel_index(vi, SHAPE)
    return "; ".join(f"{DNAME[k]} {lab(k, DIMS[k][ix[k]])}" for k in range(8))


def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None


def grid(c):
    """per copy: the seven choice arrays (each choice's sale index), the path's end, and the live exit's sale index for a config"""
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
    od = c.get("od"); net = None
    if od is not None and len(od) == nr: net = np.concatenate([[0], np.cumsum(od < 0) - np.cumsum(od > 0)])

    def pcut(x):
        if x is None: return BIG
        if net is None: return ex(d_.get("press"))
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
         np.array([fo[x] for x in FOLLOW], np.int64),
         np.array([BIG if x is None else ex(first(pr <= x)) for x in STOPS], np.int64)]

    def live(L, why=False):
        m, tp, tr, tm, st, ps, fl_, sl = L
        if fl_ is None: fx = BIG
        elif fl_ == "always": fx = fo["always"]
        else: fx = ex(fi) if fi is not None and fl_[0] <= ar[fi] < fl_[1] and pr[fi] < fl_[2] else BIG
        # (Dec 4, EXITS: which rule sold it; on a tie the first named here; "30 min" = the path's end, the bot's 1790 s)
        R = (("model", BIG if m is None else mcut(*m)), ("take profit", BIG if tp is None else ex(first(pr >= tp))),
             ("trail", BIG if tr is None else ex(first((pk >= tr[0]) & (pr <= (1 - tr[1]) * pk)))),
             ("stop", BIG if sl is None else ex(first(pr <= sl))), ("timer", BIG if tm is None else ex(first(ar >= tm))),
             ("stall", BIG if st is None else ex(first((pk >= prem) & (ar - lasthi >= st)))), ("sell pressure", pcut(ps)),
             ("its sale", fx), ("30 min", end))
        i = min(x for _, x in R)
        return (i, next(k for k, x in R if x == i)) if why else i
    return g, end, live


def all_idx(g, end):
    m_ = np.ix_(*g); idx = m_[0]
    for k in range(1, 8): idx = np.minimum(idx, m_[k])
    return np.minimum(idx.ravel(), end)


def one_idx(g, end, vi):
    ix = np.unravel_index(vi, SHAPE); return min(min(int(g[k][ix[k]]) for k in range(8)), end)


# ---- the units, their live exits, the quote tokens our routes reach
HYB = {}
try:
    for l in open(os.path.join(ETC, "hybrid-units")):
        f_ = l.split("#")[0].split()
        if f_: HYB[f_[0]] = (float(f_[1]) if len(f_) > 1 else 0.65, float(f_[2]) if len(f_) > 2 else 3.0)
except OSError: pass
if MODELS == [None]: HYB = {}   # (sss units: no scores, the hybrid units replayed without it)


def live_exit(cf, hyb, solcoin):
    se = solcoin and cf.get("sol_exits", False); g = lambda k, d: cf.get(("sol_" + k) if se else k, cf.get(k, d))
    tp = float(g("take_profit", 99.0)); tp = None if tp >= 50 else tp
    tm = int(g("max_hold_s", 1790)); tm = None if tm >= 1790 else tm
    st = int(g("stall_s", 0)) or None
    sp = list(g("sell_pressure", []) or []); ps = (tuple(int(x) for x in sp) + (5, 60, 30)[len(sp):]) if sp else None
    if ps is not None and not HAS_OD: ps = (5, 60, 30)
    tr = cf.get("trail") or None; tr = tuple(tr) if tr else None
    fo = "always" if cf.get("follow_its_sell") else ((cf["follow_early_s"][0], cf["follow_early_s"][1], float(cf.get("follow_early_below", 1.5)))
                                                       if cf.get("follow_early_s") else None)
    sl = float(g("stop", 0.0)) or None
    return (hyb, tp, tr, tm, st, ps, fo, sl)


UNITS = []; REACHED = {SOLQ, WSOL}
for f in sorted(glob.glob(os.path.join(ETC, "long*.toml"))):
    try: cf = tomllib.load(open(f, "rb"))
    except Exception: continue
    n = os.path.basename(f)[:-5]; REACHED.update(cf.get("floats") or [])
    try:
        for l in open(os.path.join(cf.get("state_dir") or f"/var/lib/rugsnipe-{n}", "closed.jsonl")):
            try: p = json.loads(l)
            except Exception: continue
            if not p.get("paper") and p.get("quote_mint"): REACHED.add(p["quote_mint"])
    except OSError: pass
    if cf.get("copy_wallet") and (os.environ.get("ALL_UNITS") or subprocess.run(["systemctl", "is-active", "--quiet", "rugsnipe-" + n]).returncode == 0):
        UNITS.append((n, cf))
if ONEDIM and ONEDIM != "all":   # (ONEDIM=long-e3e,long-39c: only these units)
    UNITS = [(n, cf) for n, cf in UNITS if n in ONEDIM.split(",")]
if CANDS:   # (sss find: the candidates from sss rich, each at 0.25 SOL, one open; qqq as it runs, the calibration)
    UNITS = [(f"cand-{w[:8]}", dict(copy_wallet=w, stake_sol=0.25, max_open=1, min_sol=0.5, copy_sol_coins=True, copy_token_coins=True,
                                    max_premium=0.5, take_profit=3.0, max_hold_s=420, stall_s=240)) for w in json.load(open(CANDS))
             if ONLYW is None or w in ONLYW] \
            + ([(n, cf) for n, cf in UNITS if n == "long"] if ONLYW is None else [])
UW = {cf["copy_wallet"] for _, cf in UNITS}
RES = []

# each token coin's quote token (quotes.json, as sss proof keeps it; the units' wallets' coins it lacks read from the tape once)
QF = os.path.join(OUT, "quotes.json")
try: QUOTE = json.load(open(QF))
except Exception: QUOTE = {}
want = {c["mint"] for c in C if c.get("wallet") in UW and c.get("solcoin") is False and c["mint"] not in QUOTE}


def field(l, key):
    a = l.find(key)
    if a < 0: return None
    a = l.find('"', a + len(key))
    return None if a < 0 else l[a + 1:l.find('"', a + 1)]


if want:
    say(f"progress {(time.time() - T0) / 60:.1f} min: the quote token of {len(want):,} token coins, from the tape (once)")
    for f in sorted(glob.glob(os.path.join(TAPE, "tape_*.jsonl*")), reverse=True):
        op = gzip.open if f.endswith(".gz") else open
        try:
            with op(f, "rt") as fh:
                for l in fh:
                    m = field(l, '"mint":')
                    if m is None or m not in want: continue
                    q = field(l, '"quote_mint":')
                    if q: QUOTE[m] = q; want.discard(m)
        except (EOFError, OSError): pass
        if not want: break
    try: json.dump(QUOTE, open(QF, "w"))
    except OSError: pass


def buyable(c):
    if c.get("solcoin"): return True
    return QUOTE.get(c["mint"]) in REACHED


def sim(items, mo):
    """one at a time as the bot: items (t, hold s, SOL, first half?) by time; a buy while max_open coins are held is missed"""
    held = []; tot = [0.0, 0.0]; n = [0, 0]
    for t, h, v, a in sorted(items):
        held = [e for e in held if e > t]
        if len(held) >= mo: continue
        held.append(t + max(h, 1.0)); k = 0 if a else 1; tot[k] += v; n[k] += 1
    return tot, n


def sim_vals(items, mo):
    """as sim, keeping each bought copy's SOL by half and each day's SOL"""
    held = []; V = [[], []]; PD = collections.defaultdict(float); last = 0
    for t, h, v, a in sorted(items):
        held = [e for e in held if e > t]
        if len(held) >= mo: continue
        held.append(t + max(h, 1.0)); V[0 if a else 1].append(v); PD[int(t // 86400)] += v
    return V, PD


def sim_seq(items, mo):
    """as sim: every bought copy in time order, (time, hold s, SOL)"""
    held = []; out = []
    for t, h, v, a in sorted(items):
        held = [e for e in held if e > t]
        if len(held) >= mo: continue
        held.append(t + max(h, 1.0)); out.append((t, h, v))
    return out


def risk(seq):
    """the worst fall from a high of the running SOL, and the holds"""
    run = peak = dd = 0.0
    for _, _, v in seq:
        run += v; peak = max(peak, run); dd = max(dd, peak - run)
    hs = sorted(h for _, h, _ in seq)
    return dd, (sum(hs) / len(hs) if hs else float("nan")), (hs[0] if hs else float("nan")), (hs[len(hs) // 2] if hs else float("nan"))


def wo2(v):
    # (Dec 4: the best 2% of its copies, at most 5: a busy wallet's 2% was 16-17 coins a half (rgk, rst), which no copy of meme coins
    # survives; the project found the same on Nov 29 and judged busy wallets without their single best coin. 1 to 5 coins now.)
    v = sorted(v); k = min(5, max(1, round(0.02 * len(v)))); return sum(v[:-k]) if len(v) > k else float("nan")


def fmt(r): return f"{r[0][0]:+7.3f} | {r[0][1]:+7.3f} SOL ({r[1][0]} | {r[1][1]} bought)"


def sdesc(fl, kd, cap): return f"buys of {fl:g}+ SOL, {kd} coins, our price at most {cap:g}x its"


TOK = collections.defaultdict(lambda: [0.0, 0.0, 0, 0, set(), 0])
if REACH: say("THE TOKEN COINS OUR BOTS CAN BUY (priced in a float or a token a unit traded through), by that token, each unit's slice and "
              "live exit, every copy (not one at a time), at its stake")
elif UNREACH: say("THE TOKEN COINS OUR BOTS COULD NOT BUY (priced in a token that is no float and that no unit ever traded through), by that token, "
                "each unit's slice and live exit, every copy (not one at a time), at its stake")
say(f"WHAT EACH RUNNING UNIT SHOULD COPY, AND HOW TO SELL IT, BY SOL ({OUT}; {NV:,} exits x {len(FLOORS) * len(KINDS) * len(CAPS)} slices; "
    f"only coins our routes can buy; one at a time as the bot (its max_open); first half | second half of the days)")
for n, cf in UNITS:
    w = cf["copy_wallet"]; stake = float(cf.get("stake_sol", 0.25)); mo = int(cf.get("max_open", 1)); hyb = HYB.get(n)
    lfl = float(cf.get("min_sol", 0.5)); lk = "both" if cf.get("copy_sol_coins") and cf.get("copy_token_coins", True) else "SOL" if cf.get("copy_sol_coins") else "token"
    lcap = 1 + float(cf.get("max_premium", 0.5)); dfl = min(lfl, 0.5)
    rows = [c for c in C if c.get("wallet") == w and "pr" in c and not c.get("refused") and c.get("solcoin") is not None]
    nb = len(rows)
    if UNREACH:   # (sss tokens: the token coins of its slice our routes cannot buy, by quote token, its live exit, every copy)
        if not cf.get("copy_token_coins", True): continue
        for c in rows:
            if c["solcoin"] or buyable(c) != REACH or c["sol"] < lfl - 1e-9 or float(c.get("prem") or 1.0) > lcap + 1e-9: continue
            g, end, live = grid(c); li = live(live_exit(cf, hyb, False)); v = float(c["vr"][li]) / STAKE * stake
            q = QUOTE.get(c["mint"], "?"); x = TOK[q]; k = 0 if c["day"] < half else 1; x[k] += v; x[2 + k] += 1; x[4].add(n); x[5] += v > 0
        continue
    rows = [c for c in rows if buyable(c)]
    say(f"\n   {n} ({w[:8]}, {stake:g} SOL a copy, {mo} open at most): {len(rows)} copies it can buy on the tape ({nb} of its buys of {dfl:g}+ SOL)")
    if len(rows) < 20: say("      too few: keep it as it is"); continue
    SL = [(fl, kd, cap) for fl in FLOORS for kd in KINDS for cap in CAPS if fl >= dfl - 1e-9]
    acc = {s: [np.zeros(NV), np.zeros(NV)] for s in SL}; keep = []
    if DAYS or MAXOPEN or HOURS or EXITS:   # (sss days: the unit as it runs, day by day; no search)
        for c in rows:
            g, end, live = grid(c); iw = live(live_exit(cf, hyb, bool(c["solcoin"])), True); keep.append((c, g, end, iw[0]))
            if EXITS: c["_why"] = iw
    if MAXOPEN:   # (Dec 3, the owner: "maybe that makes us lose money and miss profitable trades": its setup at other max_open)
        say(f"      {'max_open':>8s} {'half 1':>8s} {'half 2':>8s} {'total':>8s} {'bought':>11s} {'days up':>8s} {'SOL tied up at most':>20s}"
            + "   (now " + str(mo) + ")")
        for m_ in MAXOPEN:
            held = []; tot = [0.0, 0.0]; nb = [0, 0]; per = collections.defaultdict(float); peak = 0
            for c, g, end, li in sorted(keep, key=lambda x: x[0]["t"]):
                sc_ = bool(c["solcoin"]); prem = float(c.get("prem") or 1.0)
                if not (c["sol"] >= lfl - 1e-9 and (lk == "both" or (lk == "SOL") == sc_) and prem <= lcap + 1e-9): continue
                t = c["t"]; held = [e for e in held if e > t]
                if len(held) >= m_: continue
                held.append(t + max(float(c["ar"][li]), 1.0)); peak = max(peak, len(held)); v = float(c["vr"][li]) / STAKE * stake
                k = 0 if c["day"] < half else 1; tot[k] += v; nb[k] += 1; per[c["day"]] += v
            up = sum(x > 0 for x in per.values())
            say(f"      {('all' if m_ >= 999 else str(m_)):>8s} {tot[0]:+8.3f} {tot[1]:+8.3f} {tot[0] + tot[1]:+8.3f} {nb[0]:5d} | {nb[1]:<4d} "
                f"{up:3d} of {len(per):<3d} {peak * stake:17.2f}")
        continue
    if EXITS:   # (Dec 4, the owner: "for every wallet that has a tp, on the tape how many [times] per day it was hit, along with qqq": as
        # it runs, one copy at a time; each day its copies and how many sold on each rule, and the SOL of each rule over the tape)
        held = []; per = collections.defaultdict(collections.Counter); sol = collections.defaultdict(float); nn = collections.Counter()
        tpx = live_exit(cf, hyb, False)[1]
        for c, g, end, li in sorted(keep, key=lambda x: x[0]["t"]):
            sc_ = bool(c["solcoin"]); prem = float(c.get("prem") or 1.0)
            if not (c["sol"] >= lfl - 1e-9 and (lk == "both" or (lk == "SOL") == sc_) and prem <= lcap + 1e-9): continue
            t = c["t"]; held = [e for e in held if e > t]
            if len(held) >= mo: continue
            i, why = c["_why"]
            held.append(t + max(float(c["ar"][i]), 1.0)); v = float(c["vr"][i]) / STAKE * stake
            per[c["day"]][why] += 1; per[c["day"]]["copies"] += 1; sol[why] += v; nn[why] += 1
        ks = ["take profit", "trail", "stop", "timer", "stall", "sell pressure", "its sale", "30 min"]
        say(f"      take profit {('none' if tpx is None else f'{tpx:g}x')}; by day (UTC): copies, then how many sold on each rule")
        say(f"      {'day':6s} {'copies':>6s} " + " ".join(f"{k:>13s}" for k in ks))
        for d_, x in sorted(per.items()):
            say(f"      {dt.datetime.fromtimestamp(d_ * 86400, dt.timezone.utc):%m-%d} {x['copies']:6d} " + " ".join(f"{x[k]:13d}" for k in ks))
        tot = sum(per[d_]["copies"] for d_ in per); nd = len(per)
        say(f"      {'all':6s} {tot:6d} " + " ".join(f"{nn[k]:13d}" for k in ks))
        say(f"      {'SOL':6s} {'':6s} " + " ".join(f"{sol[k]:+13.3f}" for k in ks))
        if tpx is not None:
            say(f"      take profit {tpx:g}x hit {nn['take profit']} times in {nd} days ({nn['take profit'] / max(1, nd):.1f} a day), "
                f"{nn['take profit']} of {tot} copies; those made {sol['take profit']:+.3f} SOL of the {sum(sol.values()):+.3f} in all")
        continue
    if HOURS:   # (Dec 4, the owner: "do you have an idea of their busy hours?": as it runs, one copy at a time, by the hour of its buy,
        # Beirut time (UTC+2); copies bought, won, SOL; and the hours its wallet bought in its slice at all)
        held = []; per = collections.defaultdict(lambda: [0.0, 0, 0]); seen = collections.Counter(); nd = len({c["day"] for c, *_ in keep})
        for c, g, end, li in sorted(keep, key=lambda x: x[0]["t"]):
            sc_ = bool(c["solcoin"]); prem = float(c.get("prem") or 1.0)
            if not (c["sol"] >= lfl - 1e-9 and (lk == "both" or (lk == "SOL") == sc_)): continue
            hb = int((c["t"] + 7200) // 3600) % 24; seen[hb] += 1
            if prem > lcap + 1e-9: continue
            t = c["t"]; held = [e for e in held if e > t]
            if len(held) >= mo: continue
            held.append(t + max(float(c["ar"][li]), 1.0)); v = float(c["vr"][li]) / STAKE * stake
            d = per[hb]; d[0] += v; d[1] += 1; d[2] += v > 0
        say(f"      by hour of its buy, Beirut time (UTC+2), over {nd} days: its buys in its slice | our copies bought, won, SOL")
        for h0 in range(0, 24, 6):
            say("      " + "  ".join(f"{h:02d}h {seen[h]:3d}|{per[h][1]:3d} {per[h][2]:3d}w {per[h][0]:+6.2f}" for h in range(h0, h0 + 6)))
        busy = sorted(range(24), key=lambda h: -per[h][1])[:6]
        say(f"      busiest (most copies): " + ", ".join(f"{h:02d}h ({per[h][1]}, {per[h][0]:+.2f} SOL)" for h in sorted(busy))
            + f"; best 6 hours {sum(sorted((x[0] for x in per.values()), reverse=True)[:6]):+.2f} SOL of {sum(x[0] for x in per.values()):+.2f}")
        continue
    if DAYS:
        held = []; per = collections.defaultdict(lambda: [0.0, 0, 0])
        for c, g, end, li in sorted(keep, key=lambda x: x[0]["t"]):
            fl, kd, cap = lfl, lk, lcap; sc_ = bool(c["solcoin"]); prem = float(c.get("prem") or 1.0)
            if not (c["sol"] >= fl - 1e-9 and (kd == "both" or (kd == "SOL") == sc_) and prem <= cap + 1e-9): continue
            t = c["t"]; held = [e for e in held if e > t]
            if len(held) >= mo: continue
            held.append(t + max(float(c["ar"][li]), 1.0)); v = float(c["vr"][li]) / STAKE * stake
            d = per[c["day"]]; d[0] += v; d[1] += 1; d[2] += v > 0
        neg = [d_ for d_, x in per.items() if x[0] < 0]
        say(f"      by day (UTC): " + "  ".join(f"{dt.datetime.fromtimestamp(d_ * 86400, dt.timezone.utc):%m-%d} {x[0]:+.2f} ({x[1]})"
                                              for d_, x in sorted(per.items())))
        say(f"      {len(per) - len(neg)} of {len(per)} days up, {len(neg)} down; total {sum(x[0] for x in per.values()):+.3f} SOL; worst day "
            + (f"{min(x[0] for x in per.values()):+.3f}" if per else "-"))
        continue
    for c in rows:
        g, end, live = grid(c); a = c["day"] < half; k = 0 if a else 1
        v = c["vr"][all_idx(g, end)].astype(np.float64) / STAKE * stake
        sc_ = bool(c["solcoin"]); prem = float(c.get("prem") or 1.0)
        for s in SL:
            fl, kd, cap = s
            if c["sol"] >= fl - 1e-9 and (kd == "both" or (kd == "SOL") == sc_) and prem <= cap + 1e-9: acc[s][k] += v
        li = live(live_exit(cf, hyb, sc_)); keep.append((c, g, end, li))

    def items(s, vi):
        fl, kd, cap = s; out = []
        for c, g, end, li in keep:
            sc_ = bool(c["solcoin"]); prem = float(c.get("prem") or 1.0)
            if not (c["sol"] >= fl - 1e-9 and (kd == "both" or (kd == "SOL") == sc_) and prem <= cap + 1e-9): continue
            i = li if vi is None else one_idx(g, end, vi)
            out.append((c["t"], float(c["ar"][i]), float(c["vr"][i]) / STAKE * stake, c["day"] < half))
        return out
    cur = (lfl, lk, lcap) if (lfl, lk, lcap) in acc else min(SL, key=lambda s: (abs(s[0] - lfl), s[1] != lk, abs(s[2] - lcap)))
    A = sim(items(cur, None), mo)
    say(f"      a) live:             {fmt(A)}   {sdesc(*cur)}, its live exit")
    if ONEDIM:   # (Dec 4, the owner: "for fe3 and f39, if a lower take profit gives very similar and negligeable results, safer to lower
        # now?": its slice and live exit, then each setting changed ONE at a time to every value it can take, one copy at a time as the bot,
        # each half with and without its best 2%, and the worst fall of the running SOL)
        Lx = live_exit(cf, hyb, False); m_, tp, tr, tm, st, ps, fo, sl = Lx
        if fo is None: fk = "never"
        elif fo == "always": fk = "always"
        elif tuple(fo[:2]) == (30, 290) and abs(fo[2] - 1.5) < 1e-9: fk = "early"
        elif fo[0] == 0 and fo[1] <= 60 and fo[2] >= 50: fk = "60s"
        elif fo[0] >= 60 and fo[2] >= 50: fk = "after60"
        elif fo[0] == 0 and fo[1] >= 1790 and abs(fo[2] - 1.5) < 1e-9: fk = "under1.5"
        else: fk = None
        want_ = (m_, tp, tr, tm, st, ps, fk, sl)
        try: ix = tuple(DIMS[k].index(want_[k]) for k in range(8))
        except ValueError:
            say(f"      (its live exit {want_} is not on the grid: no table)"); continue
        def row(vi):
            V, PD = sim_vals(items(cur, vi), mo); dd = risk(sim_seq(items(cur, vi), mo))[0]
            return sum(V[0]), sum(V[1]), wo2(V[0]), wo2(V[1]), len(V[0]), len(V[1]), dd
        li = int(np.ravel_multi_index(ix, SHAPE)); L0 = row(li)
        hd = f"         {'':44s} {'half 1':>7s} {'half 2':>7s} | {'w/o best 2%':>15s} | {'copies':>9s} {'worst fall':>10s} {'half 2 vs live':>14s}"
        say(f"      EACH SETTING CHANGED ONE AT A TIME (the rest as it runs; SOL at {stake:g} a copy, one copy at a time):"); say(hd)
        fr = lambda nm, r, d: say(f"         {nm:44s} {r[0]:+7.3f} {r[1]:+7.3f} | {r[2]:+7.3f} {r[3]:+7.3f} | {r[4]:4d}|{r[5]:<4d} {-r[6]:+10.3f} {d}")
        fr("AS IT RUNS (below in full)", L0, "")
        for k in range(1, 8):
            for j, x in enumerate(DIMS[k]):
                if j == ix[k]: continue
                t_ = list(ix); t_[k] = j; r = row(int(np.ravel_multi_index(tuple(t_), SHAPE)))
                fr(f"{DNAME[k]} {lab(k, x)}", r, f"{r[1] - L0[1]:+14.3f}")
        say(f"         (as it runs, in full: {vname(li)})")
        continue
    if not CANDS:   # (Dec 4, the owner: "are they better than what we have now live?": every running bot by the candidates' own rule)
        V, PD = sim_vals(items(cur, None), mo); w_ = [wo2(V[0]), wo2(V[1])]; pc = sum(V[1]) / max(1, len(V[1])) / stake
        ok = min(len(V[0]), len(V[1])) >= 20 and w_[0] > 0 and w_[1] > 0 and pc >= 0.05
        say(f"      a) find rule:        {'PASS' if ok else 'FAIL'}: without its best 2% {w_[0]:+.3f} | {w_[1]:+.3f} SOL on {len(V[0])} | {len(V[1])} "
            f"copies, {pc * 100:+.1f}% of the stake a copy on half 2, {sum(x > 0 for x in PD.values())} of {len(PD)} days up "
            f"(the rule: both halves positive, 20+ copies each, +5% a copy)")
    # b) each slice with the live exit, one at a time; picked on half 1
    MINN = 20 if CANDS else 10   # (a slice buying under MINN copies on half 1 is never picked: buying nothing "beats" a loss)
    def pick1(r): return r[0][0] if r[1][0] >= MINN else -1e18
    bs = max(SL, key=lambda s: pick1(sim(items(s, None), mo))); B = sim(items(bs, None), mo)
    say(f"      b) best slice:       {fmt(B)}   {sdesc(*bs)}, its live exit")
    # c) each slice's best exit on half 1 (every buy counted), then the slices compared one at a time on half 1
    best = None
    for s in SL:
        vi = int(np.argmax(acc[s][0])); r = sim(items(s, vi), mo)
        if best is None or pick1(r) > pick1(best[2]): best = (s, vi, r)
    s_, vi, R = best
    say(f"      c) best of both:     {fmt(R)}   {sdesc(*s_)}; {vname(vi)}")
    if not CANDS and cur in acc:   # (Dec 4: its own slice kept, only the exit searched (the stop loss in it), one copy at a time)
        vd = int(np.argmax(acc[cur][0])); Dd = sim(items(cur, vd), mo); Vd, _ = sim_vals(items(cur, vd), mo); wd = [wo2(Vd[0]), wo2(Vd[1])]
        say(f"      d) its slice, best exit: {fmt(Dd)}   {vname(vd)}   (without its best 2% {wd[0]:+.3f} | {wd[1]:+.3f}; "
            + ("BEATS a) on both halves" if Dd[0][0] > A[0][0] and Dd[0][1] > A[0][1] else "does not beat a) on both halves") + ")")
    if CANDS and n.startswith("cand-"):   # (the fixed setup's pass: positive on BOTH halves without its best 2%, 20+ copies a half)
        V, PD = sim_vals(items(s_, vi), mo); w_ = [wo2(V[0]), wo2(V[1])]; up = sum(x > 0 for x in PD.values())
        # (Dec 4, the owner on rgk's ~830 copies a half: "they trade too much, its bad": a thin edge a copy is eaten by what live costs
        # over the tape (our fills ~4% dearer than the tape's on qqq); a pass also needs +5% of the stake a copy on the unseen half)
        pc = sum(V[1]) / max(1, len(V[1])) / stake
        ok = min(len(V[0]), len(V[1])) >= 20 and w_[0] > 0 and w_[1] > 0 and pc >= 0.05
        dd, havg, hmin, hmed = risk(sim_seq(items(s_, vi), mo))
        RES.append(dict(wallet=w, h1=R[0][0], h2=R[0][1], n1=len(V[0]), n2=len(V[1]), wo1=w_[0], wo2=w_[1], up=up, days=len(PD),
                        dd=dd, havg=havg, hmin=hmin, hmed=hmed,
                        slice=sdesc(*s_), exit=vname(vi), last=max(c["t"] for c in rows), ok=ok, fl=s_[0], kind=s_[1], cap=s_[2]))
        say(f"      -> {'PASS' if ok else 'FAIL'}: without its best 2% {w_[0]:+.3f} | {w_[1]:+.3f} SOL, {pc * 100:+.1f}% of the stake a copy on half 2, "
            f"{up} of {len(PD)} days up")
        continue
    # (Dec 3: a slice that buys under 10 copies in a half is no switch: buying nothing "beats" a losing unit)
    ch = [(lab_, x) for lab_, x in (("b", B), ("c", R)) if x[0][0] > A[0][0] and x[0][1] > A[0][1] and min(x[1]) >= 10]
    if ch:
        lab_, x = max(ch, key=lambda z: z[1][0][1])
        say(f"      -> SWITCH to {lab_}" + ("" if x[1][1] >= 20 else f"   (only {x[1][1]} bought in the second half: thin)"))
    else: say("      -> KEEP it as it is")
if CANDS:
    try: json.dump(RES, open(os.path.join(OUT, os.environ.get("FIND_JSON", "find.json")), "w"))
    except OSError: pass
if UNREACH:
    say(f"\n   {'quote token':44s} {'copies':>7s} {'won':>5s} {'half 1':>8s} {'half 2':>8s} {'total':>8s}   units")
    for q, x in sorted(TOK.items(), key=lambda kv: -(kv[1][0] + kv[1][1])):
        say(f"   {q:44s} {x[2] + x[3]:7d} {x[5]:5d} {x[0]:+8.3f} {x[1]:+8.3f} {x[0] + x[1]:+8.3f}   {', '.join(sorted(x[4]))}")
    say(f"   all {sum(x[2] + x[3] for x in TOK.values())} copies: {sum(x[0] + x[1] for x in TOK.values()):+.3f} SOL")
say(f"\nDone in {(time.time() - T0) / 60:.0f} min.")
