#!/usr/bin/env python3
# realsearch.py (`sss best`): each running unit's exit ranked by the SOL it would have made (Dec 3; the owner: "backtest on the tape the
# different versions of this, and choose the one that won the most sol, not in percentage of copy"). Two tests per unit:
#   REAL: its own closed trades the last sss can match on the tape, each at its real stake: the real result, plus the tape's difference
#         between where the bot sold and where the exit would have sold (trades.py's way); the live exit = what the bot really made.
#   TAPE: every buy of its slice on the tape (the wallet, its floor, its coin kind), each at the unit's stake.
# Every exit of search.py's grid (the model none or 0.5 / 0.65 / 0.8 under 1.5x / 2x / 3x / always x take profit 1.5x-5x or none x trail x
# timer x stall x sell pressure x its sale followed never / always / early / within 60 s / after 60 s / under 1.5x). Shown: the most SOL
# over all the days (in hindsight: the best of 131,040 on the same trades always looks good), and the fair one: picked on the first half
# of its trades by SOL, its SOL on the second half against the live exit's. A unit SWITCHES only on the fair test: its pick makes more
# SOL than the live exit on the second half (real trades when 30+ are matched, else the tape slice).
#   sudo /opt/rugsnipe/rvenv/bin/python -I realsearch.py /var/lib/rugsnipe-screen/sss [/etc/rugsnipe]
import glob, json, os, pickle, subprocess, sys, time, tomllib
import numpy as np

TABLE = bool(os.environ.get("TABLE")); OUT = sys.argv[1]; ETC = sys.argv[2] if len(sys.argv) > 2 else "/etc/rugsnipe"; T0 = time.time(); BIG = 10 ** 9


def say(s): print(s, flush=True)


with open(os.path.join(OUT, "copies.pkl"), "rb") as f: S = pickle.load(f)
C = S["copies"]; STAKE = S["stake"]
days = sorted({c["day"] for c in C}); half = S.get("half") or days[len(days) // 2]
COP = {}   # (wallet, coin) -> its copies (a coin bought more than once: the one nearest the real buy is matched)
for c in C:
    if c.get("mint") and not c.get("refused") and "pr" in c: COP.setdefault((c["wallet"], c["mint"]), []).append(c)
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
NOMODEL = np.arange(NV) < NV // len(MODELS)   # (the grid's first block: no model)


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


def grid(c, stake):
    """SOL at `stake` for every exit of the grid (the sale a slot after the decision), and the live exit's function"""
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
    m_ = np.ix_(*g); idx = m_[0]
    for k in range(1, 8): idx = np.minimum(idx, m_[k])
    v = c["vr"][np.minimum(idx.ravel(), end)].astype(np.float64) / STAKE * stake

    def live(L):
        m, tp, tr, tm, st, ps, fl_, sl = L
        if fl_ is None: fx = BIG
        elif fl_ == "always": fx = fo["always"]
        else: fx = ex(fi) if fi is not None and fl_[0] <= ar[fi] < fl_[1] and pr[fi] < fl_[2] else BIG
        i = min(BIG if m is None else mcut(*m), BIG if tp is None else ex(first(pr >= tp)),
                BIG if tr is None else ex(first((pk >= tr[0]) & (pr <= (1 - tr[1]) * pk))), BIG if tm is None else ex(first(ar >= tm)),
                BIG if st is None else ex(first((pk >= prem) & (ar - lasthi >= st))), pcut(ps), fx,
                   BIG if sl is None else ex(first(pr <= sl)), end)
        return float(c["vr"][i]) / STAKE * stake
    return v, live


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


class Acc:
    """running SOL totals per half for every exit and for the live exit (no copy's 131,040 values kept)"""
    def __init__(self): self.s = [np.zeros(NV), np.zeros(NV)]; self.l = [0.0, 0.0]; self.n = [0, 0]

    def add(self, a, v, lv): k = 0 if a else 1; self.s[k] += v; self.l[k] += lv; self.n[k] += 1


def judge(acc, lab_):
    """the hindsight best, and the fair pick (half 1 -> half 2)"""
    sa, sb = acc.s; la, lb = acc.l; tot = sa + sb
    say(f"      {lab_}: {acc.n[0] + acc.n[1]} trades ({acc.n[0]} | {acc.n[1]}); the live exit {la + lb:+.3f} SOL ({la:+.3f} | {lb:+.3f})")
    for nm, mask in (("any exit", np.ones(NV, bool)), ("no hybrid", NOMODEL)):
        hb = int(np.argmax(np.where(mask, tot, -1e18)))
        say(f"         {nm:9s} most SOL over all its days (hindsight): {tot[hb]:+.3f} SOL   {vname(hb)}")
    if acc.n[0] < 10 or acc.n[1] < 10:
        say("         too few trades in a half for the fair test"); return None
    out = None
    for nm, mask in (("any exit", np.ones(NV, bool)), ("no hybrid", NOMODEL)):
        p = int(np.argmax(np.where(mask, sa, -1e18)))
        win = sb[p] > lb and sa[p] > la
        say(f"         {nm:9s} picked on half 1 ({sa[p]:+.3f}), on half 2 {sb[p]:+.3f} SOL against the live {lb:+.3f}{'   WINS' if win else ''}   {vname(p)}")
        if win and (out is None or sb[p] > out[1]): out = (p, sb[p])
    return out


def near(seq, x, key=lambda a: a):
    """the grid's index of x, or the nearest value's (flagged)"""
    if x in seq: return seq.index(x), False
    if x is None: return 0, True
    cand = [(abs(key(a) - key(x)), i) for i, a in enumerate(seq) if a is not None]
    return min(cand)[1], True


def live_ix(L):
    """the live exit's place on the grid (approx = one of its settings is not on the grid: the nearest is used)"""
    m, tp, tr, tm, st, ps, fl_, sl = L; ap = False
    i0, a = near(MODELS, m, lambda a: a[0] * 10 + a[1]); ap |= a
    i1, a = near(TPS, tp); ap |= a
    i2, a = near(TRAILS, tr, lambda a: a[0] * 10 + a[1]); ap |= a
    i3, a = near(TIMERS, tm); ap |= a
    i4, a = near(STALLS, st); ap |= a
    i5, a = near(PRESS, ps, lambda a: a[0] * 1000 + a[1]); ap |= a
    i7, a = near(STOPS, sl); ap |= a
    if fl_ is None: f = "never"
    elif fl_ == "always": f = "always"
    elif tuple(fl_) == (30, 290, 1.5): f = "early"
    elif fl_[0] == 0 and fl_[1] <= 60: f = "60s"
    elif fl_[0] >= 60: f = "after60"
    elif fl_[0] == 0: f = "under1.5"
    else: f = "early"
    ap |= f not in ("never", "always", "early") or (f == "early" and tuple(fl_) != (30, 290, 1.5))
    return int(np.ravel_multi_index((i0, i1, i2, i3, i4, i5, FOLLOW.index(f), i7), SHAPE)), ap


RP = "the live exit replayed on the tape"


def table(acc, lab_, L):
    """the live exit, then each setting changed ONE at a time to every value it can take: SOL on half 1 | half 2 | all"""
    li, ap = live_ix(L); sa, sb = acc.s; la, lb = acc.l; ix = np.unravel_index(li, SHAPE)
    say(f"      {lab_}: {acc.n[0] + acc.n[1]} trades ({acc.n[0]} | {acc.n[1]}), SOL half 1 | half 2 | all, and all against the live exit")
    say(f"         {'the live exit (' + ('real result' if lab_ == 'REAL' else 'its config') + ')':34s} {la:+8.3f} | {lb:+8.3f} | {la + lb:+8.3f}"
        + ("   (a setting of it is not on the grid: the rows change the nearest)" if ap else ""))
    say(f"         {RP:34s} {sa[li]:+8.3f} | {sb[li]:+8.3f} | {sa[li] + sb[li]:+8.3f}")
    for k in range(8):
        for j, x in enumerate(DIMS[k]):
            if j == ix[k]: continue
            t = list(ix); t[k] = j; vi = int(np.ravel_multi_index(tuple(t), SHAPE)); d = sa[vi] + sb[vi] - (sa[li] + sb[li])
            win = sa[vi] > sa[li] and sb[vi] > sb[li]
            say(f"         {DNAME[k] + ' ' + lab(k, x):34s} {sa[vi]:+8.3f} | {sb[vi]:+8.3f} | {sa[vi] + sb[vi]:+8.3f}   {d:+7.3f}"
                + ("   better on both halves" if win else ""))
    p = int(np.argmax(np.where(NOMODEL, sa, -1e18))); q = int(np.argmax(sa))
    say(f"         best with NO hybrid, picked on half 1: {sa[p]:+.3f} | half 2 {sb[p]:+.3f}   {vname(p)}")
    say(f"         best with ANY exit,  picked on half 1: {sa[q]:+.3f} | half 2 {sb[q]:+.3f}   {vname(q)}")


UNITS = []
for f in sorted(glob.glob(os.path.join(ETC, "long*.toml"))):
    try: cf = tomllib.load(open(f, "rb"))
    except Exception: continue
    n = os.path.basename(f)[:-5]
    if cf.get("copy_wallet") and (os.environ.get("ALL_UNITS") or subprocess.run(["systemctl", "is-active", "--quiet", "rugsnipe-" + n]).returncode == 0):
        UNITS.append((n, cf))
say(f"EACH RUNNING UNIT'S EXIT BY THE SOL IT MAKES ({NV:,} exits; the copies of the last sss, {OUT}). REAL = its own closed trades at their "
    f"real stakes; TAPE = every buy of its slice at its stake. Hindsight = the best of {NV:,} on the same trades (always flatters); the "
    f"fair test = picked on half 1, judged on half 2. SWITCH only when the fair pick beats the live exit on half 2 (real trades if 30+, "
    f"else the tape).")
for n, cf in UNITS:
    w = cf["copy_wallet"]; stake = float(cf.get("stake_sol", 0.25)); fl = float(cf.get("min_sol", 0.5))
    cs, ct = bool(cf.get("copy_sol_coins", False)), bool(cf.get("copy_token_coins", True)); hyb = HYB.get(n)
    say(f"\n   {n} ({w[:8]}, {stake:g} SOL a copy, hybrid {'on' if hyb else 'off'})")
    # REAL
    real = []; land = []
    try:
        for l in open(os.path.join(cf.get("state_dir", f"/var/lib/rugsnipe-{n}"), "closed.jsonl")):
            try: p = json.loads(l)
            except Exception: continue
            if p.get("paper") or p.get("dropped") or not p.get("closed_ms"): continue
            cands = COP.get((w, p.get("mint")))
            if not cands: continue
            c = min(cands, key=lambda c: abs(c["t"] - (p.get("seen_ms") or 0) / 1000))
            if abs(c["t"] - (p.get("seen_ms") or 0) / 1000) > 60: continue
            te = (p.get("sell_sent_ms") or p["closed_ms"]) / 1000; ie = first(c["t"] + c["ar"] >= te); ie = c["nr"] - 1 if ie is None else ie
            st_ = (p.get("stake_lamports") or 0) / 1e9 or stake; net = (p.get("net_lamports") or 0) / 1e9
            v, _ = grid(c, st_); tv = float(c["vr"][ie]) / STAKE * st_
            real.append((c["t"], net + v - tv, net))
            rp = (p["quote_in"] / p["tokens"]) / (p["its_quote_in"] / p["its_tokens"]) if p.get("tokens") and p.get("its_tokens") and p.get("its_quote_in") and p.get("quote_in") else float("nan")
            land.append((net, tv, rp, float(c.get("prem") or float("nan")), p.get("seen_ms", 0) / 1000 - c["t"], (p.get("buy_sent_ms") or 0) / 1000 - c["t"]))
    except OSError: pass
    fr = None
    if real:
        tm = sorted(r[0] for r in real)[len(real) // 2]; ac = Acc()
        for r in real: ac.add(r[0] < tm, r[1], r[2])
        if TABLE:
            a = np.array(land, float); md = lambda x: float(np.nanmedian(x)) if np.isfinite(x).any() else float("nan")
            say(f"      LANDING, live against the tape on its {len(a)} real trades the tape has: real {a[:, 0].sum():+.3f} SOL, the tape at the "
                f"same sale times {a[:, 1].sum():+.3f} SOL (the difference = our real fills and fees against the tape's)")
            say(f"         we saw its buy {md(a[:, 4]):+.2f} s after it (median); the buy price and the exit trade by trade: sss land")
            table(ac, "REAL", live_exit(cf, hyb, False)); fr = None
        else: fr = judge(ac, "REAL")
    else: say("      REAL: no closed trade on the tape's scored days")
    # TAPE
    ac = Acc()
    for c in C:
        if c.get("wallet") != w or c["sol"] < fl - 1e-9 or "pr" not in c or c.get("refused"): continue
        sc_ = c.get("solcoin")
        if sc_ is None or not (cs if sc_ else ct): continue
        v, live = grid(c, stake); ac.add(c["day"] < half, v, live(live_exit(cf, hyb, bool(sc_))))
    if TABLE:
        if ac.n[0] + ac.n[1]: table(ac, "TAPE", live_exit(cf, hyb, False))
        else: say("      TAPE: no copies of its slice")
        continue
    ft = judge(ac, "TAPE") if ac.n[0] + ac.n[1] else None
    if not ac.n[0] + ac.n[1]: say("      TAPE: no copies of its slice")
    dec = fr if len(real) >= 30 else ft
    say(f"      -> {'SWITCH to: ' + vname(dec[0]) if dec else 'KEEP its live exit'}"
        + ("" if len(real) >= 30 or not dec else "   (on the tape only: its real trades are too few)"))
say(f"\nDone in {(time.time() - T0) / 60:.0f} min.")
