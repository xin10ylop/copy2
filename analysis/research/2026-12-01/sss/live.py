#!/usr/bin/env python3
# live.py (`sss live [HOURS] [unit ...]`): is a unit's live result normal, or is something wrong? (Dec 3; the owner: "for the new
# wallets added, what is the problem or what is happening is normal? only losses"). Reads the tape as it is now (the last HOURS,
# default 48), so it covers units started after the last sss. For each real closed trade of the unit:
#   our fill over its price (the bot's journal), the coin's best price in the 30 min after our buy and after our sale (over our
#   fill), the wallet's own result on the coin (its sales against its buys on the tape) and when it first sold;
#   the trade's kind: DEAD (the coin never reached 1.3x our fill: no exit wins), RAN AFTER (2x+ after our sale while we made under
#   +50%: our exit sold early), GAVE BACK (1.5x+ while we held, a loss in the end: our exit held too long), else NORMAL.
# Then the unit against its tape: its own rules on its slice of the last sss's copies (win rate, % a copy, the spread), and how
# likely its live count of wins and its SOL are if the tape is right (a run of losses that the tape makes likely is normal).
#   sudo /opt/rugsnipe/rvenv/bin/python -I live.py /var/lib/rugsnipe-screen/sss [HOURS] [/etc/rugsnipe] [/var/lib/rugsnipe-tape] [unit ...]
import collections, datetime as dt, glob, gzip, json, math, os, pickle, re, subprocess, sys, time, tomllib
import numpy as np

OUT = sys.argv[1]; H = float(sys.argv[2]) if len(sys.argv) > 2 else 48.0
ETC = sys.argv[3] if len(sys.argv) > 3 else "/etc/rugsnipe"; TAPE = sys.argv[4] if len(sys.argv) > 4 else "/var/lib/rugsnipe-tape"
ONLY = set(sys.argv[5:]); since = time.time() - H * 3600; HOLD = 1800
# (Dec 4, the owner: "how would our results have changed if 1.2 was from the start ... on the live trades"): WHATIF_TP=1.2 replays each
# real trade with that take profit (over its price, as the bot measures it) on the raw tape: the first trade at or over it after our
# buy and before the bot's own sale; our sale then fills at the next trade, valued over our real fill, the round trip charged. To show
# how far the tape's prices are from the chain's, each real sale is priced the same way at its own moment ("the tape at our sales").
WTP = float(os.environ.get("WHATIF_TP", 0) or 0); COST = 0.0064; WT = [0.0, 0.0, 0.0, 0, 0]   # live, tape at our sales, what-if, trades, changed


def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None


HYB = {}
try:
    for l in open(os.path.join(ETC, "hybrid-units")):
        f_ = l.split("#")[0].split()
        if f_: HYB[f_[0]] = (float(f_[1]) if len(f_) > 1 else 0.65, float(f_[2]) if len(f_) > 2 else 3.0)
except OSError: pass


def live_exit(cf, solcoin):
    se = solcoin and cf.get("sol_exits", False); g = lambda k, d: cf.get(("sol_" + k) if se else k, cf.get(k, d))
    tp = float(g("take_profit", 99.0)); tp = None if tp >= 50 else tp
    tm = int(g("max_hold_s", 1790)); tm = None if tm >= 1790 else tm
    st = int(g("stall_s", 0)) or None
    sp = list(g("sell_pressure", []) or []); ps = (tuple(int(x) for x in sp) + (5, 60, 30)[len(sp):]) if sp else None
    tr = cf.get("trail") or None; tr = tuple(tr) if tr else None
    fo = "always" if cf.get("follow_its_sell") else ((cf["follow_early_s"][0], cf["follow_early_s"][1], float(cf.get("follow_early_below", 1.5)))
                                                       if cf.get("follow_early_s") else None)
    sl = float(g("stop", 0.0)) or None   # (Dec 4: the bot's stop, a multiple of the price its buy left)
    return tp, tr, tm, st, ps, fo, sl


def replay(c, hyb, L):
    """the unit's rules on a saved copy (land.py's): the sale index"""
    tp, tr, tm, st, ps, fo, sl = L
    pr, ar, slr, nr = c["pr"], c["ar"], c["slr"], c["nr"]; end = nr - 1; prem = float(c.get("prem") or 1.0); d_ = c.get("dec") or {}
    pk = np.maximum.accumulate(pr); newhi = np.concatenate([[True], pk[1:] > pk[:-1]]); lasthi = np.maximum.accumulate(np.where(newhi, ar, -1e9))
    R = []
    if hyb:
        si = np.asarray(c.get("si", []), np.int64); sc = np.asarray(c.get("sc", []), float)
        if len(si) and len(sc) == len(si):
            pkf = pk[si] / prem; ka = first(pkf >= hyb[1]); kb = first(sc > hyb[0])
            if kb is not None and (ka is None or kb < ka): R.append(int(si[kb]))
    if tp is not None: R.append(first(pr >= tp))
    if sl is not None: R.append(first(pr <= sl))
    if tr is not None: R.append(first((pk >= tr[0]) & (pr <= (1 - tr[1]) * pk)))
    if tm is not None: R.append(first(ar >= tm))
    if st is not None: R.append(first((pk >= prem) & (ar - lasthi >= st)))
    if ps is not None:
        od = c.get("od")
        if od is not None and len(od) == nr:
            net = np.concatenate([[0], np.cumsum(od < 0) - np.cumsum(od > 0)]); lo = np.searchsorted(ar, ar - ps[1], side="left")
            R.append(first((net[1:] - net[lo] >= ps[0]) & (ar >= ps[2])))
        else: R.append(d_.get("press"))
    fi = d_.get("its")
    if fi is not None and fo is not None and (fo == "always" or (fo[0] <= ar[fi] < fo[1] and pr[fi] < fo[2])): R.append(fi)
    R = [x for x in R if x is not None]
    return min(int(np.searchsorted(slr, slr[min(R)] + 1, "left")), end) if R else end


def fills(unit):
    try: txt = subprocess.run(["journalctl", "-u", "rugsnipe-" + unit, "-o", "cat", "--no-pager", "-g", "long fill #", "--since", f"-{int(H) + 2}h"],
                              capture_output=True, text=True, timeout=600).stdout
    except Exception: return {}
    return {int(m.group(1)): 1 + float(m.group(2)) / 100 for m in re.finditer(r"long fill #(\d+) \S+ tokens \d+ paid .*?\(vs its price ([+-][\d.]+)%\)", txt)}


# ---- the units and their real closed trades in the window
CMD = {}
try:
    for x in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../2026-11-20/tape_screen/run_screen.sh")).read().split("RUNNING_UNITS=", 1)[1].split()[0].split(","):
        a, _, b = x.partition(":"); CMD[b] = a
except Exception: pass
UNITS = []
for f in sorted(glob.glob(os.path.join(ETC, "long*.toml"))):
    try: cf = tomllib.load(open(f, "rb"))
    except Exception: continue
    n = os.path.basename(f)[:-5]
    if ONLY and n not in ONLY and CMD.get(n) not in ONLY: continue
    if not cf.get("copy_wallet"): continue
    if not ONLY and subprocess.run(["systemctl", "is-active", "--quiet", "rugsnipe-" + n]).returncode != 0: continue
    T = []
    try:
        for l in open(os.path.join(cf.get("state_dir", f"/var/lib/rugsnipe-{n}"), "closed.jsonl")):
            try: p = json.loads(l)
            except Exception: continue
            if p.get("paper") or p.get("dropped") or not p.get("closed_ms") or p["closed_ms"] / 1000 < since: continue
            T.append(p)
    except OSError: pass
    UNITS.append(dict(n=n, cf=cf, w=cf["copy_wallet"], T=T, FX=fills(n) if T else {}))
WANT = {(u["w"], p["mint"]) for u in UNITS for p in u["T"]}; MINTS = {m for _, m in WANT}

# ---- the tape: every trade of those coins in the window
TR = collections.defaultdict(list)   # coin -> (ts, user, is_buy, tok, quote_amount)
for f in sorted(glob.glob(os.path.join(TAPE, "tape_*.jsonl*"))):
    try: h = dt.datetime.strptime(os.path.basename(f).split("_")[1], "%Y%m%d%H").replace(tzinfo=dt.timezone.utc).timestamp()
    except Exception: continue
    if h + 3600 < since - 3600: continue
    op = gzip.open if f.endswith(".gz") else open
    try:
        with op(f, "rt") as fh:
            for l in fh:
                a = l.find('"mint":')
                if a < 0: continue
                a = l.find('"', a + 7); m = l[a + 1:l.find('"', a + 1)]
                if m not in MINTS: continue
                try: r = json.loads(l)
                except Exception: continue
                if r.get("k") != "t" or not r.get("tok"): continue
                TR[m].append((r["ts"], r.get("user"), bool(r.get("is_buy")), float(r["tok"]), float(r.get("quote_amount") or 0)))
    except (EOFError, OSError): pass
for m in TR: TR[m].sort(key=lambda x: x[0])

# ---- the tape's view of each unit (its rules on its slice of the last sss's copies)
try:
    with open(os.path.join(OUT, "copies.pkl"), "rb") as f_: S = pickle.load(f_)
    STAKE = S["stake"]; CC = collections.defaultdict(list)
    UW = {u["w"] for u in UNITS}
    for c in S["copies"]:
        if c.get("wallet") in UW and "pr" in c and not c.get("refused"): CC[c["wallet"]].append(c)
    del S
except Exception: CC = {}; STAKE = 1.0


def c_sol(p):
    return p.get("quote_mint") in ("11111111111111111111111111111111", "So11111111111111111111111111111111111111112")


def binom_le(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


print(f"LIVE TRADES OF THE LAST {H:g} h AGAINST THE TAPE ({TAPE}): what the coins did, what the wallet did, what our exit did; "
      f"then whether the unit's result is normal for what its tape promised (its rules on its slice of {OUT}).")
for u in UNITS:
    n, cf, w, FX = u["n"], u["cf"], u["w"], u["FX"]; hyb = HYB.get(n); fl = float(cf.get("min_sol", 0.5))
    cs, ct = bool(cf.get("copy_sol_coins", False)), bool(cf.get("copy_token_coins", True))
    rows = []
    for p in sorted(u["T"], key=lambda p: p["closed_ms"]):
        st_ = (p.get("stake_lamports") or 0) / 1e9 or float(cf.get("stake_sol", 0.25)); net = (p.get("net_lamports") or 0) / 1e9
        seen = (p.get("seen_ms") or 0) / 1000; te = (p.get("sell_sent_ms") or p["closed_ms"]) / 1000
        itp = (p.get("its_quote_in") or 0) / max(1, p.get("its_tokens") or 1)          # its price, quote per raw token
        fx = FX.get(p.get("id")); X = TR.get(p["mint"], [])
        aft = [(t, q / k) for t, us, b, k, q in X if seen - 2 <= t <= seen + HOLD and k > 0 and q > 0]
        if not fx and aft and itp: fx = aft[0][1] / itp                                 # (no fill line: the tape's first price)
        our = itp * (fx or 1.0)
        mx = max((x for _, x in aft), default=float("nan")) / our if our else float("nan")
        mxa = max((x for t, x in aft if t >= te), default=float("nan")) / our if our else float("nan")
        mxh = max((x for t, x in aft if t < te), default=float("nan")) / our if our else float("nan")
        # its own result on the coin: its buys and sales in the window from its buy on
        qi = ti = qo = to = 0.0; s1 = None
        for t, us, b, k, q in X:
            if us != w or t < seen - 60: continue
            if b: qi += q; ti += k
            else:
                qo += q; to += k
                if s1 is None: s1 = t - seen
        own = (qo / (qi * min(1.0, to / ti)) - 1) * 100 if ti and to and qi else float("nan")
        # the live sell-pressure rule on the raw tape (the other traders' sales over their buys in the window; its wallet left out,
        # ours too as far as the tape tells: our buy and sale are the trades at our buy and sale moments): when it would fire, and
        # the count at the moment the bot sold
        sp = list((cf.get("sol_sell_pressure") if c_sol(p) and cf.get("sol_exits") else None) or cf.get("sell_pressure") or [])
        pf = pn = None
        if len(sp) == 3:
            oth = [(t, -1 if b else 1) for t, us, b, k, q in X if us != w and seen <= t <= seen + HOLD]
            for i, (t, _) in enumerate(oth):
                if t - seen < sp[2]: continue
                if sum(v for t2, v in oth[:i + 1] if t - t2 <= sp[1]) >= sp[0]: pf = t - seen; break
            pn = sum(v for t2, v in oth if te - sp[1] <= t2 <= te)
        # (the what-if: the trades after our buy, as prices over its price)
        wl = wt = wa = None
        if WTP and itp and fx:
            px = [(t, q / k / itp) for t, us, b, k, q in X if seen <= t <= seen + HOLD and k > 0 and q > 0]
            a_ = next((i for i, (t, x) in enumerate(px) if t >= te), None)
            if a_ is not None:
                vt_ = lambda i: st_ * (px[min(i, len(px) - 1)][1] / fx) - st_ - COST
                wt = vt_(a_)                                         # the tape at our real sale: the first trade from its moment on
                h_ = next((i for i, (t, x) in enumerate(px[:a_]) if x >= WTP), None)
                wa = vt_(h_ + 1) if h_ is not None else wt           # the what-if: its take profit first (sold at the next trade), else the same sale
                wl = net; WT[0] += wl; WT[1] += wt; WT[2] += wa; WT[3] += 1; WT[4] += h_ is not None
        kind = ("DEAD" if mx < 1.3 else "RAN AFTER" if mxa >= 2.0 and net / st_ < 0.5 else "GAVE BACK" if mxh >= 1.5 and net < 0 else "NORMAL") \
            if mx == mx else "NO TAPE"
        rows.append(dict(wl=wl, wt=wt, wa=wa, t=seen, mint=p["mint"], net=net, st=st_, pct=net / st_ * 100, why=str(p.get("reason") or "?"), hold=te - seen,
                         fx=fx, mx=mx, mxh=mxh, mxa=mxa, own=own, s1=s1, kind=kind, sold=to >= 0.95 * ti if ti else False, pf=pf, pn=pn))
    print(f"\n   {CMD.get(n, '')} {n} ({w[:8]}, {float(cf.get('stake_sol', 0.25)):g} SOL a copy, its {'token and SOL' if cs and ct else 'SOL' if cs else 'token'} "
          f"coins of {fl:g}+ SOL, hybrid {'%g under %gx' % hyb if hyb else 'off'})")
    if not rows: print("      no real trade closed in the window"); continue
    won = sum(r["net"] > 0 for r in rows); tot = sum(r["net"] for r in rows)
    ow = [r["own"] for r in rows if r["own"] == r["own"]]
    print(f"      LIVE: {len(rows)} trades, {won} won, {tot:+.4f} SOL, {np.mean([r['pct'] for r in rows]):+.1f}% a copy; our fill median "
          f"{np.nanmedian([r['fx'] or np.nan for r in rows]):.3f}x its price; the wallet itself on these coins: {sum(x > 0 for x in ow)} of {len(ow)} "
          f"sold won, {np.mean(ow) if ow else float('nan'):+.1f}% (its median first sale {np.nanmedian([r['s1'] if r['s1'] is not None else np.nan for r in rows]):.0f} s "
          f"after its buy, ours {np.median([r['hold'] for r in rows]):.0f} s)")
    if WTP:
        q_ = [r for r in rows if r["wa"] is not None]
        if q_: print(f"      WHAT IF TAKE PROFIT {WTP:g}x (over its price) on these {len(q_)} trades: live {sum(r['wl'] for r in q_):+.4f} SOL; the tape "
                     f"at our own sales {sum(r['wt'] for r in q_):+.4f} (how far the tape is from the chain); with {WTP:g}x {sum(r['wa'] for r in q_):+.4f} "
                     f"({sum(r['wa'] != r['wt'] for r in q_)} trades sold earlier)")
    pz = [r for r in rows if r["why"] == "sell_pressure"]
    if pz:
        print(f"      SELL PRESSURE: the bot sold on it {len(pz)} times; on the raw tape the same rule fires on {sum(r['pf'] is not None for r in pz)} "
              f"of them, within 10 s of the bot on {sum(r['pf'] is not None and abs(r['pf'] - r['hold']) <= 10 for r in pz)}; the raw tape's count "
              f"when the bot sold, median {np.median([r['pn'] for r in pz]):+.0f} (the rule needs {(list(cf.get('sell_pressure') or []) or ['?'])[0]})")
    k_ = collections.Counter(r["kind"] for r in rows)
    print(f"      the coins: " + ", ".join(f"{k} {v}" for k, v in k_.most_common()) + f"   (DEAD = never 1.3x our fill: no exit wins; "
          f"RAN AFTER = 2x+ after our sale; GAVE BACK = 1.5x+ while held, then a loss)")
    # the tape's promise
    vals = []
    for c in CC.get(w, []):
        if c["sol"] < fl - 1e-9: continue
        sc_ = c.get("solcoin")
        if sc_ is None or not (cs if sc_ else ct): continue
        vals.append(float(c["vr"][replay(c, hyb, live_exit(cf, bool(sc_)))]) / STAKE)
    bad_ps = (cf.get("sell_pressure") or cf.get("sol_sell_pressure")) and CC.get(w) and not any(
        "od" in c or "press" in (c.get("dec") or {}) for c in CC[w][:200])
    if bad_ps: print("      THE TAPE: its copies were saved before sss recorded sell pressure: its rules cannot be replayed (run sss)")
    elif len(vals) >= 20:
        v = np.array(vals); pw = float(np.mean(v > 0)); mu = float(v.mean()); sd = float(v.std())
        st = float(cf.get("stake_sol", 0.25)); nn = len(rows)
        pk = binom_le(won, nn, pw); z = (tot - nn * mu * st) / (sd * st * math.sqrt(nn))
        print(f"      THE TAPE for its rules on its slice ({len(v)} copies): {pw * 100:.0f}% won, {mu * 100:+.1f}% a copy, without the best 2% "
              f"{np.sort(v)[:-max(1, round(0.02 * len(v)))].mean() * 100:+.1f}%; {pw * 100:.0f}% of copies win, so {won} or fewer wins in {nn} happens "
              f"{pk * 100:.0f}% of the time; {nn} copies expect {nn * mu * st:+.3f} SOL, give or take {sd * st * math.sqrt(nn):.3f} (live {tot:+.4f}, "
              f"{z:+.1f} spreads)  -> {'NORMAL for its tape' if pk >= 0.05 and z > -2 else 'NOT NORMAL: worse than its tape allows'}")
    else: print(f"      THE TAPE: {len(vals)} copies of its slice in the last sss: too few to say what is normal")
    print(f"      {'bought (UTC)':12s} {'coin':8s} {'fill':>6s} | {'our exit':13s} {'held':>5s} {'SOL':>8s} {'%':>6s} | {'best held':>9s} {'best after':>10s} | "
          f"{'wallet':>7s} {'its 1st sale':>12s} | {'kind':9s} | sell pressure on the raw tape: fires at / net count when the bot sold")
    for r in rows:
        print(f"      {dt.datetime.fromtimestamp(r['t'], dt.timezone.utc):%m-%d %H:%M}  {r['mint'][:8]} {(r['fx'] or float('nan')):6.3f} | "
              f"{r['why'][:13]:13s} {r['hold']:5.0f} {r['net']:+8.4f} {r['pct']:+6.1f} | {r['mxh']:8.2f}x {r['mxa']:9.2f}x | "
              f"{r['own']:+6.1f}% {('%.0f s' % r['s1']) if r['s1'] is not None else 'held':>12s} | {r['kind']:9s} | "
              + ("" if r["pn"] is None else f"{('%.0f s' % r['pf']) if r['pf'] is not None else 'never':>7s} / {r['pn']:+d}"))

if WTP and WT[3]:
    print(f"\nWHAT IF TAKE PROFIT {WTP:g}x, ALL THE UNITS ABOVE: {WT[3]} real trades; live {WT[0]:+.4f} SOL; the tape at our own sales {WT[1]:+.4f}; "
          f"with {WTP:g}x {WT[2]:+.4f} ({WT[4]} sold earlier). Read the what-if against the tape at our own sales (same pricing), not against "
          f"live: their gap is how far the tape's prices are from the chain's. Not counted: a copy sold earlier frees its unit for a buy it skipped.")
