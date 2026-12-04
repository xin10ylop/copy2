#!/usr/bin/env python3
# qqqtrades.py (`sss qqq trades`; Dec 5, the owner: "analyze every single QQQ trade ... then you fix the tape. When the tape produces
# exactly what the live trades on QQQ produce, then we are ready to search"). Every real qqq trade, one line, from the box's export
# (sss qqq export: qqq's book + the raw tape of its coins; no tape read here, a minute):
#   LIVE  what the bot did: where our buy landed after wallet 4's, the market's price over the price its buy left when we filled, why
#         and when it sold, the result on the curve (gross) and after every fee (net, the book's).
#   ENG   THE BOT'S OWN RULES REPLAYED ON THE RAW TAPE from our real fill (engine.rs / pos.rs: the price without our tokens, the high
#         since our fill, stall and timer on the clock, the others' sell pressure since our fill, its early sale, the trail), our own
#         rows taken out of the tape (a replayed sale must not land on our real one). The sale under each fill model:
#         A = the state the decision saw; C0 / C1 / C2 = the end of the decision's slot, of the slot after it, of the second after.
#   FWD   THE FORWARD REPLAY, nothing of ours known: bought at the end of its slot (X0) or of the slot after (X1) with the same quote,
#         the bot's rules, the sale at C1. This is the candidate "tape that reproduces live": the one a wallet search would use.
#   TEST  the copy as every wallet test valued it until now (units.py + rolling.py): bought at the end of its slot, the rules checked
#         only at trades, the sale after the first trade of a later slot.
# v2 (Dec 5, after the first box run): the live take profit is spelled "tp"; the trail starts at the first live trail exit (v1 started
# it a day early and replayed five Nov 28 trades with a rule that was not on, #108 among them: live tp +255%, replayed trail +12%);
# our own rows are out of every replay (v1's fill "after the next slot's first trade" was often our own real sale: equal to live by
# construction); the fill models; where our real sale landed after the decision; the forward replay; graduations kept in the totals.
#   sudo /opt/rugsnipe/rvenv/bin/python -I qqqtrades.py /var/lib/rugsnipe-screen/qqqexport/out
import collections, csv, datetime as dt, glob, gzip, json, math, os, sys
import numpy as np
import warnings; warnings.simplefilter("ignore")

X = sys.argv[1]; E_ = os.environ.get
W4 = "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"
SYM = {"3NZ9JMVB": "WBTC", "pumpCmXq": "PUMP", "SPCXxcqX": "SPCX", "TTWofwAg": "TTWO", "he1iusmf": "hSOL", "Xsc9qvGR": "NVDAx", "EPjFWdd5": "USDC",
       "98kfF7rm": "PAID", "11111111": "SOL", "So111111": "SOL"}
TP, HOLD, STALL, PRESS, EARLY, EARLY_PX, TRAIL = 4.0, 600, 180, (5, 60, 30), (30, 290), 1.5, (1.5, 0.4)
SPS = 2.5   # slots a second (a clock decision's slot, from the last trade's)
utc = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc)
num = lambda s: float(s) if s not in ("", "None", None) else 0.0
NAME = {"tp": "tp", "take_profit": "tp", "sell_pressure": "press", "its_sell": "its", "time": "time", "stall": "stall", "trail": "trail", "hybrid": "hybrid",
        "complete": "compl", "manual": "manual", "end": "end", "stop": "stop"}
nm = lambda w: NAME.get(w, str(w)[:6])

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
        if len(r) >= 14: RAW[int(r[0])].append(r)
BOOK = []; seen_ids = set()
for f in sorted(glob.glob(os.path.join(X, "qqq", "closed*.jsonl"))):
    for l in open(f):
        try: p = json.loads(l)
        except Exception: continue
        key = (p.get("id"), p.get("buy_sig"))
        if not p.get("paper") and p.get("buy_sig") and p.get("closed_ms") and key not in seen_ids: seen_ids.add(key); BOOK.append(p)
BOOK.sort(key=lambda p: p.get("seen_ms") or 0)


def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None


class Coin:
    """a coin's raw tape in arrival order. vt0 = the curve's token reserve WITHOUT our own tokens (as the bot's price reads it); the
    arrays named o_* hold the other traders' rows only (ours out): every replay runs on those"""
    def __init__(s, i):
        R = RAW.get(i, []); s.n = len(R)
        s.slot = np.array([int(num(r[2])) for r in R], np.int64); s.ts = np.array([num(r[3]) for r in R]); s.buy = np.array([r[4] == "1" for r in R], bool)
        s.user = [r[5] for r in R]; s.qa = np.array([num(r[6]) for r in R]); s.tok = np.array([num(r[7]) for r in R])
        s.vt = np.array([num(r[8]) for r in R]); s.vq = np.array([num(r[9]) for r in R]); s.sig = [r[13] for r in R]
        fee = np.array([num(r[11]) + num(r[12]) for r in R]); bps = np.array([num(r[10]) for r in R])
        fr = np.where(s.qa > 0, fee / np.where(s.qa > 0, s.qa, 1), bps / 1e4); fr = fr[(fr > 0) & (fr < 0.1)]
        s.f = float(np.median(fr)) if len(fr) else 0.0125
        s.isW = np.array([u == "W" for u in s.user], bool); s.isB = np.array([u == "B" for u in s.user], bool)
        s.ours = np.maximum(np.cumsum(np.where(s.isB, np.where(s.buy, s.tok, -s.tok), 0.0)), 0.0)
        s.vt0 = s.vt + s.ours; s.K = s.vt * s.vq
        o = np.flatnonzero(~s.isB); s.o = o; s.m = len(o); s.pos = np.full(s.n, -1, np.int64); s.pos[o] = np.arange(s.m)
        s.o_slot = s.slot[o]; s.o_ts = s.ts[o]; s.o_buy = s.buy[o]; s.o_W = s.isW[o]; s.o_vt0 = s.vt0[o]; s.o_K = s.K[o]

    def px(s, vref): return (vref / np.where(s.o_vt0 > 0, s.o_vt0, np.nan)) ** 2          # on the others' rows

    def sellq(s, k, H):   # quote out (before the fee) for H tokens sold on the state after the others' trade k
        v0 = s.o_vt0[k]
        return s.o_K[k] / (v0 - H) - s.o_K[k] / v0 if v0 > H > 0 else 0.0

    def buyt(s, k, q):    # tokens for q quote (net of the fee) on the state after the others' trade k
        v0 = s.o_vt0[k]
        return v0 - s.o_K[k] / (s.o_K[k] / v0 + q) if v0 > 0 and q > 0 else 0.0

    def before(s, i):     # the others' last row before the raw row i
        j = int(np.searchsorted(s.o, i, "left")) - 1
        return j if j >= 0 else None


CACHE = {}
def coin(i):
    if i not in CACHE: CACHE[i] = Coin(i)
    return CACHE[i]


def engine(c, iw, jf, t_fill, vref, trail):
    """the bot's rules from our fill (after the others' row jf, at t_fill): (reason, the last row the decision saw, its time, on the
    clock, the decision's slot)"""
    tW = c.o_ts[iw]; px = c.px(vref); hi = 0.0; hi_t = t_fill; entry = px[jf]; flow = collections.deque(); net = 0; last = None

    def clock(k, T, why):
        return why, k, T, True, int(c.o_slot[k] + max(0.0, T - c.o_ts[k]) * SPS)
    for k in range(jf + 1, c.m):
        t = c.o_ts[k]
        Tt = tW + HOLD; Ts = hi_t + STALL if (STALL and hi >= entry) else math.inf; T = min(Tt, Ts)
        if T < t: return clock(k - 1, T, "time" if Tt <= Ts else "stall")
        p = px[k]
        if p > hi: hi = p; hi_t = t
        if not c.o_W[k]:   # (the others' trades since our fill; the window: PRESS[1] s up to their latest trade)
            sl = not c.o_buy[k]; flow.append((t, sl)); net += 1 if sl else -1; last = t
            while flow and last - flow[0][0] > PRESS[1]: net -= 1 if flow.popleft()[1] else -1
        hit = None
        if c.o_W[k] and not c.o_buy[k] and EARLY[0] <= t - tW < EARLY[1] and p < EARLY_PX: hit = "its_sell"
        elif p >= TP: hit = "tp"
        elif t - tW >= HOLD: hit = "time"
        elif last is not None and last - tW >= PRESS[2] and net >= PRESS[0]: hit = "sell_pressure"
        elif STALL and hi >= entry and t - hi_t >= STALL: hit = "stall"
        elif trail and hi >= TRAIL[0] and p <= hi * (1 - TRAIL[1]): hit = "trail"
        if hit: return hit, k, t, False, int(c.o_slot[k])
    T = min(tW + HOLD, hi_t + STALL if hi >= entry else math.inf); k = c.m - 1
    return clock(k, max(T, c.o_ts[k]), "time" if T == tW + HOLD else "stall")


def fill(c, k, sdec, d):
    """the others' last row in a slot up to the decision's slot + d (never before the row the decision saw)"""
    return max(k, int(np.searchsorted(c.o_slot, sdec + d, "right")) - 1)


def test(c, iw, vref, trail):
    """the wallet tests' copy (rolling.py sale(), qqq's tuple): from the first trade after its slot, rules at trades only"""
    e = first(c.o_slot > c.o_slot[iw])
    if e is None or c.m - e < 2: return None
    px = c.px(vref); pr = px[e:]; ar = c.o_ts[e:] - c.o_ts[iw]; slr = c.o_slot[e:] - c.o_slot[e]; nr = c.m - e; end = nr - 1; prem = float(px[e - 1])
    ex = lambda i: 10 ** 9 if i is None else min(int(np.searchsorted(slr, slr[i] + 1, "left")), end)
    pk = np.maximum.accumulate(pr); newhi = np.concatenate([[True], pk[1:] > pk[:-1]]); lasthi = np.maximum.accumulate(np.where(newhi, ar, -1e9))
    od = np.where(~c.o_W[e:], np.where(c.o_buy[e:], 1, -1), 0)
    net = np.concatenate([[0], np.cumsum(od < 0) - np.cumsum(od > 0)]); lo = np.searchsorted(ar, ar - PRESS[1], side="left")
    R = {"tp": ex(first(pr >= TP)), "time": ex(first(ar >= HOLD)), "stall": ex(first((pk >= prem) & (ar - lasthi >= STALL))),
         "sell_pressure": ex(first((net[1:] - net[lo] >= PRESS[0]) & (ar >= PRESS[2]))), "end": end}
    if trail: R["trail"] = ex(first((pk >= TRAIL[0]) & (pr <= (1 - TRAIL[1]) * pk)))
    fi = first(c.o_W[e:] & ~c.o_buy[e:])
    if fi is not None and EARLY[0] <= ar[fi] < EARLY[1] and pr[fi] < EARLY_PX: R["its_sell"] = ex(fi)
    why = min(R, key=R.get); return why, e + R[why], e - 1, prem


def forward(c, iw, vref, trail, q, d_in, d_out):
    """nothing of ours known: bought with q quote (net of the fee) at the end of its slot + d_in, the bot's rules, sold at the end of
    the decision's slot + d_out: (reason, seconds, the result on q x (1 + fee), the price we bought at over the price its buy left)"""
    je = fill(c, iw, int(c.o_slot[iw]), d_in)
    if je + 1 >= c.m: return None
    H = c.buyt(je, q)
    if H <= 0: return None
    why, k, T, timed, sdec = engine(c, iw, je, max(c.o_ts[je], c.o_ts[iw]), vref, trail)
    out = c.sellq(fill(c, k, sdec, d_out), H) * (1 - c.f)
    return why, T - c.o_ts[iw], out / (q * (1 + c.f)) - 1, float(c.px(vref)[je])


# ---- every real trade
first_trail = min((p["seen_ms"] / 1000 for p in BOOK if str(p.get("reason")) == "trail"), default=None)
TRAIL_SINCE = float(E_("TRAIL_SINCE", first_trail - 1 if first_trail else 1795917600))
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
    ow = int(c.pos[iw]); TAKEN.add((i, ow)); jf = c.before(ib)
    ss = set(p.get("sell_sigs") or []); isell = [k for k in range(c.n) if c.isB[k] and not c.buy[k] and k > ib and c.sig[k] in ss]
    vref = float(p.get("vt_ref") or 0) or float(c.vt0[iw]); px = c.px(vref); f = c.f; H = float(c.tok[ib])
    cost = c.qa[ib] * (1 + f); got = sum(c.qa[k] * (1 - f) for k in isell)
    stake = (p.get("stake_lamports") or 0) / 1e9; net = (p.get("net_lamports") or 0) / 1e9; why = nm(str(p.get("reason") or "?"))
    trail = seen >= TRAIL_SINCE
    r = dict(p=p, c=c, i=i, ow=ow, seen=seen, stake=stake, net=net, its=(p.get("its_lamports") or 0) / 1e9, sym=SYM.get((p.get("quote_mint") or "")[:8], (p.get("quote_mint") or "?")[:4]),
             dslot=int(c.slot[ib] - c.slot[iw]), between=int(ib - iw - 1), prem=float(px[jf]) if jf is not None else 1.0, premref=abs(float(c.vt0[iw]) / vref - 1) if vref else 9,
             liveg=(got / cost - 1) if isell and cost > 0 and why != "compl" else None, why=why, lsec=((p.get("sell_sent_ms") or p["closed_ms"]) / 1000 - seen),
             off=seen - float(c.ts[iw]), nsell=len(isell), cost=cost, f=f)
    r["lres"] = r["liveg"] if r["liveg"] is not None else (net / stake if stake > 0 else None)   # (a graduation sells on the pool: the book's net)
    if len(isell) == 1 and isell[0] > 0 and why != "compl":
        jb = c.before(isell[0]); r["valchk"] = c.sellq(jb, H) / c.qa[isell[0]] - 1 if jb is not None and c.qa[isell[0]] > 0 else None
    if jf is not None and cost > 0:
        ew, k, T, timed, sdec = engine(c, ow, jf, float(c.ts[ib]), vref, trail)
        r.update(e_why=nm(ew), e_sec=T - c.ts[iw], timed=timed)
        for lab, kk in (("A", k), ("C0", fill(c, k, sdec, 0)), ("C1", fill(c, k, sdec, 1)), ("C2", fill(c, k, sdec, 2))):
            r["e" + lab] = c.sellq(kk, H) * (1 - f) / cost - 1
        if isell and r["e_why"] == why and abs(r["e_sec"] - r["lsec"]) <= 3:   # where our real sale landed after the decision
            r["sd"] = int(c.slot[isell[0]] - sdec); r["sm"] = int(np.sum((c.o > c.o[k]) & (c.o < isell[0])))
            r["sm0"] = int(np.sum((c.o > c.o[k]) & (c.o < isell[0]) & (c.o_slot <= sdec)))
    q = cost / (1 + f)
    for lab, di, do in (("F01", 0, 1), ("F11", 1, 1), ("F00", 0, 0), ("F02", 0, 2)):
        fw = forward(c, ow, vref, trail, q, di, do)
        if fw: r[lab] = fw[2]; r[lab + "w"] = nm(fw[0]); r[lab + "s"] = fw[1]; r[lab + "p"] = fw[3]
    tt = test(c, ow, vref, trail)
    if tt:
        twhy, ti, te, tprem = tt; Ht = c.buyt(te, q)
        r.update(t_why=nm(twhy), t_sec=float(c.o_ts[ti] - c.o_ts[ow]), t_prem=tprem, tT=c.sellq(ti, Ht) * (1 - f) / cost - 1 if cost > 0 and Ht > 0 else None)
    ws = first(c.o_W[ow + 1:] & ~c.o_buy[ow + 1:]); r["w_sec"] = float(c.o_ts[ow + 1 + ws] - c.o_ts[ow]) if ws is not None else None
    r["w_px"] = float(px[ow + 1 + ws]) if ws is not None else None
    m600 = (c.o_ts > c.o_ts[ow]) & (c.o_ts <= c.o_ts[ow] + 600); r["pk600"] = float(np.nanmax(px[m600])) if m600.any() else 1.0
    ROWS.append(r)

pc = lambda v: "    n/a" if v is None or v != v else f"{v * 100:+7.1f}"
print(f"EVERY REAL QQQ TRADE AGAINST THE RAW TAPE (v2): {len(BOOK)} real closed trades in qqq's book, {len(ROWS)} on the tape ({len(NOTAPE)} not). "
      f"Results in % of what the buy cost on the curve (the curve's fee in, transaction fees and tips out); a graduation ('compl') = the book's net. "
      f"The trail from {utc(TRAIL_SINCE):%b %d %H:%M} UTC on (the first live trail exit). Times UTC.")
print(f"\n   {'#':>4s} {'when':11s} {'coin':8s} {'in':5s} {'its':>5s} {'our':>4s} {'land':>5s} {'prem':>5s} | {'LIVE':6s} {'s':>4s} {'%':>7s} {'net SOL':>8s} | "
      f"{'ENG':6s} {'s':>4s} {'A %':>7s} {'C1 %':>7s} | {'FWD':6s} {'s':>4s} {'prem':>5s} {'%':>7s} | {'TEST':6s} {'s':>4s} {'%':>7s} | {'its sale':>9s} {'pk10m':>5s}")
for r in ROWS:
    p = r["p"]; land = f"+{r['dslot']}/{r['between']}"
    ws = f"{r['w_sec']:4.0f}s {r['w_px']:.2f}" if r["w_sec"] is not None else "     none"
    print(f"   {p.get('id', 0):4d} {utc(r['seen']):%m-%d %H:%M} {p['mint'][:8]} {r['sym']:5s} {r['its']:5.2f} {r['stake']:4.2f} {land:>5s} {r['prem']:5.2f} | "
          f"{r['why']:6s} {r['lsec']:4.0f} {pc(r['lres'])} {r['net']:+8.4f} | {r.get('e_why', '-'):6s} {r.get('e_sec', 0):4.0f} {pc(r.get('eA'))} {pc(r.get('eC1'))} | "
          f"{r.get('F01w', '-'):6s} {r.get('F01s', 0):4.0f} {r.get('F01p', 0):5.2f} {pc(r.get('F01'))} | {r.get('t_why', '-'):6s} {r.get('t_sec', 0):4.0f} {pc(r.get('tT'))} | {ws:>9s} {r['pk600']:5.2f}"
          + ("" if r["premref"] < 0.002 else f"  (the tape's state after its buy is {r['premref'] * 100:.1f}% off the bot's)"))
print("   land = our buy's slot after its slot / the trades between its buy and ours; prem = the market's price over the price its buy left when we "
      "filled (FWD: at the end of its slot); ENG C1 / FWD = sold at the end of the slot after the decision's; its sale = wallet 4's first sale; "
      "pk10m = the coin's highest price within 10 min over the price its buy left.")

# ---- the totals
ALL = [r for r in ROWS if r["lres"] is not None and r["why"] not in ("hybrid", "manual")]
S = lambda L, k: sum((r.get(k) or 0) * r["stake"] for r in L)
MOD = (("eA", "ENG A"), ("eC0", "ENG C0"), ("eC1", "ENG C1"), ("eC2", "ENG C2"), ("F00", "FWD 0/0"), ("F01", "FWD 0/1"), ("F02", "FWD 0/2"), ("F11", "FWD 1/1"), ("tT", "TEST"))
print(f"\nTHE TOTALS, SOL at each trade's real stake ({len(ALL)} trades; hybrid and manual exits out: {len(ROWS) - len(ALL)}). ENG = from our real fill, "
      f"the sale at A (the state the decision saw) / C0 C1 C2 (the end of the decision's slot, +1, +2). FWD i/o = bought at the end of its slot + i, sold at "
      f"the end of the decision's slot + o. TEST = the wallet tests until now.")
print(f"   {'':22s} {'n':>4s} {'live net':>9s} {'live':>8s} | " + " ".join(f"{lab:>8s}" for _, lab in MOD))


def tot(lab, L):
    if L: print(f"   {lab:22s} {len(L):4d} {sum(r['net'] for r in L):+9.3f} {S(L, 'lres'):+8.3f} | " + " ".join(f"{S(L, k):+8.3f}" for k, _ in MOD))


tot("all", ALL)
for w in sorted({r["why"] for r in ALL}, key=lambda w: -sum(1 for r in ALL if r["why"] == w)): tot(f"live exit: {w}", [r for r in ALL if r["why"] == w])
d_ = sorted(r["seen"] for r in ALL); mid = d_[len(d_) // 2] if d_ else 0
tot("first half of trades", [r for r in ALL if r["seen"] < mid]); tot("second half", [r for r in ALL if r["seen"] >= mid])
tot("stake 0.75+ SOL", [r for r in ALL if r["stake"] >= 0.75]); tot("stake under 0.75", [r for r in ALL if r["stake"] < 0.75])
tot("without live's best 5", sorted(ALL, key=lambda r: r["net"])[:-5]); tot("live's best 10", sorted(ALL, key=lambda r: r["net"])[-10:])
print(f"\n   HOW CLOSE, trade by trade (percentage points of the buy, against live): mean | mean absolute | within 2 points | within 5 | same exit rule")
for k, lab in MOD:
    L = [r for r in ALL if r.get(k) is not None]; d = np.array([(r[k] - r["lres"]) * 100 for r in L])
    wk = {"eA": "e_why", "eC0": "e_why", "eC1": "e_why", "eC2": "e_why", "tT": "t_why"}.get(k, k + "w")
    print(f"   {lab:8s} {d.mean():+6.2f} | {np.abs(d).mean():5.2f} | {np.mean(np.abs(d) <= 2) * 100:3.0f}% | {np.mean(np.abs(d) <= 5) * 100:3.0f}% | "
          f"{sum(r.get(wk) == r['why'] for r in L)} of {len(L)}")
SD = [r for r in ROWS if "sd" in r]
for lab, L in (("decided at a trade (sell pressure, its sale, take profit, trail)", [r for r in SD if not r["timed"]]), ("decided on the clock (stall, timer)", [r for r in SD if r["timed"]])):
    if L:
        cs = collections.Counter(r["sd"] for r in L); cm = collections.Counter(min(r["sm"], 6) for r in L)
        print(f"   OUR REAL SALE AFTER THE DECISION, {lab}, {len(L)} sales: slots later " + ", ".join(f"+{k}: {v}" for k, v in sorted(cs.items())[:8])
              + " | other trades that got in before it " + ", ".join(f"{k}{'+' if k == 6 else ''}: {v}" for k, v in sorted(cm.items()))
              + f" (of them in the decision's own slot: {sum(r['sm0'] for r in L)} of {sum(r['sm'] for r in L)})")
ov = [S([r], "lres") - r["net"] for r in ALL if r["why"] != "compl"]; vc = [abs(r["valchk"]) for r in ROWS if r.get("valchk") is not None]
ls = collections.Counter(r["dslot"] for r in ROWS)
lp = np.array([r["prem"] for r in ROWS]); p0 = np.array([r.get("F01p", np.nan) for r in ROWS]); p1 = np.array([r.get("F11p", np.nan) for r in ROWS])
print(f"   CHECKS: the curve's formula against what our real sales got: median off {np.median(vc) * 100 if vc else float('nan'):.2f}%, worst {max(vc) * 100 if vc else float('nan'):.1f}% | "
      f"fees and tips a trade: median {np.median(ov) if ov else float('nan'):.4f} SOL | our buy landed at its slot " + ", ".join(f"+{k}: {v}" for k, v in sorted(ls.items()))
      + f" | the price we filled at over the price its buy left: live mean {np.nanmean(lp):.3f}, the end of its slot {np.nanmean(p0):.3f}, the end of the slot after {np.nanmean(p1):.3f}"
      + f" (landed in its slot: live {np.nanmean(lp[[r['dslot'] == 0 for r in ROWS]]):.3f} against {np.nanmean(p0[[r['dslot'] == 0 for r in ROWS]]):.3f}; a slot later: "
        f"{np.nanmean(lp[[r['dslot'] == 1 for r in ROWS]]):.3f} against {np.nanmean(p0[[r['dslot'] == 1 for r in ROWS]]):.3f} / {np.nanmean(p1[[r['dslot'] == 1 for r in ROWS]]):.3f})")
BESTK = E_("FWD", "F01")
ED = sorted([r for r in ALL if r.get(BESTK) is not None], key=lambda r: -abs((r[BESTK] - r["lres"]) * r["stake"]))[:12]
print(f"   THE 12 TRADES WHERE FWD 0/1 IS FURTHEST FROM LIVE (SOL): " + "; ".join(
    f"#{r['p'].get('id')} live {r['why']} {r['lsec']:.0f}s {r['lres'] * 100:+.0f}% / fwd {r.get(BESTK + 'w')} {r.get(BESTK + 's', 0):.0f}s {r[BESTK] * 100:+.0f}%" for r in ED))

# ---- every qualifying buy of wallet 4, taken or not, by the forward replay
print("\nEVERY QUALIFYING BUY OF WALLET 4 ON THE TAPE (token coins, its buy 1.3+ SOL), THE FORWARD REPLAY 0/1 at 0.5 SOL, taken by qqq or not "
      "(% of the buy, no transaction fees). 'runners' = copies that made +100% or more.")
RATE = {}
for r in ROWS:   # (a quote unit's SOL value, from qqq's own fills: stake / quote paid)
    if r["cost"] > 0 and r["stake"] > 0: RATE.setdefault(r["p"].get("quote_mint"), []).append(r["stake"] / r["cost"])
RATE = {k: float(np.median(v)) for k, v in RATE.items()}
G = []
for i, ci in COIN.items():
    rt = RATE.get(ci.get("quote_mint"))
    if ci.get("kind") != "token" or rt is None: continue
    c = coin(i)
    if c.m < 5: continue
    for ow in np.flatnonzero(c.o_W & c.o_buy):
        ow = int(ow); k_raw = int(c.o[ow])
        if c.qa[k_raw] * rt < 1.3 * 0.97: continue
        t = float(c.o_ts[ow]); fw = forward(c, ow, float(c.o_vt0[ow]), t >= TRAIL_SINCE, 0.5 / rt / (1 + c.f), 0, 1)
        if fw: G.append(((i, ow) in TAKEN, t, fw[2], fw[0], fw[3]))
G.sort(key=lambda x: x[1]); tm = G[len(G) // 2][1] if G else 0


def grp(lab, L):
    if not L: print(f"   {lab}: none"); return
    a = np.array([x[2] for x in L]); s = np.sort(a); n = len(a); run = int((a >= 1.0).sum()); rest = a[a < 1.0]
    print(f"   {lab:26s} {n:4d} buys | mean {a.mean() * 100:+6.1f}% | median {np.median(a) * 100:+6.1f}% | runners {run} ({run / n * 100:.1f}%), they made {a[a >= 1.0].sum() * 100:+.0f} points; "
          f"the other {len(rest)}: mean {rest.mean() * 100 if len(rest) else 0:+.1f}% | without the best 5: {s[:-5].mean() * 100 if n > 5 else 0:+.1f}% | over 1.5x at the end of its slot: {sum(x[4] > 1.5 for x in L)}")


grp("all", G); grp("taken by qqq", [x for x in G if x[0]]); grp("not taken", [x for x in G if not x[0]])
grp("first half (by time)", [x for x in G if x[1] < tm]); grp("second half", [x for x in G if x[1] >= tm])
D = collections.defaultdict(list)
for x in G: D[int(x[1] // 86400)].append(x[2])
print("   by day (buys, mean %, runners): " + "; ".join(f"{utc(d * 86400):%m-%d} {len(v)} {np.mean(v) * 100:+.0f}% {sum(y >= 1 for y in v)}" for d, v in sorted(D.items())))

# ---- how wallet 4 trades
print("\nHOW WALLET 4 TRADES (the tape, its TOKEN coins):")
first_sell = []; pnl = []; ages = []; gaps = []; nbuys = []; sizes = []; qmix = collections.Counter(); never = 0; rank = []; pk = []; days = set()
CRE = collections.Counter(); CRE_PK = collections.defaultdict(list)
for i, ci in COIN.items():
    if ci.get("kind") != "token": continue
    c = coin(i); wb = np.flatnonzero(c.o_W & c.o_buy); wsell = np.flatnonzero(c.o_W & ~c.o_buy)
    if not len(wb): continue
    rt = RATE.get(ci.get("quote_mint")); k0 = int(wb[0]); t0 = c.o_ts[k0]; days.add(int(t0 // 86400)); raw = c.o
    qmix[SYM.get((ci.get("quote_mint") or "")[:8], (ci.get("quote_mint") or "?")[:4])] += 1; nbuys.append(len(wb))
    if rt: sizes += [float(c.qa[raw[k]] * rt) for k in wb]
    cr = ci.get("create") or {}
    if cr.get("ts"): ages.append(t0 - float(cr["ts"]))
    if cr.get("slot"): gaps.append(int(c.o_slot[k0]) - int(cr["slot"]))
    rank.append(int(np.sum(c.o_buy[:k0])))
    spent = float(np.sum(c.qa[raw[wb]]) * (1 + c.f)); got = float(np.sum(c.qa[raw[wsell]]) * (1 - c.f))
    if len(wsell):
        first_sell.append(float(c.o_ts[wsell[0]] - t0))
        if spent > 0: pnl.append((got / spent - 1, (got - spent) * (rt or 0)))
    else: never += 1
    px = c.px(float(c.o_vt0[k0])); m = (c.o_ts > t0) & (c.o_ts <= t0 + 1800); p_ = float(np.nanmax(px[m])) if m.any() else 1.0; pk.append(p_)
    if cr.get("creator"): CRE[cr["creator"]] += 1; CRE_PK[cr["creator"]].append(p_)
q = lambda a, p_: float(np.quantile(a, p_)) if len(a) else float("nan")
nd = max(1, len(days)); fs = np.array(first_sell); a_ = np.array(ages); pkk = np.array(pk); sz = np.array(sizes); gp = np.array(gaps)
print(f"   {len(nbuys):,} token coins on {nd} days ({len(nbuys) / nd:.0f} a day), {int(sum(nbuys)):,} buys | paid in: " + ", ".join(f"{k} {v}" for k, v in qmix.most_common(10)))
if len(sz): print(f"   its buy, SOL (priced coins): median {q(sz, .5):.2f}, 25-75% {q(sz, .25):.2f} .. {q(sz, .75):.2f}; 1.3+ SOL {np.mean(sz >= 1.3 * 0.97) * 100:.0f}%, 0.5-1.3 {np.mean((sz >= 0.5) & (sz < 1.3 * 0.97)) * 100:.0f}%, under 0.5 {np.mean(sz < 0.5) * 100:.0f}%")
if len(a_): print(f"   the coin's age at its buy: median {q(a_, .5):.0f} s, within 2 s {np.mean(a_ <= 2) * 100:.0f}%" + (f"; slots after the create: " + ", ".join(f"+{k}: {v}" for k, v in sorted(collections.Counter(np.minimum(gp, 5).tolist()).items())) if len(gp) else "")
                + f" | buys on the coin before its own: median {np.median(rank):.0f}, none {np.mean(np.array(rank) == 0) * 100:.0f}%, 1-3 {np.mean((np.array(rank) >= 1) & (np.array(rank) <= 3)) * 100:.0f}%, 4+ {np.mean(np.array(rank) >= 4) * 100:.0f}%")
if len(fs):
    hist = collections.Counter(int(x // 15) * 15 for x in fs if x < 330)
    print(f"   its first sale after its buy: median {q(fs, .5):.0f} s; within 10 s {np.mean(fs <= 10) * 100:.0f}%, 10-30 s {np.mean((fs > 10) & (fs <= 30)) * 100:.0f}%, 30-290 s {np.mean((fs > 30) & (fs <= 290)) * 100:.0f}%, "
          f"later {np.mean(fs > 290) * 100:.0f}%; never {never / max(1, len(nbuys)) * 100:.0f}% | by 15 s step (the peaks are its own timers): " + ", ".join(f"{k}s {v}" for k, v in sorted(hist.items())))
if pnl:
    pr_ = np.array([x[0] for x in pnl]); so = np.array([x[1] for x in pnl]); s_ = np.sort(so)
    print(f"   ITS OWN RESULT on the coins it sold: {len(pnl):,} coins, won {np.mean(pr_ > 0) * 100:.0f}%, median {np.median(pr_) * 100:+.1f}%, mean {np.mean(pr_) * 100:+.1f}%; in SOL {so.sum():+.1f}, "
          f"without its best 5 {s_[:-5].sum():+.1f}, without its best 20 {s_[:-20].sum():+.1f}; made 2x+ on {np.mean(pr_ >= 1) * 100:.1f}%, lost 30%+ on {np.mean(pr_ <= -0.3) * 100:.0f}%")
print(f"   its coins afterwards (highest price within 30 min over the price its buy left): median {q(pkk, .5):.2f}x; 1.5x+ {np.mean(pkk >= 1.5) * 100:.0f}%, 2x+ {np.mean(pkk >= 2) * 100:.0f}%, 4x+ {np.mean(pkk >= 4) * 100:.1f}%")
if CRE:
    rep = [k for k, v in CRE.items() if v >= 3]; nrep = sum(CRE[k] for k in rep); pk_rep = np.array([x for k in rep for x in CRE_PK[k]]); pk_one = np.array([x for k, v in CRE.items() if v < 3 for x in CRE_PK[k]])
    print(f"   WHO MADE ITS COINS: {len(CRE):,} creators for {sum(CRE.values()):,} coins; creators with 3+ of its coins: {len(rep)} ({nrep} coins, {nrep / max(1, sum(CRE.values())) * 100:.0f}%); the 5 biggest: "
          + ", ".join(f"{k[:8]} {v}" for k, v in CRE.most_common(5)) + f" | 4x+ within 30 min: repeat creators' coins {np.mean(pk_rep >= 4) * 100 if len(pk_rep) else 0:.1f}%, the others' {np.mean(pk_one >= 4) * 100 if len(pk_one) else 0:.1f}%")
print("\n   READ IT: the fixed tape is the FWD line whose totals and trade-by-trade distance sit closest to live (and ENG with the same sale fill): "
      "that method, with nothing of ours known, is what a wallet search may use. qqq's SOL is in its few runners: a search for wallets like wallet 4 "
      "must measure the runner rate and what the rest cost, never 'without its best' (that removes the edge by construction).")
