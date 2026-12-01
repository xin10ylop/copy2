#!/usr/bin/env python3
# sss.py: THE wallet screen, one pipeline (Dec 1; the owner: "isnt it just simply check the best wallets over the whole tape,
# with the fixed landing blocks, then the hybrid model and full exit engineering, without timer, and then evaluate wallets?").
# It replaces the 12 modes `sss` had grown (the screen, all, wallets, slices, grid, match, features, discover, paths, pick,
# risk, floats; their scripts stay in git). Every rule is fixed here, before the run:
#   1. THE WALLETS (pass 1 over the whole tape): every wallet's first buys of a coin of FLOOR+ SOL (token-priced coins valued
#      at Jupiter's price now). Kept: MIN_COPIES+ such buys on MIN_DAYS+ days, a median hold (its buy to its first sale) of
#      MIN_HOLD+ s (a faster trader can't be copied), under BUNDLE of its buys in the coin's create slot (a launch bundle,
#      unreachable), a buy in the last QUIET_H hours (a quiet wallet has moved on); a busy wallet's copies sampled to
#      PER_WALLET (by the coin's address). Our running units' wallets always, at their own floor and coin kind.
#   2. OUR COPY OF EACH BUY (pass 2): its path from its buy to 30 min (1,500 trades), built by hyb_tape.py, the live
#      helper's own code. Our buy lands at the end of ITS OWN SLOT (Nov 29: `sss match` on 338 live trades, the nearest to
#      live); refused over PMAX x its price; STAKE SOL, COST SOL a round trip; every sale lands on the first trade one slot
#      after the decision (a take profit, a trailing stop, the model's cut alike).
#   3. THE MODEL, walk-forward: the run-or-dump model (up 1.5x before down 0.8x from a moment, hyb_feats.py's ~90
#      measurements at the same moments as the live helper) taught on every copy of the days BEFORE each day, scoring that
#      day; the first TRAIN_DAYS days only teach.
#   4. THE EXIT, no hold timer: the model may cut a copy while it is under A x our fill (A in ACAPS, or never), when P(dump) -
#      P(run) passes a threshold; the backstops are a take profit and a trailing stop (both on the price over its price, as
#      the bot's own take_profit and trail); a copy nothing sells is sold when its path ends (30 min: the live bots' cap,
#      max_hold_s 1790). Every combination run on every scored copy; the pick on the FIRST half of the scored days, judged on
#      the SECOND. The same search on each running unit's own slice.
#   5. THE WALLETS JUDGED with the picked exit on the second half (blind to the model and the exit), and the method check:
#      do wallets ranked on the first half beat the average on the second?
#   6. Saved: the live model taught on every day (OUT/hybrid_model.pkl, for the helper), the results (OUT/sss.txt) and the
#      picks (OUT/sss_top.json).
#   python3 -I sss.py TAPE_DIR OUT_DIR        (rugsnipe's rvenv: numpy, scikit-learn; `sss` runs it in the background)
import collections, datetime as dt, glob, gzip, heapq, json, os, pickle, sys, time, tomllib, urllib.request, zlib
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "2026-11-30", "features"))
import hyb_feats as H  # noqa: E402
import hyb_tape  # noqa: E402
from hyb_tape import uid  # noqa: E402

TAPE, OUT = sys.argv[1], sys.argv[2]
E_ = os.environ.get
FLOOR, UNIT_FLOOR = float(E_("FLOOR", 0.5)), 0.1
MIN_COPIES, MIN_DAYS, MIN_HOLD, BUNDLE, QUIET_H = int(E_("MIN_COPIES", 20)), int(E_("MIN_DAYS", 3)), 20.0, 0.5, 48
PER_WALLET, MAX_COPIES = 300, int(E_("MAX_COPIES", 70000))
STAKE, COST, PMAX = 0.5, 0.0064, 1.5
PERIOD = int(E_("PERIOD", 86400))          # a "day" (the walk-forward's step; a test tape uses hours)
TRAIN_DAYS = int(E_("TRAIN_DAYS", 2))
ETC = E_("ETC", "/etc/rugsnipe"); RUNNING = [x for x in E_("RUNNING", "").split(",") if x]   # check command:unit file, e.g. qqq:long
GOOD_JSON = E_("GOOD_JSON", "/var/lib/rugsnipe-screen/screen_top.json")
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
THRS, ACAPS = (0.5, 0.65, 0.8), (1.5, 2.0, 3.0, 99.0)
TPS = (3.0, 5.0, None)
TRAILS = (None, (1.5, 0.3), (1.5, 0.4), (2.0, 0.3), (2.0, 0.4), (3.0, 0.4))
BARRIER = (1.5, 0.8)
os.makedirs(OUT, exist_ok=True)
T0 = time.time()
logf = open(os.path.join(OUT, "sss.txt"), "w")


def say(*a):   # the result, and the journal
    s = " ".join(str(x) for x in a); print(s, file=logf, flush=True); print(s, flush=True)


def prog(s):
    rss = int(open("/proc/self/statm").read().split()[1]) * os.sysconf("SC_PAGE_SIZE") / 1e9
    print(f"progress {(time.time() - T0) / 60:5.1f} min, memory {rss:.1f} GB: {s}", flush=True)


files = sorted((f for f in glob.glob(f"{TAPE}/tape_*.jsonl*") if "broken" not in f), key=lambda f: (os.path.basename(f).split("_")[1], f))


def rows():
    for f in files:
        if not os.path.exists(f):            # the recorder compressed the hour while the run read the tape
            if os.path.exists(f + ".gz"): f = f + ".gz"
            else: continue
        op = gzip.open if f.endswith(".gz") else open
        try:
            with op(f, "rt") as fh:
                for l in fh:
                    try: r = json.loads(l)
                    except Exception: continue
                    if r.get("k") == "t" and 1.7e9 < (r.get("ts") or 0) < 1.9e9: yield r
        except EOFError: pass


# ---- the quote tokens' prices (SOL per raw unit), Jupiter now, cached (a refused fetch uses the last good prices)
quotes = collections.Counter()
for i, r in enumerate(rows()):
    if r["quote_mint"] != SOLQ: quotes[r["quote_mint"]] += 1
    if i > 3_000_000: break
RATE = {SOLQ: 1.0}; ids = [q for q, _ in quotes.most_common(200)]; pr = {}
for i in range(0, len(ids), 40):
    for att in range(4):
        try:
            pr.update({k: v for k, v in json.load(urllib.request.urlopen("https://lite-api.jup.ag/price/v3?ids=" + ",".join(ids[i:i + 40] + [WSOL]), timeout=20)).items() if v}); break
        except Exception: time.sleep(3 * (att + 1))
PC = os.path.join(OUT, "prices.json")
try:
    for k, v in json.load(open(PC)).items(): pr.setdefault(k, v)
except Exception: pass
try: json.dump(pr, open(PC, "w"))
except Exception: pass
su = (pr.get(WSOL) or {}).get("usdPrice")
for q in ids:
    v = pr.get(q) or {}
    if su and v.get("usdPrice") and v.get("decimals") is not None: RATE[q] = v["usdPrice"] / su * 1e9 / 10 ** v["decimals"]
prog(f"{len(RATE) - 1} of the {len(ids)} commonest quote tokens priced")

# ---- our running units: their wallet, floor and coin kind (their config files)
UNITS = []
for spec in RUNNING:
    cmd, f = spec.split(":")
    try: c = tomllib.load(open(os.path.join(ETC, f + ".toml"), "rb"))
    except Exception as ex: say(f"(unit {cmd}: {f}.toml not read: {ex!r})"); continue
    UNITS.append(dict(cmd=cmd, file=f, wallet=c["copy_wallet"], floor=float(c.get("min_sol", 0.5)),
                      sol=bool(c.get("copy_sol_coins", True)), token=bool(c.get("copy_token_coins", True)),
                      stake=float(c.get("stake_sol", c.get("buy_sol", 0.5)) or 0.5)))
UW = {u["wallet"] for u in UNITS}
KNOWN = set()
for f in glob.glob(os.path.join(ETC, "long*.toml")):
    try: KNOWN.add(tomllib.load(open(f, "rb"))["copy_wallet"])
    except Exception: pass
GOOD = set()
try: GOOD = {d_["wallet"] for d_ in json.load(open(GOOD_JSON))}
except Exception: pass

# ---- 1. THE WALLETS: one pass, counting
WS = collections.defaultdict(lambda: dict(n=0, days=set(), last=0.0, cslot=0, holds=[]))
seen = set(); openb = {}; launch = {}; n_rows = 0; t_first = t_last = None
for r in rows():
    n_rows += 1; m, u, t = r["mint"], r["user"], r["ts"]; t_first = t_first or t; t_last = t
    if m not in launch:
        pre = (r["vtok"] or 0) + ((r["tok"] or 0) if r["is_buy"] else -(r["tok"] or 0))
        launch[m] = r["slot"] if pre >= 1.0725e15 else None
    if r["is_buy"]:
        if u and (u, m) not in seen:
            seen.add((u, m)); rate = RATE.get(r["quote_mint"])
            if rate and (r["quote_amount"] or 0) * rate / 1e9 >= FLOOR:
                w = WS[u]; w["n"] += 1; w["days"].add(int(t // PERIOD)); w["last"] = t
                if launch.get(m) == r["slot"]: w["cslot"] += 1
                openb[(u, m)] = t
    else:
        b0 = openb.pop((u, m), None)
        if b0 is not None:
            hs = WS[u]["holds"]
            if len(hs) < 300: hs.append(t - b0)
    if n_rows % 5_000_000 == 0: prog(f"pass 1 (the wallets): {n_rows:,} trades, {len(WS):,} wallets")
del seen, openb, launch
why = collections.Counter(); CAND = {}
for u, w in WS.items():
    if w["n"] < MIN_COPIES: why["fewer copies"] += 1; continue
    if len(w["days"]) < MIN_DAYS: why[f"buying on under {MIN_DAYS} days"] += 1; continue
    if w["holds"] and np.median(w["holds"]) < MIN_HOLD: why["speed trader"] += 1; continue
    if w["cslot"] >= BUNDLE * w["n"]: why["launch bundle"] += 1; continue
    if w["last"] < t_last - QUIET_H * 3600: why[f"quiet {QUIET_H}+ h"] += 1; continue
    CAND[u] = w
# the cap on the run's size: the wallets on the most days first, a busy wallet sampled
order = sorted(CAND, key=lambda u: (-len(CAND[u]["days"]), -CAND[u]["n"])); kept, tot = {}, 0
for u in order:
    k_ = min(CAND[u]["n"], PER_WALLET)
    if tot + k_ > MAX_COPIES: why["over the run's size cap"] += 1; continue
    kept[u] = CAND[u]["n"]; tot += k_
CAND = kept
span_h = (t_last - t_first) / 3600
say(f"THE SCREEN of {dt.datetime.now(dt.timezone.utc):%b %d %H:%M} UTC: the tape {dt.datetime.fromtimestamp(t_first, dt.timezone.utc):%b %d %H:%M} to "
    f"{dt.datetime.fromtimestamp(t_last, dt.timezone.utc):%b %d %H:%M} UTC ({span_h:.0f} h, {n_rows:,} trades)")
say(f"1. the wallets: {len(WS):,} bought a coin for {FLOOR}+ SOL; {len(CAND):,} kept ({tot:,} copies); left out: "
    + ", ".join(f"{k} {v:,}" for k, v in why.most_common()))
del WS


def sampled(u, m):
    return CAND.get(u, 0) <= PER_WALLET or zlib.crc32(m.encode()) % CAND[u] < PER_WALLET


# ---- 2. OUR COPY OF EACH BUY: the paths (hyb_tape, the live helper's code), each finished copy turned into its numbers
TP = hyb_tape.Tape(KNOWN, GOOD, t_first)
PKI = H.NAMES.index("peak_vs_fill")
BIG = 10 ** 9
C = []           # per copy: dict


def first(mask):
    i = np.flatnonzero(mask); return int(i[0]) if len(i) else None


def finish(key, w):
    R = w["rows"]; n = len(R)
    if n < 4: return
    sl = np.array([x[0] for x in R], np.int64); e = first(sl > sl[0])
    if e is None or e < 1 or n - e < 3: return
    a = np.array([x[1] for x in R], float); uu = np.array([x[2] for x in R], np.int64); b = np.array([x[3] for x in R], bool)
    q = np.array([x[4] for x in R], float); tk = np.array([x[5] for x in R], float); p = np.array([x[6] for x in R], float)
    fr = np.array([x[7] for x in R], np.int8); kf = np.array([x[8] for x in R], np.int8)
    vt = np.array([x[9] or 0 for x in R], float); vq = np.array([x[10] or 0 for x in R], float); bps = np.array([x[11] for x in R], float)
    rate = R[0][12]; j = e - 1; prem = float(p[j])
    rec = dict(wallet=w["wallet"], mint=w["mint"], t=w["t0"], day=int(w["t0"] // PERIOD), sol=float(q[0]), solcoin=rate == 1.0, prem=prem)
    if not (prem == prem) or prem > PMAX or vt[j] <= 0:
        rec.update(refused=True); C.append(rec); return
    # our copy's value if sold at each trade from our entry (the curve with our buy in it, the trade's fee, the round trip's cost)
    Q = STAKE * 1e9 / rate; net_in = Q * 1e4 / (1e4 + bps[j]); tok = vt[j] - vt[j] * vq[j] / (vq[j] + net_in)
    with np.errstate(all="ignore"):
        vqr = vq + net_in; vtr = vt * vq / vqr
        val = (vqr - vtr * vqr / (vtr + tok)) * (1 - bps / 1e4) * rate / 1e9 - STAKE - COST
    val[:e] = np.nan; val[~np.isfinite(val)] = -STAKE
    # the model's moments and measurements (as d4_paths.py and the live helper)
    itsw = uid(w["wallet"]); rp = H.replay(uu, b, tk, e, w["bal0"], w["bund"], w["dev"], itsw)
    ev, grid = H.events(a, b, q, p, kf, uu, e, rp, w["dev"], itsw); ia = np.arange(n)
    snaps = np.unique(np.concatenate([ia[ev & (ia >= e)], grid[(grid >= e) & (grid < n - 1)]])); snaps = snaps[snaps < n - 1]
    if len(snaps) > 100: snaps = np.unique(np.concatenate([snaps[ev[snaps]][:70], snaps[~ev[snaps]][:: max(1, len(snaps) // 30)]]))[:100]
    cs_ = H.prepare(a, b, q, p, fr, kf, e, rp)
    X = np.array([H.row_at(int(i), a, q, p, val, e, prem, rp, cs_) for i in snaps], np.float32) if len(snaps) else np.zeros((0, len(H.NAMES)), np.float32)
    U_, D_ = BARRIER; y = np.ones(len(snaps), np.int8)
    for k_, i in enumerate(snaps):
        f_ = p[i + 1:]; up = first(f_ >= U_ * p[i]); dn = first(f_ <= D_ * p[i])
        if up is not None and (dn is None or up < dn): y[k_] = 2
        elif dn is not None: y[k_] = 0
    # the backstops' decisions (index from our entry); every sale on the first trade a slot after its decision
    ar, pr_, slr = a[e:], p[e:], sl[e:]; nr = n - e
    pk = np.maximum.accumulate(pr_); newhi = np.concatenate([[True], pk[1:] > pk[:-1]]); lasthi = np.maximum.accumulate(np.where(newhi, ar, -1e9))
    dec = dict(tp={x: first(pr_ >= x) for x in TPS if x}, trail={tr: first((pk >= tr[0]) & (pr_ <= (1 - tr[1]) * pk)) for tr in TRAILS if tr},
               stall=first((pk >= prem) & (ar - lasthi >= 240)), t420=first(ar >= 420))
    rec.update(refused=False, pr=pr_.astype(np.float32), ar=ar.astype(np.float32), vr=val[e:].astype(np.float32), slr=(slr - slr[0]).astype(np.int32), si=(snaps - e).astype(np.int16),
               X=X, y=y, dec=dec, nr=nr)
    C.append(rec)


due = []; seen2 = set(); n2 = 0; unit_fl = {u["wallet"]: u["floor"] for u in UNITS}
for r in rows():
    n2 += 1; m, u, t = r["mint"], r["user"], r["ts"]; rate = RATE.get(r["quote_mint"])
    while due and due[0][0] <= t:
        _, k = heapq.heappop(due)
        try: finish(k, TP.W[k])
        except Exception as ex: print(f"(a copy not built: {ex!r})", flush=True)
        TP.drop(k)
    if r["is_buy"] and rate and (u in CAND or u in UW) and (u, m) not in seen2:
        seen2.add((u, m)); sol = (r["quote_amount"] or 0) * rate / 1e9
        if (u in CAND and sol >= FLOOR and sampled(u, m)) or (u in UW and sol >= min(unit_fl.get(u, FLOOR), FLOOR) - 1e-9):
            if TP.watch(r) is not None: heapq.heappush(due, (t + hyb_tape.MAXAGE + 1, (u, m)))
    TP.handle(r, rate)
    if n2 % 600_000 == 0: TP.prune(t, keep_s=1e12)
    if n2 % 5_000_000 == 0: prog(f"pass 2 (our copies): {n2:,} of {n_rows:,} trades, {len(C):,} copies done, {len(TP.W):,} open")
del TP, seen2
C = [c for c in C if c["t"] <= t_last - hyb_tape.MAXAGE]   # (the last 30 min: unfinished)
built = [c for c in C if not c["refused"]]
say(f"2. our copies: {len(C):,} ({len(C) - len(built):,} refused over {PMAX}x its price), our buy at the end of its slot, "
    f"{STAKE} SOL, {COST} SOL a round trip, every sale a slot after its decision")
prog("the copies are built")

# ---- 3. THE MODEL, walk-forward by day
days = sorted({c["day"] for c in built}); dname = lambda d_: dt.datetime.fromtimestamp(d_ * PERIOD, dt.timezone.utc).strftime("%m-%d %H:%M" if PERIOD < 86400 else "%m-%d")


def fit(cs_):
    X = np.vstack([c["X"] for c in cs_ if len(c["X"])]); y = np.concatenate([c["y"] for c in cs_ if len(c["X"])])
    if len(y) > 1_200_000:
        k_ = np.random.default_rng(3).choice(len(y), 1_200_000, replace=False); X, y = X[k_], y[k_]
    X = X.copy(); zero = []
    for j in range(X.shape[1]):
        v_ = X[:, j][~np.isnan(X[:, j])]
        if v_.size == 0 or np.unique(v_).size < 2: X[:, j] = 0.0; zero.append(j)
    m = HistGradientBoostingClassifier(max_iter=250, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=200, l2_regularization=1.0,
                                       early_stopping=True, validation_fraction=0.15, random_state=1).fit(X, y)
    return m, zero, len(y)


def scores(m, X):
    if not len(X): return np.zeros(0)
    pr_ = m.predict_proba(X); cl = list(m.classes_); g = lambda k_: pr_[:, cl.index(k_)] if k_ in cl else 0.0
    return g(0) - g(2)


scored = []
for D in days[TRAIN_DAYS:]:
    tr = [c for c in built if c["day"] < D]; te = [c for c in built if c["day"] == D]
    if len(tr) < 200 or not te: continue
    m, _, nrow = fit(tr)
    for c in te: c["sc"] = scores(m, c["X"])
    scored += te; prog(f"the model for {dname(D)}: taught on {len(tr):,} copies ({nrow:,} moments), scoring {len(te):,}")
sdays = sorted({c["day"] for c in scored})
if len(sdays) < 2: say("too few days on the tape for the walk-forward test"); sys.exit(1)
half = sdays[len(sdays) // 2]
say(f"3. the run-or-dump model, walk-forward: each day scored by a model taught on the days before it only; scored {len(scored):,} "
    f"copies on {len(sdays)} days ({dname(sdays[0])} to {dname(sdays[-1])}); the first {TRAIN_DAYS} days only teach")

# ---- 4. THE EXIT: every combination on every scored copy (indices first, values once)
MCOMBO = [None] + [(th, A) for th in THRS for A in ACAPS]
VARS = [(mc, tp, tr) for mc in MCOMBO for tp in TPS for tr in TRAILS]


def exec_(c, i, ds=1):
    if i is None: return BIG
    k_ = first(c["slr"][i + 1:] >= c["slr"][i] + ds); return c["nr"] - 1 if k_ is None else i + 1 + k_


def model_cut(c, th, A, ds=1):
    X, sc, si = c["X"], c["sc"], c["si"]
    for k_ in range(len(si)):
        if X[k_, PKI] >= A: return BIG
        if sc[k_] > th: return exec_(c, int(si[k_]), ds)
    return BIG


def outcomes(cs_, ds=1):
    """% a copy, copies x variants (and the standard exit, and today's live: the hybrid 0.65 / 2x with the standard)"""
    out = np.zeros((len(cs_), len(VARS)), np.float32); std = np.zeros(len(cs_), np.float32); live = np.zeros(len(cs_), np.float32)
    for ci, c in enumerate(cs_):
        if c["refused"]: out[ci] = std[ci] = live[ci] = -0.0004 / STAKE * 100; continue
        vr, end = c["vr"], c["nr"] - 1; d_ = c["dec"]
        M = {mc: (BIG if mc is None else model_cut(c, mc[0], mc[1], ds)) for mc in MCOMBO}
        TPI = {tp: (BIG if tp is None else exec_(c, d_["tp"][tp], ds)) for tp in TPS}
        TRI = {tr: (BIG if tr is None else exec_(c, d_["trail"][tr], ds)) for tr in TRAILS}
        for vi, (mc, tp, tr) in enumerate(VARS): out[ci, vi] = vr[min(M[mc], TPI[tp], TRI[tr], end)] / STAKE * 100
        si = min(TPI[3.0], exec_(c, d_["stall"], ds), exec_(c, d_["t420"], ds), end); std[ci] = vr[si] / STAKE * 100
        live[ci] = vr[min(model_cut(c, 0.65, 2.0, ds), si)] / STAKE * 100
    return out, std, live


def wo(v, frac=0.02):
    v = np.sort(np.asarray(v)); k_ = max(1, round(frac * len(v))); return float(v[:-k_].mean()) if len(v) > k_ else float("nan")


def vname(v):
    mc, tp, tr = v
    s = "no model" if mc is None else (f"model cuts at {mc[0]}" + (" (always)" if mc[1] >= 99 else f" under {mc[1]}x"))
    return s + f", tp {('%gx' % tp) if tp else 'none'}, trail {('%gx / %d%%' % (tr[0], tr[1] * 100)) if tr else 'none'}, 30 min cap"


refs = [c for c in scored] + [c for c in C if c["refused"] and c["day"] in sdays]
O, STD, LIVE = outcomes(refs); dayv = np.array([c["day"] for c in refs]); A_ = dayv < half; B_ = ~A_
fl = np.array([c["sol"] >= FLOOR and c["wallet"] in CAND for c in refs])
if not (A_ & fl).any() or not (B_ & fl).any(): say("too few candidate copies in one of the halves"); sys.exit(1)
best = int(np.argmax(O[A_ & fl].mean(0))); V = VARS[best]
say(f"4. the exit, no hold timer ({len(VARS)} combinations: the model's threshold x its cap x take profit x trailing stop, every "
    f"sale a slot after its decision); picked on the first half ({int((A_ & fl).sum()):,} copies), judged on the second "
    f"({int((B_ & fl).sum()):,}), % a copy (without the best 2%):")
rk = np.argsort(-O[A_ & fl].mean(0))
for vi in rk[:6]:
    say(f"   {vname(VARS[vi]):75s} first half {O[A_ & fl, vi].mean():+6.1f} ({wo(O[A_ & fl, vi]):+6.1f})   second {O[B_ & fl, vi].mean():+6.1f} ({wo(O[B_ & fl, vi]):+6.1f})")
for lab, v_ in (("the standard (tp 3x, 420 s, stall 240)", STD), ("today's live (the hybrid 0.65 under 2x + the standard)", LIVE)):
    say(f"   {lab:75s} first half {v_[A_ & fl].mean():+6.1f} ({wo(v_[A_ & fl]):+6.1f})   second {v_[B_ & fl].mean():+6.1f} ({wo(v_[B_ & fl]):+6.1f})")
nm = max((vi for vi, v in enumerate(VARS) if v[0] is None), key=lambda vi: O[A_ & fl, vi].mean())
say(f"   {'the best without the model: ' + vname(VARS[nm]):75s} first half {O[A_ & fl, nm].mean():+6.1f}   second {O[B_ & fl, nm].mean():+6.1f} ({wo(O[B_ & fl, nm]):+6.1f})")
say(f"   PICKED: {vname(V)}")
pd_ = {dname(d_): (O[(dayv == d_) & fl, best].mean(), STD[(dayv == d_) & fl].mean(), LIVE[(dayv == d_) & fl].mean()) for d_ in sdays}
say("   by day, % a copy (picked / standard / today's live): " + "  ".join(f"{k} {a:+.1f}/{b:+.1f}/{c_:+.1f}" for k, (a, b, c_) in pd_.items()))
bw = sum(1 for d_ in sdays if d_ >= half and pd_[dname(d_)][0] > pd_[dname(d_)][1])
say(f"   the picked exit beats the standard on {bw} of {sum(1 for d_ in sdays if d_ >= half)} second-half days")
idxB = [i for i in np.flatnonzero(B_ & fl)]
for ds in (2, 4):
    o_, s_, _ = outcomes([refs[i] for i in idxB], ds)
    say(f"   its sale {ds} slots after the decision (second half): {o_[:, best].mean():+.1f} against the standard's {s_.mean():+.1f}")

# ---- 4b. WAIT, THEN ENTER? (Dec 1; the owner: "maybe we can now with the data we have pick the coins we enter to, safely ...
# catch coins that will go up"). Picking at the buy failed on Nov 30 (../../2026-11-30/features/: 541,759 copies, 115
# measurements). Not tested: wait D s after its buy, ask the model at that moment, and buy (a slot later, at that price) only
# if P(dump) - P(run) is under T; the picked exit from there. A skipped buy counts 0. Against buying every one at once, and
# waiting and buying every one (T = 9: what the wait alone costs). D and T picked on the first half, judged on the second.
DELAYS, ENT_T = (2, 5, 10, 20), (-0.5, -0.25, 0.0, 0.25, 9.0)


def delayed(c, D):
    """(the model's score D+ s after its buy, our % with the picked exit from a buy one slot later) or None (no moment, refused)"""
    if c["refused"]: return None
    si, ar, pr_, vr = c["si"], c["ar"], c["pr"], c["vr"]
    ks = np.flatnonzero(ar[si] >= D) if len(si) else np.zeros(0, int)
    if not len(ks): return None
    k = int(ks[0]); ei = exec_(c, int(si[k]))
    if ei >= c["nr"] - 2 or not (pr_[ei] > 0) or pr_[ei] > PMAX: return None
    scale = c["prem"] / float(pr_[ei])                       # fewer tokens for the same stake, at the later price
    val2 = lambda i: ((float(vr[i]) + STAKE + COST) * scale - STAKE - COST) / STAKE * 100
    mc, tp, tr = V; rest = pr_[ei:]; pk2 = np.maximum.accumulate(rest); end = c["nr"] - 1; cut = BIG
    if mc is not None:
        for k2 in range(k + 1, len(si)):
            s_ = int(si[k2])
            if s_ <= ei: continue
            if pk2[s_ - ei] / rest[0] >= mc[1]: break
            if c["sc"][k2] > mc[0]: cut = exec_(c, s_); break
    tpi = BIG if tp is None else exec_(c, None if first(rest[1:] >= tp) is None else ei + 1 + first(rest[1:] >= tp))
    tri = BIG if tr is None else exec_(c, None if first((pk2 >= tr[0]) & (rest <= (1 - tr[1]) * pk2)) is None
                                       else ei + first((pk2 >= tr[0]) & (rest <= (1 - tr[1]) * pk2)))
    return float(c["sc"][k]), val2(min(cut, tpi, tri, end))


iA = [i for i in np.flatnonzero(A_ & fl)]; iB = [i for i in np.flatnonzero(B_ & fl)]
DL = {D: [delayed(c, D) for c in refs] for D in DELAYS}
def per_buy(ii, D, T):
    return np.array([(DL[D][i][1] if DL[D][i] is not None and DL[D][i][0] < T else 0.0) for i in ii])
def entered(ii, D, T):
    return np.mean([DL[D][i] is not None and DL[D][i][0] < T for i in ii]) if ii else float("nan")
cands = [(D, T) for D in DELAYS for T in ENT_T]
bD, bT = max(cands, key=lambda g_: per_buy(iA, *g_).mean())
say(f"4b. wait, then enter? (the model asked D s after its buy; we buy a slot later only if P(dump) - P(run) is under T; a skipped "
    f"buy counts 0; % a wallet buy, first half | second half):")
say(f"   buy every one at once (the picked exit):        {O[iA, best].mean():+6.1f} | {O[iB, best].mean():+6.1f}")
for D in DELAYS:
    say(f"   wait {D:2d} s, then buy every one:                {per_buy(iA, D, 9.0).mean():+6.1f} | {per_buy(iB, D, 9.0).mean():+6.1f}"
        + "   | with the model: " + "  ".join(f"T {T:+.2f}: {per_buy(iA, D, T).mean():+5.1f} | {per_buy(iB, D, T).mean():+5.1f} ({entered(iB, D, T):.0%} bought)"
                                          for T in ENT_T[:-1]))
pb = per_buy(iB, bD, bT)
say(f"   PICKED on the first half: wait {bD} s, buy if under {bT:+.2f}: second half {pb.mean():+.1f} (without the best 2% {wo(pb):+.1f}) "
    f"against buying every one at once {O[iB, best].mean():+.1f} ({wo(O[iB, best]):+.1f}); it buys {entered(iB, bD, bT):.0%} of them: "
    + ("BETTER" if pb.mean() > O[iB, best].mean() and wo(pb) > wo(O[iB, best]) else "NOT BETTER"))

# ---- 5. THE WALLETS, judged on the second half with the picked exit (blind to the model and the exit)
W2 = collections.defaultdict(list)
for i, c in enumerate(refs):
    if fl[i]: W2[c["wallet"]].append((c["day"], O[i, best], c["t"]))


def judge(xs, lo, hi):
    v = np.array([x[1] for x in xs if lo <= x[0] < hi])
    if len(v) < 10: return None
    dd = collections.defaultdict(float)
    for x in xs:
        if lo <= x[0] < hi: dd[x[0]] += x[1]
    return dict(n=len(v), mean=float(v.mean()), wob=float(np.sort(v)[:-1].mean()), up=sum(1 for z in dd.values() if z > 0), nd=len(dd))


inf = max(sdays) + 1
res = []
for u, xs in W2.items():
    jb = judge(xs, half, inf)
    if jb: res.append((jb["wob"], u, jb, judge(xs, sdays[0], half), max(x[2] for x in xs)))
res.sort(key=lambda z: -z[0])
nb = (sdays[-1] - half + 1) * PERIOD / 86400
say(f"5. the wallets with the picked exit, the second half ({len(res)} with 10+ copies there), ranked by the mean without their "
    f"best coin; % a copy:")
say(f"   {'wallet':44s} {'copies':>6s} {'a day':>5s} {'mean':>7s} {'w/o best':>8s} {'days up':>7s}  {'first half':>10s}  last buy (UTC)")
for sc, u, jb, ja, last in res[:25]:
    say(f"   {u:44s} {jb['n']:6d} {jb['n'] / nb:5.1f} {jb['mean']:+7.1f} {sc:+8.1f} {jb['up']:3d} of {jb['nd']:<2d}  "
        f"{(('%+6.1f (%d)' % (ja['mean'], ja['n'])) if ja else '     -'):>10s}  {dt.datetime.fromtimestamp(last, dt.timezone.utc):%m-%d %H:%M}"
        + ("  (ours)" if u in UW else ""))
allB = np.array([z for xs in W2.values() for x in xs for z in [x[1]] if x[0] >= half])
ra = sorted([(ja["wob"], u) for u, xs in W2.items() for ja in [judge(xs, sdays[0], half)] if ja], reverse=True)
say(f"   the method check: wallets ranked the same way on the first half, judged on the second (every copy {allB.mean():+.1f}% a copy):")
rng = np.random.default_rng(7); pool = [u for _, u in ra]
for N_ in (5, 10, 20):
    if len(pool) < N_: break
    top = [u for _, u in ra[:N_]]; v_ = [x[1] for u in top for x in W2[u] if x[0] >= half]
    rnd = [np.mean([x[1] for u in rng.choice(pool, min(N_, len(pool)), replace=False) for x in W2[u] if x[0] >= half] or [0]) for _ in range(200)]
    say(f"   top {N_:2d} of the first half: {np.mean(v_) if v_ else float('nan'):+6.1f}% a copy on {len(v_)} copies (without the best 2% "
        f"{wo(v_) if v_ else float('nan'):+6.1f}); {N_} wallets at random {np.mean(rnd):+6.1f}")

# ---- 6. OUR RUNNING UNITS: their slice, their exit search with the model in it
say("6. our running units on the tape, their slice (wallet, floor, coin kind), % a copy, first half | second half:")
for un in UNITS:
    idx = [i for i, c in enumerate(refs) if c["wallet"] == un["wallet"] and c["sol"] >= un["floor"] - 1e-9 and (un["sol"] if c["solcoin"] else un["token"])]
    if not idx: say(f"   {un['cmd']}: no copies on the scored days"); continue
    ia_ = [i for i in idx if A_[i]]; ib_ = [i for i in idx if B_[i]]
    f_ = lambda ii, col: (f"{O[ii, col].mean():+6.1f}" if ii else "     -")
    own = int(np.argmax(O[ia_].mean(0))) if len(ia_) >= 20 else best
    say(f"   {un['cmd']} ({un['wallet'][:8]}, {un['floor']}+ SOL, {'all' if un['sol'] and un['token'] else 'SOL' if un['sol'] else 'token'} coins), "
        f"{len(ia_)} | {len(ib_)} copies: the picked exit {f_(ia_, best)} | {f_(ib_, best)};  standard "
        f"{(STD[ia_].mean() if ia_ else float('nan')):+6.1f} | {(STD[ib_].mean() if ib_ else float('nan')):+6.1f};  today's live "
        f"{(LIVE[ia_].mean() if ia_ else float('nan')):+6.1f} | {(LIVE[ib_].mean() if ib_ else float('nan')):+6.1f}")
    if own != best and ib_:
        better = O[ib_, own].mean() > O[ib_, best].mean()
        say(f"      its own search (first half, {len(ia_)} copies): {vname(VARS[own])}: second half {O[ib_, own].mean():+6.1f} against the picked "
            f"{O[ib_, best].mean():+6.1f}: {'KEEP ITS OWN' if better else 'the shared one'}")

# ---- 7. the live model, taught on every day, with the picked settings
m, zero, nrow = fit(built)
mc = V[0] or (0.65, 2.0)
meta = dict(model=m, names=list(H.NAMES), a_cap=float(mc[1]), threshold=float(mc[0]), barrier=BARRIER, classes=list(m.classes_), zero_cols=zero,
            trained_on=len(built), rows=nrow, built=time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), source="sss.py (hyb_tape paths)",
            exit=dict(model=V[0], take_profit=V[1], trail=V[2], cap_s=1790))
with open(os.path.join(OUT, "hybrid_model.pkl"), "wb") as f: pickle.dump(meta, f, protocol=pickle.HIGHEST_PROTOCOL)
json.dump(dict(exit=dict(model=V[0], take_profit=V[1], trail=V[2]), wallets=[dict(wallet=u, **jb, first_half=ja) for _, u, jb, ja, _ in res[:60]]),
          open(os.path.join(OUT, "sss_top.json"), "w"), indent=1)
say(f"7. saved: the live model taught on every day ({len(built):,} copies, {nrow:,} moments; cuts under {mc[1]}x at {mc[0]}) "
    f"{OUT}/hybrid_model.pkl, the picks {OUT}/sss_top.json. Done in {(time.time() - T0) / 60:.0f} min.")
