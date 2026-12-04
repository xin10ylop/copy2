#!/usr/bin/env python3
# qqqtrades.py (`sss qqq trades`; Dec 5, the owner: "analyze every single QQQ trade ... then you fix the tape. When the tape produces
# exactly what the live trades on QQQ produce, then we are ready to search"). Every real qqq trade, one line, from the box's export
# (sss qqq export: qqq's book + the raw tape of its coins; no tape read here, seconds):
#   LIVE   what the bot did: where our buy landed after wallet 4's (slot, trades in between), the market's price over the price its
#          buy left when we filled, why and when it sold, the result on the curve (gross) and after every fee (net, the book's).
#   ENG    THE BOT'S OWN RULES REPLAYED ON THE RAW TAPE from our real fill (engine.rs / pos.rs, line for line: the price without our
#          tokens, the high since our fill, stall and timer on the clock, sell pressure of the others since our fill, its early sale,
#          the trail), our sale filled on the state the decision saw (A) or after the next slot's first trade (B, as the tests fill).
#   TEST   the copy as every wallet test values it (units.py + rolling.py): bought at the END of its slot, the rules checked only at
#          trades from the first trade after its slot, the sale after the next slot's first trade.
# Then the totals (live against ENG A / B against TEST, by exit reason): the gap that has to close before any wallet search is
# trusted; whether the taken buys differ from wallet 4's other qualifying buys; and HOW WALLET 4 TRADES.
#   sudo /opt/rugsnipe/rvenv/bin/python -I qqqtrades.py /var/lib/rugsnipe-screen/qqqexport/out
import collections, csv, datetime as dt, glob, gzip, json, math, os, sys
import numpy as np
import warnings; warnings.simplefilter("ignore")

X = sys.argv[1]; E_ = os.environ.get
W4 = "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
SYM = {"3NZ9JMVB": "WBTC", "pumpCmXq": "PUMP", "SPCXxcqX": "SPCX", "TTWofwAg": "TTWO", "he1iusmf": "hSOL", "Xsc9qvGR": "NVDAx", "EPjFWdd5": "USDC",
       "98kfF7rm": "PAID", "11111111": "SOL", "So111111": "SOL"}
TP, HOLD, STALL, PRESS, EARLY, EARLY_PX, TRAIL = 4.0, 600, 180, (5, 60, 30), (30, 290), 1.5, (1.5, 0.4)
HYB = (1796118540, 1796139660)   # the hybrid on qqq: Dec 1 09:49 - 15:41 UTC
utc = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc)
num = lambda s: float(s) if s not in ("", "None", None) else 0.0

# ---- the export
COIN = {}
with gzip.open(os.path.join(X, "tape_coins.jsonl.gz"), "rt") as fh:
    for l in fh:
        c = json.loads(l); COIN[c["coin"]] = c
MINT = {c["mint"]: i for i, c in COIN.items()}
RAW = collections.defaultdict(list)
with gzip.open(os.path.join(X, "tape_trades.csv.gz"), "rt") as fh:
    rd = csv.reader(fh); next(rd)
    for r in rd:
        if len(r) < 14: continue
        RAW[int(r[0])].append(r)
BOOK = []
for f in sorted(glob.glob(os.path.join(X, "qqq", "closed*.jsonl"))):
    for l in open(f):
        try: p = json.loads(l)
        except Exception: continue
        if not p.get("paper") and p.get("buy_sig") and p.get("closed_ms"): BOOK.append(p)
BOOK.sort(key=lambda p: p.get("seen_ms") or 0)
seen_ids = set(); BOOK = [p for p in BOOK if not ((p.get("id"), p.get("buy_sig")) in seen_ids or seen_ids.add((p.get("id"), p.get("buy_sig"))))]


class Coin:
    """a coin's raw tape, in arrival order; vt0 = the curve's token reserve WITHOUT our own tokens (as the bot's price reads it)"""
    def __init__(s, i):
        R = RAW.get(i, []); s.n = len(R)
        s.slot = np.array([int(num(r[2])) for r in R], np.int64); s.ts = np.array([num(r[3]) for r in R]); s.buy = np.array([r[4] == "1" for r in R], bool)
        s.user = [r[5] for r in R]; s.qa = np.array([num(r[6]) for r in R]); s.tok = np.array([num(r[7]) for r in R])
        s.vt = np.array([num(r[8]) for r in R]); s.vq = np.array([num(r[9]) for r in R]); s.sig = [r[13] for r in R]
        fee = np.array([num(r[11]) + num(r[12]) for r in R]); bps = np.array([num(r[10]) for r in R])
        with np.errstate(all="ignore"): fr = np.where(s.qa > 0, fee / np.where(s.qa > 0, s.qa, 1), bps / 1e4)
        fr = fr[(fr > 0) & (fr < 0.1)]; s.f = float(np.median(fr)) if len(fr) else 0.0125
        s.isW = np.array([u == "W" for u in s.user], bool); s.isB = np.array([u == "B" for u in s.user], bool)
        ours = np.cumsum(np.where(s.isB, np.where(s.buy, s.tok, -s.tok), 0.0)); s.ours = np.maximum(ours, 0.0)
        s.vt0 = s.vt + s.ours; s.K = s.vt * s.vq; s.oth = ~s.isW & ~s.isB

    def px(s, vref): return (vref / np.where(s.vt0 > 0, s.vt0, np.nan)) ** 2

    def sellq(s, k, H):   # quote out (before the fee) for H tokens sold on the state after trade k, the curve holding H fewer than without us
        v0 = s.vt0[k]
        return s.K[k] / (v0 - H) - s.K[k] / v0 if v0 > H > 0 else 0.0

    def buyt(s, k, q):    # tokens for q quote (net of the fee) on the state after trade k without us
        v0 = s.vt0[k]
        return v0 - s.K[k] / (s.K[k] / v0 + q) if v0 > 0 and q > 0 else 0.0


CACHE = {}
def coin(i):
    if i not in CACHE: CACHE[i] = Coin(i)
    return CACHE[i]


def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None


def engine(c, iw, ifill, vref, trail):
    """the bot's rules from our fill (trade ifill): (reason, the trade the decision saw, the decision's time, decided on the clock)"""
    tW = c.ts[iw]; px = c.px(vref); hi = 0.0; hi_t = c.ts[ifill]; entry = px[ifill]; flow = collections.deque(); net = 0; last = None
    for k in range(ifill + 1, c.n):
        t = c.ts[k]
        Tt = tW + HOLD; Ts = hi_t + STALL if (STALL and hi >= entry) else math.inf; T = min(Tt, Ts)
        if T < t: return ("time" if Tt <= Ts else "stall"), k - 1, T, True
        p = px[k]
        if p > hi: hi = p; hi_t = t
        if c.oth[k]:   # (the others' trades since our fill; the window: PRESS[1] s up to their latest trade)
            sl = not c.buy[k]; flow.append((t, sl)); net += 1 if sl else -1; last = t
            while flow and last - flow[0][0] > PRESS[1]: net -= 1 if flow.popleft()[1] else -1
        if c.isW[k] and not c.buy[k] and EARLY[0] <= t - tW < EARLY[1] and p < EARLY_PX: return "its_sell", k, t, False
        if p >= TP: return "take_profit", k, t, False
        if t - tW >= HOLD: return "time", k, t, False
        if last is not None and last - tW >= PRESS[2] and net >= PRESS[0]: return "sell_pressure", k, t, False
        if STALL and hi >= entry and t - hi_t >= STALL: return "stall", k, t, False
        if trail and hi >= TRAIL[0] and p <= hi * (1 - TRAIL[1]): return "trail", k, t, False
    T = min(tW + HOLD, hi_t + STALL if hi >= entry else math.inf)
    return ("time" if T == tW + HOLD else "stall") if T < math.inf and c.n else "end", c.n - 1, max(T, c.ts[-1]) if T < math.inf else c.ts[-1], True


def after(c, k, timed, T):
    """the tests' fill: the first trade a slot after the decision's trade (a clock decision: the next trade)"""
    if timed: j = first(c.ts > T - 1e-9) if k + 1 < c.n else None; return min(k + 1, c.n - 1) if j is None else max(j, min(k + 1, c.n - 1))
    j = int(np.searchsorted(c.slot, c.slot[k] + 1, "left")); return min(j, c.n - 1)


def test(c, iw, vref, trail):
    """the wallet tests' copy (rolling.py sale(), qqq's tuple): from the first trade after its slot, rules at trades only"""
    e = first(c.slot > c.slot[iw])
    if e is None or c.n - e < 2: return None
    px = c.px(vref); pr = px[e:]; ar = c.ts[e:] - c.ts[iw]; slr = c.slot[e:] - c.slot[e]; nr = c.n - e; end = nr - 1; prem = float(px[e - 1])
    ex = lambda i: 10 ** 9 if i is None else min(int(np.searchsorted(slr, slr[i] + 1, "left")), end)
    pk = np.maximum.accumulate(pr); newhi = np.concatenate([[True], pk[1:] > pk[:-1]]); lasthi = np.maximum.accumulate(np.where(newhi, ar, -1e9))
    od = np.where(c.oth[e:], np.where(c.buy[e:], 1, -1), 0)
    net = np.concatenate([[0], np.cumsum(od < 0) - np.cumsum(od > 0)]); lo = np.searchsorted(ar, ar - PRESS[1], side="left")
    R = {"take_profit": ex(first(pr >= TP)), "time": ex(first(ar >= HOLD)), "stall": ex(first((pk >= prem) & (ar - lasthi >= STALL))),
         "sell_pressure": ex(first((net[1:] - net[lo] >= PRESS[0]) & (ar >= PRESS[2]))), "end": end}
    if trail: R["trail"] = ex(first((pk >= TRAIL[0]) & (pr <= (1 - TRAIL[1]) * pk)))
    fi = first(c.isW[e:] & ~c.buy[e:])
    if fi is not None and EARLY[0] <= ar[fi] < EARLY[1] and pr[fi] < EARLY_PX: R["its_sell"] = ex(fi)
    why = min(R, key=R.get); return why, e + R[why], e - 1, prem


# ---- every real trade
first_trail = min((p["seen_ms"] / 1000 for p in BOOK if str(p.get("reason")) == "trail"), default=None)
TRAIL_SINCE = float(E_("TRAIL_SINCE", first_trail - 86400 if first_trail else 1795910400))
ROWS = []; NOTAPE = []; TAKEN = set()
for p in BOOK:
    seen = p["seen_ms"] / 1000; i = MINT.get(p["mint"]); c = coin(i) if i is not None else None
    if c is None or not c.n: NOTAPE.append(p); continue
    iw = next((k for k in range(c.n) if c.isW[k] and c.sig[k] == p.get("its_sig")), None)
    if iw is None:
        cand = [k for k in range(c.n) if c.isW[k] and c.buy[k] and abs(c.ts[k] - seen) <= 6]
        iw = min(cand, key=lambda k: abs(c.ts[k] - seen)) if cand else None
    ib = next((k for k in range(c.n) if c.isB[k] and c.sig[k] == p.get("buy_sig")), None)
    if iw is None or ib is None: NOTAPE.append(p); continue
    TAKEN.add((i, iw))
    ss = set(p.get("sell_sigs") or []); isell = [k for k in range(c.n) if c.isB[k] and not c.buy[k] and k > ib and c.sig[k] in ss]
    vref = float(p.get("vt_ref") or 0) or float(c.vt0[iw]); px = c.px(vref); f = c.f; H = float(c.tok[ib])
    cost = c.qa[ib] * (1 + f); got = sum(c.qa[k] * (1 - f) for k in isell)
    stake = (p.get("stake_lamports") or 0) / 1e9; net = (p.get("net_lamports") or 0) / 1e9
    trail = seen >= TRAIL_SINCE
    r = dict(p=p, c=c, i=i, iw=iw, ib=ib, seen=seen, stake=stake, net=net, its=(p.get("its_lamports") or 0) / 1e9, sym=SYM.get((p.get("quote_mint") or "")[:8], (p.get("quote_mint") or "?")[:4]),
             dslot=int(c.slot[ib] - c.slot[iw]), between=int(ib - iw - 1), prem=float(px[ib]) if ib > 0 else 1.0, premref=abs(float(c.vt0[iw]) / vref - 1) if vref else 9,
             liveg=(got / cost - 1) if isell and cost > 0 else None, reason=str(p.get("reason") or "?"), lsec=((p.get("sell_sent_ms") or p["closed_ms"]) / 1000 - seen),
             hyb=HYB[0] <= seen < HYB[1], off=seen - float(c.ts[iw]), nsell=len(isell))
    # the valuation itself: the curve's formula on the state just before our real sale against what the sale really got
    if len(isell) == 1 and isell[0] > 0: r["valchk"] = c.sellq(isell[0] - 1, H) / c.qa[isell[0]] - 1 if c.qa[isell[0]] > 0 else None
    r["sale_dslot"] = int(c.slot[isell[0]] - c.slot[max(k for k in range(isell[0]) if not c.isB[k])]) if isell and isell[0] > 0 else None
    why, k, T, timed = engine(c, iw, ib, vref, trail)
    r["e_why"] = why; r["e_sec"] = T - c.ts[iw]; r["eA"] = c.sellq(k, H) * (1 - f) / cost - 1 if cost > 0 else None
    kb = after(c, k, timed, T); r["eB"] = c.sellq(kb, H) * (1 - f) / cost - 1 if cost > 0 else None
    tt = test(c, iw, vref, trail)
    if tt:
        twhy, ti, te, tprem = tt; Ht = c.buyt(te, cost / (1 + f))
        r.update(t_why=twhy, t_sec=float(c.ts[ti] - c.ts[iw]), t_prem=tprem, tT=c.sellq(ti, Ht) * (1 - f) / cost - 1 if cost > 0 and Ht > 0 else None)
    ws = first(c.isW[iw + 1:] & ~c.buy[iw + 1:]); r["w_sec"] = float(c.ts[iw + 1 + ws] - c.ts[iw]) if ws is not None else None
    r["w_px"] = float(px[iw + 1 + ws]) if ws is not None else None
    m600 = (c.ts > c.ts[iw]) & (c.ts <= c.ts[iw] + 600); r["pk600"] = float(np.nanmax(px[m600])) if m600.any() else 1.0
    m1800 = (c.ts > c.ts[iw]) & (c.ts <= c.ts[iw] + 1800); r["pk1800"] = float(np.nanmax(px[m1800])) if m1800.any() else 1.0
    ROWS.append(r)

pc = lambda v: "    n/a" if v is None or v != v else f"{v * 100:+7.1f}"
SH = {"take_profit": "tp", "sell_pressure": "press", "its_sell": "its", "time": "time", "stall": "stall", "trail": "trail", "hybrid": "hybrid", "complete": "compl", "manual": "manual", "end": "end", "stop": "stop"}
print(f"EVERY REAL QQQ TRADE AGAINST THE RAW TAPE: {len(BOOK)} real closed trades in qqq's book, {len(ROWS)} on the tape "
      f"({len(NOTAPE)} not: before the tape's first day, Nov 21 13:59 UTC, or its buy not found). Results in % of what the buy cost on the curve "
      f"(gross: the curve's fee in, the transaction fees and tips out; 'net' = the book's SOL after everything). The trail from "
      f"{utc(TRAIL_SINCE):%b %d %H:%M} UTC on. Times UTC.")
print(f"\n   {'#':>4s} {'when':11s} {'coin':8s} {'in':5s} {'its':>5s} {'our':>4s} {'land':>5s} {'prem':>5s} | {'LIVE why':8s} {'s':>5s} {'gross%':>7s} {'net SOL':>8s} | "
      f"{'ENG why':8s} {'s':>5s} {'A %':>7s} {'B %':>7s} | {'TEST why':8s} {'s':>5s} {'prem':>5s} {'%':>7s} | {'its sale':>9s} {'pk 10m':>6s} {'pk 30m':>6s}")
for r in ROWS:
    p = r["p"]; land = f"+{r['dslot']}/{r['between']}"
    ws = f"{r['w_sec']:4.0f}s {r['w_px']:.2f}" if r["w_sec"] is not None else "     none"
    print(f"   {p.get('id', 0):4d} {utc(r['seen']):%m-%d %H:%M} {p['mint'][:8]} {r['sym']:5s} {r['its']:5.2f} {r['stake']:4.2f} {land:>5s} {r['prem']:5.2f} | "
          f"{SH.get(r['reason'], r['reason'][:8]):8s} {r['lsec']:5.0f} {pc(r['liveg'])} {r['net']:+8.4f} | {SH.get(r['e_why'], r['e_why']):8s} {r['e_sec']:5.0f} {pc(r['eA'])} {pc(r['eB'])} | "
          f"{SH.get(r.get('t_why'), '-'):8s} {r.get('t_sec', 0):5.0f} {r.get('t_prem', 0):5.2f} {pc(r.get('tT'))} | {ws:>9s} {r['pk600']:6.2f} {r['pk1800']:6.2f}"
          + ("  HYBRID WINDOW" if r["hyb"] else "") + ("" if r["premref"] < 0.002 else f"  (tape's state after its buy differs from the bot's by {r['premref'] * 100:.1f}%)"))
print("   land = our buy's slot after its slot / the other trades between its buy and ours; prem = the market's price over the price its buy "
      "left when we filled (TEST: at the end of its slot); its sale = wallet 4's first sale after this buy, seconds and price; pk = the coin's "
      "highest price over the price its buy left within 10 / 30 min.")

# ---- the totals
OK = [r for r in ROWS if r["liveg"] is not None and r["eA"] is not None and r.get("tT") is not None and r["reason"] not in ("hybrid", "manual", "complete")]
S = lambda L, k: sum((r[k] or 0) * r["stake"] for r in L)
print(f"\nTHE TOTALS, SOL at each trade's real stake ({len(OK)} trades with a tape replay; hybrid, manual and graduated exits left out: {len(ROWS) - len(OK)}):")
print(f"   {'':24s} {'trades':>6s} {'live net':>9s} {'live gross':>10s} {'ENG A':>8s} {'ENG B':>8s} {'TEST':>8s} | {'ENG = live reason':>17s} {'TEST = live':>11s}")


def tot(lab, L):
    if not L: return
    same = sum(r["e_why"] == r["reason"] for r in L); tsame = sum(r.get("t_why") == r["reason"] for r in L)
    print(f"   {lab:24s} {len(L):6d} {sum(r['net'] for r in L):+9.3f} {S(L, 'liveg'):+10.3f} {S(L, 'eA'):+8.3f} {S(L, 'eB'):+8.3f} {S(L, 'tT'):+8.3f} | {same:10d} of {len(L):3d} {tsame:7d}")


tot("all", OK)
for why in sorted({r["reason"] for r in OK}, key=lambda w: -sum(1 for r in OK if r["reason"] == w)): tot(f"live exit: {why}", [r for r in OK if r["reason"] == why])
d_ = sorted(r["seen"] for r in OK)
if d_:
    mid = d_[len(d_) // 2]; tot("first half of trades", [r for r in OK if r["seen"] < mid]); tot("second half", [r for r in OK if r["seen"] >= mid])
ov = [S([r], "liveg") - r["net"] for r in OK]; vc = [abs(r["valchk"]) for r in ROWS if r.get("valchk") is not None]
ls = collections.Counter(r["dslot"] for r in ROWS); sd = collections.Counter(r["sale_dslot"] for r in ROWS if r["sale_dslot"] is not None)
dd = [abs(r["e_sec"] - r["lsec"]) for r in OK if r["e_why"] == r["reason"]]
print(f"\n   CHECKS: the curve's formula against what our real sales got: median off {np.median(vc) * 100 if vc else float('nan'):.2f}%, worst {max(vc) * 100 if vc else float('nan'):.1f}% "
      f"({len(vc)} sales) | fees and tips a trade (live gross - net): median {np.median(ov) if ov else float('nan'):.4f} SOL, 10-90% {np.quantile(ov, .1) if ov else 0:.4f} .. {np.quantile(ov, .9) if ov else 0:.4f} | "
      f"the bot's clock - the tape's at its buy: median {np.median([r['off'] for r in ROWS]) if ROWS else 0:+.1f} s | our buy landed at its slot "
      + ", ".join(f"+{k}: {v}" for k, v in sorted(ls.items())) + " | our sale landed slots after the last trade before it "
      + ", ".join(f"+{k}: {v}" for k, v in sorted(sd.items())[:6]) + f" | where ENG and live sold on the same rule: median {np.median(dd) if dd else float('nan'):.0f} s apart, "
      f"within 3 s on {sum(x <= 3 for x in dd)} of {len(dd)}")
ED = sorted(OK, key=lambda r: -abs(((r["eA"] or 0) - r["liveg"]) * r["stake"]))[:12]
print("   THE 12 TRADES WHERE ENG A IS FURTHEST FROM LIVE (SOL): " + "; ".join(
    f"#{r['p'].get('id')} live {SH.get(r['reason'], r['reason'])} {r['lsec']:.0f}s {r['liveg'] * 100:+.0f}% / eng {SH.get(r['e_why'], r['e_why'])} {r['e_sec']:.0f}s {r['eA'] * 100:+.0f}%" for r in ED))

# ---- the buys qqq did not take (wallet 4's token buys as big as the smallest qqq took), valued as the tests do and by the bot's rules
print("\nWALLET 4'S QUALIFYING BUYS THAT QQQ DID NOT TAKE against those it took, one method for both (bought after the next slot's first trade, "
      "the bot's rules, the sale on the state the decision saw; % of the buy, no transaction fees):")
RATE = {}
for r in ROWS:   # (a quote unit's SOL value, from qqq's own fills: stake / quote paid)
    c = r["c"]; q = c.qa[r["ib"]] * (1 + c.f)
    if q > 0 and r["stake"] > 0: RATE.setdefault(r["p"].get("quote_mint"), []).append(r["stake"] / q)
RATE = {k: float(np.median(v)) for k, v in RATE.items()}
G = collections.defaultdict(list); MINSOL = 1.3
for i, cinfo in COIN.items():
    qm = cinfo.get("quote_mint"); rt = RATE.get(qm)
    if cinfo.get("kind") != "token" or rt is None: continue
    c = coin(i)
    if c.n < 5: continue
    for iw in np.flatnonzero(c.isW & c.buy):
        iw = int(iw); val = c.qa[iw] * rt
        if val < MINSOL * 0.97: continue
        e = first(c.slot > c.slot[iw])
        if e is None or c.n - e < 2: continue
        vref = float(c.vt0[iw]); q = 0.5 / rt / (1 + c.f); H = c.buyt(e, q)
        if H <= 0: continue
        why, k, T, timed = engine(c, iw, e, vref, c.ts[iw] >= TRAIL_SINCE)
        g = c.sellq(k, H) * (1 - c.f) / (q * (1 + c.f)) - 1
        G[(i, iw) in TAKEN].append((float(c.ts[iw]), g, why, float(c.px(vref)[e])))
for tk, lab in ((True, "taken by qqq"), (False, "not taken")):
    L = sorted(G.get(tk, []))
    if not L: print(f"   {lab}: none"); continue
    h = len(L) // 2; a = [x[1] for x in L]; s = sorted(a)
    print(f"   {lab:13s} {len(L):4d} buys | mean {np.mean(a) * 100:+6.1f}% a copy, median {np.median(a) * 100:+6.1f}%, without the best 5 {np.mean(s[:-5]) * 100 if len(s) > 5 else 0:+6.1f}% | "
          f"first half {np.mean(a[:h]) * 100:+6.1f}%, second {np.mean(a[h:]) * 100:+6.1f}% | landed over 1.5x its price {sum(x[3] > 1.5 for x in L)} | exits: "
          + ", ".join(f"{SH.get(w, w)} {n}" for w, n in collections.Counter(x[2] for x in L).most_common()))

# ---- how wallet 4 trades
print("\nHOW WALLET 4 TRADES (the tape, its TOKEN coins; a 'round' = its buys of one coin up to its last sale):")
B = []; holds = []; first_sell = []; pnl = []; ages = []; nbuys = []; sizes = []; qmix = collections.Counter(); rebuy = 0; never = 0; rank = []; pk = []
days = set()
for i, cinfo in COIN.items():
    if cinfo.get("kind") != "token": continue
    c = coin(i); wb = np.flatnonzero(c.isW & c.buy); wsell = np.flatnonzero(c.isW & ~c.buy)
    if not len(wb): continue
    rt = RATE.get(cinfo.get("quote_mint")); k0 = int(wb[0]); t0 = c.ts[k0]; days.add(int(t0 // 86400))
    qmix[SYM.get((cinfo.get("quote_mint") or "")[:8], (cinfo.get("quote_mint") or "?")[:4])] += 1
    nbuys.append(len(wb)); rebuy += len(wb) > 1
    if rt: sizes += [float(c.qa[k] * rt) for k in wb]
    cr = (cinfo.get("create") or {}).get("ts")
    if cr: ages.append(t0 - float(cr))
    rank.append(int(np.sum(c.buy[:k0] & ~c.isB[:k0])))
    spent = float(np.sum(c.qa[wb]) * (1 + c.f)); got = float(np.sum(c.qa[wsell]) * (1 - c.f))
    if len(wsell):
        first_sell.append(float(c.ts[wsell[0]] - t0)); holds.append(float(c.ts[wsell[-1]] - t0))
        if spent > 0: pnl.append((got / spent - 1, spent * (rt or 0), (got - spent) * (rt or 0)))
    else: never += 1
    px = c.px(float(c.vt0[k0])); m = (c.ts > t0) & (c.ts <= t0 + 1800); pk.append(float(np.nanmax(px[m])) if m.any() else 1.0)
q = lambda a, p_: float(np.quantile(a, p_)) if len(a) else float("nan")
nd = max(1, len(days)); fs = np.array(first_sell); a_ = np.array(ages); pkk = np.array(pk); sz = np.array(sizes)
print(f"   {len(nbuys):,} token coins on {nd} days ({len(nbuys) / nd:.0f} a day), {int(sum(nbuys)):,} buys; more than one buy of the coin: {rebuy / max(1, len(nbuys)) * 100:.0f}% | paid in: "
      + ", ".join(f"{k} {v}" for k, v in qmix.most_common(8)))
if len(sz): print(f"   its buy, SOL: median {q(sz, .5):.2f}, 25-75% {q(sz, .25):.2f} .. {q(sz, .75):.2f}; 1.3+ SOL {np.mean(sz >= 1.3 * 0.97) * 100:.0f}%, 0.5-1.3 {np.mean((sz >= 0.5) & (sz < 1.3 * 0.97)) * 100:.0f}%, under 0.5 {np.mean(sz < 0.5) * 100:.0f}%")
if len(a_): print(f"   the coin's age at its first buy: median {q(a_, .5):.0f} s, 25-75% {q(a_, .25):.0f} .. {q(a_, .75):.0f} s; within 5 s of the create {np.mean(a_ <= 5) * 100:.0f}%, within 60 s {np.mean(a_ <= 60) * 100:.0f}% | "
                f"buys on the coin before its own: median {np.median(rank):.0f} (it is the first buyer on {np.mean(np.array(rank) == 0) * 100:.0f}%)")
if len(fs): print(f"   its first sale after its first buy: median {q(fs, .5):.0f} s, 25-75% {q(fs, .25):.0f} .. {q(fs, .75):.0f} s; within 10 s {np.mean(fs <= 10) * 100:.0f}%, 10-30 s {np.mean((fs > 10) & (fs <= 30)) * 100:.0f}%, "
                f"30-290 s {np.mean((fs > 30) & (fs <= 290)) * 100:.0f}%, later {np.mean(fs > 290) * 100:.0f}%; never sold on the tape's window {never / max(1, len(nbuys)) * 100:.0f}% | its last sale: median {np.median(holds):.0f} s")
if pnl:
    pr_ = np.array([x[0] for x in pnl]); so = np.array([x[2] for x in pnl]); s_ = np.sort(so)
    print(f"   ITS OWN RESULT on the coins it sold: {len(pnl):,} coins, won {np.mean(pr_ > 0) * 100:.0f}%, median {np.median(pr_) * 100:+.1f}%, mean {np.mean(pr_) * 100:+.1f}% of what it spent; "
          f"in SOL {so.sum():+.1f} in all, without its best 5 {s_[:-5].sum():+.1f}, its best 5 {s_[-5:].sum():+.1f}; lost 30%+ on {np.mean(pr_ <= -0.3) * 100:.0f}%, made 2x+ on {np.mean(pr_ >= 1) * 100:.0f}%")
print(f"   its coins afterwards (highest price within 30 min over the price its first buy left): median {q(pkk, .5):.2f}x; 1.2x+ {np.mean(pkk >= 1.2) * 100:.0f}%, 1.5x+ {np.mean(pkk >= 1.5) * 100:.0f}%, "
      f"2x+ {np.mean(pkk >= 2) * 100:.0f}%, 4x+ {np.mean(pkk >= 4) * 100:.0f}%")
try:
    ws = collections.defaultdict(list)
    with gzip.open(os.path.join(X, "w4_sol.csv.gz"), "rt") as fh:
        rd = csv.reader(fh); next(rd)
        for r in rd: ws[r[0]].append((num(r[3]), r[4] == "1", num(r[5])))
    hs = []; pn = []; bs = []
    for m, L in ws.items():
        L.sort(); b = [x for x in L if x[1]]; s = [x for x in L if not x[1]]
        if not b: continue
        bs += [x[2] / 1e9 for x in b]
        if s: hs.append(s[0][0] - b[0][0]); pn.append((sum(x[2] for x in s) * 0.9875 - sum(x[2] for x in b) * 1.0125) / 1e9)
    hs = np.array(hs); pn = np.array(pn); bs = np.array(bs)
    print(f"   ITS SOL-PRICED COINS (qqq never copied them): {len(ws):,} coins, its buy median {q(bs, .5):.2f} SOL; first sale median {q(hs, .5):.0f} s, within 10 s {np.mean(hs <= 10) * 100:.0f}%; "
          f"its own result {pn.sum():+.1f} SOL, won {np.mean(pn > 0) * 100:.0f}%, without its best 5 {np.sort(pn)[:-5].sum():+.1f}")
except Exception as ex: print(f"   (its SOL coins not read: {ex!r})")
print("\n   READ IT: ENG A near live = the bot's rules on the raw tape reproduce qqq; the gap TEST - live is what every wallet test has been "
      "off by on the one wallet we know. The search is redone with the ENG method once ENG matches live trade by trade.")
