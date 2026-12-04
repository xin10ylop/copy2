#!/usr/bin/env python3
# signals.py (`sss signals`; Dec 4 night, the owner: "forget about it, lets move on to another strategy, that makes at least 5 sol a
# day ... we have the tape"). Copying a wallet is a race to its slot that our bot loses one time in two (sss find clean land): this
# copies NOBODY. Every SOL-priced pump.fun coin created on the tape, its first 30 minutes, and a few RULES on what the coin itself does,
# each a moment the bot can see on its feed and act on:
#   flowXinT     net SOL bought (buys - sales, everyone) reaches X SOL within T s of the coin's creation
#   buyersNinT   N different buyers within T s of its creation
#   progP        the SOL really in the curve first reaches P (it completes at about 85 SOL: a coin on its way)
#   ageAprogP    the coin is A s old or more and has P SOL in its curve (later entries, out of the snipers' race)
# Our buy lands in the NEXT slot after the moment (the bot sees the trade in its slot, sends, lands a slot later): land1 = after
# that slot's first trade, landslot = after its last (sss find clean land's two models). The exits, all over OUR fill: take profit
# 1.3 / 1.5 / 2x, out at 60 / 300 s, with or without a stop at 0.7x; each sale fills at the first trade a slot after the rule fires.
# 0.25 SOL a copy, the curve's 1.25% each way and the 0.0064 SOL round trip charged; our own buy's weight kept in every later price
# (as units.py). A coin that completes its curve is valued at its last curve trade (its pool trades are not on this tape).
# THE REPORT: every rule x exit x landing on the FIRST half of the days and the SECOND, SOL a day, % a copy, copies a day, days up,
# without the best 5; then the same with at most K copies open at once (the capital we have); the pick made on half 1 judged on
# half 2; and what each would need to make 5 SOL a day.
# (and the owner: "it catches token buys too yh?": the coins priced in a token one of our floats is (the bot pays those from the
# float), valued in SOL at the last sss's prices; the report for all coins, then SOL coins and token coins apart)
#   sudo /opt/rugsnipe/rvenv/bin/python -I signals.py /var/lib/rugsnipe-tape OUT_DIR [/etc/rugsnipe] [PRICES_JSON]
import collections, datetime as dt, glob, gzip, json, os, pickle, sys, time, tomllib
import numpy as np

TAPE, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
ETC = sys.argv[3] if len(sys.argv) > 3 else "/etc/rugsnipe"; PJ = sys.argv[4] if len(sys.argv) > 4 else "/var/lib/rugsnipe-screen/sss/prices.json"
E_ = os.environ.get
STAKE, COST, FEE = float(E_("STAKE", 0.25)), 0.0064, 0.0125
AGE, MAXN, KOPEN = 1800, 4000, [int(x) for x in E_("KOPEN", "1,3,5").split(",")]
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
T0 = time.time()
RATE = {SOLQ: 1e9 / 1e9, WSOL: 1.0}   # a quote unit's value in lamports, / 1e9 = SOL a raw unit x 1e9
try:
    pr = json.load(open(PJ)); su = (pr.get(WSOL) or {}).get("usdPrice")
    for q_, v in pr.items():
        if su and v and v.get("usdPrice") and v.get("decimals") is not None: RATE[q_] = v["usdPrice"] / su * 1e9 / 10 ** v["decimals"]
except Exception: pass
RATE[SOLQ] = RATE[WSOL] = 1.0
try: FLOATS = set(tomllib.load(open(os.path.join(ETC, "long.toml"), "rb")).get("floats") or [])
except Exception: FLOATS = set()
REACH = {SOLQ, WSOL} | {f for f in FLOATS if f in RATE}
ENTRY = {}
for X in (5, 10, 20):
    for T in (15, 60): ENTRY[f"flow{X}in{T}"] = ("flow", X, T)
for N in (10, 25, 50):
    for T in (30, 120): ENTRY[f"buyers{N}in{T}"] = ("buyers", N, T)
for P in (20, 40, 60, 75): ENTRY[f"prog{P}"] = ("prog", P)
for A in (120, 600):
    for P in (30, 50): ENTRY[f"age{A}prog{P}"] = ("age", A, P)
EXITS = {f"tp{tp:g}/{tm}" + ("/sl0.7" if sl else ""): (tp, tm, sl) for tp in (1.3, 1.5, 2.0) for tm in (60, 300) for sl in (None, 0.7)}
LAND = ("land1", "landslot")
REC = collections.defaultdict(list)   # (entry, exit, land) -> [(t_entry, t_exit, SOL)]
NCOIN = collections.Counter(); NKIND = collections.Counter()


def prog(s): print(f"progress {(time.time() - T0) / 60:5.1f} min: {s}", flush=True)


def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None


def finish(c):
    R = c["rows"]
    if len(R) < 5: return
    rate = c["rate"]; kind = 1.0 if c["tokcoin"] else 0.0
    sl = np.array([r[0] for r in R], np.int64); ts = np.array([r[1] for r in R], float)
    buy = np.array([r[2] for r in R], bool); q = np.array([r[3] for r in R], float); us = [r[4] for r in R]
    vt = np.array([r[5] for r in R], float); vq = np.array([r[6] for r in R], float); rs = np.array([r[7] for r in R], float) / 1e9
    ok = (vt > 0) & (vq > 0)
    if ok.sum() < 5: return
    age = ts - c["t0"]; flow = np.cumsum(np.where(buy, q, -q)); px = np.where(ok, vq / np.where(vt > 0, vt, 1), np.nan)
    seen = set(); nb = np.zeros(len(R), int)
    for i, (b, u) in enumerate(zip(buy, us)):
        if b: seen.add(u)
        nb[i] = len(seen)
    day = int(c["t0"] // 86400); NCOIN[day] += 1; NKIND["token" if c["tokcoin"] else "SOL"] += 1
    for en, rule in ENTRY.items():
        if rule[0] == "flow": e = first((flow >= rule[1]) & (age <= rule[2]))
        elif rule[0] == "buyers": e = first((nb >= rule[1]) & (age <= rule[2]))
        elif rule[0] == "prog": e = first(rs >= rule[1])
        else: e = first((age >= rule[1]) & (rs >= rule[2]))
        if e is None: continue
        nx = first(sl > sl[e])
        if nx is None: continue
        for ld in LAND:
            j = nx if ld == "land1" else int(np.searchsorted(sl, sl[nx], "right")) - 1
            if j + 1 >= len(R) or not ok[j]: continue
            net = STAKE * 1e9 / rate / (1 + FEE); tok = vt[j] - vt[j] * vq[j] / (vq[j] + net)
            if tok <= 0: continue
            fill = net / tok; A = np.arange(j + 1, len(R)); A = A[ok[A]]
            if not len(A): continue
            vqr = vq[A] + net; vtr = vt[A] * vq[A] / vqr
            val = (vqr - vtr * vqr / (vtr + tok)) * (1 - FEE) * rate / 1e9 - STAKE - COST
            pA = px[A]; tA = ts[A]; sA = sl[A]

            def fill_at(k):   # the first trade a slot after trade A[k]
                if k is None: return None
                m = int(np.searchsorted(sA, sA[k] + 1, "left")); return min(m, len(A) - 1)
            for xn, (tp, tm, st) in EXITS.items():
                cands = [fill_at(first(pA >= tp * fill)), fill_at(first(tA - ts[j] >= tm)), len(A) - 1]
                if st: cands.append(fill_at(first(pA <= st * fill)))
                k = min(x for x in cands if x is not None)
                REC[(en, xn, ld)].append((ts[j], tA[k], float(val[k]), kind))


# ---- one pass over the tape
COINS = {}; n = 0; last_sweep = 0; tmax = 0.0
# (REPORT_ONLY=1: no tape read, the report again on the saved signals.pkl: the first box run read the tape in 17 minutes and its
# report, a Python loop over every copy, ran far longer; the report is now vectorized)
REPORT_ONLY = E_("REPORT_ONLY") == "1"
if REPORT_ONLY:
    with open(os.path.join(OUT, "signals.pkl"), "rb") as fh: S_ = pickle.load(fh)
    REC = S_["rec"]; NCOIN = collections.Counter({int(k): v for k, v in S_["ncoin"].items()}); NKIND = collections.Counter(S_.get("nkind") or {})
files = [] if REPORT_ONLY else sorted((f for f in glob.glob(f"{TAPE}/tape_*.jsonl*") if "broken" not in f), key=lambda f: (os.path.basename(f).split("_")[1], f))
for f in files:
    op = gzip.open if f.endswith(".gz") else open
    try:
        with op(f, "rt") as fh:
            for l in fh:
                if '"k": "c"' in l or '"k":"c"' in l:
                    try: r = json.loads(l)
                    except Exception: continue
                    # (Dec 4 night, the first box run: 0 token coins: the create lines carry no quote token, so every coin was
                    # taken as SOL-priced and a token coin's trades never matched; the quote now comes from the coin's first trade)
                    q_ = r.get("quote_mint")
                    if (q_ is None or q_ in REACH) and r.get("mint") and 1.7e9 < float(r.get("ts") or 0) < 1.9e9:
                        COINS[r["mint"]] = dict(t0=float(r["ts"]), rows=[], q=q_, rate=RATE.get(q_), tokcoin=None if q_ is None else q_ not in (SOLQ, WSOL))
                    continue
                if '"k": "t"' not in l and '"k":"t"' not in l: continue
                try: r = json.loads(l)
                except Exception: continue
                c = COINS.get(r.get("mint"))
                n += 1
                if c is not None and c["q"] is None:
                    tq = r.get("quote_mint") or SOLQ
                    if tq not in REACH: COINS.pop(r.get("mint"), None); c = None
                    else: c["q"] = tq; c["rate"] = RATE[tq]; c["tokcoin"] = tq not in (SOLQ, WSOL)
                t = float(r.get("ts") or 0)
                # (Dec 4 night, the first box run: coins done stopped at 56,715 while the open ones grew to 128,000: a line with a
                # timestamp out of range (as units.py skips) pushed the sweep's clock past every later trade; skip it, and sweep on
                # the newest good time seen)
                if not 1.7e9 < t < 1.9e9: continue
                tmax = max(tmax, t)
                if c is not None and t - c["t0"] <= AGE and len(c["rows"]) < MAXN and (r.get("quote_mint") or SOLQ) == c["q"]:
                    rt = c["rate"]
                    c["rows"].append((int(r.get("slot") or 0), t, bool(r.get("is_buy")), (r.get("quote_amount") or 0) * rt / 1e9, r.get("user"),
                                      float(r.get("vtok") or 0), float(r.get("vquote") or r.get("vsol") or 0),
                                      float(r.get("rquote") or r.get("rsol") or 0) * rt))
                if tmax - last_sweep > 60:
                    last_sweep = tmax
                    for m in [m for m, c_ in COINS.items() if tmax - c_["t0"] > AGE + 5]:
                        try: finish(COINS.pop(m))
                        except Exception as ex: COINS.pop(m, None); print(f"(a coin skipped: {ex!r})", flush=True)
                if n % 5_000_000 == 0: prog(f"{n:,} trades, {sum(NCOIN.values()):,} coins done, {len(COINS):,} open")
    except (EOFError, OSError): pass
for m in list(COINS):
    try: finish(COINS.pop(m))
    except Exception: pass
prog(f"done reading: {n:,} trades, {sum(NCOIN.values()):,} coins (SOL-priced {NKIND['SOL']:,}, priced in a float {NKIND['token']:,})")
REC = {k: np.array(v, np.float64).reshape(-1, 4) for k, v in REC.items()}
with open(os.path.join(OUT, "signals.pkl"), "wb") as fh:
    pickle.dump(dict(rec=REC, ncoin=dict(NCOIN), nkind=dict(NKIND), stake=STAKE), fh)

# ---- the report
days = sorted(d for d in NCOIN if NCOIN[d] > 100)
if len(days) < 4: sys.exit("too few days on the tape")
days = days[1:-1] if len(days) > 6 else days   # (the first and last day are partial)
mid = len(days) // 2; H1, H2 = set(days[:mid]), set(days[mid:])
dname = lambda d: dt.datetime.fromtimestamp(d * 86400, dt.timezone.utc).strftime("%b %d")


import heapq


def limit(a, K):
    """at most K copies open at once, in time order (a copy whose moment comes while K are held is missed)"""
    if K is None or not len(a): return a
    a = a[np.argsort(a[:, 0], kind="stable")]; keep = np.zeros(len(a), bool); h = []
    t0s = a[:, 0].tolist(); t1s = a[:, 1].tolist()
    for i in range(len(a)):
        t0 = t0s[i]
        while h and h[0] <= t0: heapq.heappop(h)
        if len(h) < K: heapq.heappush(h, max(t1s[i], t0 + 1)); keep[i] = True
    return a[keep]


DAYS_ALL = None


def stats(a, D):
    if not len(a): return dict(sol=0.0, n=0, up=0, nd=len(D), wo5=0.0, pc=0.0)
    d = (a[:, 0] // 86400).astype(np.int64); Dl = np.array(sorted(D)); m = np.isin(d, Dl); v = a[m, 2]; d = d[m]
    if not len(v): return dict(sol=0.0, n=0, up=0, nd=len(D), wo5=0.0, pc=0.0)
    per = np.bincount(np.searchsorted(Dl, d), weights=v, minlength=len(Dl))
    s = np.sort(v); return dict(sol=float(v.sum()), n=len(v), up=int((per > 0).sum()), nd=len(D),
                                wo5=float(s[:-5].sum()) if len(s) > 5 else 0.0, pc=float(v.mean() / STAKE * 100))


print(f"\nTHE SIGNAL SEARCH: no wallet copied; {sum(NCOIN[d] for d in days):,} coins created (priced in SOL or in a float: "
      f"{', '.join(sorted(x[:8] for x in REACH - {SOLQ, WSOL})) or 'no float priced'}; SOL-priced {NKIND['SOL']:,}, priced in a float {NKIND['token']:,} over the whole tape) on {len(days)} full days "
      f"({dname(days[0])} to {dname(days[-1])}), {len(ENTRY)} entry rules x {len(EXITS)} exits x 2 landings; {STAKE:g} SOL a copy, the "
      f"curve's 1.25% each way and 0.0064 SOL a round trip charged. Half 1: {dname(days[0])}-{dname(days[mid - 1])}, half 2 (unseen by "
      f"the pick): {dname(days[mid])}-{dname(days[-1])}. SOL a day = the half's SOL / its days.")
for kd, K in [("all", K_) for K_ in [None] + KOPEN] + [(k_, K_) for k_ in ("SOL coins", "token coins") for K_ in (None, 3)]:
    lab = ("no limit on copies open at once" if K is None else f"at most {K} open at once") + ("" if kd == "all" else f", {kd} only")
    rows = []
    for key, v in REC.items():
        if kd != "all": v = v[v[:, 3] == (1.0 if kd == "token coins" else 0.0)]
        a = limit(v, K); s1 = stats(a, H1); s2 = stats(a, H2)
        rows.append((key, s1, s2))
    good = [r for r in rows if r[1]["wo5"] > 0 and r[2]["wo5"] > 0 and r[1]["n"] >= 20 and r[2]["n"] >= 20]
    print(f"\n   {lab.upper()}: {len(good)} of {len(rows)} settings positive WITHOUT THEIR BEST 5 in BOTH halves (20+ copies each)")
    best1 = sorted(rows, key=lambda r: -r[1]["wo5"])[:15]
    print(f"   the 15 best on HALF 1 (by SOL without the best 5), and what they made on the UNSEEN half 2:")
    print(f"   {'entry':16s} {'exit':14s} {'land':8s} | {'h1 SOL/day':>10s} {'%/copy':>7s} {'copies/d':>8s} {'up':>5s} | {'h2 SOL/day':>10s} {'%/copy':>7s} {'copies/d':>8s} {'up':>5s} {'w/o best5':>9s}")
    for (en, xn, ld), s1, s2 in best1:
        nd1, nd2 = s1["nd"], s2["nd"]
        print(f"   {en:16s} {xn:14s} {ld:8s} | {s1['sol'] / nd1:+10.3f} {s1['pc']:+7.1f} {s1['n'] / nd1:8.1f} {s1['up']:2d}/{nd1:<2d} | "
              f"{s2['sol'] / nd2:+10.3f} {s2['pc']:+7.1f} {s2['n'] / nd2:8.1f} {s2['up']:2d}/{nd2:<2d} {s2['wo5']:+9.2f}")
    if good:
        print(f"   positive in both halves, by half 2's SOL a day (the ones to look at; many tried, so check their neighbours agree):")
        for (en, xn, ld), s1, s2 in sorted(good, key=lambda r: -r[2]["sol"])[:15]:
            nd1, nd2 = s1["nd"], s2["nd"]; need = 5.0 / (s2["sol"] / nd2) * STAKE if s2["sol"] > 0 else float("inf")
            print(f"   {en:16s} {xn:14s} {ld:8s} | h1 {s1['sol'] / nd1:+.3f}/day {s1['up']}/{nd1} up | h2 {s2['sol'] / nd2:+.3f}/day "
                  f"{s2['pc']:+.1f}% a copy, {s2['n'] / nd2:.0f} copies a day, {s2['up']}/{nd2} up | 5 SOL a day would need {need:.2f} SOL a copy")
print("\n   READ IT: a setting counts only positive in BOTH halves without its best 5, in BOTH landings, with its neighbours (the next "
      "threshold, the next exit) agreeing; '5 SOL a day would need' scales the stake linearly, which a bigger buy's own price impact "
      "makes optimistic above ~0.5 SOL.")
