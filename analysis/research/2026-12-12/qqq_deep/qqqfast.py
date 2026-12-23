#!/usr/bin/env python3
# qqqexit.py (`sss qqq exit`; Dec 5, the owner: "no paper, all at 0.25, stop loss at drawdown, also what about the exit? ... one best
# for each no and pass on unseen"). Until now every candidate was replayed on qqq's exit. Here: is there a better exit for each
# wallet, AND DOES IT HOLD ON DATA IT WAS NOT PICKED ON? The per-wallet exit searches of Dec 3-4 fitted luck (+1.56 SOL a wallet where
# picked, about 0 on unseen days), so the grid is small on purpose and nothing is believed without the unseen half:
#   192 exits = take profit 2x / 3x / 4x / none  x  timer 300 / 600 / 1200 s  x  stall 180 s or none  x  sell pressure [5, 60, 30] or
#   none  x  trail [1.5, 0.4] or none  x  its early sale followed (30-290 s under 1.5x) or not;   qqq's own exit is one of them.
# Every buy of 0.1+ SOL of each wallet from the raw tape, the replay that reproduced qqq (engine.rs's rules: stall and timer on the
# clock, the others' sell pressure since our fill, the sale at the end of the decision's slot), bought a FULL SLOT LATE (the price a
# late bot can count on), refused over 1.5x its price, 1.3% of the stake for fees.
# THE RULE, fixed before the run: for each wallet the best exit of half 1 is scored on half 2, and the best of half 2 on half 1,
# each against qqq's exit on that same unseen half. OWN EXIT = both picks beat qqq's exit on the half they did not see and are
# positive there; the wallet then gets the exit with the best weaker half. Otherwise QQQ'S EXIT. And the method's own check, over
# all the wallets together: did the picks beat qqq's exit on unseen halves at all?
# Then for the exit each wallet gets: SOL at 0.25 a copy, days up, the worst day and THE DRAWDOWN (the unit's stop loss).
#   sudo /opt/rugsnipe/rvenv/bin/python -I qqqexit.py /var/lib/rugsnipe-tape OUT_DIR WALLET8:kind [WALLET8:kind ...]
import collections, datetime as dt, functools, glob, gzip, itertools, json, math, os, pickle, re, sys, time
import numpy as np
import warnings; warnings.simplefilter("ignore")

TAPE, OUT = sys.argv[1], sys.argv[2]; PJ = os.environ.get("PRICES", "/var/lib/rugsnipe-screen/sss/prices.json")
W4 = "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"; OURW = "Eao8T2Pk2aDzPWUFCA8si7oWd5ndFKfnX3HjYMpERst6"
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
WANT = collections.OrderedDict((a.split(":")[0], (a.split(":") + ["all"])[1]) for a in sys.argv[3:]); WANT.setdefault(W4[:8], "tok")
# (Dec 5, the owner: "how much in total each made on the tape with our filters, at 0.5 sol, with max drawdown": WALLET8:kind:MINSOL:EXIT,
# MINSOL = the unit's min_sol (its buys under it left out), EXIT = 'qqq' or the six grid indexes 'a,b,c,d,e,f' of the exit it runs
# (no tp / 300 s / its sale = 3,0,0,0,0,1); STAKE = SOL a copy in the last table, the % a copy scaled to it)
MINS = {a.split(":")[0]: float(a.split(":")[2]) for a in sys.argv[3:] if len(a.split(":")) > 2 and a.split(":")[2]}
FIXX = {a.split(":")[0]: a.split(":")[3] for a in sys.argv[3:] if len(a.split(":")) > 3 and a.split(":")[3]}
EARLY, EARLY_PX, PMAX, FEES, ST, INF = (30, 290), 1.5, 1.5, 0.013, float(os.environ.get("STAKE", 0.25)), float("inf")
SIZES = json.load(open(os.environ["SIZES"]))["size"] if os.environ.get("SIZES") else None
LAND = int(os.environ.get("LAND", 1)); PMAX = float(os.environ.get("PMAX", PMAX))
# (TPS=2,2.5,...,none: the take profits tried, Dec 5, the owner: "if a safer take profit is ... very close to 4, isnt it better? ... lets test")
TPS = [None if x.strip() == "none" else float(x) for x in (os.environ.get("TPS") or "2,3,4,none").split(",")]
if 4.0 not in TPS or None not in TPS: sys.exit("TPS must hold 4 (qqq's take profit) and none")
TMS, STS, PRS, TRS, ITS = [300, 600, 1200], [None, 180], [None, (5, 60, 30)], [None, (1.5, 0.4)], [False, True]
GRID = list(itertools.product(range(len(TPS)), range(3), range(2), range(2), range(2), range(2))); QQQ = GRID.index((TPS.index(4.0), 1, 1, 1, 1, 1))
def spec(fx):
    """an exit given as 'qqq', as the grid's six indexes 'a,b,c,d,e,f', or by value 'tp/timer/stall/pressure/trail/its' (e.g. none/300/0/0/0/1)"""
    if fx == "qqq": return QQQ
    if "/" in fx:
        t, m, a, b, c, d = fx.split("/")
        return GRID.index((TPS.index(None if t == "none" else float(t)), TMS.index(int(m)), int(a), int(b), int(c), int(d)))
    return GRID.index(tuple(int(z) for z in fx.split(",")))
def name(g):
    a, b, c_, d, e, f = g
    return (f"tp {TPS[a]:g}x" if TPS[a] else "no tp") + f" / {TMS[b]} s" + (" / stall 180" if STS[c_] else "") + (" / pressure" if PRS[d] else "") + (" / trail" if TRS[e] else "") + (" / its sale" if ITS[f] else "")
T0 = time.time()
def prog(s): print(f"progress {(time.time() - T0) / 60:5.1f} min: {s}", file=sys.stderr, flush=True)
def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None



TR15 = (1.5, 0.4)
FASTT = [3, 5, 10, 20, 30, 60]; DS = [0.15, 0.2, 0.25, 0.3, 0.4]
VN = ["tp2", "tp2.5", "tp3", "tp4", "tp5", "none"]
VN += [f"fast{T}->4x" for T in FASTT] + [f"fast{T}->none" for T in FASTT] + [f"fast{T}->tr0.25" for T in FASTT]
VN += [f"none+tr2/{d}" for d in DS] + [f"tp4+tr2/{d}" for d in DS] + [f"none+tr3/{d}" for d in DS]
VN += [f"tp2+floor" ]  # placeholder kept for index stability
DN = ["t2", "t4", "peak600", "peakall", "v_tp2_px", "tpeak"]
def exits(c, isW, iw):
    """qqq's frozen exit with its take profit swapped for each variant in VN; then diagnostics DN"""
    je = max(iw, int(np.searchsorted(c.slot, c.slot[iw] + LAND, "right")) - 1)
    if c.m - je < 2: return None
    px = (c.vt0[iw] / np.where(c.vt0 > 0, c.vt0, np.nan)) ** 2
    if not px[je] <= PMAX: return None
    q = ST * 1e9 / c.rate / (1 + c.f); v0 = c.vt0[je]; H = v0 - c.K[je] / (c.K[je] / v0 + q)
    if not H > 0: return None
    s = slice(je, None); p = px[s]; t = c.ts[s] - c.ts[iw]; sl = c.slot[s]; n = len(p); vt0 = c.vt0[s]; K = c.K[s]; w = isW[s]; buy = c.buy[s]
    v = np.where(vt0 > H, K / (vt0 - H) - K / vt0, 0.0) * (1 - c.f) / (q * (1 + c.f)) - 1 - FEES
    vtr = v[np.searchsorted(sl, sl, "right") - 1]
    i1 = np.arange(n) >= 1; hi = np.concatenate([[0.0], np.maximum.accumulate(p[1:])]); new = np.concatenate([[False], p[1:] > np.concatenate([[0.0], hi[1:-1]])])
    hit = np.maximum.accumulate(np.where(new, t, -1e18)); tn = np.concatenate([t[1:], [INF]]); okh = i1 & (hi >= p[0])
    def fi(m):
        k = first(m); return INF if k is None else float(k)
    k = first(i1 & (t >= 600)); tm = (n - 1) + 0.5 if k is None else (float(k) if t[k] == 600 else k - 0.5)
    a_ = first(okh & (tn > hit + 180)); b_ = first(okh & (t - hit >= 180)); st = min(INF if a_ is None else a_ + 0.5, INF if b_ is None else float(b_))
    oth = i1 & ~w; cs = np.cumsum(oth & ~buy); cb = np.cumsum(oth & buy); li = np.maximum.accumulate(np.where(oth, np.arange(n), -1))
    ok = li >= 0; tl = np.where(ok, t[np.maximum(li, 0)], -1e18); lo = np.searchsorted(t, tl - 60, "left"); lo = np.maximum(lo, 1)
    net = (cs[np.maximum(li, 0)] - cs[lo - 1]) - (cb[np.maximum(li, 0)] - cb[lo - 1]); pr = fi(i1 & ok & (tl >= 30) & (net >= 5))
    tr = fi(i1 & (hi >= 1.5) & (p <= hi * 0.6)); it = fi(i1 & w & ~buy & (t >= 30) & (t < 290) & (p < 1.5))
    rest = min(tm, st, pr, tr, it)
    def trail(a, d): return fi(i1 & (hi >= a) & (p <= hi * (1 - d)))
    K_ = {x: fi(i1 & (p >= x)) for x in (2, 2.5, 3, 4, 5)}
    t2 = t[int(K_[2])] if K_[2] < INF else INF
    pos = [K_[2], K_[2.5], K_[3], K_[4], K_[5], INF]
    for T in FASTT: pos.append(K_[4] if t2 <= T else K_[2])
    for T in FASTT: pos.append(INF if t2 <= T else K_[2])
    for T in FASTT: pos.append(trail(2, 0.25) if t2 <= T else K_[2])
    for d in DS: pos.append(trail(2, d))
    for d in DS: pos.append(min(K_[4], trail(2, d)))
    for d in DS: pos.append(trail(3, d))
    pos.append(K_[2])
    pos = np.minimum(np.array(pos), rest)
    fl = np.minimum(np.floor(pos).astype(int), n - 1)
    out = np.where(pos != np.floor(pos), v[fl], vtr[fl])
    m600 = t <= 600
    t4 = t[int(K_[4])] if K_[4] < INF else INF
    k2v = int(min(K_[2], n - 1)); v2 = vtr[k2v] if K_[2] < INF else np.nan
    diag = [t2, t4, float(np.nanmax(p[m600])) if m600.any() else np.nan, float(np.nanmax(p)), v2, float(t[int(np.nanargmax(np.where(m600, p, -1)))])]
    return np.concatenate([out, diag]).astype(np.float64)


SAVE = os.path.join(OUT, "qqqexit.pkl"); os.makedirs(OUT, exist_ok=True)
if os.environ.get("REPORT_ONLY") == "1" and os.path.exists(SAVE):   # (copies saved with another take-profit list cannot be read with this one)
    with open(SAVE, "rb") as fh: _B = pickle.load(fh)
    _n = next((len(x[3]) for v in _B.values() for x in v), len(GRID))
    if _n != len(GRID): sys.exit(f"the saved copies have {_n} exits, this TPS list makes {len(GRID)}: run without 'report' (a new tape read) or with the TPS it was saved with")
if os.environ.get("REPORT_ONLY") == "1" and os.path.exists(SAVE):
    with open(SAVE, "rb") as fh: B = pickle.load(fh)
else:
    RATE = {SOLQ: 1.0, WSOL: 1.0}
    try:
        pr = json.load(open(PJ)); su = (pr.get(WSOL) or {}).get("usdPrice")
        for q_, x in pr.items():
            if su and x and x.get("usdPrice") and x.get("decimals") is not None: RATE[q_] = x["usdPrice"] / su * 1e9 / 10 ** x["decimals"]
    except Exception: pass
    RATE[SOLQ] = RATE[WSOL] = 1.0
    files = sorted((f for f in glob.glob(f"{TAPE}/tape_*.jsonl*") if "broken" not in f), key=lambda f: (os.path.basename(f).split("_")[1], f))
    def lines():
        for f in files:
            op = gzip.open if f.endswith(".gz") else open
            try:
                with op(f, "rt") as fh:
                    for l in fh: yield l
            except (EOFError, OSError): continue
    PAT = re.compile(r'"user": ?"(' + "|".join(WANT) + ")"); FULL = {}; WIN = collections.defaultdict(list); n = 0
    for l in lines():
        n += 1
        if n % 20_000_000 == 0: prog(f"pass 1: {n:,} lines, {len(WIN):,} coins")
        if not PAT.search(l): continue
        try: r = json.loads(l)
        except Exception: continue
        if r.get("k") != "t" or not r.get("is_buy"): continue
        u = r.get("user") or ""; t = float(r.get("ts") or 0)
        if u[:8] not in WANT or not 1.7e9 < t < 1.9e9: continue
        FULL[u[:8]] = u; W_ = WIN[r["mint"]]
        if W_ and t - 5 <= W_[-1][1]: W_[-1][1] = max(W_[-1][1], t + 1300)
        else: W_.append([t - 5, t + 1300])
    LISTED = set(FULL.values()); prog(f"pass 1 done: {n:,} lines, {len(WIN):,} coins bought by {len(FULL)} wallets")
    RAW = collections.defaultdict(list); n = 0; kept = 0
    for l in lines():
        n += 1
        if n % 20_000_000 == 0: prog(f"pass 2: {n:,} lines, {kept:,} trades kept")
        i = l.find('"mint": "'); k = 9
        if i < 0: i = l.find('"mint":"'); k = 8
        if i < 0: continue
        m = l[i + k:l.find('"', i + k)]; W_ = WIN.get(m)
        if W_ is None: continue
        try: r = json.loads(l)
        except Exception: continue
        if r.get("k") != "t": continue
        t = float(r.get("ts") or 0)
        if not any(a <= t <= b for a, b in W_): continue
        q = r.get("quote_mint") or SOLQ; rt = RATE.get(q)
        if rt is None: continue
        u = r.get("user"); qa = r.get("quote_amount") if r.get("quote_amount") is not None else r.get("sol"); vq = r.get("vquote") if r.get("vquote") is not None else r.get("vsol")
        RAW[m].append((int(r.get("slot") or 0), t, bool(r.get("is_buy")), u if u in LISTED else "B" if u == OURW else "", float(qa or 0), float(r.get("tok") or 0),
                       float(r.get("vtok") or 0), float(vq or 0), float((r.get("fee") or 0) + (r.get("creator_fee") or 0)), rt, q not in (SOLQ, WSOL), q))
        kept += 1
    prog(f"pass 2 done: {kept:,} trades of {len(RAW):,} coins")

    class Coin:   # (qqqreal.py's Coin: the others' rows only, vt0 = the curve without our own tokens)
        def __init__(s, R):
            isB = np.array([r[3] == "B" for r in R], bool); buy = np.array([r[2] for r in R], bool); tok = np.array([r[5] for r in R]); qa = np.array([r[4] for r in R])
            vt = np.array([r[6] for r in R]); vq = np.array([r[7] for r in R]); fee = np.array([r[8] for r in R])
            fr = np.where(qa > 0, fee / np.where(qa > 0, qa, 1), 0.0); fr = fr[(fr > 0) & (fr < 0.1)]; s.f = float(np.median(fr)) if len(fr) else 0.0125
            ours = np.maximum(np.cumsum(np.where(isB, np.where(buy, tok, -tok), 0.0)), 0.0); o = np.flatnonzero(~isB); s.m = len(o)
            s.slot = np.array([r[0] for r in R], np.int64)[o]; s.ts = np.array([r[1] for r in R])[o]; s.buy = buy[o]; s.user = [R[i][3] for i in o]; s.qa = qa[o]
            s.vt0 = (vt + ours)[o]; s.K = (vt * vq)[o]; s.rate = R[0][9]; s.tokc = R[0][10]; s.q = R[0][11]
    B = collections.defaultdict(list)
    for mi, (m, R) in enumerate(RAW.items()):
        if len(R) < 6: continue
        c = Coin(R)
        for w in {u for u in c.user if u in LISTED}:
            isW = np.array([u == w for u in c.user], bool)
            for iw in np.flatnonzero(isW & c.buy):
                iw = int(iw); sol = c.qa[iw] * c.rate / 1e9
                if SIZES is not None:   # (Dec 23: jupsize.py: its buy, and our stake in the token, at the price of the buy's minute, not today's)
                    z = SIZES.get(f"{m}|{int(c.slot[iw])}")
                    if z is None: continue
                    sol = z; c.rate = z * 1e9 / c.qa[iw]
                if sol < 0.1 or c.m - iw < 3: continue
                e = exits(c, isW, iw)
                if e is not None:
                    px = (c.vt0[iw] / np.where(c.vt0 > 0, c.vt0, np.nan)) ** 2
                    j1 = max(iw, int(np.searchsorted(c.slot, c.slot[iw] + 1, "right")) - 1); j0 = max(iw, int(np.searchsorted(c.slot, c.slot[iw], "right")) - 1)
                    ob = c.buy & ~isW
                    F = dict(off=int(c.slot[iw] - c.slot[0]), before=int(ob[:iw].sum()), inslot=int((ob & (c.slot == c.slot[iw]))[:iw].sum()),
                             after0=int((ob & (c.slot == c.slot[iw]))[iw + 1:].sum()), next1=int((ob & (c.slot == c.slot[iw] + 1)).sum()),
                             dev=float(c.qa[0] * c.rate / 1e9), p0=float(px[j0]), p1=float(px[j1]), t0=float(c.ts[0]))
                    B[w].append((float(c.ts[iw]), bool(c.tokc), float(sol), e, c.q, m, F))   # (+ the buy's features: slots after the coin's first trade, buys before ...)
        if mi % 2000 == 0: prog(f"replay: {mi:,} of {len(RAW):,} coins")
    B = dict(B)
    with open(SAVE, "wb") as fh: pickle.dump(B, fh)
    sys.exit(0)

# (FROM / TO = YYYY-MM-DD, UTC: only the buys of those days, e.g. a stopped unit's live days, Dec 5: ppp's Nov 25-27)
_lo = dt.datetime.strptime(os.environ["FROM"], "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp() if os.environ.get("FROM") else 0
_hi = (dt.datetime.strptime(os.environ["TO"], "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp() + 86400) if os.environ.get("TO") else 9e9
if _lo or _hi < 9e9: B = {w: [x for x in v if _lo <= x[0] < _hi] for w, v in B.items()}; B = {w: v for w, v in B.items() if v}
# (REACH=1, Dec 5, the owner: "when you searched for the wallets, you havent filtered by tokens yes?": only the copies a unit can buy, paid
# with SOL or a float it holds (HELD, first letters; the slots' floats by default); needs copies saved since f549b5b)
HELDF = (os.environ.get("HELD") or "3NZ9JMVBmGAqocybic2c7LQCJScmgsAZ6vQqTDzcqmJh,SPCXxcqXj6e5dJDVNovHN8744zkbhM2bYudU45BimGb,"
         "Xsc9qvGR1efVDFGLrVsmkzv3qi45LTBjeUKSPmx9qEh,he1iusmfkpAdwvxLNGV8Y1iSbj4rUy6yMhEA3fotn9A,ANTBTZQ1EUuTxUs3tfeampxdqTWPHmwyJmcWj4xoAyNe").split(",")
HELD = {m[:8] for m in HELDF}
# (Dec 5, the owner: "3 step route cant work?": a coin paid with a token we hold no float of is still bought when a PumpSwap canonical pool
# links that token to wrapped SOL or a float (route.rs `front`: our route = that pool hop, then its curve or its own route). Each quote
# token's pools are looked up once on chain (POOL_RPC, the public node by default; cached in OUT/pools.json): route "pool". Tokens with
# no such pool (USDC, the xStocks, PUMP, TTWO ...) are bought only with a float of their own: "no route". The replay does not charge the
# pool hop's fee and price impact: "pool" copies are a little dearer live.)
_A58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
def _b58d(s_):
    n = 0
    for ch in s_: n = n * 58 + _A58.index(ch)
    return n.to_bytes(32, "big")
def _b58e(b_):
    n = int.from_bytes(b_, "big"); o = ""
    while n: n, r_ = divmod(n, 58); o = _A58[r_] + o
    return "1" * (len(b_) - len(b_.lstrip(b"\0"))) + o
def _on_curve(b_):   # ed25519 point decompression succeeds (Solana's rule for a PDA: it must fail)
    P_ = 2 ** 255 - 19; y = int.from_bytes(b_, "little") & ((1 << 255) - 1)
    if y >= P_: return False
    d_ = -121665 * pow(121666, P_ - 2, P_) % P_; u = (y * y - 1) % P_; v_ = (d_ * y * y + 1) % P_
    x2 = u * pow(v_, P_ - 2, P_) % P_
    return x2 == 0 or pow(x2, (P_ - 1) // 2, P_) == 1
def _pda(seeds_, prog):
    import hashlib
    for bump in range(255, -1, -1):
        h = hashlib.sha256(b"".join(seeds_) + bytes([bump]) + prog + b"ProgramDerivedAddress").digest()
        if not _on_curve(h): return h
def _pool(base, quote):
    auth = _pda([b"pool-authority", _b58d(base)], _b58d("6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P"))
    return _b58e(_pda([b"pool", (0).to_bytes(2, "little"), auth, _b58d(base), _b58d(quote)], _b58d("pAMMBay6oceH9fJKBRHGP5D4bD4sWpmSwMn52FMfXEA")))
PJS = os.path.join(OUT, "pools.json")
try: POOLS = json.load(open(PJS))
except Exception: POOLS = {}
_need = sorted({x[4] for v in B.values() for x in v if len(x) > 5 and x[4] not in (SOLQ, WSOL) and x[4][:8] not in HELD} - set(POOLS))
if _need:
    import urllib.request
    ANCH = [WSOL] + HELDF; PR_ = {(q, a): _pool(q, a) for q in _need for a in ANCH if a != q}; keys = sorted(set(PR_.values())); EX = {}
    for i in range(0, len(keys), 100):
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "getMultipleAccounts", "params": [keys[i:i + 100], {"encoding": "base64", "dataSlice": {"offset": 0, "length": 0}}]}).encode()
        for att in range(6):
            try:
                with urllib.request.urlopen(urllib.request.Request(os.environ.get("POOL_RPC", "https://api.mainnet-beta.solana.com"), body, {"Content-Type": "application/json"}), timeout=60) as r_:
                    EX.update(zip(keys[i:i + 100], (v is not None for v in json.load(r_)["result"]["value"]))); break
            except Exception: time.sleep(3 + 3 * att)
    for q in _need:
        if all(PR_[(q, a)] in EX for a in ANCH if a != q): POOLS[q] = [a[:8] for a in ANCH if a != q and EX[PR_[(q, a)]]]
    try: json.dump(POOLS, open(PJS, "w"))
    except Exception: pass
def route(q): return "SOL" if q in (SOLQ, WSOL) else "held" if q[:8] in HELD else ("pool" if POOLS[q] else "no route") if q in POOLS else "?"
if os.environ.get("REACH") == "1":
    if not any(len(x) > 5 for v in B.values() for x in v): sys.exit("REACH=1 needs copies that carry their token: run sss qqq exit once (a new tape read)")
    B = {w: [x for x in v if route(x[4]) in ("SOL", "held", "pool")] for w, v in B.items()}; B = {w: v for w, v in B.items() if v}
ts = sorted(x[0] for v in B.values() for x in v); days = sorted({int(t // 86400) for t in ts}); TM = days[len(days) // 2] * 86400.0
utc = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc)
print(f"AN EXIT FOR EACH WALLET, AND DOES IT HOLD UNSEEN? {len(B) - (W4 in B)} wallets and wallet 4, every buy of 0.1+ SOL ({utc(ts[0]):%b %d} to {utc(ts[-1]):%b %d}; half 1 "
      f"before {utc(TM):%b %d}), bought a FULL SLOT LATE, refused over 1.5x its price, 1.3% fees, {len(GRID)} exits (take profit 2 / 3 / 4x / none x timer 300 / 600 / 1200 s x "
      f"stall 180 x sell pressure [5, 60, 30] x trail [1.5, 0.4] x its early sale). Means in % of the stake a copy. qqq's exit = {name(GRID[QQQ])}.")
print(f"\n   {'wallet':9s} {'':3s} {'buys':>5s} | {'qqq exit h1':>11s} {'h2':>7s} | {'best of h1 -> on h2':>48s} {'vs qqq':>7s} | {'best of h2 -> on h1':>48s} {'vs qqq':>7s} | verdict")
RES = {}; GAIN = []
for w, v in B.items():
    kind = WANT.get(w[:8], "all"); ms = 1.3 if w == W4 else MINS.get(w[:8], 0.1)
    L = sorted((x for x in v if (kind == "all" or x[1] == (kind == "tok")) and x[2] >= ms - 1e-9), key=lambda x: x[0])
    few = (lambda M_, t_: RES.__setitem__(w, (kind, L, M_, t_, spec(FIXX[w[:8]]) if FIXX.get(w[:8]) else QQQ, False)))   # (too few for the pick: its fixed exit in the tables below)
    if not L: continue
    if len(L) < 40: print(f"   {w[:8]:9s} {kind:3s} {len(L):5d} | too few buys"); few(np.stack([x[3] for x in L]).astype(float), np.array([x[0] for x in L])); continue
    M = np.stack([x[3] for x in L]).astype(float); t = np.array([x[0] for x in L]); a = t < TM; b = ~a
    if a.sum() < 15 or b.sum() < 15: print(f"   {w[:8]:9s} {kind:3s} {len(L):5d} | too few buys in one half"); few(M, t); continue
    m1 = M[a].mean(axis=0); m2 = M[b].mean(axis=0); b1 = int(np.argmax(m1)); b2 = int(np.argmax(m2))
    g1 = m2[b1] - m2[QQQ]; g2 = m1[b2] - m1[QQQ]; own = g1 > 0 and g2 > 0 and m2[b1] > 0 and m1[b2] > 0
    if w != W4: GAIN += [g1, g2]
    pick = int(np.argmax(np.minimum(m1, m2))) if own else QQQ
    fx = FIXX.get(w[:8])
    if fx: pick = spec(fx)
    RES[w] = (kind, L, M, t, pick, own)
    print(f"   {w[:8]:9s} {kind:3s} {len(L):5d} | {m1[QQQ] * 100:+10.1f}% {m2[QQQ] * 100:+6.1f}% | {name(GRID[b1]):38s} {m2[b1] * 100:+8.1f}% {g1 * 100:+6.1f} | "
          f"{name(GRID[b2]):38s} {m1[b2] * 100:+8.1f}% {g2 * 100:+6.1f} | " + (f"OWN EXIT: {name(GRID[pick])}" if own else "QQQ'S EXIT") + ("   <- wallet 4 as qqq copies it" if w == W4 else ""))
if GAIN:
    G = np.array(GAIN)
    print(f"\n   THE METHOD'S OWN CHECK: over the {len(G)} picks (each wallet's best exit of one half, scored on its other half), against qqq's exit on that same unseen half: "
          f"mean {G.mean() * 100:+.1f} points a copy, {int((G > 0).sum())} of {len(G)} better. " + ("The picks beat qqq's exit unseen: a wallet's own exit means something."
          if G.mean() > 0 and (G > 0).mean() > 0.5 else "The picks do NOT beat qqq's exit on halves they did not see: a wallet's 'best exit' is its luckiest, as on Dec 3-4."))

# ---- one setting at a time, every listed wallet's buys together (far more copies than any one wallet has)
ALL = [(x[0], x[3]) for w, v in B.items() if w != W4 for x in v if WANT.get(w[:8], "all") == "all" or x[1] == (WANT.get(w[:8]) == "tok")]
if ALL:
    M = np.stack([x[1] for x in ALL]).astype(float); t = np.array([x[0] for x in ALL]); a = t < TM
    print(f"\n   ONE SETTING AT A TIME, the others as qqq runs, all {len(ALL):,} buys of the listed wallets together (half 1 | half 2, % a copy):")
    base = list(GRID[QQQ])
    for dim, vals, lab in ((0, TPS, "take profit"), (1, TMS, "timer"), (2, STS, "stall"), (3, PRS, "sell pressure"), (4, TRS, "trail"), (5, ITS, "its early sale")):
        cells = []
        for k, val in enumerate(vals):
            g = list(base); g[dim] = k; j = GRID.index(tuple(g))
            cells.append(f"{('none' if val in (None, False) else 'on' if val is True else (str(val[0]) + '/' + str(val[1]) if isinstance(val, tuple) else f'{val:g}')):>8s} "
                         f"{M[a, j].mean() * 100:+5.1f} | {M[~a, j].mean() * 100:+5.1f}" + (" *" if j == QQQ else "  "))
        print(f"      {lab:15s} " + "   ".join(cells))
    print("      (* = qqq's setting. A change is worth making only where one value wins in BOTH halves.)")

# ---- the exit each wallet gets, by day: the unit's numbers
print(f"\n   THE EXIT EACH WALLET GETS, {ST:g} SOL a copy, every copy counted, a full slot late" + (f"; its buys of at least: " + ", ".join(f"{k} {v:g}" for k, v in MINS.items()) if MINS else "")
      + (" (a bigger stake moves the curve more than the 0.25 SOL replay: slightly optimistic)" if ST > 0.25 else "") + ":")
print(f"   {'wallet':9s} {'':3s} | {'exit':44s} | {'copies':>6s} {'SOL':>7s} {'h1':>6s} {'h2':>6s} | {'days up':>8s} {'worst day':>9s} {'best day %':>10s} | {'DRAWDOWN':>8s} {'SOL / dd':>8s} {'a day':>5s}")
for w, (kind, L, M, t, pick, own) in RES.items():
    a = M[:, pick] * ST; cum = np.cumsum(a); dd = float(np.max(np.maximum.accumulate(np.maximum(cum, 0)) - cum)); D = collections.defaultdict(float)
    for tt, av in zip(t, a): D[int(tt // 86400)] += av
    dv = np.array(list(D.values())); tot = float(a.sum())
    print(f"   {w[:8]:9s} {kind:3s} | {name(GRID[pick]):44s} | {len(L):6d} {tot:+7.2f} {a[t < TM].sum():+6.2f} {a[t >= TM].sum():+6.2f} | {int((dv > 0).sum()):3d} of {len(dv):2d} {dv.min():+9.2f} "
          f"{(dv.max() / tot * 100 if tot > 0 else float('nan')):9.0f}% | {-dd:+8.2f} {(tot / dd if dd > 0 else float('nan')):8.2f} {len(L) / max(1, len(dv)):5.1f}" + ("   <- wallet 4" if w == W4 else ""))
# ---- the take profit alone, each wallet on the exit it runs (Dec 5, the owner: "lets test")
if len(TPS) > 4 or os.environ.get("TPS"):
    print(f"\n   THE TAKE PROFIT ALONE, each wallet on the exit it runs with only the take profit changed, {ST:g} SOL a copy, every copy, a full slot late: "
          f"SOL half 1 | half 2, and the max drawdown, for each take profit (x = over the price its buy left; * = what it runs):")
    print(f"   {'wallet':9s} {'':3s} | " + " | ".join(f"{('none' if x is None else f'{x:g}x'):^22s}" for x in TPS))
    POOL = collections.defaultdict(list)
    for w, (kind, L, M, t, pick, own) in RES.items():
        g = list(GRID[pick]); cells = []
        for k in range(len(TPS)):
            g[0] = k; j = GRID.index(tuple(g)); a = M[:, j] * ST; cum = np.cumsum(a); dd = float(np.max(np.maximum.accumulate(np.maximum(cum, 0)) - cum))
            cells.append(f"{a[t < TM].sum():+5.2f} {a[t >= TM].sum():+5.2f} {-dd:+5.2f}{'*' if j == pick else ' '}")
            if w != W4: POOL[k].append((t, a))
        print(f"   {w[:8]:9s} {kind:3s} | " + " | ".join(cells) + ("   <- wallet 4" if w == W4 else ""))
    cells = []
    for k in range(len(TPS)):
        t = np.concatenate([x[0] for x in POOL[k]]); a = np.concatenate([x[1] for x in POOL[k]]); o = np.argsort(t); a2 = a[o]; cum = np.cumsum(a2)
        dd = float(np.max(np.maximum.accumulate(np.maximum(cum, 0)) - cum)); D = collections.defaultdict(float)
        for tt, av in zip(t[o], a2): D[int(tt // 86400)] += av
        cells.append(f"{a[t < TM].sum():+5.2f} {a[t >= TM].sum():+5.2f} {-dd:+5.2f} ")
    print(f"   {'THE SIX':13s} | " + " | ".join(cells) + "   (all six together, one running total: its drawdown)")
    print("   READ IT: a take profit is better only if it makes more in BOTH halves; it is safer only if the drawdown is smaller for about the same SOL.")

# ---- what to copy: coin kind x buy size (Dec 5, the owner: "for qqq we didnt trade its sol coins and buy size less than 1.3 sol because
# it lost on our copies, you made these tests?"): every buy of each wallet, both coin kinds, by the size of ITS buy, on the exit it runs
BANDS = ((0.1, 0.25), (0.25, 0.5), (0.5, 1.0), (1.0, 1e9))
print(f"\n   WHAT TO COPY, each wallet's buys by coin kind and by the size of ITS buy (SOL), on the exit it gets, a full slot late: copies, mean % a copy "
      f"half 1 | half 2. DROP = 10+ copies in each half and negative in both (as wallet 4's SOL coins and small buys); few = under 10 in a half.")
print(f"   {'wallet':9s} {'coins':5s} | " + " | ".join(f"{(f'{lo:g}-{hi:g}' if hi < 1e8 else f'{lo:g}+'):^28s}" for lo, hi in BANDS) + f" | {'all sizes':^28s}")
for w, v in B.items():
    pick = RES[w][4] if w in RES else spec(FIXX[w[:8]]) if w[:8] in FIXX else QQQ   # (a wallet with too few buys for the pick keeps its fixed exit: Dec 5, 3SiQo8MJ on Nov 25-27)
    for tokc, lab in ((False, "SOL"), (True, "token")):
        cells = []
        for lo, hi in BANDS + ((0.1, 1e9),):
            L = [x for x in v if x[1] == tokc and lo - 1e-9 <= x[2] < hi]
            a = np.array([x[3][pick] for x in L if x[0] < TM], float); b = np.array([x[3][pick] for x in L if x[0] >= TM], float)
            if not len(L): cells.append(f"{'-':^28s}"); continue
            tag = "few" if min(len(a), len(b)) < 10 else "DROP" if a.mean() < 0 and b.mean() < 0 else "ok" if a.mean() > 0 and b.mean() > 0 else "mixed"
            cells.append(f"{len(L):4d} {(a.mean() * 100 if len(a) else float('nan')):+6.1f} | {(b.mean() * 100 if len(b) else float('nan')):+6.1f} {tag:5s}")
        print(f"   {w[:8]:9s} {lab:5s} | " + " | ".join(cells) + ("   <- wallet 4 (qqq copies its token buys of 1.3+)" if w == W4 else ""))
# ---- the token paid with (Dec 5, the owner on p06's two missed buys, paid with USDC and AMZNx: "would these have been wins or losses,
# and if it is a big part of p6, worth adding"): each wallet's copies by the token its buy was paid with, on the exit it gets, and its
# copies of the coins named in COINS (first letters, comma-separated). Copies saved before Dec 5 carry no token: nothing printed.
SYMS = {"3NZ9JMVB": "WBTC", "pumpCmXq": "PUMP", "SPCXxcqX": "SPCX", "TTWofwAg": "TTWO", "he1iusmf": "hSOL", "Xsc9qvGR": "NVDAx", "EPjFWdd5": "USDC",
        "98kfF7rm": "PAID", "Xs3eBt7u": "AMZNx", "XsbEhLAt": "AAPLx", "GTA6ot7g": "GTA6", "ANTBTZQ1": "ANT", "SQQQAa3g": "SQQQ"}
if any(len(x) > 5 for v in B.values() for x in v):
    print(f"\n   BY THE TOKEN ITS BUY WAS PAID WITH, each wallet's copies in its unit's slice, on the exit it gets, {ST:g} SOL a copy, a full slot late: "
          f"copies, mean % a copy half 1 | half 2, SOL. held = a float the units hold now ({', '.join(SYMS.get(h, h) for h in sorted(HELD))}); the others cannot be bought.")
    TOK = collections.defaultdict(list); PER = {}; PICK = {}
    for w, v in B.items():
        kind = WANT.get(w[:8], "all"); ms = 1.3 if w == W4 else MINS.get(w[:8], 0.1); pick = RES[w][4] if w in RES else spec(FIXX[w[:8]]) if w[:8] in FIXX else QQQ
        L = [x for x in v if len(x) > 5 and (kind == "all" or x[1] == (kind == "tok")) and x[2] >= ms - 1e-9]
        if not L: continue
        G = collections.defaultdict(list)
        for x in L: G["SOL" if x[4] in (SOLQ, WSOL) else x[4]].append(x)
        cells = []
        for q, X in sorted(G.items(), key=lambda kv: -len(kv[1])):
            a = [x[3][pick] for x in X if x[0] < TM]; b = [x[3][pick] for x in X if x[0] >= TM]
            lab = "SOL" if q == "SOL" else SYMS.get(q[:8], q[:8]) + (" held" if q[:8] in HELD else " pool" if route(q) == "pool" else "")
            cells.append(f"{lab} {len(X)}: {(np.mean(a) * 100 if a else float('nan')):+.1f} | {(np.mean(b) * 100 if b else float('nan')):+.1f}% {sum(a + b) * ST:+.2f}")
        print(f"   {w[:8]:9s} {kind:3s} | " + "   ".join(cells[:8]) + ("   <- wallet 4" if w == W4 else ""))
        PER[w] = G; PICK[w] = pick
        if w != W4:
            for q, X in G.items(): TOK[q] += [(x[0], x[3][pick]) for x in X]
    print(f"\n   EACH WALLET BY TOKEN (the table below, wallet by wallet; tokens with 3+ copies; route: held / pool / no route, see THE FLOATS): copies half 1 + half 2, mean % a copy half 1 | half 2, SOL at {ST:g}")
    for w, G in PER.items():
        print(f"   {w[:8]}" + ("  (wallet 4, as qqq copies it)" if w == W4 else ""))
        for q, X in sorted(G.items(), key=lambda kv: -len(kv[1])):
            if len(X) < 3: continue
            a = [x[3][PICK[w]] for x in X if x[0] < TM]; b = [x[3][PICK[w]] for x in X if x[0] >= TM]
            lab = "SOL coins" if q == "SOL" else SYMS.get(q[:8], q[:8]); rt = "SOL" if q == "SOL" else route(q)
            print(f"      {lab:10s} {rt:8s} {len(a):4d} + {len(b):<4d} {(np.mean(a) * 100 if a else float('nan')):+6.1f} | {(np.mean(b) * 100 if b else float('nan')):+6.1f}%  {sum(a + b) * ST:+6.2f} SOL")
        RT = collections.defaultdict(lambda: [0, 0.0]); RS = collections.defaultdict(lambda: [0, 0.0])
        for q, X in G.items():
            rt = "SOL" if q == "SOL" else route(q); v_ = sum(x[3][PICK[w]] for x in X) * ST
            RT[rt][0] += len(X); RT[rt][1] += v_
            if len(X) < 3: RS[rt][0] += len(X); RS[rt][1] += v_
        print("      BY ROUTE, every token: " + "   ".join(f"{k} {n} copies {v_:+.2f} SOL" for k, (n, v_) in sorted(RT.items()))
              + ("   (of which in tokens with 1-2 copies: " + ", ".join(f"{k} {n} {v_:+.2f}" for k, (n, v_) in sorted(RS.items())) + ")" if RS else ""))
    print(f"\n   THE FLOATS, all the listed wallets but wallet 4 together, by THE FIXED SETUP's rule (a float is dropped when its copies lose in both "
          f"halves on 10+ copies each, added only when positive in both with 20+ copies; route: held = a float we hold, pool = bought through a PumpSwap pool from SOL or a float, no route = only a float of its own buys it): copies half 1 + half 2, mean % a copy half 1 | half 2, SOL at {ST:g}")
    for q, X in sorted(TOK.items(), key=lambda kv: -len(kv[1])):
        if q == "SOL" or len(X) < 5: continue
        a = [r for t, r in X if t < TM]; b = [r for t, r in X if t >= TM]; ma = np.mean(a) if a else float("nan"); mb = np.mean(b) if b else float("nan")
        held = q[:8] in HELD; rt = route(q)
        if rt == "pool": v_ = "bought through its pool"
        else: v_ = ("DROP" if min(len(a), len(b)) >= 10 and ma < 0 and mb < 0 else "keep" if min(len(a), len(b)) >= 10 else "keep (few)") if held else ("ADD" if len(X) >= 20 and a and b and ma > 0 and mb > 0 else "no")
        print(f"      {SYMS.get(q[:8], q[:8]):9s} {rt:8s} {len(a):4d} + {len(b):<4d} {ma * 100:+6.1f} | {mb * 100:+6.1f}%  {sum(a + b) * ST:+6.2f} SOL   {v_}")
    CO = [c for c in os.environ.get("COINS", "").split(",") if c]
    if CO:
        print(f"\n   THE COINS NAMED (COINS=...), each copy on its wallet's exit, {ST:g} SOL a copy, a full slot late:")
        for w, v in B.items():
            pick = RES[w][4] if w in RES else spec(FIXX[w[:8]]) if w[:8] in FIXX else QQQ
            for x in v:
                if len(x) > 5 and any(x[5].startswith(c) for c in CO):
                    print(f"   {w[:8]:9s} {x[5][:8]}  {utc(x[0]):%m-%d %H:%M:%S} UTC  its {x[2]:.3f} SOL  paid with {SYMS.get(x[4][:8], x[4][:8]) if x[4] not in (SOLQ, WSOL) else 'SOL'}"
                          f"  ->  {x[3][pick] * 100:+.1f}%  {x[3][pick] * ST:+.4f} SOL  ({name(GRID[pick])})")
print("   READ IT: a wallet keeps qqq's exit unless its own pick held on BOTH unseen halves. DRAWDOWN is what the same copies fell from a high on the tape with "
      "every copy counted: the unit's stop (no new buys once its realized total is that far under zero). Live holds one or two coins at a time, so it buys fewer copies than this.")
