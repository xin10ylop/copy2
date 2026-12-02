#!/usr/bin/env python3
# proof.py (`sss proof`): does picking wallets work, or not? (Dec 1 night; the owner: "when will it no longer be 'part of it'
# and have something solid? push your limits".) Two tests, every rule fixed here before the run, from the copies the last
# `sss` saved (copies.pkl: every copy's result with the picked exit, scored by that day's walk-forward model):
#
# 1. LIVE AGAINST THE FORECAST, every unit we ever ran (/etc/rugsnipe/long*.toml, stopped ones too): its slice on the tape
#    (its wallet, floor and coin kind, by the bot's own defaults) BEFORE its first live trade, the forecast we could have made,
#    against its real trades after. If the tape before does not tell the winners from the losers, no screen built on it can.
# 2. PICKING, DAY BY DAY: on each scored day D, the wallets ranked on the days before D only (10+ copies on 2+ days, ranked by
#    their mean without their best coin), the top 5 / 10 / 20 judged on day D against every ranked wallet's copies that day
#    (what a wallet picked at random gives). Every day a fresh pick, never a day it was ranked on. For all coins, token coins
#    only (qqq's kind) and SOL coins only. WORKS only if the top beat the rest on 2 of 3 days or more AND the 90% interval of
#    the gain (resampled by wallet-day) stays above 0; MAKES MONEY only if, on top of that, the top's own mean is above 0, also
#    without their best 2% (added after the first box run: there the top 20 beat the rest at +0.3% a copy, -3.3 without 2%).
#   sudo /opt/rugsnipe/rvenv/bin/python -I proof.py /var/lib/rugsnipe-screen/sss [/var/lib/rugsnipe-tape] [/etc/rugsnipe]
import collections, datetime as dt, glob, gzip, json, os, pickle, sys, tomllib
import numpy as np

OUT = sys.argv[1]; TAPE = sys.argv[2] if len(sys.argv) > 2 else "/var/lib/rugsnipe-tape"
ETC = sys.argv[3] if len(sys.argv) > 3 else "/etc/rugsnipe"
SOLQ = "11111111111111111111111111111111"; BIG = 10 ** 9
with open(os.path.join(OUT, "copies.pkl"), "rb") as f: S = pickle.load(f)
C = S["copies"]; OB = np.array(S["O_best"], float); FL = np.array(S["fl"], bool); STAKE = S["stake"]
PERIOD = int(os.environ.get("PERIOD", 86400))
dname = lambda d: dt.datetime.fromtimestamp(d * PERIOD, dt.timezone.utc).strftime("%m-%d" if PERIOD == 86400 else "%m-%d %H")


def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None


def exec_(c, i):
    if i is None: return BIG
    k = first(c["slr"][i + 1:] >= c["slr"][i] + 1); return c["nr"] - 1 if k is None else i + 1 + k


def val(c, i): return float(c["vr"][min(i, c["nr"] - 1)]) / STAKE * 100


# every copy: the picked exit (as sss judged it), the standard (tp 3x, 420 s, stall 240) and qqq's exit, % a copy
STD = np.zeros(len(C)); W4 = np.zeros(len(C))
for i, c in enumerate(C):
    if "std" in c: STD[i], W4[i] = c["std"], c["w4x"]; continue   # (the wide screen's joined copies carry their results)
    if c["refused"] or "dec" not in c: STD[i] = W4[i] = OB[i]; continue
    d = c["dec"]; STD[i] = val(c, min(exec_(c, d["tp"].get(3.0)), exec_(c, d["stall"]), exec_(c, d["t420"])))
    W4[i] = val(c, exec_(c, d.get("w4")))

# the coin kind (SOL-priced or priced in another token): saved by sss since 45b55b3, else read once from the tape and kept
def field(l, key):
    a = l.find(key)
    if a < 0: return None
    a = l.find('"', a + len(key))
    if a < 0: return None
    return l[a + 1:l.find('"', a + 1)]


# each copy's coin's quote token (Dec 2: kept as the token itself, not only SOL / not SOL, to tell the coins our routes can buy),
# read once from the tape and kept (quotes.json)
quotes_f = os.path.join(OUT, "quotes.json"); QUOTE = {}
try: QUOTE = json.load(open(quotes_f))
except Exception: QUOTE = {}
want = {c["mint"] for c in C if c["mint"] not in QUOTE}
if want:
    print(f"(each coin's quote token, from the tape, once: {len(want):,} coins; about 5-10 minutes)", flush=True)
    for f in sorted(glob.glob(os.path.join(TAPE, "tape_*.jsonl*"))):
        op = gzip.open if f.endswith(".gz") else open
        try:
            with op(f, "rt") as fh:
                for l in fh:
                    m = field(l, '"mint":')   # (the recorder writes compact JSON: "mint":"..."; the test tape spaces)
                    if m is None or m not in want: continue
                    q = field(l, '"quote_mint":')
                    if q is None: continue
                    QUOTE[m] = q; want.discard(m)
        except (EOFError, OSError): pass
        if not want: break
    print(f"(found {sum(1 for c in C if c['mint'] in QUOTE):,} of {len(C):,} copies' coins)", flush=True)
    try: json.dump(QUOTE, open(quotes_f, "w"))
    except OSError: pass
for c in C:
    if "solcoin" not in c and c["mint"] in QUOTE: c["solcoin"] = QUOTE[c["mint"]] == SOLQ
# the quote tokens our routes REACH: every quote one of our units ever closed a real trade through (stopped units too)
REACHED = {SOLQ, "So11111111111111111111111111111111111111112"}
for f in glob.glob(os.path.join(ETC, "long*.toml")):
    try: sd = tomllib.load(open(f, "rb")).get("state_dir")
    except Exception: continue
    try:
        for l in open(os.path.join(sd or "", "closed.jsonl")):
            try: p_ = json.loads(l)
            except Exception: continue
            if not p_.get("paper") and p_.get("quote_mint"): REACHED.add(p_["quote_mint"])
    except OSError: pass
SOLC = np.array([c.get("solcoin") is True for c in C]); TOKC = np.array([c.get("solcoin") is False for c in C])
DAY = np.array([c["day"] for c in C]); WAL = [c["wallet"] for c in C]; T = np.array([c["t"] for c in C], float)
SOLAMT = np.array([c["sol"] for c in C], float)
REACH = np.array([QUOTE.get(c["mint"]) in REACHED for c in C])
print(f"the copies of the sss of {dname(min(DAY))} to {dname(max(DAY))}: {len(C):,} ({int(TOKC.sum()):,} token coins, "
      f"{int(SOLC.sum()):,} SOL coins; {int((TOKC & REACH).sum()):,} token coins priced in one of the {len(REACHED) - 2} tokens our units "
      f"have traded through), % a copy of the stake after every cost")

# ---- 1. live against the forecast
print("\n1. EVERY UNIT WE RAN: its slice on the tape BEFORE its first live trade (the forecast), against its real trades after")
print(f"   {'unit':10s} {'wallet':8s} {'slice':16s} | {'live':>5s} {'% a trade':>9s} | {'tape before':>11s} {'std':>6s} {'qqq ex':>6s} {'picked':>6s} | "
      f"{'tape after':>10s} {'std':>6s}")
rowsL = []
for f in sorted(glob.glob(os.path.join(ETC, "long*.toml"))):
    try: cf = tomllib.load(open(f, "rb"))
    except Exception: continue
    name = os.path.basename(f)[:-5]; w = cf.get("copy_wallet"); sd = cf.get("state_dir")
    if not w or not sd: continue
    try: rows = [json.loads(l) for l in open(os.path.join(sd, "closed.jsonl")) if l.strip()]
    except Exception: continue
    real = [p for p in rows if not p.get("paper") and not p.get("dropped") and p.get("closed_ms") and p.get("leg") != "dip"]
    if not real: continue
    fl_ = float(cf.get("min_sol", 0.5)); cs, ct = bool(cf.get("copy_sol_coins", False)), bool(cf.get("copy_token_coins", True))
    t0 = min((p.get("seen_ms") or p["closed_ms"]) for p in real) / 1000
    stake = sum((p.get("stake_lamports") or 0) for p in real); net = sum((p.get("net_lamports") or 0) for p in real)
    live = net / stake * 100 if stake else float("nan")
    m = np.array([WAL[i] == w for i in range(len(C))]) & (SOLAMT >= fl_ - 1e-9) & ((SOLC & cs) | (TOKC & ct))
    own = abs(float(cf.get("take_profit", 0)) - 4.0) < 1e-9 and int(cf.get("stall_s", 0)) == 180
    bef, aft = m & (T < t0), m & (T >= t0)
    fc = (W4 if own else STD)[bef]
    sl = f"{fl_:g}+ " + ("all" if cs and ct else "SOL coins" if cs else "token coins")
    mean = lambda v: float(np.mean(v)) if len(v) else float("nan")
    print(f"   {name:10s} {w[:8]} {sl:16s} | {len(real):5d} {live:+8.1f}% | {int(bef.sum()):5d} copies {mean(STD[bef]):+6.1f} {mean(W4[bef]):+6.1f} "
          f"{mean(OB[bef]):+6.1f} | {int(aft.sum()):4d} copies {mean(STD[aft]):+6.1f}")
    rowsL.append((name, len(real), live, int(bef.sum()), mean(fc), net / 1e9))
ok = [r for r in rowsL if r[1] >= 10 and r[3] >= 10]
if len(ok) >= 4:
    fc = np.array([r[4] for r in ok]); lv = np.array([r[2] for r in ok])
    rk = lambda v: np.argsort(np.argsort(v)).astype(float)
    rho = float(np.corrcoef(rk(fc), rk(lv))[0, 1])
    agree = sum(1 for r in ok if (r[4] > 0) == (r[2] > 0))
    pos = [r for r in ok if r[4] > 5]
    print(f"   units with 10+ live trades and 10+ tape copies before: {len(ok)}; the forecast's sign right on {agree}; rank correlation "
          f"forecast / live {rho:+.2f} (1 = perfect, 0 = none); forecast over +5% a copy: {len(pos)} units, live "
          f"{sum(r[5] for r in pos):+.2f} SOL; the rest {sum(r[5] for r in ok if r not in pos):+.2f} SOL")
    print("   -> " + ("the tape before a unit's start FORECAST its live result" if rho >= 0.4 and agree >= 0.7 * len(ok)
                        else "the tape before a unit's start did NOT forecast its live result: no pick from it is solid yet"))
else:
    print("   (too few units with 10+ live trades and 10+ tape copies before their start)")

# ---- the wallets' OWN result, realized by day (Dec 2; `sss own` showed 8 of the 10 token-portfolio wallets losing themselves
# while every proven unit's wallet won): each sale against the average cost of the tokens it held, on the day of the sale,
# pump curve trades only, at the last sss's prices; read once from the tape and kept (own_days.json)
SOLQ_, WSOL_ = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
own_f = os.path.join(OUT, "own_days.json"); OWND = None
try:
    j = json.load(open(own_f))
    if j.get("n") == len(C): OWND = {u: {int(k): v for k, v in dd.items()} for u, dd in j["own"].items()}
except Exception: pass
if OWND is None:
    try:
        prc = json.load(open(os.path.join(OUT, "prices.json"))); su_ = (prc.get(WSOL_) or {}).get("usdPrice"); RT = {SOLQ_: 1.0}
        for q_, v_ in prc.items():
            if su_ and v_ and v_.get("usdPrice") and v_.get("decimals") is not None: RT[q_] = v_["usdPrice"] / su_ * 1e9 / 10 ** v_["decimals"]
        WS_ = set(WAL); OWND = collections.defaultdict(lambda: collections.defaultdict(float)); held = {}
        print(f"(each copied wallet's own result by day, from the tape, once: {len(WS_):,} wallets; about 5-10 minutes)", flush=True)
        for f in sorted(glob.glob(os.path.join(TAPE, "tape_*.jsonl*"))):
            op = gzip.open if f.endswith(".gz") else open
            try:
                with op(f, "rt") as fh:
                    for l in fh:
                        u = field(l, '"user":')
                        if u not in WS_: continue
                        try: r = json.loads(l)
                        except Exception: continue
                        rt = RT.get(r.get("quote_mint"))
                        if r.get("k") != "t" or rt is None: continue
                        v_ = (r.get("quote_amount") or 0) * rt / 1e9; tk = float(r.get("tok") or 0); h = held.setdefault((u, r["mint"]), [0.0, 0.0])
                        if r["is_buy"]: h[0] += v_; h[1] += tk
                        elif h[1] > 0 and tk > 0:
                            sold = min(tk, h[1]); cost = h[0] * sold / h[1]
                            OWND[u][int(r["ts"] // PERIOD)] += v_ * sold / tk - cost; h[0] -= cost; h[1] -= sold
            except (EOFError, OSError): pass
        OWND = {u: dict(dd) for u, dd in OWND.items()}
        try: json.dump({"n": len(C), "own": OWND}, open(own_f, "w"))
        except OSError: pass
    except Exception as ex:
        print(f"(the wallets' own results not read: {ex!r})"); OWND = {}
own_before = lambda u, d: sum(v for k, v in OWND.get(u, {}).items() if k < d)

# ---- 2. picking, day by day
print("\n2. PICKING, DAY BY DAY: each day's top wallets ranked on the days before it only (10+ copies on 2+ days, by the mean "
      "without the best coin), judged that day against every ranked wallet's copies (= a wallet at random); % a copy")
days = sorted(set(DAY[FL].tolist()))
rng = np.random.default_rng(7)


def test(uni, V, lab, gate=False):
    gains = {N: [] for N in (5, 10, 20)}; tops = {N: [] for N in (5, 10, 20)}; base_all = []; clus = {N: [] for N in (5, 10, 20)}
    perday = []
    for d in days[2:]:
        hist = collections.defaultdict(list); hd = collections.defaultdict(set)
        for i in np.flatnonzero(uni & (DAY < d)): hist[WAL[i]].append(V[i]); hd[WAL[i]].add(DAY[i])
        rk = sorted(((float(np.sort(v)[:-1].mean()), u) for u, v in hist.items() if len(v) >= 10 and len(hd[u]) >= 2
                     and (not gate or own_before(u, d) > 0)), reverse=True)
        if len(rk) < 25: continue
        today = collections.defaultdict(list)
        for i in np.flatnonzero(uni & (DAY == d)): today[WAL[i]].append(V[i])
        ranked = [u for _, u in rk]
        base = [x for u in ranked for x in today.get(u, [])]
        if len(base) < 30: continue
        bm = float(np.mean(base)); base_all += base; row = [dname(d), len(ranked), bm]
        for N in (5, 10, 20):
            xs = [(u, x) for u in ranked[:N] for x in today.get(u, [])]
            if xs:
                tm = float(np.mean([x for _, x in xs])); gains[N].append(tm - bm); tops[N] += [x for _, x in xs]
                for u in ranked[:N]:
                    if today.get(u): clus[N].append((np.array(today[u]), bm))
                row += [tm, len(xs)]
            else: row += [float("nan"), 0]
        perday.append(row)
    if not perday: print(f"   {lab}: too few ranked wallets"); return None
    print(f"   {lab}: by day, the rest (wallets ranked) | top 5 / 10 / 20 (copies):")
    print("      " + "  ".join(f"{r[0]} {r[2]:+.1f} | {r[3]:+.1f} ({r[4]}) {r[5]:+.1f} ({r[6]}) {r[7]:+.1f} ({r[8]})" for r in perday))
    verdict = {}
    for N in (5, 10, 20):
        g = gains[N]
        if not g or not clus[N]: continue
        bs = []
        for _ in range(2000):
            k = rng.integers(0, len(clus[N]), len(clus[N])); xs = np.concatenate([clus[N][j][0] for j in k])
            bb = np.concatenate([np.full(len(clus[N][j][0]), clus[N][j][1]) for j in k]); bs.append(float(xs.mean() - bb.mean()))
        lo, hi = np.percentile(bs, [5, 95]); won = sum(1 for x in g if x > 0)
        tw = np.sort(tops[N]); wo2 = float(tw[:-max(1, round(0.02 * len(tw)))].mean()) if len(tw) > 50 else float("nan")
        v = won >= 2 * len(g) / 3 and lo > 0
        money = v and np.mean(tops[N]) > 0 and wo2 > 0   # (added after the first box run, stricter: beating the rest at -1% is no income)
        verdict[N] = "MAKES MONEY" if money else "beats the rest, no money" if v else "no"
        print(f"      top {N:2d}: {np.mean(tops[N]):+6.1f}% a copy on {len(tops[N]):4d} (without the best 2% {wo2:+6.1f}) against the rest's "
              f"{np.mean(base_all):+6.1f}; better on {won} of {len(g)} days; the gain's 90% interval {lo:+.1f} to {hi:+.1f} -> "
              + ("WORKS, and the top make money (also without the best 2%)" if money else "WORKS against the rest, but the top lose or only break even" if v else "not proven"))
    return verdict


res = {}
for lab, uni in (("ALL COINS", FL.copy()), ("TOKEN COINS ONLY (qqq's kind)", FL & TOKC), ("SOL COINS ONLY", FL & SOLC)):
    for exl, V in (("the picked exit", OB), ("qqq's exit", W4)):
        res[(lab, exl)] = test(uni, V, f"{lab}, {exl}")
print("\n   THE SAME, ONLY THE TOKEN COINS WE CAN BUY (Dec 2: their quote token one our units have traded through; the token pick of Dec 1"
      " counted coins no route of ours reaches):")
for exl, V in (("the picked exit", OB), ("qqq's exit", W4)):
    res[("TOKEN COINS WE CAN BUY", exl)] = test(FL & TOKC & REACH, V, f"TOKEN COINS WE CAN BUY, {exl}")
if OWND:
    res[("TOKEN COINS WE CAN BUY, SELF-PROFITABLE", "the picked exit")] = test(FL & TOKC & REACH, OB, "TOKEN COINS WE CAN BUY, the picked exit, only self-profitable wallets", gate=True)
if OWND:
    print("\n   THE SAME, ONLY WALLETS THAT MADE MONEY THEMSELVES on the days before (their own realized result > 0; rule fixed Dec 2,"
          " after sss own):")
    for lab, uni in (("ALL COINS", FL.copy()), ("TOKEN COINS ONLY (qqq's kind)", FL & TOKC)):
        for exl, V in (("the picked exit", OB), ("qqq's exit", W4)):
            res[(lab + ", SELF-PROFITABLE", exl)] = test(uni, V, f"{lab}, {exl}, only self-profitable wallets", gate=True)
print("\nVERDICT (rules fixed before the run): " + "; ".join(
    f"{lab}, {exl}: " + (", ".join(f"top {N} {ok_}" for N, ok_ in v.items()) if v else "-")
    for (lab, exl), v in res.items()))

# ---- 3. the pick now: the rule that passed (token coins, ranked by the mean without the best coin, 10+ copies on 2+ days),
# on every scored day, the top 20; the running units marked
run = {}
for f in glob.glob(os.path.join(ETC, "long*.toml")):
    try: cf = tomllib.load(open(f, "rb"))
    except Exception: continue
    run[cf.get("copy_wallet")] = os.path.basename(f)[:-5]
act = set()
try:
    import subprocess
    for w, n in run.items():
        if subprocess.run(["systemctl", "is-active", "--quiet", "rugsnipe-" + n]).returncode == 0: act.add(w)
except Exception: pass
uni = FL & TOKC & REACH   # (Dec 2: only the token coins we can buy)
for exl, V in (("the picked exit", OB), ("qqq's exit", W4)):
    hist = collections.defaultdict(list); hd = collections.defaultdict(set); lastt = {}
    for i in np.flatnonzero(uni): hist[WAL[i]].append((DAY[i], V[i])); hd[WAL[i]].add(DAY[i]); lastt[WAL[i]] = max(lastt.get(WAL[i], 0), T[i])
    rk = sorted(((float(np.sort([x for _, x in v])[:-1].mean()), u) for u, v in hist.items() if len(v) >= 10 and len(hd[u]) >= 2), reverse=True)
    print(f"\n3. THE PICK NOW (token coins we can buy, {exl}, every scored day, ranked as in 2): the top 20 of {len(rk)} wallets, % a copy")
    print(f"   {'wallet':44s} {'copies':>6s} {'days':>4s} {'mean':>6s} {'w/o best':>8s} {'days up':>7s} {'own SOL':>8s}  last buy (UTC)")
    for k, (wob, u) in enumerate(rk[:20]):
        v = hist[u]; dd = collections.defaultdict(float)
        for d_, x in v: dd[d_] += x
        st = (" RUNNING " + run[u]) if u in act else (" (ran: " + run[u] + ", stopped)") if u in run else ""
        print(f"   {u:44s} {len(v):6d} {len(hd[u]):4d} {np.mean([x for _, x in v]):+6.1f} {wob:+8.1f} {sum(1 for z in dd.values() if z > 0):3d} of {len(dd):<2d} {sum(OWND.get(u, {}).values()):+8.1f} "
              f" {dt.datetime.fromtimestamp(lastt[u], dt.timezone.utc):%m-%d %H:%M}{st}")
