#!/usr/bin/env python3
# qqqreal.py (`sss qqq real`; Dec 5, the owner on "some of these are real, some are not": "ok know which are real"). The wallets of
# sss qqq short that HOLD a slot late were picked on their buys of 0.5+ SOL over both halves of the tape: no unseen day is left for
# them. But every search has only ever looked at buys of 0.5+ SOL. THEIR SMALLER BUYS (0.1 to 0.5 SOL) WERE NEVER SEEN BY ANY PICK:
# the same trader, the same days, other coins. If a wallet's edge is its coin picking, its small buys carry it too; if the list
# caught it on luck, they will not. So, from the raw tape (two passes, about 10 minutes), every buy of 0.1+ SOL of those wallets,
# the replay that reproduced qqq (qqqtrades.py's engine: qqq's rules, the sale at the end of the decision's slot), bought at the end
# of its slot (END) and a full slot late (NEXT), refused over 1.5x its price, 1.3% of the stake for the round trip's fees:
#   SEEN   its buys of 0.5+ SOL (what the list was picked on: must read like sss qqq short, or this replay is not the same);
#   UNSEEN its buys of 0.1 to 0.5 SOL;
# and for each wallet the chance that its true mean a copy (a full slot late, all its buys) is zero or less, by resampling its copies.
# THE VERDICT, fixed before the run: CONFIRMED = 20+ unseen copies with a mean above 0 a full slot late AND under 10% chance of a
# true mean of zero or less; NOT CONFIRMED = 20+ unseen copies at or under 0; CANNOT TELL = fewer than 20 unseen copies.
# Wallet 4 on the same lines (token coins: seen = 1.3+ SOL as qqq copies, unseen = its 0.1 to 1.3 SOL buys, which qqq never copied).
#   sudo /opt/rugsnipe/rvenv/bin/python -I qqqreal.py /var/lib/rugsnipe-tape /var/lib/rugsnipe-screen/findclean [PRICES_JSON]
import collections, datetime as dt, glob, gzip, json, math, os, re, sys, time
import numpy as np
import warnings; warnings.simplefilter("ignore")

TAPE, FC = sys.argv[1], sys.argv[2]; PJ = sys.argv[3] if len(sys.argv) > 3 else "/var/lib/rugsnipe-screen/sss/prices.json"
W4 = "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"; OURW = "Eao8T2Pk2aDzPWUFCA8si7oWd5ndFKfnX3HjYMpERst6"
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
TP, HOLD, STALL, PRESS, EARLY, EARLY_PX, TRAIL, PMAX, SPS, FEES = 4.0, 600, 180, (5, 60, 30), (30, 290), 1.5, (1.5, 0.4), 1.5, 2.5, 0.013
T0 = time.time()
def prog(s): print(f"progress {(time.time() - T0) / 60:5.1f} min: {s}", file=sys.stderr, flush=True)


# ---- the wallets: sss qqq short's "HOLDS a slot late" lines (their coin kind), and wallet 4
WANT = collections.OrderedDict()
for l in open(os.path.join(FC, "qqqshort.txt")):
    m = re.match(r"\s+([1-9A-HJ-NP-Za-km-z]{8})\s+(tok|sol|all)\s+#\d+ \|.*\| (HOLDS a slot late)", l)
    if m and m.group(1) != W4[:8]: WANT.setdefault(m.group(1), set()).add(m.group(2))
WANT[W4[:8]] = {"tok"}
if len(WANT) < 2: sys.exit("no wallet that holds a slot late in qqqshort.txt: sss qqq short first")
RATE = {SOLQ: 1.0, WSOL: 1.0}
try:
    pr = json.load(open(PJ)); su = (pr.get(WSOL) or {}).get("usdPrice")
    for q_, v in pr.items():
        if su and v and v.get("usdPrice") and v.get("decimals") is not None: RATE[q_] = v["usdPrice"] / su * 1e9 / 10 ** v["decimals"]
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


# (REPORT_ONLY=1: no tape read, the report again on the copies the last run saved, qqqreal_copies.json: a new column is a new line
# here, not a new read)
SAVE = os.path.join(FC, "qqqreal_copies.json"); REPORT_ONLY = os.environ.get("REPORT_ONLY") == "1" and os.path.exists(SAVE)
if REPORT_ONLY: files = []
# ---- pass 1: those wallets' buys (which coins, when)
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
    if W_ and t - 5 <= W_[-1][1]: W_[-1][1] = max(W_[-1][1], t + 700)
    else: W_.append([t - 5, t + 700])
LISTED = set(FULL.values())
prog(f"pass 1 done: {n:,} lines, {len(WIN):,} coins bought by {len(FULL)} wallets")
# ---- pass 2: every trade of those coins inside the windows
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
                   float(r.get("vtok") or 0), float(vq or 0), float((r.get("fee") or 0) + (r.get("creator_fee") or 0)), rt, q not in (SOLQ, WSOL)))
    kept += 1
prog(f"pass 2 done: {kept:,} trades of {len(RAW):,} coins")


def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None


class Coin:   # (qqqtrades.py's Coin: the others' rows only, vt0 = the curve without our own tokens)
    def __init__(s, R):
        isB = np.array([r[3] == "B" for r in R], bool); buy = np.array([r[2] for r in R], bool); tok = np.array([r[5] for r in R]); qa = np.array([r[4] for r in R])
        vt = np.array([r[6] for r in R]); vq = np.array([r[7] for r in R]); fee = np.array([r[8] for r in R])
        fr = np.where(qa > 0, fee / np.where(qa > 0, qa, 1), 0.0); fr = fr[(fr > 0) & (fr < 0.1)]; s.f = float(np.median(fr)) if len(fr) else 0.0125
        ours = np.maximum(np.cumsum(np.where(isB, np.where(buy, tok, -tok), 0.0)), 0.0); o = np.flatnonzero(~isB); s.m = len(o)
        s.slot = np.array([r[0] for r in R], np.int64)[o]; s.ts = np.array([r[1] for r in R])[o]; s.buy = buy[o]; s.user = [R[i][3] for i in o]; s.qa = qa[o]
        s.vt0 = (vt + ours)[o]; s.K = (vt * vq)[o]; s.rate = R[0][9]; s.tokc = R[0][10]

    def sellq(s, k, H):
        v0 = s.vt0[k]; return s.K[k] / (v0 - H) - s.K[k] / v0 if v0 > H > 0 else 0.0

    def buyt(s, k, q):
        v0 = s.vt0[k]; return v0 - s.K[k] / (s.K[k] / v0 + q) if v0 > 0 and q > 0 else 0.0


def engine(c, isW, iw, jf, px):
    """qqq's rules from our fill after row jf (engine.rs as qqqtrades.py replays it): (the last row the decision saw, the decision's slot)"""
    tW = c.ts[iw]; hi = 0.0; hi_t = max(c.ts[jf], tW); entry = px[jf]; flow = collections.deque(); net = 0; last = None
    clock = lambda k, T: (k, int(c.slot[k]))   # (a clock decision sells on the state it saw: closest to live, qqqtrades.py v2's ENG A on stall exits)
    for k in range(jf + 1, c.m):
        t = c.ts[k]; T = min(tW + HOLD, hi_t + STALL if hi >= entry else math.inf)
        if T < t: return clock(k - 1, T)
        p = px[k]
        if p > hi: hi = p; hi_t = t
        if not isW[k]:
            sl = not c.buy[k]; flow.append((t, sl)); net += 1 if sl else -1; last = t
            while flow and last - flow[0][0] > PRESS[1]: net -= 1 if flow.popleft()[1] else -1
        if (isW[k] and not c.buy[k] and EARLY[0] <= t - tW < EARLY[1] and p < EARLY_PX) or p >= TP or t - tW >= HOLD or (last is not None and last - tW >= PRESS[2] and net >= PRESS[0]) \
                or (hi >= entry and t - hi_t >= STALL) or (hi >= TRAIL[0] and p <= hi * (1 - TRAIL[1])):
            return k, int(c.slot[k])
    k = c.m - 1; return clock(k, max(min(tW + HOLD, hi_t + STALL if hi >= entry else math.inf), c.ts[k]))


def forward(c, isW, iw, d_in):
    je = max(iw, int(np.searchsorted(c.slot, c.slot[iw] + d_in, "right")) - 1)
    if je + 1 >= c.m: return None
    px = (c.vt0[iw] / np.where(c.vt0 > 0, c.vt0, np.nan)) ** 2
    if not px[je] <= PMAX: return "over"
    q = 0.25e9 / c.rate / (1 + c.f); H = c.buyt(je, q)
    if H <= 0: return None
    k, sdec = engine(c, isW, iw, je, px); kk = max(k, int(np.searchsorted(c.slot, sdec, "right")) - 1)
    return c.sellq(kk, H) * (1 - c.f) / (q * (1 + c.f)) - 1 - FEES


B = collections.defaultdict(list)   # wallet -> (t, token coin, its SOL, END, NEXT)
for mi, (m, R) in enumerate(RAW.items()):
    if len(R) < 6: continue
    c = Coin(R)
    for w in {u for u in c.user if u in LISTED}:
        isW = np.array([u == w for u in c.user], bool)
        for iw in np.flatnonzero(isW & c.buy):
            iw = int(iw); sol = c.qa[iw] * c.rate / 1e9
            if sol < 0.1 or c.m - iw < 3: continue
            e = forward(c, isW, iw, 0); nx = forward(c, isW, iw, 1)
            if e is None: continue
            B[w].append((float(c.ts[iw]), bool(c.tokc), float(sol), e, nx))
    if mi % 5000 == 0: prog(f"replay: {mi:,} of {len(RAW):,} coins")

if REPORT_ONLY: B = collections.defaultdict(list, {w: [tuple(x) for x in v] for w, v in json.load(open(SAVE)).items()})
else:
    try: json.dump(B, open(SAVE, "w"))
    except OSError: pass
ts = sorted(x[0] for v in B.values() for x in v); days = sorted({int(t // 86400) for t in ts}); TM = days[len(days) // 2] * 86400.0
rng = np.random.default_rng(7)


def cell(L, k):
    a = np.array([x[k] for x in L if isinstance(x[k], float)])
    if not len(a): return "   0     n/a   n/a", a
    return f"{len(a):4d} {a.mean() * 100:+6.1f}% {np.mean(a >= 1.0) * 100:4.1f}%", a


def chance(a):
    if len(a) < 20: return None
    return float(np.mean(rng.choice(a, (4000, len(a))).mean(axis=1) <= 0))


print(f"WHICH ARE REAL? The {len(B) - 1} wallets of sss qqq short that hold a slot late, and wallet 4: every buy of 0.1+ SOL from the raw tape "
      f"({dt.datetime.fromtimestamp(ts[0], dt.timezone.utc):%b %d} to {dt.datetime.fromtimestamp(ts[-1], dt.timezone.utc):%b %d}), the replay that reproduced qqq, bought at the END of its slot and a "
      f"full slot late (NEXT), refused over 1.5x its price, 1.3% of the stake for fees. SEEN = its buys of 0.5+ SOL (what the list was picked on); UNSEEN = its buys of "
      f"0.1-0.5 SOL (no pick ever looked at them). Each cell: copies, mean % of the stake, runners (+100% or more). chance = the chance its true mean a copy, a full slot "
      f"late, is zero or less (its copies resampled 4,000 times).")
print(f"\n   {'wallet':9s} {'':3s} | {'SEEN END':>17s} | {'SEEN NEXT':>17s} | {'UNSEEN END':>17s} | {'UNSEEN NEXT':>17s} | {'un. NEXT h1':>17s} | {'un. NEXT h2':>17s} | {'ALL NEXT':>17s} | {'chance':>6s} | verdict")
OUT = []
for w, v in B.items():
    for kind in sorted(WANT.get(w[:8], {"all"})):
        L = [x for x in v if kind == "all" or x[1] == (kind == "tok")]
        cut = 1.3 if w == W4 else 0.5
        seen = [x for x in L if x[2] >= cut - 1e-9]; un = [x for x in L if x[2] < cut - 1e-9]
        se, _ = cell(seen, 3); sn, _ = cell(seen, 4); ue, _ = cell(un, 3); un_s, ua = cell(un, 4)
        u1, _ = cell([x for x in un if x[0] < TM], 4); u2, _ = cell([x for x in un if x[0] >= TM], 4); al, aa = cell(L, 4); ch = chance(aa)
        verdict = ("CANNOT TELL (few unseen buys)" if len(ua) < 20 else "NOT CONFIRMED" if ua.mean() <= 0 else "CONFIRMED" if ch is not None and ch < 0.10 else "unseen positive, not sure")
        OUT.append((["CONFIRMED", "unseen positive, not sure", "CANNOT TELL (few unseen buys)", "NOT CONFIRMED"].index(verdict), -(ua.mean() if len(ua) else -9),
                    f"   {w[:8]:9s} {kind:3s} | {se} | {sn} | {ue} | {un_s} | {u1} | {u2} | {al} | {'n/a' if ch is None else f'{ch * 100:4.0f}%':>6s} | {verdict}"
                    + ("   <- wallet 4 (seen = 1.3+ SOL, unseen = 0.1-1.3)" if w == W4 else "")))
for _, _, s in sorted(OUT): print(s)

# ---- by day (Dec 5, the owner: "why not also check by max drawdown and positive days?")
ST = 0.25
print(f"\nTHE SAME WALLETS BY DAY: every buy of 0.1+ SOL, a full slot late, {ST:g} SOL a copy, every copy counted (SOL = the sum of its copies). days up = days "
      f"with a positive sum of the days it bought; drawdown = the deepest fall of its running total from a high; best day % = the share of its total made on "
      f"its single best day; SOL / drawdown = how many times its total covers its worst fall. Ranked by SOL / drawdown; wallet 4 is the ruler (qqq, real money: "
      f"+9.12 SOL, 9 of 14 days up, worst day -2.81).")
print(f"\n   {'wallet':9s} {'':3s} | {'copies':>6s} {'SOL':>7s} | {'days up':>8s} {'worst day':>9s} {'best day':>8s} {'best day %':>10s} | {'drawdown':>8s} {'SOL / dd':>8s} | "
      f"{'h1 SOL':>7s} {'h2 SOL':>7s} | verdict above")
DAY = []
for w, v in B.items():
    for kind in sorted(WANT.get(w[:8], {"all"})):
        L = sorted((x for x in v if (kind == "all" or x[1] == (kind == "tok")) and isinstance(x[4], float)), key=lambda x: x[0])
        if len(L) < 20: continue
        a = np.array([x[4] for x in L]) * ST; t = np.array([x[0] for x in L]); cum = np.cumsum(a); dd = float(np.max(np.maximum.accumulate(np.maximum(cum, 0)) - cum))
        D = collections.defaultdict(float)
        for tt, av in zip(t, a): D[int(tt // 86400)] += av
        dv = np.array(list(D.values())); tot = float(a.sum()); best = float(dv.max())
        ver = next((o[2].rsplit("| ", 1)[1].split("   <-")[0] for o in OUT if o[2].startswith(f"   {w[:8]:9s} {kind:3s}")), "")
        DAY.append((-(tot / dd) if dd > 0 else -99, f"   {w[:8]:9s} {kind:3s} | {len(L):6d} {tot:+7.2f} | {int((dv > 0).sum()):3d} of {len(dv):2d} {dv.min():+9.2f} {best:+8.2f} "
                    f"{(best / tot * 100 if tot > 0 else float('nan')):9.0f}% | {-dd:+8.2f} {(tot / dd if dd > 0 else float('nan')):8.2f} | "
                    f"{float(a[t < TM].sum()):+7.2f} {float(a[t >= TM].sum()):+7.2f} | {ver}" + ("   <- wallet 4, every token buy of 0.1+ SOL" if w == W4 else "")))
for _, s in sorted(DAY): print(s)
L4 = sorted((x for x in B.get(W4, []) if x[1] and x[2] >= 1.3 - 1e-9 and isinstance(x[4], float)), key=lambda x: x[0])
if L4:
    a = np.array([x[4] for x in L4]) * ST; cum = np.cumsum(a); dd = float(np.max(np.maximum.accumulate(np.maximum(cum, 0)) - cum)); D = collections.defaultdict(float)
    for x, av in zip(L4, a): D[int(x[0] // 86400)] += av
    dv = np.array(list(D.values()))
    print(f"   wallet 4 as qqq copies it (token coins, 1.3+ SOL), the same way: {len(L4)} copies {a.sum():+.2f} SOL, days up {int((dv > 0).sum())} of {len(dv)}, worst day "
          f"{dv.min():+.2f}, best day {dv.max():+.2f}, drawdown {-dd:+.2f}, SOL / drawdown {(a.sum() / dd if dd > 0 else float('nan')):.2f}")
print("   READ IT: a wallet whose SOL is one day's (best day % near or over 100) or whose drawdown is as big as its total has shown nothing steady. These are the "
      "same copies as above (the buys of 0.5+ SOL were what the list was picked on): the days are a second look at them, not new evidence.")
nun = sum(1 for o in OUT if o[0] < 2)
print(f"\n   READ IT: SEEN must read like sss qqq short's END and NEXT columns (the same wallets, the same buys, replayed from the raw tape here): if it does not, "
      f"stop. UNSEEN is the test: buys no pick looked at. CONFIRMED = positive on them a full slot late, and its whole book unlikely to be luck. A wallet that sizes "
      f"its bets by conviction can be real and still weak on its small buys (wallet 4's own line shows how much): NOT CONFIRMED means 'the tape gives no second "
      f"reason to believe it', not 'it loses'. {nun} of {len(OUT)} lines have unseen buys that are positive.")
