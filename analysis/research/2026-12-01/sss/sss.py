#!/usr/bin/env python3
# sss.py: THE wallet screen, one pipeline (Dec 1; the owner: "isnt it just simply check the best wallets over the whole tape,
# with the fixed landing blocks, then the hybrid model and full exit engineering, without timer, and then evaluate wallets?").
# It replaces the 12 modes `sss` had grown (the screen, all, wallets, slices, grid, match, features, discover, paths, pick,
# risk, floats; their scripts stay in git). Every rule is fixed here, before the run:
#   1. THE WALLETS (pass 1 over the whole tape): every wallet's first buys of a coin of FLOOR+ SOL (token-priced coins valued
#      at Jupiter's price now). Kept: MIN_COPIES+ such buys on MIN_DAYS+ days, a median hold (its buy to its first sale) of
#      MIN_HOLD+ s (a faster trader can't be copied), under BUNDLE of its buys in the coin's create slot unless it holds a median 60+ s (a launch bundle,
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
PER_WALLET, MAX_COPIES = 100, int(E_("MAX_COPIES", 70000))
STAKE, COST, PMAX = 0.5, 0.0064, 1.5
PERIOD = int(E_("PERIOD", 86400))          # a "day" (the walk-forward's step; a test tape uses hours)
TRAIN_DAYS = int(E_("TRAIN_DAYS", 2))
ETC = E_("ETC", "/etc/rugsnipe"); RUNNING = [x for x in E_("RUNNING", "").split(",") if x]   # check command:unit file, e.g. qqq:long
GOOD_JSON = E_("GOOD_JSON", "/var/lib/rugsnipe-screen/screen_top.json")
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
OURW = uid("Eao8T2Pk2aDzPWUFCA8si7oWd5ndFKfnX3HjYMpERst6")   # our bot wallet: the bot leaves its trades out of sell pressure
W4 = E_("W4", "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"); N_LIKE = int(E_("N_LIKE", 40))   # wallet 4 (qqq's), and how many wallets like it to follow
THRS, ACAPS = (0.5, 0.65, 0.8), (1.5, 2.0, 3.0, 99.0)
TPS = (1.5, 2.0, 2.5, 3.0, 5.0, None)   # (Dec 2, the owner: "1.5? 2? 2.5?": the low take profits added, 7,488 combinations)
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
for i in range(0, 0 if E_("NO_PRICE_FETCH") else len(ids), 40):   # (NO_PRICE_FETCH: the cached prices only, for a test tape)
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
    UNITS.append(dict(cmd=cmd, file=f, wallet=c["copy_wallet"], floor=float(c.get("min_sol", 0.5)), state=c.get("state_dir", f"/var/lib/rugsnipe-{f}"),
                      sol=bool(c.get("copy_sol_coins", False)), token=bool(c.get("copy_token_coins", True)),
                      stake=float(c.get("stake_sol", c.get("buy_sol", 0.5)) or 0.5)))
UW = {u["wallet"] for u in UNITS}
KNOWN = set()
for f in glob.glob(os.path.join(ETC, "long*.toml")):
    try: KNOWN.add(tomllib.load(open(f, "rb"))["copy_wallet"])
    except Exception: pass
GOOD = set()
try: GOOD = {d_["wallet"] for d_ in json.load(open(GOOD_JSON))}
except Exception: pass

# ---- 1. THE WALLETS (a wide screen's later parts take part 0's count instead: the same wallets, an hour saved per run)
PLANF = os.path.join(os.path.dirname(os.path.abspath(OUT)), "part_0", "plan.pkl")
PLAN = None
if E_("WIDE_PART") not in (None, "0") and os.path.exists(PLANF):
    try:
        with open(PLANF, "rb") as f_: PLAN = pickle.load(f_)
    except Exception: PLAN = None
if PLAN is None:
    # ---- 1. THE WALLETS: one pass, counting
    WS = collections.defaultdict(lambda: dict(n=0, days=set(), last=0.0, cslot=0, holds=[], sols=[], tokn=0, ages=[], mcaps=[]))
    seen = set(); openb = {}; launch = {}; n_rows = 0; t_first = t_last = None
    t0m = {}; ownb = {}   # a coin's first time on the tape; (wallet, coin) -> [SOL in, SOL out, tokens in, tokens out] (its own result)
    for r in rows():
        n_rows += 1; m, u, t = r["mint"], r["user"], r["ts"]; t_first = t_first or t; t_last = t
        if m not in launch:
            t0m[m] = t
            pre = (r["vtok"] or 0) + ((r["tok"] or 0) if r["is_buy"] else -(r["tok"] or 0))
            launch[m] = r["slot"] if pre >= 1.0725e15 else None
        if r["is_buy"]:
            if u and (u, m) not in seen:
                seen.add((u, m)); rate = RATE.get(r["quote_mint"])
                if rate and (r["quote_amount"] or 0) * rate / 1e9 >= FLOOR:
                    w = WS[u]; w["n"] += 1; w["days"].add(int(t // PERIOD)); w["last"] = t
                    if launch.get(m) == r["slot"]: w["cslot"] += 1
                    openb[(u, m)] = t; ownb[(u, m)] = [0.0, 0.0, 0.0, 0.0]
                    if len(w["sols"]) < 300:
                        w["sols"].append((r["quote_amount"] or 0) * rate / 1e9); w["ages"].append(t - t0m.get(m, t))
                        w["mcaps"].append((r["vquote"] or 0) * rate / 1e9)
                    if r["quote_mint"] != SOLQ: w["tokn"] += 1
        o_ = ownb.get((u, m))
        if o_ is not None:
            rt_ = RATE.get(r["quote_mint"]) or 0.0; v_ = (r["quote_amount"] or 0) * rt_ / 1e9
            if r["is_buy"]: o_[0] += v_; o_[2] += r["tok"] or 0
            else: o_[1] += v_; o_[3] += r["tok"] or 0
        if not r["is_buy"]:
            b0 = openb.pop((u, m), None)
            if b0 is not None:
                hs = WS[u]["holds"]
                if len(hs) < 300: hs.append(t - b0)
        if n_rows % 5_000_000 == 0: prog(f"pass 1 (the wallets): {n_rows:,} trades, {len(WS):,} wallets")
    own = collections.defaultdict(lambda: [0.0, 0, 0])   # wallet -> its realized SOL on coins it sold, coins sold, coins won
    for (u, m), (si_, so_, ti_, to_) in ownb.items():
        if to_ > 0 and ti_ > 0:
            pnl_ = so_ - si_ * min(1.0, to_ / ti_); x_ = own[u]; x_[0] += pnl_; x_[1] += 1; x_[2] += pnl_ > 0
    del seen, openb, launch, ownb, t0m
    why = collections.Counter(); CAND = {}
    for u, w in WS.items():
        if w["n"] < MIN_COPIES: why["fewer copies"] += 1; continue
        if len(w["days"]) < MIN_DAYS: why[f"buying on under {MIN_DAYS} days"] += 1; continue
        if w["holds"] and np.median(w["holds"]) < MIN_HOLD: why["speed trader"] += 1; continue
        # (Dec 2: a launch bundle is a create-slot buyer that also dumps fast; wallet 4 buys 59% of its coins in the create slot
        # and holds a median 145 s, so the create-slot share alone left it, and any wallet like it, out of every screen but as a unit)
        if w["cslot"] >= BUNDLE * w["n"] and w["holds"] and np.median(w["holds"]) < 60: why["launch bundle"] += 1; continue
        if w["last"] < t_last - QUIET_H * 3600: why[f"quiet {QUIET_H}+ h"] += 1; continue
        CAND[u] = w
else:
    CAND = {u: dict(n=x["n"], days=set(x["days"])) for u, x in PLAN["cand"].items()}
    t_first, t_last, n_rows, why = PLAN["t_first"], PLAN["t_last"], PLAN["n_rows"], collections.Counter(PLAN["why"])
    WS = {}; own = collections.defaultdict(lambda: [0.0, 0, 0])
    prog(f"the wallets from part 1's count: {len(CAND):,} kept")
if E_("WIDE_PART") == "0":
    try:
        with open(os.path.join(OUT, "plan.pkl"), "wb") as f_:
            pickle.dump(dict(cand={u: dict(n=w["n"], days=sorted(w["days"])) for u, w in CAND.items()}, t_first=t_first, t_last=t_last,
                             n_rows=n_rows, why=dict(why)), f_, protocol=pickle.HIGHEST_PROTOCOL)
    except Exception as ex: say(f"(the wide screen's count was not saved: {ex!r})")
# THE WIDE SCREEN (Dec 2; the owner: "how to screen all"): the size cap left out 10,558 wallets, the busiest. With WIDE_PART=k
# the kept wallets are split by their address into as many parts as fit MAX_COPIES (with room), and this run screens part k
# only; `sss wide` runs every part in turn (with the main run's exit, FIXED_EXIT) and merge.py joins their compact results
WIDE = E_("WIDE_PART")
if WIDE is not None:
    tot_all = sum(min(w["n"], PER_WALLET) for w in CAND.values()); NW = max(1, -(-tot_all // int(0.85 * MAX_COPIES)))
    # (Dec 2: the tape grows while the parts run, 410,667 copies at part 2, 413,335 at part 3; a recount could change the number
    # of parts mid-run and split the wallets differently, leaving some out: every part takes the first part's number)
    pf0 = os.path.join(os.path.dirname(os.path.abspath(OUT)), "part_0", "parts")
    if int(WIDE) > 0 and os.path.exists(pf0):
        try: NW = int(open(pf0).read().split()[0])
        except Exception: pass
    open(os.path.join(OUT, "parts"), "w").write(f"{NW} {tot_all}")
    if int(WIDE) >= NW: say(f"the wide screen: part {WIDE} of {NW} does not exist"); sys.exit(3)
    CAND = {u: w for u, w in CAND.items() if zlib.crc32(u.encode()) % NW == int(WIDE)}
    say(f"the wide screen, part {int(WIDE) + 1} of {NW}: {len(CAND):,} wallets of every kept one ({tot_all:,} copies in all)")
# the cap on the run's size: the wallets on the most days first, a busy wallet sampled
order = sorted(CAND, key=lambda u: (-len(CAND[u]["days"]), -CAND[u]["n"])); kept, tot = {}, 0
for u in order:
    k_ = min(CAND[u]["n"], PER_WALLET)
    if tot + k_ > MAX_COPIES: why["over the run's size cap"] += 1; continue
    kept[u] = CAND[u]["n"]; tot += k_
CAND = kept
# ---- 9's search: WALLETS THAT TRADE LIKE WALLET 4 (Dec 1; the owner: "why arent we finding another qqq ... analyze how it trades to
# find others similar"). Each wallet's fingerprint from its own trades on the tape (nothing about our copies' results): the size
# of its buys, how many are 1.3+ SOL, how many token-priced coins, how long it holds, how often it holds past 10 min, its share of
# create-slot buys, buys a day, the coin's age and market cap at its buy, and its own win rate on the coins it sold. Each number
# in standard units over every wallet with MIN_COPIES+ buys and a buy in the last QUIET_H hours; the N_LIKE nearest to wallet 4
# are followed in full (every copy up to PER_WALLET) and judged in section 9 with qqq's own exit.
FP_NAMES = ["buy SOL", "1.3+ share", "token coins", "hold s", "held 10m+", "create slot", "buys/day", "coin age s", "mcap SOL", "own win"]
def fprint(w, o):
    hs = w["holds"] or [1800.0]; sols = w["sols"] or [0.5]
    return np.array([np.log(np.median(sols)), np.mean(np.array(sols) >= 1.3), w["tokn"] / max(1, w["n"]), np.log1p(np.median(hs)),
                     np.mean(np.array(hs) >= 600), w["cslot"] / max(1, w["n"]), np.log(w["n"] / max(1, len(w["days"]))),
                     np.log1p(np.median(w["ages"] or [0])), np.log1p(np.median(w["mcaps"] or [0])), o[2] / o[1] if o[1] else 0.5])
FPU = [u for u, w in WS.items() if w["n"] >= MIN_COPIES and w["last"] >= t_last - QUIET_H * 3600]
LIKE = []
if W4 in WS and WS[W4]["n"] >= 5 and len(FPU) > 50:
    FPX = np.array([fprint(WS[u], own[u]) for u in FPU]); mu, sd_ = FPX.mean(0), FPX.std(0) + 1e-9
    fw4 = (fprint(WS[W4], own[W4]) - mu) / sd_; dist = np.sqrt((((FPX - mu) / sd_ - fw4) ** 2).sum(1))
    LIKE = [(float(dist[i]), FPU[i]) for i in np.argsort(dist) if FPU[i] != W4][:N_LIKE]
    for _, u in LIKE: CAND.setdefault(u, WS[u]["n"])
FPV = {u: fprint(WS[u], own[u]) for u in [W4] + [u for _, u in LIKE] if u in WS}
OWN = {u: tuple(own[u]) for u in FPV}
# ---- 10's search: TOKEN-COIN TRADERS (Dec 1; the owner: "search token wallets too, but maybe some traders trade both and their
# token part can make us the money"; qqq and yyy, our two best units, copy token-priced coins only). The N_TOK wallets with the
# most first buys of token-priced coins (MIN_COPIES+ of them, on MIN_DAYS+ days, not a speed trader, not a launch bundle, not
# quiet), whatever their SOL coins: their token buys followed (up to PER_WALLET of them), judged in section 10 on their own.
N_TOK = int(E_("N_TOK", 200))
TOKN = {u: w["tokn"] for u, w in WS.items()}
TOKW = set(sorted([u for u, w in WS.items() if w["tokn"] >= MIN_COPIES and len(w["days"]) >= MIN_DAYS and w["last"] >= t_last - QUIET_H * 3600
                   and not (w["holds"] and np.median(w["holds"]) < MIN_HOLD) and not (w["cslot"] >= BUNDLE * w["n"] and w["holds"] and np.median(w["holds"]) < 60)], key=lambda u: -WS[u]["tokn"])[:N_TOK])
NALL = {u: WS[u]["n"] for u in TOKW}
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
    # qqq's own exit (its live config): tp 4x its price, 600 s, the others' sales over their buys 5+ in 60 s from 30 s, stall 180,
    # trail from 1.5x 40% under the high, and its own sale followed when it comes 30-290 s after its buy under 1.5x
    ur, br = uu[e:], b[e:]; oth = (ur != itsw) & (ur != OURW); lo60 = np.searchsorted(ar, ar - 60, side="left")
    cs1 = np.concatenate([[0], np.cumsum(oth & ~br)]); cb1 = np.concatenate([[0], np.cumsum(oth & br)])
    press = (cs1[1:] - cs1[lo60]) - (cb1[1:] - cb1[lo60]); fi = first((ur == itsw) & ~br)
    w4c = [first(pr_ >= 4.0), first(ar >= 600), first((press >= 5) & (ar >= 30)), first((pk >= prem) & (ar - lasthi >= 180)),
           first((pk >= 1.5) & (pr_ <= 0.6 * pk))]
    if fi is not None and 30 <= ar[fi] < 290 and pr_[fi] < 1.5: w4c.append(fi)
    dec["w4"] = min([x for x in w4c if x is not None], default=None)
    dec["its"] = fi   # its own first sale (our sale lands a slot after it: the price its sale left)
    # (Dec 2, the owner: "it tests other variations of that too?": sell pressure and the stall back in the search as on / off
    # choices, with and without the model: the others' sales over their buys 5+ in 60 s from 30 s; no new high for 180 s once
    # back at our fill)
    dec["press"] = first((press >= 5) & (ar >= 30)); dec["stall180"] = first((pk >= prem) & (ar - lasthi >= 180))
    # (and the owner: "if we follow its sell or not, and follow its sell if x or y or after x minutes": its first sale followed
    # always, only early (30-290 s after its buy, under 1.5x: qqq's rule) or only within 60 s)
    dec["its_early"] = fi if fi is not None and 30 <= ar[fi] < 290 and pr_[fi] < 1.5 else None
    dec["its60"] = fi if fi is not None and ar[fi] < 60 else None
    # (Dec 2 night; the owner: "only 5 in 60 s? shouldnt we test several?": each trade's side when another trader made it, +1 a buy,
    # -1 a sale, 0 its wallet or ours, saved so sss search can test any sell pressure n / window / from)
    rec["od"] = np.where(oth, np.where(br, 1, -1), 0).astype(np.int8)
    # (Dec 3; the owner: "why dont you get raw data on the trades, then do all these tests": every trade after our buy saved as it
    # is on the tape, so a test computes any rule from it and never depends on a decision baked in here: who traded (0 another
    # trader, 1 the copied wallet, 2 our bot), the trader's number within this copy (to count distinct traders), buy or sale, its
    # SOL and tokens; the price after each trade is pr, our copy's value at it vr)
    rec["raw"] = dict(who=np.where(ur == itsw, 1, np.where(ur == OURW, 2, 0)).astype(np.int8),
                      tid=np.unique(ur, return_inverse=True)[1].astype(np.int32), buy=br.astype(np.int8),
                      sol=q[e:].astype(np.float32), tok=tk[e:].astype(np.float32))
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
    if r["is_buy"] and rate and (u in CAND or u in UW or u in TOKW) and (u, m) not in seen2:
        seen2.add((u, m)); sol = (r["quote_amount"] or 0) * rate / 1e9
        if (u in CAND and sol >= FLOOR and sampled(u, m)) or (u in UW and sol >= min(unit_fl.get(u, FLOOR), FLOOR) - 1e-9) \
                or (u in TOKW and rate != 1.0 and sol >= FLOOR and (TOKN[u] <= PER_WALLET or zlib.crc32(m.encode()) % TOKN[u] < PER_WALLET)):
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


scored = []; DAYM = {}; USEM = {}
if E_("DAY_MODELS") and os.path.exists(E_("DAY_MODELS")):   # (a wide screen's part: the main run's day models, not taught again)
    try:
        with open(E_("DAY_MODELS"), "rb") as f_: USEM = pickle.load(f_)
    except Exception: USEM = {}
for D in days[TRAIN_DAYS:]:
    tr = [c for c in built if c["day"] < D]; te = [c for c in built if c["day"] == D]
    if not te: continue
    if D in USEM: m, nrow = USEM[D], 0
    else:
        if len(tr) < 200: continue
        m, _, nrow = fit(tr)
    DAYM[D] = m
    for c in te: c["sc"] = scores(m, c["X"])
    scored += te; prog(f"the model for {dname(D)}: taught on {len(tr):,} copies ({nrow:,} moments), scoring {len(te):,}")
if WIDE is None and DAYM:
    try:
        with open(os.path.join(OUT, "day_models.pkl"), "wb") as f_: pickle.dump(DAYM, f_, protocol=pickle.HIGHEST_PROTOCOL)
    except Exception as ex: say(f"(the day models were not saved: {ex!r})")
sdays = sorted({c["day"] for c in scored})
if len(sdays) < 2: say("too few days on the tape for the walk-forward test"); sys.exit(1)
half = sdays[len(sdays) // 2]
say(f"3. the run-or-dump model, walk-forward: each day scored by a model taught on the days before it only; scored {len(scored):,} "
    f"copies on {len(sdays)} days ({dname(sdays[0])} to {dname(sdays[-1])}); the first {TRAIN_DAYS} days only teach")

# ---- 4. THE EXIT: every combination on every scored copy (indices first, values once)
MCOMBO = [None] + [(th, A) for th in THRS for A in ACAPS]
PS_ST = ((False, False), (False, True), (True, False), (True, True))   # sell pressure, stall 180
FOLLOW = ("never", "always", "early", "60s")                           # its sale followed
VARS = [(mc, tp, tr, ps, st, fo) for mc in MCOMBO for tp in TPS for tr in TRAILS for ps, st in PS_ST for fo in FOLLOW]
FX = E_("FIXED_EXIT")   # (the wide screen: the main run's picked exit, from its sss_top.json; the second a no-model reference)
if FX:
    fx = json.load(open(FX))["exit"]
    VARS = [(None if fx["model"] is None else tuple(fx["model"]), fx["take_profit"], None if fx["trail"] is None else tuple(fx["trail"]),
             bool(fx.get("pressure", False)), bool(fx.get("stall", False)), fx.get("follow", "never")), (None, 3.0, None, False, False, "never")]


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
    """% a copy, copies x variants (and the standard exit, today's live: the hybrid 0.65 / 2x with the standard, and qqq's exit)"""
    out = np.zeros((len(cs_), len(VARS)), np.float32 if FX else np.float16)   # (7,488 variants: half the memory)
    std = np.zeros(len(cs_), np.float32); live = np.zeros(len(cs_), np.float32)
    w4x = np.zeros(len(cs_), np.float32); itx = np.zeros(len(cs_), np.float32)
    for ci, c in enumerate(cs_):
        if c["refused"]: out[ci] = std[ci] = live[ci] = w4x[ci] = itx[ci] = -0.0004 / STAKE * 100; continue
        vr, end = c["vr"], c["nr"] - 1; d_ = c["dec"]
        M = {mc: (BIG if mc is None else model_cut(c, mc[0], mc[1], ds)) for mc in MCOMBO}
        TPI = {tp: (BIG if tp is None else exec_(c, d_["tp"][tp], ds)) for tp in TPS}
        TRI = {tr: (BIG if tr is None else exec_(c, d_["trail"][tr], ds)) for tr in TRAILS}
        PSI = BIG if d_.get("press") is None else exec_(c, d_["press"], ds); STI = BIG if d_.get("stall180") is None else exec_(c, d_["stall180"], ds)
        X4 = {(False, False): BIG, (False, True): STI, (True, False): PSI, (True, True): min(PSI, STI)}
        FI = {"never": BIG, "always": exec_(c, d_.get("its"), ds), "early": exec_(c, d_.get("its_early"), ds), "60s": exec_(c, d_.get("its60"), ds)}
        if FX: idx = np.array([min(M[mc], TPI[tp], TRI[tr], X4[(ps, st)], FI[fo], end) for (mc, tp, tr, ps, st, fo) in VARS], np.int64)
        else:   # every combination at once, in VARS's order
            g = [np.array([M[x] for x in MCOMBO]), np.array([TPI[x] for x in TPS]), np.array([TRI[x] for x in TRAILS]),
                 np.array([X4[x] for x in PS_ST]), np.array([FI[x] for x in FOLLOW])]
            m_ = np.ix_(*g); idx = m_[0]
            for k_ in range(1, 5): idx = np.minimum(idx, m_[k_])
            idx = np.minimum(idx.ravel(), end)
        out[ci] = vr[idx] / STAKE * 100
        si = min(TPI[3.0], exec_(c, d_["stall"], ds), exec_(c, d_["t420"], ds), end); std[ci] = vr[si] / STAKE * 100
        live[ci] = vr[min(model_cut(c, 0.65, 2.0, ds), si)] / STAKE * 100
        w4x[ci] = vr[min(exec_(c, d_.get("w4"), ds), end)] / STAKE * 100
        itx[ci] = vr[min(exec_(c, d_.get("its"), ds), end)] / STAKE * 100   # sell with it (or at the path's end)
    return out, std, live, w4x, itx


def wo(v, frac=0.02):
    v = np.sort(np.asarray(v)); k_ = max(1, round(frac * len(v))); return float(v[:-k_].mean()) if len(v) > k_ else float("nan")


def vname(v):
    mc, tp, tr, ps, st, fo = v
    s = "no model" if mc is None else (f"model cuts at {mc[0]}" + (" (always)" if mc[1] >= 99 else f" under {mc[1]}x"))
    return (s + f", tp {('%gx' % tp) if tp else 'none'}, trail {('%gx / %d%%' % (tr[0], tr[1] * 100)) if tr else 'none'}"
            + (", sell pressure 5/60" if ps else "") + (", stall 180" if st else "")
            + {"never": "", "always": ", its sale followed", "early": ", its early sale followed (30-290 s, under 1.5x)",
               "60s": ", its sale within 60 s followed"}[fo] + ", 30 min cap")


refs = [c for c in scored] + [c for c in C if c["refused"] and c["day"] in sdays]
O, STD, LIVE, W4X, ITX = outcomes(refs); dayv = np.array([c["day"] for c in refs]); A_ = dayv < half; B_ = ~A_
fl = np.array([c["sol"] >= FLOOR and c["wallet"] in CAND for c in refs])
if not (A_ & fl).any() or not (B_ & fl).any(): say("too few candidate copies in one of the halves"); sys.exit(1)
def cmean(mask, ch=4096):
    """every variant's mean over the rows in mask, a chunk of rows at a time (O[mask] whole would copy a GB or more)"""
    ii = np.flatnonzero(mask); s_ = np.zeros(O.shape[1], np.float64)
    for a in range(0, len(ii), ch): s_ += O[ii[a:a + ch]].sum(0, dtype=np.float64)
    return s_ / max(1, len(ii))


MA = cmean(A_ & fl)
best = 0 if FX else int(np.argmax(MA)); V = VARS[best]
say(f"4. the exit, no hold timer ({len(VARS)} combinations: the model's threshold x its cap x take profit (1.5x to 5x, none) x trailing stop x sell pressure x stall x following its sale, every "
    f"sale a slot after its decision); picked on the first half ({int((A_ & fl).sum()):,} copies), judged on the second "
    f"({int((B_ & fl).sum()):,}), % a copy (without the best 2%):")
rk = np.argsort(-MA)
for vi in rk[:6]:
    say(f"   {vname(VARS[vi]):75s} first half {O[A_ & fl, vi].mean():+6.1f} ({wo(O[A_ & fl, vi]):+6.1f})   second {O[B_ & fl, vi].mean():+6.1f} ({wo(O[B_ & fl, vi]):+6.1f})")
for lab, v_ in (("the standard (tp 3x, 420 s, stall 240)", STD), ("today's live (the hybrid 0.65 under 2x + the standard)", LIVE)):
    say(f"   {lab:75s} first half {v_[A_ & fl].mean():+6.1f} ({wo(v_[A_ & fl]):+6.1f})   second {v_[B_ & fl].mean():+6.1f} ({wo(v_[B_ & fl]):+6.1f})")
nm = max((vi for vi, v in enumerate(VARS) if v[0] is None), key=lambda vi: MA[vi])
say(f"   {'the best without the model: ' + vname(VARS[nm]):75s} first half {O[A_ & fl, nm].mean():+6.1f}   second {O[B_ & fl, nm].mean():+6.1f} ({wo(O[B_ & fl, nm]):+6.1f})")
say(f"   PICKED: {vname(V)}")
pd_ = {dname(d_): (O[(dayv == d_) & fl, best].mean(), STD[(dayv == d_) & fl].mean(), LIVE[(dayv == d_) & fl].mean()) for d_ in sdays}
say("   by day, % a copy (picked / standard / today's live): " + "  ".join(f"{k} {a:+.1f}/{b:+.1f}/{c_:+.1f}" for k, (a, b, c_) in pd_.items()))
bw = sum(1 for d_ in sdays if d_ >= half and pd_[dname(d_)][0] > pd_[dname(d_)][1])
say(f"   the picked exit beats the standard on {bw} of {sum(1 for d_ in sdays if d_ >= half)} second-half days")
idxB = [i for i in np.flatnonzero(B_ & fl)]
for ds in (2, 4):
    o_, s_, _, _, _ = outcomes([refs[i] for i in idxB], ds)
    say(f"   its sale {ds} slots after the decision (second half): {o_[:, best].mean():+.1f} against the standard's {s_.mean():+.1f}")

# every copy's results, compact (the wide screen's parts are joined from these; proof.py reads them as copies)
try:
    with open(os.path.join(OUT, "compact.pkl"), "wb") as f:
        pickle.dump(dict(V=V, stake=STAKE, floor=FLOOR, rows=[(c["wallet"], c["mint"], c["t"], c["day"], c["sol"], c.get("solcoin"), c["refused"],
                    bool(fl[i]), float(O[i, best]), float(STD[i]), float(W4X[i])) for i, c in enumerate(refs)]), f, protocol=pickle.HIGHEST_PROTOCOL)
except Exception as ex: say(f"(the compact results were not saved: {ex!r})")
# the scored copies, slim, for the entry test (`sss enter`, enter.py: a different question, run from these in minutes)
try:
    if WIDE is not None: raise RuntimeError("a wide part keeps its compact results only")
    keep = ("wallet", "mint", "t", "day", "sol", "solcoin", "prem", "refused", "pr", "ar", "vr", "slr", "si", "sc", "nr", "dec", "od", "raw")
    with open(os.path.join(OUT, "copies.pkl"), "wb") as f:
        pickle.dump(dict(V=V, half=half, floor=FLOOR, stake=STAKE, cost=COST, pmax=PMAX, fl=fl.tolist(), O_best=O[:, best].tolist(),
                         copies=[{k: c[k] for k in keep if k in c} for c in refs]), f, protocol=pickle.HIGHEST_PROTOCOL)
except Exception as ex: say(f"(the copies were not saved for sss enter: {ex!r})")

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
    own = int(np.argmax(O[ia_].mean(0, dtype=np.float64))) if len(ia_) >= 20 else best
    say(f"   {un['cmd']} ({un['wallet'][:8]}, {un['floor']}+ SOL, {'all' if un['sol'] and un['token'] else 'SOL' if un['sol'] else 'token'} coins), "
        f"{len(ia_)} | {len(ib_)} copies: the picked exit {f_(ia_, best)} | {f_(ib_, best)};  standard "
        f"{(STD[ia_].mean() if ia_ else float('nan')):+6.1f} | {(STD[ib_].mean() if ib_ else float('nan')):+6.1f};  today's live "
        f"{(LIVE[ia_].mean() if ia_ else float('nan')):+6.1f} | {(LIVE[ib_].mean() if ib_ else float('nan')):+6.1f};  "
        f"selling a slot after it sells {(ITX[ia_].mean() if ia_ else float('nan')):+6.1f} | {(ITX[ib_].mean() if ib_ else float('nan')):+6.1f}")
    if own != best and ib_:
        better = O[ib_, own].mean() > O[ib_, best].mean()
        say(f"      its own search (first half, {len(ia_)} copies): {vname(VARS[own])}: second half {O[ib_, own].mean():+6.1f} against the picked "
            f"{O[ib_, best].mean():+6.1f}: {'KEEP ITS OWN' if better else 'the shared one'}")

# ---- 9. WALLETS THAT TRADE LIKE WALLET 4, judged with qqq's own exit (the fingerprint search is above, after section 1)
if LIKE:
    say(f"9. wallets that trade like wallet 4: the {len(LIKE)} nearest by their own trades' fingerprint (no copy result used to pick them), "
        f"their TOKEN-coin copies (qqq copies only wallet 4's token coins; 0.5+ SOL, wallet 4's 1.3+) with qqq's own exit (tp 4x, 600 s, sell pressure 5/60, stall 180, trail 1.5x / 40%, "
        f"its early sale), % a copy:")
    say(f"   {'wallet':12s} {'dist':>4s} | {'buy':>4s} {'1.3+':>4s} {'tok':>4s} {'hold':>5s} {'10m+':>4s} {'crt':>4s} {'/day':>5s} {'age':>5s} {'mcap':>5s} {'win':>4s} "
        f"{'own SOL':>8s} | {'first half':>12s} {'second half':>12s} {'w/o best':>8s} {'days up':>7s} | {'hybrid exit 2nd':>15s}")
    WX = collections.defaultdict(list)
    for i, c in enumerate(refs):
        if not c["solcoin"] and c["sol"] >= (1.3 if c["wallet"] == W4 else FLOOR) - 1e-9: WX[c["wallet"]].append((c["day"], float(W4X[i]), c["t"], float(O[i, best])))
    def row9(u, dist_):
        f = FPV[u]; o = OWN[u]; xs = WX.get(u, [])
        ja, jb = judge(xs, sdays[0], half), judge(xs, half, inf)
        hb = [x[3] for x in xs if x[0] >= half]
        say(f"   {(u[:8] + (' (qqq)' if u == W4 else '')):12s} {dist_:4.1f} | {np.exp(f[0]):4.1f} {f[1]:4.0%} {f[2]:4.0%} {np.expm1(f[3]):5.0f} {f[4]:4.0%} {f[5]:4.0%} "
            f"{np.exp(f[6]):5.1f} {np.expm1(f[7]):5.0f} {np.expm1(f[8]):5.0f} {f[9]:4.0%} {o[0]:+8.1f} | "
            + (f"{ja['mean']:+6.1f} ({ja['n']:3d})" if ja else "     -      ") + " "
            + (f"{jb['mean']:+6.1f} ({jb['n']:3d}) {jb['wob']:+8.1f} {jb['up']:3d} of {jb['nd']:<2d}" if jb else "     -                        ")
            + (f" | {np.mean(hb):+14.1f}" if hb else ""))
    if W4 in FPV: row9(W4, 0.0)
    for d_, u in LIKE[:20]: row9(u, d_)
    allB9 = [x[1] for u in [u for _, u in LIKE] for x in WX.get(u, []) if x[0] >= half]
    everyB = [float(W4X[i]) for i in range(len(refs)) if B_[i] and fl[i] and not refs[i]["solcoin"]]
    near10 = [x[1] for u in [u for _, u in LIKE[:10]] for x in WX.get(u, []) if x[0] >= half]
    say(f"   second half with qqq's exit: the {len(LIKE)} nearest together {np.mean(allB9) if allB9 else float('nan'):+.1f}% a copy on {len(allB9)} "
        f"(without the best 2% {wo(allB9) if allB9 else float('nan'):+.1f}); the 10 nearest {np.mean(near10) if near10 else float('nan'):+.1f} on {len(near10)}; "
        f"every wallet's token-coin copies {np.mean(everyB):+.1f} on {len(everyB)}")

# ---- 10. TOKEN-COIN SLICES: every candidate's and token trader's token-priced copies alone (0.5+ SOL), the picked exit and qqq's
TK = collections.defaultdict(list)
for i, c in enumerate(refs):
    if not c["solcoin"] and c["sol"] >= FLOOR - 1e-9 and (c["wallet"] in CAND or c["wallet"] in TOKW):
        TK[c["wallet"]].append((c["day"], float(O[i, best]), c["t"], float(W4X[i])))
rk10 = []
for u, xs in TK.items():
    jb = judge(xs, half, inf)
    if jb: rk10.append((jb["wob"], u, jb, judge(xs, sdays[0], half), [x[3] for x in xs if x[0] >= half]))
rk10.sort(key=lambda z: -z[0])
allT = [x[1] for xs in TK.values() for x in xs if x[0] >= half]
say(f"10. token-coin slices: {len(TK)} wallets' token-priced copies on their own ({len(rk10)} with 10+ in the second half; every one "
    f"{np.mean(allT) if allT else float('nan'):+.1f}% a copy there), ranked by the second half's mean without the best coin, the picked exit; % a copy:")
say(f"   {'wallet':44s} {'tok/all':>7s} {'copies':>6s} {'a day':>5s} {'mean':>6s} {'w/o best':>8s} {'days up':>7s} {'first half':>11s} {'qqq exit':>8s}")
for sc, u, jb, ja, q4 in rk10[:25]:
    say(f"   {u:44s} {TOKN.get(u, 0):3d}/{NALL.get(u, CAND.get(u, 0)):<3d} {jb['n']:6d} {jb['n'] / nb:5.1f} {jb['mean']:+6.1f} {sc:+8.1f} {jb['up']:3d} of {jb['nd']:<2d} "
        f"{(('%+6.1f (%d)' % (ja['mean'], ja['n'])) if ja else '     -'):>11s} {np.mean(q4):+8.1f}" + ("  (ours)" if u in UW else ""))
ra10 = sorted([(ja["wob"], u) for u, xs in TK.items() for ja in [judge(xs, sdays[0], half)] if ja], reverse=True); pool10 = [u for _, u in ra10]
say("   the method check (token slices ranked on the first half, judged on the second):")
for N_ in (5, 10, 20):
    if len(pool10) < N_: break
    v_ = [x[1] for u in pool10[:N_] for x in TK[u] if x[0] >= half]
    rnd = [np.mean([x[1] for u in rng.choice(pool10, N_, replace=False) for x in TK[u] if x[0] >= half] or [0]) for _ in range(200)]
    say(f"   top {N_:2d}: {np.mean(v_) if v_ else float('nan'):+6.1f}% a copy on {len(v_)} (without the best 2% {wo(v_) if v_ else float('nan'):+6.1f}); "
        f"{N_} at random {np.mean(rnd):+6.1f}")

# ---- 8. OUR LIVE TRADES WITH THE HYBRID (Dec 1; the owner: "for all the trades we took today, with the new model how would it
# have changed, also for the full trades of every running wallet"). Each running unit's real closed trades on the scored days,
# matched to the tape's copy of the same buy (its wallet, the coin). The hybrid as it runs now (cuts at 0.65 under 3x our fill),
# with that day's walk-forward score (a model never taught on that day), its sale a slot after the decision: if it would have
# sold before the bot's own sale, the trade moves by the tape's value at the cut minus the tape's value at the bot's sale (both
# on the same path, % of our stake), times the trade's stake; otherwise the trade stays as it was. Trades the live hybrid
# itself closed (reason hybrid, since Dec 1 09:49 UTC) stay as they were.
LTH, LTA = 0.65, 3.0
byk = {(c["wallet"], c["mint"]): c for c in scored}
ixk = {(c["wallet"], c["mint"]): i for i, c in enumerate(refs) if not c["refused"]}
today = max(sdays)
say(f"8. our live trades, as they were and with the hybrid as it runs now (0.65 under 3x, each day's walk-forward model), on the "
    f"scored days ({dname(sdays[0])} on; today = {dname(today)} UTC), SOL:")
say(f"   {'unit':5s} {'judged':>9s} {'live':>9s} {'w/ hybrid':>9s} | {'today live':>10s} {'w/ hybrid':>9s} | sold sooner: better / worse")
T_ = [0, 0.0, 0.0, 0, 0.0, 0.0]
for un in UNITS:
    try: rows_ = [json.loads(l) for l in open(os.path.join(un["state"], "closed.jsonl")) if l.strip()]
    except Exception as ex: say(f"   {un['cmd']}: its closed trades not read ({ex!r})"); continue
    real = [p for p in rows_ if not p.get("paper") and not p.get("dropped") and p.get("closed_ms")]
    n = nt = better = worse = 0; live = adj = lt = at = 0.0; cal = []   # (live %, the tape's qqq exit %, standard %, today's live %)
    for p in real:
        c = byk.get((un["wallet"], p.get("mint")))
        if c is None or c["refused"]: continue
        net = (p.get("net_lamports") or 0) / 1e9; stake = (p.get("stake_lamports") or 0) / 1e9 or STAKE
        t_exit = (p.get("sell_sent_ms") or p["closed_ms"]) / 1000
        ie = first(c["t"] + c["ar"] >= t_exit); ie = c["nr"] - 1 if ie is None else ie
        ic = model_cut(c, LTH, LTA); d = 0.0
        if ic < ie and str(p.get("reason") or "").lower() != "hybrid":
            d = (float(c["vr"][ic]) - float(c["vr"][ie])) / STAKE * stake
            better += d > 0; worse += d < 0
        n += 1; live += net; adj += net + d
        j_ = ixk.get((un["wallet"], p.get("mint")))
        if j_ is not None and stake: cal.append((net / stake * 100, float(W4X[j_]), float(STD[j_]), float(LIVE[j_])))
        if c["day"] == today: nt += 1; lt += net; at += net + d
    say(f"   {un['cmd']:5s} {n:4d} of {len(real):<3d} {live:+9.4f} {adj:+9.4f} | {lt:+10.4f} {at:+9.4f} ({nt:2d}) | {better:3d} / {worse:<3d}")
    if cal:
        cm = np.array(cal).mean(0)
        say(f"         the same {len(cal)} trades, % a trade: live {cm[0]:+.1f}; the tape's replay with qqq's exit {cm[1]:+.1f}, the standard {cm[2]:+.1f}, "
            f"today's live setup {cm[3]:+.1f} (a big gap = the tape misjudges this wallet's coins)")
    T_ = [T_[0] + n, T_[1] + live, T_[2] + adj, T_[3] + nt, T_[4] + lt, T_[5] + at]
say(f"   {'all':5s} {T_[0]:9d} {T_[1]:+9.4f} {T_[2]:+9.4f} | {T_[4]:+10.4f} {T_[5]:+9.4f} ({T_[3]:2d})")
say("   (judged: the unit's real trades whose buy is on the scored tape days; the rest came before them or were not on the tape)")

# ---- 7. the live model, taught on every day, with the picked settings (not in a wide part: the main run's model is the live one)
if WIDE is not None:
    say(f"7. the wide screen's part done (no live model taught). Done in {(time.time() - T0) / 60:.0f} min."); sys.exit(0)
m, zero, nrow = fit(built)
mc = V[0] or (0.65, 2.0)
meta = dict(model=m, names=list(H.NAMES), a_cap=float(mc[1]), threshold=float(mc[0]), barrier=BARRIER, classes=list(m.classes_), zero_cols=zero,
            trained_on=len(built), rows=nrow, built=time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), source="sss.py (hyb_tape paths)",
            exit=dict(model=V[0], take_profit=V[1], trail=V[2], pressure=V[3], stall=V[4], follow=V[5], cap_s=1790))
with open(os.path.join(OUT, "hybrid_model.pkl"), "wb") as f: pickle.dump(meta, f, protocol=pickle.HIGHEST_PROTOCOL)
json.dump(dict(exit=dict(model=V[0], take_profit=V[1], trail=V[2], pressure=V[3], stall=V[4], follow=V[5]), wallets=[dict(wallet=u, **jb, first_half=ja) for _, u, jb, ja, _ in res[:60]]),
          open(os.path.join(OUT, "sss_top.json"), "w"), indent=1)
say(f"7. saved: the live model taught on every day ({len(built):,} copies, {nrow:,} moments; cuts under {mc[1]}x at {mc[0]}) "
    f"{OUT}/hybrid_model.pkl, the picks {OUT}/sss_top.json. Done in {(time.time() - T0) / 60:.0f} min.")
