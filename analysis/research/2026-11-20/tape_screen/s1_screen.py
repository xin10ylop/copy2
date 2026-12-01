# The wallet screen on the pump tape (Nov 20; the owner: "do a study until now so we know what to do in a couple of
# days"). Reads the recorder's hourly files (tape/t1_record.py: every pump curve trade, in arrival order) in one pass,
# keeping only the last ~31 minutes of each coin that some wallet bought into, so two days of tape fit in a few hundred MB.
# For every wallet's FIRST buy of a coin of MIN_SOL+ (non-SOL quotes valued at Jupiter's price now), our copy: STAKE SOL
# landing at the end of the slot after its buy, refused over 1.5x its price, 0.0345 SOL a round trip, and five fixed
# exits (no fitting per wallet):
#   w4   = wallet 4's live exit: tp 4x its price, 600 s, 5+ more sells than buys over 60 s (from 30 s), stall 180 s from our
#          fill, its sale followed 30-290 s under 1.5x
#   its  = sell when it sells (its first sale), else 600 s
#   tp2  = tp 2x, 120 s        held = 300 s        scalp = tp 1.5x, 60 s
# Per wallet: copies, each exit's mean in each half of the tape (by time). The pick: the exit best on the FIRST half,
# scored on the SECOND (blind). Also the pooled mean of every copy (what a random wallet gives) and wallet 4's line.
#   python3 -I s1_screen.py TAPE_DIR [MIN_SOL=0.5] [MIN_COPIES=10] > screen.txt     (on the box: nice -n 19)
import sys, os, json, gzip, glob, heapq, collections, urllib.request, numpy as np
MIN_HOLD = float(os.environ.get("MIN_HOLD", 20))   # wallets whose median holding (buy to its first sale) is shorter: speed traders, left out
D = sys.argv[1]; MIN_SOL = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5; MINN = int(sys.argv[3]) if len(sys.argv) > 3 else 10
STAKE, PMAX, WIN = 0.5, 1.5, 1860
COST = float(os.environ.get("COST", 0.0345))
# Nov 29 (the owner: "still, do the full engineering for both"): GRID="WALLET:EXIT,..." keeps each listed wallet's coin paths
# (its first buys of 0.1+ SOL) for the exit and rule search on the tape (below)
# Nov 30 (the owner: "isnt there a way to run all of them at once?"): ALL=1 runs, in one tape load, the slices (SLICES) and the
# live-against-model check (MATCH) without stopping, then the whole screen, then the tape verdict on its candidates; the
# job (run_screen.sh `sss all`) runs the exit search on those that pass in a second load
ALL = os.environ.get("ALL")
# Nov 30 (the owner: "maybe there are other metrics we never tested ... candles, orderbooks, kol wallets"): FEAT = the MATCH spec
# of the running units; ~20 measurements of the coin at each copied buy, from the tape before it, and which of them pick
# better copies on data they never saw (../../2026-11-30/features/features_lib.py)
FEAT = os.environ.get("FEAT")
if FEAT:
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../2026-11-30/features")); import features_lib as FL
    FL.KNOWN = {sp_.split(":")[0] for sp_ in FEAT.split(",")}
    try: FL.KNOWN |= {l.split(":")[0] for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "watch_slices.txt")) if l.strip() and not l.startswith("#")}
    except OSError: pass
    try: FL.GOODW = {d_["wallet"] for d_ in json.load(open(os.environ.get("FEAT_TOP", "/var/lib/rugsnipe-screen/screen_top.json")))}
    except Exception: pass
    print(f"v4 trade paths: {len(FL.GOODW)} wallets from the screen's top list, {len(FL.KNOWN)} ours and watched", file=sys.stderr)
GRIDW = {sp_.split(":")[0] for sp_ in os.environ.get("GRID", "").split(",") if sp_}; gpaths = {}   # the convention; the live bot pays ~0.0064 a round trip (journal: paid -0.0032 a buy)
W4 = "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"; SOLQ = "11111111111111111111111111111111"; WSOL = "So11111111111111111111111111111111111111112"
files = sorted((f for f in glob.glob(f"{D}/tape_*.jsonl*") if "broken" not in f), key=lambda f: (os.path.basename(f).split("_")[1], f))
def rows():
    for f in files:
        # Nov 25: the recorder compresses the hour it just closed while a run reads the tape (tape_...jsonl became
        # tape_...jsonl.gz under a 12-minute run, FileNotFoundError): read the compressed one then
        if not os.path.exists(f):
            if os.path.exists(f + ".gz"): f = f + ".gz"
            else: continue
        op = gzip.open if f.endswith(".gz") else open
        try:
            with op(f, "rt") as fh:
                for l in fh:
                    try: r = json.loads(l)
                    except Exception: continue          # a line cut by a restart
                    if r.get("k") == "t" and 1.7e9 < (r.get("ts") or 0) < 1.9e9: yield r   # a few events decode a wrong time
        except EOFError: pass                           # the hour being written
# quote token prices (SOL per raw unit), once
quotes = collections.Counter()
for i, r in enumerate(rows()):
    if r["quote_mint"] != SOLQ: quotes[r["quote_mint"]] += 1
    if i > 3_000_000: break
RATE = {SOLQ: 1.0}
ids = [q for q, _ in quotes.most_common(200)]
# Jupiter's prices, retried, and kept in a file: a run whose fetch fails (HTTP 429) uses the last good prices instead of
# silently leaving every token coin out (Nov 21: a run counted 97,670 copies against 151,229 the run before)
PC = os.environ.get("PRICE_CACHE", "/tmp/tape_prices.json")
pr = {}
for i in range(0, len(ids), 40):
    for attempt in range(4):
        try:
            pr.update({k: v for k, v in json.load(urllib.request.urlopen("https://lite-api.jup.ag/price/v3?ids=" + ",".join(ids[i:i + 40] + [WSOL]), timeout=20)).items() if v})
            break
        except Exception: __import__("time").sleep(3 * (attempt + 1))
old = {}
try: old = json.load(open(PC))
except Exception: pass
for k, v in old.items(): pr.setdefault(k, v)
try: json.dump(pr, open(PC, "w"))
except Exception: pass
su = (pr.get(WSOL) or {}).get("usdPrice")
for q in ids:
    v = pr.get(q) or {}
    if su and v.get("usdPrice") and v.get("decimals") is not None: RATE[q] = v["usdPrice"] / su * 1e9 / 10 ** v["decimals"]
print(f"prices: {len(RATE) - 1} of the {len(ids)} commonest quote tokens priced", file=sys.stderr)
# one pass: per coin the trades since its oldest open watch; a watch = (wallet, coin, index of its buy)
buf = collections.defaultdict(list); watches = collections.defaultdict(list); due = []; seen = set(); out = []
def tup(r):
    q = r["quote_amount"] or 0; b = r["fee_bps"] or 0
    return (r["slot"], r["ts"], r["user"], bool(r["is_buy"]), q, r["vtok"], r["vquote"], b + 1e4 * (r["creator_fee"] or 0) / max(1, q))
def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None
# Nov 29, the entry (`sss match` on 338 live trades of the 12 running units: we landed in its own slot on 202, the next on
# 132, later on 4; live +7.4% a copy against +3.3% with our buy at the end of the slot after its buy, +6.1% at the end of
# its own slot, +13.8% right behind it; our fill 1.05x its price against 1.10x / 1.07x / 1.01x): ENTRY = "own" (default)
# puts our buy at the end of its own slot, the nearest to live and still a little under it; "next" = the end of the slot
# after (every screen before Nov 29, ENTRY=next to compare)
ENTRY = os.environ.get("ENTRY", "own")
def model(tr, k, rate, user):
    s0 = tr[k][0]; j = k; lim = s0 + (1 if ENTRY == "next" else 0)
    while j + 1 < len(tr) and tr[j + 1][0] <= lim: j += 1
    if (ENTRY == "next" and j == k) or j >= len(tr) - 1: return None
    vta = tr[k][5]; ent = tr[j]; prem = (vta / ent[5]) ** 2
    if prem > PMAX: return "refused"
    rest = tr[j + 1:]; t0 = tr[k][1]
    vt = np.array([e[5] for e in rest], float); vq = np.array([e[6] for e in rest], float); bps = np.array([e[7] for e in rest], float)
    age = np.array([e[1] - t0 for e in rest], float); px = (vta / vt) ** 2; n = len(rest)
    Q = STAKE * 1e9 / rate; net_in = Q * 1e4 / (1e4 + ent[7]); tok = ent[5] - ent[5] * ent[6] / (ent[6] + net_in)
    vq_r = vq + net_in; vt_r = vt * vq / vq_r
    val = (vq_r - vt_r * vq_r / (vt_r + tok)) * (1 - bps / 1e4) * rate / 1e9 - STAKE - COST
    its_sell = np.array([e[2] == user and not e[3] for e in rest]); other = np.array([e[2] != user for e in rest])
    sell = np.array([not e[3] for e in rest])
    BIG = 10 ** 9; trig = lambda i: BIG if i is None else min(i + 1, n - 1); at = lambda i: BIG if i is None else i
    tm = lambda h: at(first(age >= h))
    s = np.concatenate([[0], np.cumsum(other & sell)]); b = np.concatenate([[0], np.cumsum(other & ~sell)])
    lo = np.searchsorted(age, age - 60, side="left"); sp = trig(first(((s[1:] - s[lo]) - (b[1:] - b[lo]) >= 5) & (age >= 30)))
    pk = np.maximum.accumulate(px); newhi = np.concatenate([[True], pk[1:] > pk[:-1]]); lasthi = np.maximum.accumulate(np.where(newhi, age, -1e9))
    st = trig(first((pk >= prem) & (age - lasthi >= 180)))
    early = trig(first(its_sell & (age >= 30) & (age < 290) & (px < 1.5))); its = trig(first(its_sell))
    ex = {"w4": min(trig(first(px >= 4)), tm(600), sp, st, early, n - 1), "its": min(its, tm(600), n - 1),
          "tp2": min(trig(first(px >= 2)), tm(120), n - 1), "held": min(tm(300), n - 1), "scalp": min(trig(first(px >= 1.5)), tm(60), n - 1)}
    o = {k_: float(val[i]) for k_, i in ex.items()}; fi = first(its_sell); o["held"] = o["held"]; o["_its_hold"] = float(age[fi]) if fi is not None else 9e9
    o["_prem"] = float(prem)   # Nov 23: what our copy pays over its price (w3_entry.py: 1.3x = a crowd buys in its block)
    # Nov 25 (the owner: "maybe we can copy fast traders too"): a fast trader's copy, realistically: out at 1.5x its price,
    # or in the first trade 2 slots after its sale (we see its sale and land a slot or two later: on FatoU1bj selling in
    # the next trade made +17% a copy, a slot later +4%; ../../2026-11-24/fatou_exit/), or 15 / 30 s after its buy
    slots = np.array([e[0] for e in rest]); fi = first(its_sell)
    its2 = BIG if fi is None else at(first(slots >= rest[fi][0] + 2))
    for cap in (15, 30): o[f"fast{cap}"] = float(val[min(trig(first(px >= 1.5)), its2, tm(cap), n - 1)])
    # Nov 27 (the method test, at the end): the standard exit 9 of 11 units run (tp 3x, 420 s, stall 240 from our fill;
    # analysis/research/2026-11-27/exits_all/), and the highest price over our fill within 420 s
    st240 = trig(first((pk >= prem) & (age - lasthi >= 240)))
    o["std"] = float(val[min(trig(first(px >= 3)), tm(420), st240, n - 1)])
    # Nov 29 (the owner: "can we prevent these in sss?", after bbb and jjj lost on copies of wallets that sell within
    # seconds, jjj paying 20% over its price): the same standard exit with our buy landing ONE SLOT LATER (end of its slot
    # +2): a wallet whose edge is gone a slot later is fragile, as a crowd of copiers lands in its block. None when the
    # coin has no trade after that slot.
    j2 = j
    while j2 + 1 < len(tr) and tr[j2 + 1][0] <= lim + 1: j2 += 1
    o["std_late"] = None
    if j2 > j and j2 < len(tr) - 1:
        e2 = tr[j2]; prem2 = (vta / e2[5]) ** 2; r2 = tr[j2 + 1:]
        if prem2 <= PMAX:
            vt2 = np.array([e[5] for e in r2], float); vq2 = np.array([e[6] for e in r2], float); bp2 = np.array([e[7] for e in r2], float)
            ag2 = np.array([e[1] - t0 for e in r2], float); px2 = (vta / vt2) ** 2; n2 = len(r2)
            ni2 = Q * 1e4 / (1e4 + e2[7]); tk2 = e2[5] - e2[5] * e2[6] / (e2[6] + ni2); vqr2 = vq2 + ni2; vtr2 = vt2 * vq2 / vqr2
            vl2 = (vqr2 - vtr2 * vqr2 / (vtr2 + tk2)) * (1 - bp2 / 1e4) * rate / 1e9 - STAKE - COST
            pk2 = np.maximum.accumulate(px2); nh2 = np.concatenate([[True], pk2[1:] > pk2[:-1]]); lh2 = np.maximum.accumulate(np.where(nh2, ag2, -1e9))
            tg2 = lambda i: BIG if i is None else min(i + 1, n2 - 1); at2 = lambda i: BIG if i is None else i
            o["std_late"] = float(vl2[min(tg2(first(px2 >= 3)), at2(first(ag2 >= 420)), tg2(first((pk2 >= prem2) & (ag2 - lh2 >= 240))), n2 - 1)])
        else:
            o["std_late"] = -0.0004   # refused a slot later: the send's fee
    else:
        o["std_late"] = float(o["std"])
    # Nov 29 (qqq live +9.1% a copy on 118 against the model's +3.5% on 154 over the same days, up 7 of 9 days against 4):
    # the same exits with our buy RIGHT BEHIND its buy (the curve as its buy left it: what a buy landing in its own slot
    # gets), and both fills over its price, for `sss match` (live trades against the model on the same buys)
    vqa = tr[k][6]; ni0 = Q * 1e4 / (1e4 + tr[k][7]); tk0 = vta - vta * vqa / (vqa + ni0); vqr0 = vq + ni0; vtr0 = vt * vq / vqr0
    v0 = (vqr0 - vtr0 * vqr0 / (vtr0 + tk0)) * (1 - bps / 1e4) * rate / 1e9 - STAKE - COST
    o["w4_early"] = float(v0[ex["w4"]]); o["std_early"] = float(v0[min(trig(first(px >= 3)), tm(420), st240, n - 1)])
    # and our buy at the END OF ITS OWN SLOT (after the rest of its slot, before the next): between the two
    j1 = k
    while j1 + 1 < len(tr) and tr[j1 + 1][0] <= s0: j1 += 1
    e1 = tr[j1]; ni1 = Q * 1e4 / (1e4 + e1[7]); tk1 = e1[5] - e1[5] * e1[6] / (e1[6] + ni1); vqr1 = vq + ni1; vtr1 = vt * vq / vqr1
    v1 = (vqr1 - vtr1 * vqr1 / (vtr1 + tk1)) * (1 - bps / 1e4) * rate / 1e9 - STAKE - COST
    o["w4_same"] = float(v1[ex["w4"]]); o["std_same"] = float(v1[min(trig(first(px >= 3)), tm(420), st240, n - 1)])
    o["_fill1"] = float((ni1 / tk1) / (vqa / vta)) if tk1 > 0 else float("nan")
    o["_slot"] = int(s0); o["_vpost"] = float(vqa / vta)   # its slot, and the price its buy left (quote per token)
    o["_fill"] = float((net_in / tok) / (vqa / vta)) if tok > 0 else float("nan")
    o["_fill0"] = float((ni0 / tk0) / (vqa / vta)) if tk0 > 0 else float("nan")
    w420 = age < 420; o["_pk"] = float(px[w420].max() / prem) if w420.any() else 1.0
    if FEAT and FL.CUR and FL.CUR[5]: FL.save_path(tr, k, j, n, age, val, prem, rate, o["std"], o["w4"])   # v4: every good wallet's copy
    if FEAT and FL.CUR and FL.CUR[2]:   # (the sampled copies only: 7 more numbers on 2 million copies ran the screen out of memory)
        # Nov 30 (the owner: "i dont know why the time filter is super bad, these are memecoins, time is irrelevant"): the exit
        # search tried timers of 60-600 s only. Exits with a longer timer or none (the tape keeps each coin ~30 min after the
        # buy), and exits on the market instead of the clock: a trailing stop, the coin's net SOL flow turning to sellers
        tp3 = trig(first(px >= 3)); end = n - 1
        o["x_std900"] = float(val[min(tp3, tm(900), st240, end)]); o["x_std1800"] = float(val[min(tp3, tm(1800), st240, end)])
        o["x_tp3_only"] = float(val[min(tp3, end)])
        o["x_trail"] = float(val[min(trig(first((pk >= 1.5 * prem) & (px <= 0.7 * pk))), st240, end)])
        o["x_trail_nostall"] = float(val[min(trig(first((pk >= 1.5 * prem) & (px <= 0.7 * pk))), tp3, end)])
        fl = np.array([(e[4] if e[3] else -e[4]) * rate / 1e9 for e in rest], float); cf = np.concatenate([[0], np.cumsum(fl)])
        f60 = cf[1:] - cf[np.searchsorted(age, age - 60, side="left")]; sellers = trig(first((age >= 30) & (f60 <= -1.0)))
        o["x_flow"] = float(val[min(sellers, tp3, end)]); o["x_flow_stall"] = float(val[min(sellers, tp3, st240, end)])
        o["_xs"] = FL.xexits(rest, user, age, px, pk, prem, val, trig, first, tp3, st240, end, rate)
        if FL.CUR and FL.CUR[3]: FL.key_rate[0] = rate; FL.exit_rows(rest, user, age, px, pk, lasthi, prem, val, n, tp3, end, its_sell, o["std"], o["w4"], trig(first(px >= 5)))
    return o
EX = ["w4", "its", "tp2", "held", "scalp"]
def settle(now):
    while due and due[0][0] <= now:
        _, m, wid = heapq.heappop(due)
        w = watches[m].pop(0) if watches[m] and watches[m][0][3] == wid else None
        if w is None:
            ws = watches[m]; idx = next((i for i, x in enumerate(ws) if x[3] == wid), None)
            if idx is None: continue
            w = ws.pop(idx)
        user, k, t0, _, rate, sol = w; tr = buf[m]
        if FEAT: FL.CUR = FL.cur(user, m, t0)
        r = model(tr, k, rate, user)
        if user in GRIDW: gpaths.setdefault(user, []).append((t0, sol, rate, rate == 1.0, m, tr[k:]))
        if r is not None and sol >= MIN_SOL - 1e-9: out.append((user, t0, sol, r, m, rate == 1.0))
        if watches[m]:   # trim the coin's buffer to its oldest open watch
            cut = min(x[1] for x in watches[m])
            if cut > 0:
                buf[m] = tr[cut:]
                watches[m] = [(u, kk - cut, t, i, ra, so) for u, kk, t, i, ra, so in watches[m]]
        else: del buf[m]; del watches[m]
QMINT = {}
own = {}   # (wallet, coin) -> [SOL in, SOL out, tokens in, tokens out]
# launch bundles (Nov 21, GYhRMtoD: +249.94 SOL itself in 5 days, every buy in the coin's create slot with the same ~10
# wallets): a coin's create slot = its first slot on the tape when the curve was still untouched (virtual tokens before
# that trade 1.0725e15+, pump's start is 1.073e15); a first buy in that slot is a create-slot buy, which a copy can't reach
launch = {}; cslot = set()
OURW = "Eao8T2Pk2aDzPWUFCA8si7oWd5ndFKfnX3HjYMpERst6"; ourbuys = {}   # Nov 29: the units' wallet's own buys (sss match: where we landed)
n_rows = 0; wid = 0; t_first = None; t_last = 0
for r in rows():
    n_rows += 1; m = r["mint"]; t = r["ts"]; t_first = t_first or t; t_last = max(t_last, t)
    if m not in launch:
        pre = (r["vtok"] or 0) + ((r["tok"] or 0) if r["is_buy"] else -(r["tok"] or 0))
        launch[m] = r["slot"] if pre >= 1.0725e15 else None
    settle(t - WIN)
    if m in buf: buf[m].append(tup(r) + ((FL.is_fresh(r["user"], t),) if FEAT else ()))
    o = own.get((r["user"], m))
    if o is not None:
        v = (r["quote_amount"] or 0) * o[4] / 1e9
        if r["is_buy"]: o[0] += v; o[2] += r["tok"] or 0
        else: o[1] += v; o[3] += r["tok"] or 0
    if r["user"] == OURW and r["is_buy"] and r["tok"]: ourbuys.setdefault(m, []).append((r["slot"], r["quote_amount"] or 0, r["tok"]))
    if r["is_buy"] and r["user"] != "" and (r["user"], m) not in seen:
        seen.add((r["user"], m)); rate = RATE.get(r["quote_mint"])
        sol = (r["quote_amount"] or 0) * rate / 1e9 if rate else 0
        if FEAT and rate and sol >= MIN_SOL: FL.feat(r, sol, rate, t_first)
        # Nov 30: the feature run follows only the copies it measures (our units' and screened wallets', and a fixed 25% of
        # the coins): following all ~2 million ran the 8 GB screen out of memory twice (oom-kill after 47 and 55 min)
        if rate and (sol >= MIN_SOL or (r["user"] in GRIDW and sol >= 0.1 - 1e-9)) and (not FEAT or FL.EXT2(r["user"], m)):
            if m not in buf: buf[m] = [tup(r) + ((FL.is_fresh(r["user"], t),) if FEAT else ())]
            wid += 1; watches[m].append((r["user"], len(buf[m]) - 1, t, wid, rate, sol)); heapq.heappush(due, (t + WIN, m, wid))
            QMINT.setdefault(m, r["quote_mint"])   # Nov 29: the token the coin is priced in (the float check)
            vt_a = r["vtok"]; impact = ((vt_a + (r["tok"] or 0)) / vt_a) ** 2 - 1 if vt_a else 0   # how far its own buy moved the price
            own[(r["user"], m)] = [sol, 0.0, r["tok"] or 0, 0, rate, impact]
            if launch.get(m) == r["slot"]: cslot.add((r["user"], m))
    if FEAT:
        FL.upd(r, RATE.get(r["quote_mint"]))
        if n_rows % 2_000_000 == 0:
            FL.prune(t)
            try: rss = int(open("/proc/self/statm").read().split()[1]) * os.sysconf("SC_PAGE_SIZE") / 1e9
            except Exception: rss = float("nan")
            print(f"progress: {n_rows:,} trades read, {len(out):,} copies, {len(FL.FS):,} coins held, memory {rss:.2f} GB", file=sys.stderr, flush=True)
settle(t_last - WIN)   # the last 31 minutes stay out: not finished
print(f"tape: {len(files)} files, {n_rows:,} trades, {t_first} to {t_last} ({(t_last - t_first) / 3600:.1f} h); "
      f"{len(out):,} copies of first buys of {MIN_SOL}+ SOL ({sum(1 for x in out if x[3] == 'refused'):,} refused over {PMAX}x)")
mid = t_first + (t_last - WIN - t_first) / 2
ok = [x for x in out if x[3] != "refused"]
pool = {e: np.mean([x[3][e] for x in ok]) / STAKE * 100 for e in EX}
print("every copy pooled (a random wallet), % a copy: " + "  ".join(f"{e} {v:+.1f}%" for e, v in pool.items()))
by = collections.defaultdict(list)
for x in out: by[x[0]].append(x)
# One wallet from the tape alone (Nov 21, 4vw54BmA: its address carries ~11,000 failed transactions a minute, so its
# history cannot be read from the chain cheaply; the tape keeps successful trades only): WALLET=... prints, day by day
# (UTC), its own result on its first-bought coins of MIN_SOL+ (sold out, and still held at cost) and our copy under the
# five exits, then stops. No Triton.
# The hot hand (Nov 22, the owner: "if a wallet is having a good streak it will keep going, super short term"):
# STREAK=1 asks, at each copy, how this wallet's copies did over the last LOOK hours, counting only copies already
# closed (bought 600 s+ before: the longest exit), and whether a hot wallet's next copy beats the rest. Walk-forward:
# nothing from after the buy is used. Each rule is reported on the two halves of the tape apart. No Triton.
if os.environ.get("STREAK"):
    import bisect
    def streak(e, look_h, k, thr, fast):
        res = {"hot": [[], []], "rest": [[], []]}
        for u, xs in by.items():
            xs = sorted(xs, key=lambda x: x[1]); ts = [x[1] for x in xs]
            for i, x in enumerate(xs):
                j = bisect.bisect_right(ts, x[1] - 600); lo = bisect.bisect_left(ts, x[1] - look_h * 3600)
                past = [y for y in xs[lo:j] if y[3] != "refused"]
                if x[3] == "refused": continue
                v = x[3][e] / STAKE * 100; half = 0 if x[1] < mid else 1
                hot = len(past) >= k and np.mean([y[3][e] for y in past[-k:]]) / STAKE * 100 > thr
                if hot and fast:   # its own holding so far: a wallet out in under MIN_HOLD s is a speed trader, not hot
                    hh = [y[3]["_its_hold"] for y in past if y[3]["_its_hold"] < 9e8]
                    hot = bool(hh) and np.median(hh) >= MIN_HOLD
                res["hot" if hot else "rest"][half].append(v)
        return res
    print("\nthe hot hand: a wallet's next copy after its last k closed copies (within LOOK h) averaged over thr% (% a copy)")
    print(f"{'exit':6s} {'look':>4s} {'k':>3s} {'thr':>4s} {'speed out':>9s}   {'hot: n, half 1 / half 2':>28s}   {'the rest: half 1 / half 2':>26s}")
    for e in EX:
        for look_h in (2, 6):
            for k in (3, 5):
                for thr in (0, 20):
                    for fast in (False, True):
                        r_ = streak(e, look_h, k, thr, fast); h, o = r_["hot"], r_["rest"]
                        mm = lambda a: f"{np.mean(a):+6.1f}" if a else "   nan"
                        print(f"{e:6s} {look_h:4d} {k:3d} {thr:4d} {str(fast):>9s}   n {len(h[0]):5d}/{len(h[1]):5d} {mm(h[0])} / {mm(h[1])}   "
                              f"n {len(o[0]):6d}/{len(o[1]):6d} {mm(o[0])} / {mm(o[1])}")
    sys.exit()
WALLET = os.environ.get("WALLET")
def tape_verdicts(WL):
    results = []
    # Nov 28: several wallets at once (comma-separated: one tape load for all), with the standard exit (tp 3x / 420 s / stall 240)
    # beside the five fixed ones, its up days and the result without its best 2% (the owner pasted five names off the mean list)
    import datetime as dt_
    day = lambda t: dt_.datetime.fromtimestamp(t, dt_.timezone.utc).strftime("%m-%d"); EXW = EX + ["std"]
    for W_ in WL:
        W_ = W_.strip(); xs = by.get(W_, []); coin_day = {x[4]: day(x[1]) for x in xs}
        print(f"\n{W_}: {len(xs)} copies on the tape ({sum(1 for x in xs if x[3] == 'refused')} refused over {PMAX}x)")
        print(f"{'day':6s} {'copies':>6s} {'own sold-out':>13s} {'own held':>9s}   our copy, % a copy: " + " ".join(f"{e:>6s}" for e in EXW))
        for d in sorted(set(coin_day.values())):
            dx = [x for x in xs if day(x[1]) == d]; ok_ = [x for x in dx if x[3] != "refused"]
            oc = [own[(W_, m)] for m, dd in coin_day.items() if dd == d and (W_, m) in own]
            sold = sum(o[1] - o[0] for o in oc if o[3] >= 0.99 * o[2]); held = sum(o[1] - o[0] for o in oc if o[3] < 0.99 * o[2])
            mv = {e: np.mean([x[3][e] for x in ok_]) / STAKE * 100 if ok_ else float("nan") for e in EXW}
            print(f"{d:6s} {len(dx):6d} {sold:+13.2f} {held:+9.2f}   " + " ".join(f"{mv[e]:+6.1f}" for e in EXW))
        okall = [x for x in xs if x[3] != "refused"]
        if okall:
            print("all    " + f"{len(xs):6d}" + " " * 25 + " ".join(f"{np.mean([x[3][e] for x in okall]) / STAKE * 100:+6.1f}" for e in EXW))
            v = sorted(x[3]["std"] / STAKE * 100 for x in okall); k = max(1, round(0.02 * len(v)))
            ud = [np.mean([x[3]["std"] for x in okall if day(x[1]) == d]) for d in sorted(set(coin_day.values()))]
            print(f"std: {np.mean(v):+.1f}% a copy, without its best 2% {np.mean(v[:-k]):+.1f}%, up on {sum(1 for u in ud if u > 0)} of {len(ud)} days")
            # Nov 29 (the owner: "but why arent you studying candidates after all the fixes? because of helius?"): the deep
            # test's verdict on the tape alone (no Helius): the same rules, written Nov 27-29 before these wallets were seen,
            # on the copies with the fair entry (ENTRY), each of the exits: R1 over +3% a copy, positive without its single
            # best coin, positive in 3+ of 4 time blocks, a 2x+ copy on at least half its days; R3 40+ copies. Beside it: the
            # same exit a slot later (std only), its own result, the share it sold within 15 s, and its last day with a buy.
            okt = sorted(okall, key=lambda x: x[1]); tt = np.array([x[1] for x in okt]); q_ = np.quantile(tt, [.25, .5, .75])
            bk = np.clip(np.searchsorted(q_, tt, side="right"), 0, 3); dys = [day(x[1]) for x in okt]
            vd = {}
            for e in EXW:
                vv_ = np.array([x[3][e] / STAKE * 100 for x in okt]); o_ = np.sort(vv_)
                wo1 = o_[:-1].mean() if len(o_) > 1 else float("nan")
                bp = sum(1 for i in range(4) if (bk == i).any() and vv_[bk == i].mean() > 0)
                big = len({d for d, y in zip(dys, vv_) if y >= 100}); nd = len(set(dys))
                r1 = vv_.mean() > 3 and wo1 > 0 and bp >= 3 and big >= nd / 2; vd[e] = (r1, vv_.mean(), wo1, bp, big, nd)
            # Nov 29: R3 also asks for copies on 4+ days: EDMURKVC "passed" on 326 copies of ONE day (11-29), where "3 of 4 blocks"
            # and "2x+ on half its days" mean nothing (without its best 2% -13.6%), as the owner said of it on Nov 29
            r3 = len(okt) >= 40 and len(set(dys)) >= 4
            lt = [x[3]["std_late"] / STAKE * 100 for x in okt if x[3].get("std_late") is not None]
            oc_ = [own[(W_, x[4])] for x in okt if (W_, x[4]) in own]; osold = sum(o[1] - o[0] for o in oc_ if o[3] >= 0.99 * o[2])
            fast_ = np.mean([x[3]["_its_hold"] < 15 for x in okt]); last_d = max(dys)
            gap = (dt_.datetime.fromtimestamp(t_last, dt_.timezone.utc).date() - dt_.datetime.strptime(f"{dt_.datetime.now().year}-{last_d}", "%Y-%m-%d").date()).days
            passes = [e for e in EXW if vd[e][0]]
            # PASS on the standard exit, as the deep test's R1 names it; the other exits are shown, not used (six tries would pass more by luck)
            print(f"TAPE VERDICT {W_[:8]}: {'PASS' if vd['std'][0] and r3 else 'FAIL'} (R1 on the standard exit {'yes' if vd['std'][0] else 'NO'}; other exits passing: {', '.join(e for e in passes if e != 'std') or 'none'}; R3 40+ copies on 4+ days "
                  f"{'yes' if r3 else 'NO'}, {len(okt)} on {len(set(dys))} days) | std {vd['std'][1]:+.1f}% a copy, w/o its best coin {vd['std'][2]:+.1f}%, {vd['std'][3]}/4 blocks, "
                  f"2x+ on {vd['std'][4]} of {vd['std'][5]} days; a slot later {np.mean(lt) if lt else float('nan'):+.1f}% | own sold-out {osold:+.2f} SOL | "
                  f"sold within 15 s {100 * fast_:.0f}% | last buy {last_d}" + ("  QUIET" if gap >= 2 else ""))
            for e in EXW:
                r1, m_, w1, bp, big, nd = vd[e]
                print(f"    {e:5s} R1 {'yes' if r1 else 'no ':3s}  {m_:+6.1f}% a copy, w/o its best coin {w1:+6.1f}%, {bp}/4 blocks, 2x+ on {big} of {nd} days")
            results.append((W_, vd, r3, gap))
    return results
if WALLET:
    tape_verdicts(WALLET.split(","))
    sys.exit()
if os.environ.get("FLOATCHECK"):
    # Nov 29 (the owner: "do the float check, check what are we missing because of balances, and if any floats should be
    # added, for all wallets"): each running unit's copies of coins priced in another token, grouped by that token: how
    # many, and our copy's result (the unit's exit where the model has it: w4 for qqq and bbb, std for the rest; ttt's tp 5x
    # and ooo's tp 5x are not in the model, std stands in). Tokens we hold as floats are marked; the rest reach us only through
    # a pool route or not at all (the journal part of `sss floats` says which were skipped). Two halves of the tape apart.
    FLOATS_HELD = {"3NZ9JMVBmGAqocybic2c7LQCJScmgsAZ6vQqTDzcqmJh": "WBTC", "pumpCmXqMfrsAkQ5r49WcJnRayYRqmXz6ae8H7H9Dfn": "PUMP",
                   "SPCXxcqXj6e5dJDVNovHN8744zkbhM2bYudU45BimGb": "SPCX", "TTWofwAge91oFhZs7kpQdyrVRkmevgM88xijGvQFbKo": "TTWO",
                   "he1iusmfkpAdwvxLNGV8Y1iSbj4rUy6yMhEA3fotn9A": "hSOL", "98kfF7rmsg1QDUEoCqNE7g7M1FdrTt92TEp2CLzypump": "PAID",
                   "Xsc9qvGR1efVDFGLrVsmkzv3qi45LTBjeUKSPmx9qEh": "NVDAx", "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v": "USDC"}
    FC_UNITS = [("qqq", W4, "token", 1.3, "w4"), ("eee", "CgyPomTGt9BFqnjBdRS38BCBUZvtMJDf3aKQy8sMTVKX", "all", 0.5, "std"),
                ("rrr", "3XeFcZKSn8WzqoDAm5vvgbdfkU82rMmhJfp1q4LXtnX6", "all", 0.5, "std"), ("ttt", "6LwMLkCeEAqYp9Pv33ujrgd9uF987zPXdGKr9Z9sebh5", "token", 0.5, "std"),
                ("yyy", "6nNzEg86rbY4J1Z6euDn9iQoih8uaSj6ZVZHZVvFxjJf", "token", 0.5, "std"), ("uuu", "GqWfqfG6Mt6RL8BKUWiBkirqzycUc15bgZVtFERQzxJ8", "all", 0.5, "std"),
                ("iii", "Bing35WCqmhUwFBJ9xVNfMoNpECj8vdWEr5hD5wYyobc", "all", 0.5, "std"), ("ooo", "HtHkKxYN43BdJ8QJU1srMa3bqjpncLFcZgVCX8yU3AJS", "all", 0.5, "std"),
                ("hhh", "2GJUPUrkxs6RZfJCgRncf1Xq9Xe6MbuDynVaoiiPKoJ4", "all", 0.5, "std"), ("jjj", "6K5GCZemzLjpn8GMZ9T5NaESnp3RpUUMR9Cvv1keVCgj", "all", 1.0, "std"),
                ("kkk", "CNQQuavwL3WgXfvV51gGcT36dCVYAW7CuAhPgDgqKmKk", "all", 1.0, "std"), ("lll", "wik1TBPzmLRUNtx8Kx15UFxswJc799FokWMCS2JJKbj", "all", 0.5, "std"),
                ("xxx", "HLZ3wicHLAAj9adoAZtwKpRZvjmCdwVRZddsdN2hDUs7", "all", 0.5, "std"), ("vvv", "45JhwE8FLmmDG2y437sjVsWVVJ3jmJuqF78XCCK4AVQH", "all", 0.5, "std")]
    nm = lambda q: FLOATS_HELD.get(q, q[:8])
    fv = lambda x, e: (x[3][e] if x[3] != "refused" else -0.0004) / STAKE * 100
    def stat(v):
        if not v: return "    0"
        v = sorted(v); k = max(1, round(0.02 * len(v))); wo = np.mean(v[:-k]) if len(v) > k else float("nan")
        return f"{len(v):5d} {np.mean(v):+6.1f}% (w/o 2% {wo:+6.1f}%)"
    print(f"\nthe float check: each unit's copies of coins priced in another token, by that token (held floats marked *); "
          f"tape {(t_last - t_first) / 3600:.0f} h; % a copy with the unit's exit; half 1 | half 2")
    pooled = collections.defaultdict(list); pooled_u = collections.defaultdict(set)
    for lab, w_, kind, fl, e in FC_UNITS:
        xs = [x for x in by.get(w_, []) if not x[5] and x[2] >= fl - 1e-9]
        if not xs: print(f"  {lab}: no token-priced copies"); continue
        g = collections.defaultdict(list)
        for x in xs: g[QMINT.get(x[4], "?")].append(x)
        held = sum(len(v) for q, v in g.items() if q in FLOATS_HELD)
        print(f"  {lab} {w_[:8]}: {len(xs)} token-priced copies, {held} in held floats ({100 * held / len(xs):.0f}%), {len(g)} tokens")
        for q, v in sorted(g.items(), key=lambda kv: -len(kv[1]))[:8]:
            h1 = [fv(x, e) for x in v if x[1] < mid]; h2 = [fv(x, e) for x in v if x[1] >= mid]
            print(f"      {('*' if q in FLOATS_HELD else ' ')}{nm(q):9s} all {stat([fv(x, e) for x in v])}   half 1 {stat(h1)} | half 2 {stat(h2)}")
        for q, v in g.items():
            if q not in FLOATS_HELD:
                pooled[q] += [(x[1], fv(x, e)) for x in v]; pooled_u[q].add(lab)
    print("  not held, all units together (5+ copies), by copies:")
    for q, v in sorted(pooled.items(), key=lambda kv: -len(kv[1]))[:15]:
        if len(v) < 5: break
        h1 = [y for t_, y in v if t_ < mid]; h2 = [y for t_, y in v if t_ >= mid]
        print(f"      {q}  {stat([y for _, y in v])}   half 1 {stat(h1)} | half 2 {stat(h2)}   units {','.join(sorted(pooled_u[q]))}")
    sys.exit()
SLICES = os.environ.get("SLICES")
if SLICES:
    # Nov 29 (Helius out of credits again; the owner: "cant this be made on the box since we have data?"): each wallet's
    # SLICE on the tape alone, SLICES="WALLET:KIND:FLOOR:EXIT,..." (KIND all|SOL|token, EXIT w4|its|held|tp2|scalp|std, as
    # the slice search names them), by UTC day, the whole tape, and SINCE (a unix time, default the first slice search, Nov 29
    # 00:49 box time = 1795906140): the copies after it, which the search never saw (the forward test). The same rules as
    # the deep test where the record allows: over +3% a copy, positive without the best 2%.
    import datetime as dt_
    SINCE = float(os.environ.get("SINCE", 1795906140)); day = lambda t: dt_.datetime.fromtimestamp(t, dt_.timezone.utc).strftime("%m-%d")
    kinds = {"all": lambda x: True, "SOL": lambda x: x[5], "token": lambda x: not x[5]}
    val = lambda x, e: (x[3][e] if x[3] != "refused" else -0.0004) / STAKE * 100
    def line(v):
        if not v: return "  0 copies"
        v = sorted(v); k = max(1, round(0.02 * len(v))); wo = float(np.mean(v[:-k])) if len(v) > k else float("nan")
        return f"{len(v):4d} copies {np.mean(v):+6.1f}% (w/o best 2% {wo:+6.1f}%)"
    print(f"\nslices on the tape; 'since' = the copies after {dt_.datetime.fromtimestamp(SINCE, dt_.timezone.utc):%m-%d %H:%M} UTC (the forward test)")
    for sp_ in SLICES.split(","):
        pt = sp_.strip().split(":"); W_, kn, fl, e = pt[:4]; fl = float(fl)
        since_ = float(pt[4]) if len(pt) > 4 else SINCE   # Nov 29: a line's own start (unix), for wallets added later
        xs = sorted((x for x in by.get(W_, []) if x[2] >= fl - 1e-9 and kinds[kn](x)), key=lambda x: x[1])
        oc = [own[(W_, x[4])] for x in xs if (W_, x[4]) in own]; o_ = sum(o[1] - o[0] for o in oc if o[3] >= 0.99 * o[2])
        days = collections.OrderedDict()
        for x in xs: days.setdefault(day(x[1]), []).append(val(x, e))
        dl = [(d, v) for d, v in days.items() if len(v) >= 2]; up = sum(1 for d, v in dl if np.mean(v) > 0)
        print(f"{W_[:8]} {kn} {fl}+ {e}: all {line([val(x, e) for x in xs])}, up {up} of {len(dl)} days (2+ copies) | "
              f"since {day(since_)} {line([val(x, e) for x in xs if x[1] >= since_])} | own {o_:+.2f} SOL")
        print("    by day: " + "  ".join(f"{d} {np.mean(v):+.0f}% ({len(v)})" for d, v in days.items()))
    if not ALL: sys.exit()
GRID = os.environ.get("GRID")
if GRID:
    # Nov 29 (the owner: "still, do the full engineering for both", after the tape verdicts of 6HpWkb1D and 2AAyebZF): the exit
    # and rule search every running unit got (../../2026-11-27/exits_all/: x1_grid.py's 12,960 exits on each copy, x2_analyze.py's
    # walk-forward pick and one-axis changes, x4_rules.py's floor x coin kind x limit x a SOL-coin exit, the same verdict rules
    # A / B / C), on the tape's coin paths instead of Helius's: w2_grid.py's grid() on each copy (our buy at the end of its own
    # slot, 0.5 SOL, COST a round trip), its first buys of 0.5+ SOL as the copies the unit takes and those of 0.1-0.5 SOL as the
    # ones it does not (each for itself, w = 1). The "live" exit is the one the unit would start with (EXIT w4 or std).
    # Curve trades only: a coin that completes ends its path at its last curve trade.
    import subprocess
    HERE_ = os.path.dirname(os.path.abspath(__file__)); EXD = os.path.join(HERE_, "../../2026-11-27/exits_all")
    sys.path.insert(0, os.path.join(HERE_, "../../2026-11-17/wallet_hunt")); import hunt_lib as HL
    GO = os.environ.get("GRID_OUT", "/tmp/tape_grid"); os.makedirs(f"{GO}/exits_all", exist_ok=True)
    src = open(os.path.join(HERE_, "w2_grid.py")).read(); seg = src[src.index("TP = [None] + "):src.index("def fetch(cs):")]
    for a, b in [("TP = [None] + [round(1.2 + 0.1 * i, 1) for i in range(39)]; HOLD = list(range(60, 601, 30))",
                  "TP = [None, 1.3, 1.5, 1.75, 2.0, 2.5, 3.0, 4.0, 5.0]; HOLD = [60, 90, 120, 180, 240, 300, 420, 600]"),
                 ("SPS = [None] + [(n, w) for n in (3, 5, 8, 10, 15) for w in (30, 60, 120)]; STALL = [0, 60, 90, 120, 180, 240, 300]",
                  "SPS = [None, (3, 30), (5, 30), (5, 60), (8, 60), (10, 120)]; STALL = [0, 60, 120, 180, 240]")]:
        assert a in seg, a
        seg = seg.replace(a, b)
    LIVEX = {"w4": (4.0, 600, (5, 60), 180, ("early", 30, 290, 1.5)), "std": (3.0, 420, None, 240, ("never",)),
             "kkk": (3.0, 180, None, 240, ("never",)), "ttt": (5.0, 600, (10, 120), 180, ("never",))}   # Nov 30: the live exits of kkk and ttt
    print(f"\nthe exit and rule search on the tape ({(t_last - t_first) / 86400:.1f} days, our buy at the end of its own slot, {STAKE} SOL a copy)")
    for sp_ in GRID.split(","):
        # Nov 30: W:EXIT[:FLOOR[:LAB]]: the unit's floor (its copies; those of 0.1+ under it are the ones it does not take) and a
        # running unit's name as LAB, so x4_rules.py starts from that unit's own rule (kkk: all coins of 1.0+)
        pt = sp_.split(":"); W_, ex_ = pt[0], pt[1]; FL_ = float(pt[2]) if len(pt) > 2 else 0.5; lab = pt[3] if len(pt) > 3 else f"cand_{W_[:8]}"
        g = dict(np=np, os=os, H=HL, W=W_, STAKE=STAKE, COST=COST); exec(compile(seg, "w2_grid", "exec"), g)
        rows = []
        for t0, sol, rate, issol, m, path in gpaths.get(W_, []):
            tr = [dict(slot=e[0], t=e[1], user=e[2], buy=e[3], vt=e[5], vq=e[6], bps=e[7]) for e in path]
            r_ = g["grid"](dict(slot=path[0][0], rate=rate, sol=sol, tok=not issol, t=t0), tr)
            if r_: rows.append(r_)
        TP_, HOLD_, SPS_, STALL_, ITS_, SH_ = (g[k_] for k_ in ("TP", "HOLD", "SPS", "STALL", "ITS", "SH")); lx = LIVEX[ex_]
        live = np.ravel_multi_index((TP_.index(lx[0]), HOLD_.index(lx[1]), SPS_.index(lx[2]), STALL_.index(lx[3]), ITS_.index(lx[4])), SH_)
        for part, keep in (("", lambda r_: r_["sol"] >= FL_ - 1e-9), ("_out", lambda r_: r_["sol"] < FL_ - 1e-9)):
            rr = [r_ for r_ in rows if keep(r_)]
            G_ = np.stack([r_["g"] for r_ in rr]) / STAKE if rr else np.zeros((0, int(np.prod(SH_))), np.float32)
            pm = np.array([r_["prem"] for r_ in rr]); G_[pm > 1.5] = -0.0004 / STAKE if rr else 0
            np.savez_compressed(f"{GO}/exits_all/{lab}{part}.npz", w=1.0, G=G_.astype(np.float32), t=np.array([r_["t"] for r_ in rr]),
                                sol=np.array([r_["sol"] for r_ in rr]), tok=np.array([r_["tok"] for r_ in rr]), prem=pm, live=live, SH=np.array(SH_),
                                axes=json.dumps(dict(TP=TP_, HOLD=HOLD_, SPS=SPS_, STALL=STALL_, ITS=ITS_)))
            print(f"{W_[:8]}{f' (0.1-{FL_} SOL, not taken)' if part else f' ({FL_}+ SOL)'}: {len(rr)} copies; the start exit ({ex_}) {100 * G_[:, live].mean() if rr else float('nan'):+.1f}% a copy")
        for scr in ("x2_analyze.py", "x4_rules.py"):
            o_ = subprocess.run([sys.executable, "-I", os.path.join(EXD, scr), GO, lab], capture_output=True, text=True)
            print(f"--- {W_[:8]} {scr}\n" + o_.stdout + (o_.stderr[-1500:] if o_.returncode else ""))
    sys.exit()
PICK = os.environ.get("PICK")
if PICK:
    # Dec 1 (the owner: "should we pick everyday? every morning? test that"): every copy of the tape saved once (wallet, time,
    # the standard exit's result, create-slot buy, its sale's delay) and the portfolio test run on it
    # (../../2026-12-01/pick/p1_pick.py); PICK = the MATCH spec of the running units (their wallets are the reference line)
    ok_ = list(out); wl = {}
    wid_ = np.array([wl.setdefault(x[0], len(wl)) for x in ok_], np.int32)
    vv_ = np.array([(x[3]["std"] if x[3] != "refused" else -0.0004) / STAKE * 100 for x in ok_], np.float32)
    path_ = os.environ.get("FEAT_OUT", "/tmp/features.npz").replace("features.npz", "copies.npz")
    ours_ = {sp_.split("=")[0].split(":")[0] for sp_ in PICK.split(",") if sp_}
    np.savez_compressed(path_, wallet=wid_, t=np.array([x[1] for x in ok_], np.float64), std=vv_,
                        cslot=np.array([(x[0], x[4]) in cslot for x in ok_], bool),
                        hold=np.array([x[3]["_its_hold"] if x[3] != "refused" else 9e9 for x in ok_], np.float32),
                        names=np.array(list(wl)), ours=np.array([wl[w] for w in ours_ if w in wl], np.int32))
    print(f"saved every copy: {len(ok_):,} of {len(wl):,} wallets: {path_}\nTHE PORTFOLIO TEST")
    import runpy; sys.argv = ["p1_pick.py", path_]
    runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../2026-12-01/pick/p1_pick.py"), run_name="__main__")
    sys.exit()
if FEAT:
    units_ = []
    for sp_ in FEAT.split(","):
        spec, path = sp_.split("=", 1); W_, kn, fl, e = spec.split(":")
        units_.append((os.path.basename(path).replace("match_", "").replace(".jsonl", ""), W_, kn, float(fl), e))
    FL.report(out, own, by, mid, t_first, STAKE, units_)
    sys.exit()
RISK = os.environ.get("RISK")
if RISK:
    # Nov 30 (the owner, after qqq -2.42 and uuu -2.47 SOL on one day: "find a solution ... to no longer lose this much and not
    # affect the winnings"): the rules of ../../2026-11-30/risk/risk_rules.py on the tape, each running unit's slice with its
    # exit as if it had run the whole tape, at its live stake (the copy closed at its buy + 600 s), then on its live trades.
    # RISK = the MATCH spec (WALLET:KIND:FLOOR:EXIT=PATH,...).
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../2026-11-30/risk")); import risk_rules as RR
    kinds = {"all": lambda x: True, "SOL": lambda x: x[5], "token": lambda x: not x[5]}
    tr_ = []; paths = []
    for sp_ in RISK.split(","):
        spec, path = sp_.split("=", 1); W_, kn, fl, e = spec.split(":"); fl = float(fl); paths.append(path)
        u = os.path.basename(path).replace("match_", "").replace(".jsonl", "")
        live = RR.load_live([path]); stake = live[-1][3] if live else 0.5
        for x in by.get(W_, []):
            if x[2] >= fl - 1e-9 and kinds[kn](x):
                v = (x[3][e] if x[3] != "refused" else -0.0004) / STAKE * stake
                tr_.append((u, x[1], x[1] + 600, stake, v))
    tr_.sort(key=lambda x: x[1])
    print(f"the risk rules on the tape ({(t_last - t_first) / 3600:.0f} h)")
    RR.verdict(tr_, "THE TAPE (the running units' slices, model copies at today's stakes)")
    sys.exit()
MATCH = os.environ.get("MATCH")
if MATCH:
    # Nov 29 (the owner: "but it still makes us money...", qqq dropped as a launch bundle while it earns most live; its live
    # +9.1% a copy against the model's +3.5% over Nov 21-29): each live REAL trade of a unit (its closed.jsonl) against the
    # model on the SAME buy (the wallet's first buy of that coin on the tape): our live result, the model's with our buy at
    # the end of the slot after its buy (as every screen counts), and right behind its buy; our fill over its price live and
    # in the model; split by buys in the coin's create slot. Then the tape's copies of the unit's slice over the same days
    # that the unit did NOT trade (skipped: unpriced, max_open, a float short, ...). MATCH="WALLET:KIND:FLOOR:EXIT=PATH,..."
    import datetime as dt_
    day = lambda t: dt_.datetime.fromtimestamp(t, dt_.timezone.utc).strftime("%m-%d")
    kinds = {"all": lambda x: True, "SOL": lambda x: x[5], "token": lambda x: not x[5]}
    pc = lambda v: v / STAKE * 100
    def mm_(v): return f"{np.mean(v):+6.1f}%" if len(v) else "     - "
    def md_(v): return f"{np.median(v):5.2f}x" if len(v) else "   -  "
    first_of = {(x[0], x[4]): x for x in out}
    # Nov 30 (the owner: "for the rest of our bots, should we exclude any? do that too everytime"): every running unit judged by
    # rules written before they were applied: its live trades (the money) first, the tape on its own slice and exit second.
    #   STOP    its live result at or under -4 stakes (the trials' stop rule: -1.0 SOL at 0.25), or 20+ trades, negative in all
    #           AND the tape on its slice no longer positive
    #   CUT     20+ trades and negative in all: half the stake (at 0.25: STOP)
    #   WATCH   its last 20 trades negative, or the tape on its slice not positive or positive in under 3 of 4 blocks, or under
    #           20 trades and negative
    #   QUIET   (STOP) no buy of MIN_SOL+ on the tape for 2+ days (Nov 30, after vvv)
#   KEEP    otherwise; "could raise" when 20+ trades, positive in all and in its last 20, the tape positive in 3+ blocks, under 1 SOL
    # The tape undercounts some wallets (qqq: live +15.8% against the model's +11.5%): the money decides, the tape only warns.
    def unit_review(cmd, W_, kn, fl, e, live):
        n = len(live); net = [q["net_lamports"] / 1e9 for q in live]
        pct = [q["net_lamports"] / max(1, q["stake_lamports"]) * 100 for q in live]
        stake = max([q["stake_lamports"] for q in live[-20:]] or [0]) / 1e9
        tot = sum(net); l20 = float(np.mean(pct[-20:])) if pct else float("nan")
        xs = sorted((x for x in by.get(W_, []) if x[2] >= fl - 1e-9 and kinds[kn](x) and x[3] != "refused"), key=lambda x: x[1])
        tv = np.array([x[3][e] / STAKE * 100 for x in xs]); tm = float(tv.mean()) if len(tv) else float("nan")
        bp = 0
        if len(tv) >= 8:
            tt = np.array([x[1] for x in xs]); qs = np.quantile(tt, [.25, .5, .75]); bk = np.clip(np.searchsorted(qs, tt, side="right"), 0, 3)
            bp = sum(1 for i in range(4) if (bk == i).any() and tv[bk == i].mean() > 0)
        o_ = np.sort(tv); wo1 = float(o_[:-1].mean()) if len(o_) > 1 else float("nan")
        why = []
        # Nov 30: 45JhwE8F (vvv) made 1 live trade in 2 days; on the tape its last trade was 43 hours before: a wallet with no buy
        # of MIN_SOL+ on the tape for 2+ days is QUIET and its unit stops (lll's wallet stopped too, Nov 26)
        lastb = max([x[1] for x in by.get(W_, [])] or [0]); quiet = (t_last - lastb) / 86400 if lastb else 99
        if quiet >= 2: v = "STOP"; why.append(f"QUIET: no buy of {MIN_SOL}+ SOL on the tape for {quiet:.1f} days; a new wallet? "
                                              f"sudo python3 -I deploy/bin/rugsnipe-successor {W_}")
        elif n == 0: v = "KEEP"; why.append("no live trade yet")
        elif stake and tot <= -4 * stake: v = "STOP"; why.append(f"{tot:+.2f} SOL is past -4 stakes ({-4 * stake:.2f})")
        elif n >= 20 and tot < 0 and not (tm > 0): v = "STOP"; why.append("20+ trades, negative in all, the tape no longer positive")
        elif n >= 20 and tot < 0: v = "STOP" if stake <= 0.25 + 1e-9 else f"CUT to {max(0.25, stake / 2):.2f}"; why.append("20+ trades, negative in all")
        else:
            w = []
            if pct and l20 < 0: w.append(f"its last {min(20, n)} trades {l20:+.1f}% a copy")
            if not (tm > 0): w.append("the tape on its slice not positive")
            elif bp < 3: w.append(f"the tape positive in {bp} of 4 blocks")
            if n < 20 and tot < 0: w.append(f"{n} trades, negative so far")
            v = "WATCH" if w else "KEEP"; why += w
            if v == "KEEP" and n >= 20 and tot > 0 and l20 > 0 and bp >= 3 and stake < 1.0 - 1e-9: v = "KEEP (could raise)"
        return (cmd, W_, n, tot, float(np.mean(pct)) if pct else float("nan"), l20, stake, len(tv), tm, wo1, bp, v, "; ".join(why))
    review = []
    print("\nlive against the model, the same buys (% a copy; model = 0.5 SOL copies, live = the unit's stake)")
    pooled = []
    for sp_ in MATCH.split(","):
        spec, path = sp_.split("=", 1); W_, kn, fl, e = spec.split(":"); fl = float(fl)
        live = []
        for l in open(path):
            try: q = json.loads(l)
            except Exception: continue
            if q.get("paper"): continue
            live.append(q)
        live.sort(key=lambda q: q["seen_ms"])
        t_live0 = live[0]["seen_ms"] / 1000 if live else 0
        review.append(unit_review(os.path.basename(path).replace("match_", "").replace(".jsonl", ""), W_, kn, fl, e, live))
        rows_ = []; nomatch = 0; refused = 0
        for q in live:
            x = first_of.get((W_, q["mint"]))
            if x is None or not (t_first <= q["seen_ms"] / 1000 <= t_last - WIN): nomatch += 1; continue
            if x[3] == "refused": refused += 1; continue
            lp = q["net_lamports"] / max(1, q["stake_lamports"]) * 100
            # our own buy of the coin on the tape (the units' wallet): the first at or after its slot
            ob = next((b for b in sorted(ourbuys.get(q["mint"], [])) if b[0] >= x[3]["_slot"]), None)
            lf = (ob[1] / ob[2]) / x[3]["_vpost"] if ob else float("nan"); dsl = ob[0] - x[3]["_slot"] if ob else None
            e0 = {"w4": "w4_early", "std": "std_early"}.get(e); e1 = {"w4": "w4_same", "std": "std_same"}.get(e)
            rows_.append((day(q["seen_ms"] / 1000), lp, pc(x[3][e]), pc(x[3][e0]) if e0 else float("nan"), lf, x[3]["_fill"], x[3]["_fill0"],
                          (W_, q["mint"]) in cslot, pc(x[3][e1]) if e1 else float("nan"), x[3]["_fill1"], dsl))
        print(f"{W_[:8]} {kn} {fl}+ {e}: {len(live)} live trades, {len(rows_)} found on the tape ({nomatch} not on it: before the tape, "
              f"its last 31 min, a pool coin or a later buy; {refused} the model refuses over {PMAX}x)")
        if not rows_: continue
        col = lambda i, f=lambda r: True: [r[i] for r in rows_ if f(r) and r[i] == r[i]]
        print(f"  % a copy: live / model with our buy at the end of " + ("the slot after its buy" if ENTRY == "next" else "its own slot (the screen's entry)") + " / at the end of its own slot / right behind its buy")
        print(f"  fill over its price (median): live / the same three")
        for lab, f in (("all", lambda r: True), ("create-slot buys", lambda r: r[7]), ("later buys", lambda r: not r[7])):
            c = [r for r in rows_ if f(r)]
            if c: print(f"  {lab:16s} {len(c):4d}:  {mm_(col(1, f))} / {mm_(col(2, f))} / {mm_(col(8, f))} / {mm_(col(3, f))}    fill {md_(col(4, f))} / {md_(col(5, f))} / {md_(col(9, f))} / {md_(col(6, f))}")
        ds = [r[10] for r in rows_ if r[10] is not None]
        if ds: print(f"  where our buy landed (our wallet's buy on the tape, {len(ds)} found): its own slot {sum(1 for d in ds if d == 0)}, "
                     f"the next {sum(1 for d in ds if d == 1)}, 2 later {sum(1 for d in ds if d == 2)}, 3+ later {sum(1 for d in ds if d >= 3)}")
        k_ = max(1, round(0.02 * len(rows_))); srt = sorted(rows_, key=lambda r: r[1])
        print(f"  without the best 2% of live ({k_}): live {mm_([r[1] for r in srt[:-k_]])}, the model on those {mm_([r[2] for r in srt[:-k_]])}")
        print(f"  live beats the model (a slot later) on {sum(1 for r in rows_ if r[1] > r[2])} of {len(rows_)} trades")
        dd = collections.OrderedDict()
        for r in rows_: dd.setdefault(r[0], []).append(r)
        print("  by day (live / slot after / own slot / right behind): " + "  ".join(f"{d} {np.mean([r[1] for r in v]):+.0f}/{np.mean([r[2] for r in v]):+.0f}/{np.mean([r[8] for r in v]):+.0f}/{np.mean([r[3] for r in v]):+.0f} ({len(v)})" for d, v in dd.items()))
        pooled += rows_
        traded = {q["mint"] for q in live}
        miss = [x for x in by.get(W_, []) if x[1] >= t_live0 and x[2] >= fl - 1e-9 and kinds[kn](x) and x[4] not in traded]
        mv = [pc(x[3][e]) if x[3] != "refused" else pc(-0.0004) for x in miss]
        print(f"  its slice's copies on the tape since the unit's first live trade that the unit did NOT trade: {len(miss)}, the model {mm_(mv)} a copy")
    if pooled:
        c_ = lambda i, f=lambda r: True: [r[i] for r in pooled if f(r) and r[i] == r[i]]
        print(f"\nall units together, {len(pooled)} live trades (live / slot after / own slot / right behind; fill the same):")
        for lab, f in (("all", lambda r: True), ("create-slot buys", lambda r: r[7]), ("later buys", lambda r: not r[7])):
            print(f"  {lab:16s} {len(c_(1, f)):4d}:  {mm_(c_(1, f))} / {mm_(c_(2, f))} / {mm_(c_(8, f))} / {mm_(c_(3, f))}    fill {md_(c_(4, f))} / {md_(c_(5, f))} / {md_(c_(9, f))} / {md_(c_(6, f))}")
        ds = [r[10] for r in pooled if r[10] is not None]
        if ds: print(f"  where our buy landed ({len(ds)}): its own slot {sum(1 for d in ds if d == 0)}, the next {sum(1 for d in ds if d == 1)}, "
                     f"2 later {sum(1 for d in ds if d == 2)}, 3+ later {sum(1 for d in ds if d >= 3)}")
    if review:
        print("\nTHE RUNNING UNITS' REVIEW (live first; the tape on the unit's own slice and exit second; the rules: s1_screen.py, Nov 30)")
        print(f"  {'unit':4s} {'wallet':8s} {'trades':>6s} {'SOL':>8s} {'% a copy':>8s} {'last 20':>8s} {'stake':>5s}   tape: {'copies':>6s} {'% a copy':>8s} {'w/o best':>8s} blocks   verdict")
        for cmd, W_, n, tot, mp, l20, stake, tn, tm, wo1, bp, v, why in review:
            print(f"  {cmd:4s} {W_[:8]:8s} {n:6d} {tot:+8.3f} {mp:+7.1f}% {l20:+7.1f}% {stake:5.2f}   tape: {tn:6d} {tm:+7.1f}% {wo1:+7.1f}%   {bp}/4   {v}" + (f"  ({why})" if why else ""))
    if not ALL: sys.exit()
# each wallet tuned on half 1 (the owner: "each wallet can be tweaked"): its buy floor 0.5 / 1 / 1.5 / 2 SOL x the coins
# all / SOL-quoted / token-quoted x the five exits = 60 choices, a choice needing 5+ copies in each half; scored on half 2
FLOORS = [float(x) for x in os.environ.get("FLOORS", str(MIN_SOL)).split(",")]; KINDS = {"all": lambda x: True, "SOL": lambda x: x[5], "token": lambda x: not x[5]}
def vv(xs_, e): return np.mean([x[3][e] if x[3] != "refused" else -0.0004 for x in xs_]) / STAKE * 100
def tune(h1, h2):
    best = None
    for fl in FLOORS:
        for kn, f in KINDS.items():
            a = [x for x in h1 if x[2] >= fl and f(x)]; b = [x for x in h2 if x[2] >= fl and f(x)]
            if len(a) < 5 or len(b) < 5: continue
            for e in EX:
                v1 = vv(a, e)
                if best is None or v1 > best[0]: best = (v1, fl, kn, e, len(a), len(b), vv(b, e))
    return best
res = []; fast = 0; flat = 0; loser = 0; bundle = 0; own_of = {}; elig = []; jumpy = 0; late = 0; late_own = []; jumpy_own = []
BUNDLE = float(os.environ.get("BUNDLE", 0.5))   # a wallet with this share or more of its copies bought in the create slot: a launch bundle, left out
OWN_MIN = float(os.environ.get("OWN_MIN", 0))   # a wallet that loses money itself on its sold-out tape coins is left out
# Nov 23 (w3_entry.py): a wallet whose copies pay a median MAX_PREM+ over its price buys inside a crowd that lands in its
# block (965Nk2u3 1.32x, HCq8h5ad 1.29x: up every day themselves, their copies lose); the edge is in that block. The two
# copied wallets pay 1.00-1.02x. A refused copy counts as PMAX.
MAX_PREM = float(os.environ.get("MAX_PREM", 1.15))
def prem_of(xs):
    return float(np.median([x[3]["_prem"] if x[3] != "refused" else PMAX for x in xs]))
def hold_of(xs):
    h = [x[3]["_its_hold"] for x in xs if x[3] != "refused"]
    return float(np.median(h)) if h else 9e9
fast_w = []; launch_elig = []; why = {}   # Nov 25: the filter that left a wallet out (the benchmark below says why a copied wallet is missing)
for u, xs in by.items():
    if len(xs) < MINN: why[u] = f"under {MINN} copies"; continue
    if hold_of(xs) < MIN_HOLD: fast += 1; why[u] = f"speed trader (median hold {hold_of(xs):.0f} s)"; fast_w.append(u); continue
    if np.mean([(u, x[4]) in cslot for x in xs]) >= BUNDLE:
        bundle += 1
        # Nov 25: wallet 4 buys in the create slot too, and our copies of it (a slot later) work: these wallets get a list of
        # their own (TOPLAUNCH, below) rather than none
        ob = [own[(u, x[4])] for x in xs if (u, x[4]) in own]; db = [o for o in ob if o[3] >= 0.99 * o[2]]
        launch_elig.append((sum(o[1] - o[0] for o in db), u, len(xs), prem_of(xs)))
        # Nov 29: no longer left out of the main lists (BUNDLE_OUT=1 for the old way). `sss match`: our live copies of
        # create-slot buys made +11.6% a copy on 75 against the model's +7.9% (own slot) and +2.8% (slot after): the model
        # prices them fairly, a bundle's own buys in its slot included (our buy lands after them), so a bundle we can't
        # copy loses in the model instead of being dropped by a rule that also dropped wallet 4
        if os.environ.get("BUNDLE_OUT"): why[u] = "launch bundle"; continue
    oc = [own[(u, x[4])] for x in xs if (u, x[4]) in own]; done_ = [o for o in oc if o[3] >= 0.99 * o[2]]
    own_sol = sum(o[1] - o[0] for o in done_); own_of[u] = (own_sol, len(done_), float(np.median([o[5] for o in oc])) if oc else 0)
    # Nov 22, the owner: rank also by what the wallets MADE, with only the can't-copy filters (speed, bundles, flat, and
    # coins that jump past the price limit before our copy lands on most of its buys): the TOPOWN list
    if np.mean([x[3] == "refused" for x in xs]) > 0.5: jumpy += 1; jumpy_own.append((own_sol, u)); why[u] = "jumpy"; continue
    if prem_of(xs) > MAX_PREM: late += 1; late_own.append((own_sol, u, prem_of(xs))); why[u] = f"late ({prem_of(xs):.2f}x)"; continue
    if np.std([x[3]["w4"] for x in xs if x[3] != "refused"] or [0]) >= 0.02 * STAKE:
        # Nov 22 (after the overfitting lesson): no tuning; the mean of our copy over the 5 fixed exits, all its copies
        mv = float(np.mean([np.mean([x[3][e] for e in EX]) if x[3] != "refused" else -0.0004 for x in xs])) / STAKE * 100
        elig.append((own_sol, u, mv, len(xs), prem_of(xs)))
    if done_ and own_sol < OWN_MIN: loser += 1; continue
    if np.std([x[3]["w4"] for x in xs if x[3] != "refused"] or [0]) < 0.02 * STAKE: flat += 1; continue   # coins that never move
    h1 = [x for x in xs if x[1] < mid]; h2 = [x for x in xs if x[1] >= mid]
    t = tune(h1, h2)
    if t is None: continue
    v1, fl, kn, e, n1, n2, v2 = t
    shrunk = (n2 * v2 + 30 * pool[e]) / (n2 + 30)      # a small sample is pulled toward what a random wallet makes
    res.append((shrunk, u, n1, n2, f"{fl}+ {kn} {e}", v1, np.median([x[2] for x in xs]), {e_: vv(xs, e_) for e_ in EX}, v2))
res.sort(reverse=True)
print(f"\n{fast} wallets with {MINN}+ copies left out as speed traders (median holding under {MIN_HOLD:.0f} s), {flat} as flat (their coins never move: bundles)")
print(f"{bundle} launch buyers ({BUNDLE:.0%}+ of their copies bought in the coin's create slot): " + ("left out (BUNDLE_OUT)" if os.environ.get("BUNDLE_OUT") else "kept in the lists, priced at our fill (ENTRY " + ENTRY + ")"))
print(f"{loser} left out as losing money themselves on their sold-out coins of the tape (own result under {OWN_MIN} SOL)")
print(f"token coins priced: {len(RATE) - 1} quote tokens")
print(f"{len(res)} wallets with {MINN}+ copies, each tuned on half 1 (buy floor x coin kind x exit, 5+ copies a half), scored on half 2:")
print("ranked by the second half shrunk toward the pooled mean (30 copies of weight): a wallet must beat a random one on many copies")
print(f"{'wallet':44s} {'n1':>4s} {'n2':>4s} {'choice':>18s} {'half 1':>7s} {'half 2':>7s} {'score':>7s} {'its SOL':>7s} {'holds':>6s} {'own SOL':>8s} {'impact':>7s}   all its 0.5+ copies by exit")
for sc, u, n1, n2, pick, h1v, med, allv, h2v in res[:30]:
    hh = hold_of(by[u]); hs = f"{hh:5.0f}s" if hh < 1e8 else "  none"; os_, nd, im = own_of.get(u, (0, 0, 0))
    print(f"{u:44s} {n1:4d} {n2:4d} {pick:>18s} {h1v:+6.1f}% {h2v:+6.1f}% {sc:+6.1f}% {med:7.2f} {hs:>6s} {os_:+8.2f} {100 * im:+6.1f}%   " + " ".join(f"{e} {allv[e]:+.0f}%" for e in EX))
print("own SOL = its own result on its sold-out coins of the tape; impact = how far its own buy moved the price (median)")
TOPN = int(os.environ.get("TOPN", 30))   # the candidate list for the history tests (Nov 22: the top 60), one line to paste
print(f"TOP{TOPN}: " + ",".join(r_[1] for r_ in res[:TOPN]))
elig.sort(reverse=True)
# Nov 24: this line printed the top of `elig` (the wallets kept) under the jumpy label; it lists the jumpy ones now
jumpy_own.sort(reverse=True)
print(f"{jumpy} left out as jumpy (over half their copies refused over {PMAX}x); by their own result: " +
      ", ".join(f"{u[:8]} {o:+.1f}" for o, u in jumpy_own[:10]))
late_own.sort(reverse=True)
print(f"{late} left out as late (our copy pays a median over {MAX_PREM}x its price: a crowd buys in its block); by their own result: " +
      ", ".join(f"{u[:8]} {o:+.1f} ({p:.2f}x)" for o, u, p in late_own[:10]))
for name, w_ in (("wallet 4", W4), ("CqCAzte8", "CqCAzte8TwCDbCBrhjUpsfG6Au9pZPdrTXrVDidKHGAn"), ("CgyPomTG", "CgyPomTGt9BFqnjBdRS38BCBUZvtMJDf3aKQy8sMTVKX")):
    if by.get(w_): print(f"  the median price over its own for {name}'s copies: {prem_of(by[w_]):.2f}x ({len(by[w_])} copies)")
print(f"TOPOWN{TOPN}: " + ",".join(u for o, u, _, _, _ in elig[:TOPN] if o > 0))
# TOPMEAN: the can't-copy filters only (speed, bundles, flat, jumpy), ranked by the mean of our copy over the 5 fixed exits,
# shrunk toward every copy's mean (30 copies of weight): an edge under any exit, as wallet 4's is; no picking
pm = float(np.mean([np.mean([x[3][e] for e in EX]) if x[3] != "refused" else -0.0004 for x in out])) / STAKE * 100
rk = sorted(((n * mv + 30 * pm) / (n + 30), u, mv, n, o, pr) for o, u, mv, n, pr in elig)[::-1]
print(f"\nby the mean over the 5 fixed exits (no tuning; every copy's mean {pm:+.1f}%), the can't-copy filters only ({len(elig)} wallets):")
for sc, u, mv, n, o, pr in rk[:15]: print(f"  {u:44s} {n:4d} copies  mean {mv:+6.1f}%  shrunk {sc:+6.1f}%  own {o:+7.2f} SOL  price {pr:.2f}x")
print(f"TOPMEAN{TOPN}: " + ",".join(u for sc, u, mv, n, o, pr in rk[:TOPN]))
# Nov 25 (the owner: "we need a super good wallet, even better than wallet 4, how will we find it?"). Two additions:
# CONSISTENCY: wallet 4's strength is being up on most days, not one lucky burst. Per wallet that passed the can't-copy
# filters: our copy (the mean of the 5 fixed exits, as TOPMEAN) by UTC day; a day with 2+ copies counts; ranked by the
# share of those days positive (days up / (days + 2), so a short record ranks lower), then the mean a copy without its best 2% of copies. Needs 3+ such days and its own
# result positive. TOPCONS is that list.
# BENCHMARK: where our copied wallets rank (or the filter that left them out), on all their copies and on the coins
# their units copy, so the ranking can be checked against wallets known to be good.
import datetime as _dt
def m5(x): return float(np.mean([x[3][e] for e in EX])) / STAKE * 100 if x[3] != "refused" else -0.0004 / STAKE * 100
def cons(xs):
    d = collections.defaultdict(list)
    for x in xs: d[_dt.datetime.fromtimestamp(x[1], _dt.timezone.utc).strftime("%m-%d")].append(m5(x))
    act = [np.mean(v) for v in d.values() if len(v) >= 2]
    v = np.array([m5(x) for x in xs]) if xs else np.array([0.0]); k = max(1, round(0.02 * len(v)))
    w = (v.sum() - np.sort(v)[-k:].sum()) / max(1, len(v) - k)
    return len(act), sum(1 for a in act if a > 0), float(v.mean()), float(w)
cr = []
for o, u, mv, n, pr in elig:
    na, nu, mean_, w = cons(by[u])
    if na >= 3 and o > 0: cr.append((nu / (na + 2), w, u, n, na, nu, mean_, o, pr))   # up 5 of 5 above up 3 of 3: few days shrink
cr.sort(reverse=True)
print(f"\nby consistency (the share of its days, 2+ copies a day, on which our copy was up; then the mean a copy without its best 2%), "
      f"3+ such days and its own result positive ({len(cr)} wallets):")
for sh, w, u, n, na, nu, mean_, o, pr in cr[:15]:
    print(f"  {u:44s} {n:4d} copies  up {nu:2d} of {na:2d} days  mean {mean_:+6.1f}%  w/o best 2% {w:+6.1f}%  own {o:+7.2f} SOL  price {pr:.2f}x")
print(f"TOPCONS{TOPN}: " + ",".join(r_[2] for r_ in cr[:TOPN]))
lr = []
for o, u, n, pr in launch_elig:
    if o <= 0 or pr > MAX_PREM: continue
    na, nu, mean_, w = cons(by[u])
    if na >= 3: lr.append((nu / (na + 2), w, u, n, na, nu, mean_, o, pr))
lr.sort(reverse=True)
print(f"\nlaunch-slot buyers (half+ of their buys in the coin's create slot, as wallet 4's often are; our copy priced at ENTRY {ENTRY}), "
      f"by consistency, own result positive, price under {MAX_PREM}x ({len(lr)} wallets):")
for sh, w, u, n, na, nu, mean_, o, pr in lr[:10]:
    print(f"  {u:44s} {n:4d} copies  up {nu:2d} of {na:2d} days  mean {mean_:+6.1f}%  w/o best 2% {w:+6.1f}%  own {o:+7.2f} SOL  price {pr:.2f}x")
print(f"TOPLAUNCH{TOPN}: " + ",".join(r_[2] for r_ in lr[:TOPN]))
rank_launch = {r_[2]: i + 1 for i, r_ in enumerate(lr)}
# the fast traders (median hold under MIN_HOLD s), copied as above: by consistency of the fast15 copy, own result positive,
# not jumpy, price under MAX_PREM (FASTX = the exit ranked: fast15 or fast30)
FX = os.environ.get("FASTX", "fast15")
def mf(x, k): return x[3][k] / STAKE * 100 if x[3] != "refused" else -0.0004 / STAKE * 100
fr = []
for u in fast_w:
    xs = by[u]
    if np.mean([x[3] == "refused" for x in xs]) > 0.5 or prem_of(xs) > MAX_PREM: continue
    ob = [own[(u, x[4])] for x in xs if (u, x[4]) in own]; db = [o for o in ob if o[3] >= 0.99 * o[2]]; o_ = sum(o[1] - o[0] for o in db)
    if o_ <= 0: continue
    d = collections.defaultdict(list)
    for x in xs: d[_dt.datetime.fromtimestamp(x[1], _dt.timezone.utc).strftime("%m-%d")].append(mf(x, FX))
    act = [np.mean(v) for v in d.values() if len(v) >= 2]
    if len(act) < 3: continue
    v = np.array([mf(x, FX) for x in xs]); k = max(1, round(0.02 * len(v))); w = (v.sum() - np.sort(v)[-k:].sum()) / max(1, len(v) - k)
    v30 = np.mean([mf(x, "fast30") for x in xs])
    nu = sum(1 for a_ in act if a_ > 0)
    fr.append((nu / (len(act) + 2), w, u, len(xs), len(act), nu, float(v.mean()), float(v30), o_, prem_of(xs), hold_of(xs)))
fr.sort(reverse=True)
pf = np.mean([mf(x, FX) for u in fast_w for x in by[u]]) if fast_w else float("nan")
print(f"\nfast traders (median hold under {MIN_HOLD:.0f} s; {len(fast_w)} wallets, their copies' mean {pf:+.1f}% with {FX}): "
      f"copied as out at 1.5x, 2 slots after its sale, or {FX[4:]} s; by consistency, own result positive, price under {MAX_PREM}x ({len(fr)} wallets):")
for sh, w, u, n, na, nu, mean_, m30, o, pr, hd in fr[:15]:
    print(f"  {u:44s} {n:4d} copies  hold {hd:4.0f} s  up {nu:2d} of {na:2d} days  mean {mean_:+6.1f}% (30 s: {m30:+6.1f}%)  w/o best 2% {w:+6.1f}%  own {o:+7.2f} SOL  price {pr:.2f}x")
print(f"TOPFAST{TOPN}: " + ",".join(r_[2] for r_ in fr[:TOPN]))
# AGREEMENT (Nov 25; the owner: "this also can work with much more wallets on the screener no?"). The good set: the top
# AGREE_N wallets by consistency (as TOPCONS: days up, own result positive) on ONE half of the tape; scored on the OTHER
# half: each copy of a good wallet's first buy, by how many OTHER good wallets bought the coin in the hour before it
# (known when we decide). Both ways round (pick on half 1, score half 2, and back). Also with our ten copied wallets as
# the set. The 5-exit mean, as TOPMEAN. The can't-copy filters are the whole tape's (they say what can be copied, not
# what pays); the own result and the consistency are the picking half's only.
AN = int(os.environ.get("AGREE_N", 60)); AW = 3600
def half_rank(lo, hi):
    out_ = []
    for o, u, mv, n, pr in elig + [(0, u_, 0, 0, 0) for o_, u_, n_, pr_ in launch_elig]:
        xs = [x for x in by[u] if lo <= x[1] < hi]
        if len(xs) < 5: continue
        oh = sum(own[(u, x[4])][1] - own[(u, x[4])][0] for x in xs if (u, x[4]) in own and own[(u, x[4])][3] >= 0.99 * own[(u, x[4])][2])
        na, nu, mean_, w = cons(xs)
        if na >= 2 and oh > 0: out_.append((nu / (na + 2), w, u))
    out_.sort(reverse=True); return {u for _, _, u in out_[:AN]}
def agree(G, lo, hi):
    ev = collections.defaultdict(list)
    for u in G:
        for x in by.get(u, []): ev[x[4]].append((x[1], u, x))
    res = collections.defaultdict(list)
    for m, es in ev.items():
        for t, u, x in es:
            if not (lo <= t < hi): continue
            k = len({u2 for t2, u2, _ in es if u2 != u and t - AW <= t2 < t})
            res[min(k, 2)].append(m5(x))
    return res
t_lo, t_mid, t_hi = t_first, mid, t_last + 1
OURS = [W4, "3XeFcZKSn8WzqoDAm5vvgbdfkU82rMmhJfp1q4LXtnX6", "6LwMLkCeEAqYp9Pv33ujrgd9uF987zPXdGKr9Z9sebh5",
        "6nNzEg86rbY4J1Z6euDn9iQoih8uaSj6ZVZHZVvFxjJf", "GqWfqfG6Mt6RL8BKUWiBkirqzycUc15bgZVtFERQzxJ8", "Bing35WCqmhUwFBJ9xVNfMoNpECj8vdWEr5hD5wYyobc",
        "2GJUPUrkxs6RZfJCgRncf1Xq9Xe6MbuDynVaoiiPKoJ4", "CNQQuavwL3WgXfvV51gGcT36dCVYAW7CuAhPgDgqKmKk",
        "HLZ3wicHLAAj9adoAZtwKpRZvjmCdwVRZddsdN2hDUs7", "45JhwE8FLmmDG2y437sjVsWVVJ3jmJuqF78XCCK4AVQH",
        "6HpWkb1DEyTFsn8rQvPWWgV2bDP3mkJjAtozmwRbP72Q", "JAmx4Wsh7cWXRzQuVt3TCKAyDfRm9HA7ztJa4f7RM8h9"]   # Nov 29: the running units (ooo stopped Nov 29 evening, eee Nov 30)
print(f"\nagreement: copies of a good wallet's buy by how many OTHER good wallets bought the coin in the hour before (5-exit mean, % a copy):")
for lab, G, lo, hi in (("top %d by consistency on half 1, scored on half 2" % AN, half_rank(t_lo, t_mid), t_mid, t_hi),
                       ("top %d by consistency on half 2, scored on half 1" % AN, half_rank(t_mid, t_hi), t_lo, t_mid),
                       ("our %d running units' wallets, the whole tape" % len(OURS), set(OURS), t_lo, t_hi)):
    r_ = agree(G, lo, hi)
    cell = lambda k: f"{np.mean(r_[k]):+6.1f}% ({len(r_[k]):4d})" if r_[k] else "     -      "
    print(f"  {lab:52s} alone {cell(0)}   1 other {cell(1)}   2+ others {cell(2)}   ({len(G)} wallets)")
BENCH = [("qqq wallet 4", W4, "token", 1.3),
         ("rrr 3XeFcZKS", "3XeFcZKSn8WzqoDAm5vvgbdfkU82rMmhJfp1q4LXtnX6", "all", 0.5), ("ttt 6LwMLkCe", "6LwMLkCeEAqYp9Pv33ujrgd9uF987zPXdGKr9Z9sebh5", "token", 0.5),
         ("yyy 6nNzEg86", "6nNzEg86rbY4J1Z6euDn9iQoih8uaSj6ZVZHZVvFxjJf", "token", 0.5), ("uuu GqWfqfG6", "GqWfqfG6Mt6RL8BKUWiBkirqzycUc15bgZVtFERQzxJ8", "all", 0.5),
         ("iii Bing35WC", "Bing35WCqmhUwFBJ9xVNfMoNpECj8vdWEr5hD5wYyobc", "all", 0.5),
         ("hhh 2GJUPUrk", "2GJUPUrkxs6RZfJCgRncf1Xq9Xe6MbuDynVaoiiPKoJ4", "all", 0.5), ("kkk CNQQuavw", "CNQQuavwL3WgXfvV51gGcT36dCVYAW7CuAhPgDgqKmKk", "all", 1.0),
         ("xxx HLZ3wicH", "HLZ3wicHLAAj9adoAZtwKpRZvjmCdwVRZddsdN2hDUs7", "all", 0.5), ("vvv 45JhwE8F", "45JhwE8FLmmDG2y437sjVsWVVJ3jmJuqF78XCCK4AVQH", "all", 0.5),
         ("nnn 6HpWkb1D", "6HpWkb1DEyTFsn8rQvPWWgV2bDP3mkJjAtozmwRbP72Q", "all", 0.5), ("jam JAmx4Wsh", "JAmx4Wsh7cWXRzQuVt3TCKAyDfRm9HA7ztJa4f7RM8h9", "all", 0.5)]
# Nov 29: the running units (ooo stopped Nov 29 evening, eee Nov 30) (www and ppp stopped; hhh, kkk, xxx, vvv added; rrr all coins since Nov 27). The tape
# holds buys of MIN_SOL+ only, so xxx's and vvv's 0.1+ and yyy's 0.25+ show here from 0.5.
rank_mean = {r_[1]: i + 1 for i, r_ in enumerate(rk)}; rank_cons = {r_[2]: i + 1 for i, r_ in enumerate(cr)}
print(f"\nbenchmark, our copied wallets (rank among {len(rk)} by TOPMEAN, among {len(cr)} by consistency; all copies | the coins its unit copies):")
for lab, w_, kind, mn in BENCH:
    xs = by.get(w_, [])
    if not xs: print(f"  {lab:14s} no copies on the tape"); continue
    sub = [x for x in xs if x[2] >= mn and (kind == "all" or (kind == "SOL") == x[5])]
    a, b_ = cons(xs), cons(sub) if sub else (0, 0, 0.0, 0.0)
    place = (f"TOPMEAN #{rank_mean[w_]}" if w_ in rank_mean else f"out: {why.get(w_, 'not ranked')}") + (f", consistency #{rank_cons[w_]}" if w_ in rank_cons else "") + (f", launch list #{rank_launch[w_]}" if w_ in rank_launch else "")
    print(f"  {lab:14s} {place:44s} all {len(xs):4d}: up {a[1]}/{a[0]} days, {a[2]:+6.1f}% (w/o 2% {a[3]:+6.1f}%) | "
          f"{kind} {mn}+ {len(sub):4d}: up {b_[1]}/{b_[0]} days, {b_[2]:+6.1f}% (w/o 2% {b_[3]:+6.1f}%)")
json.dump([dict(wallet=r_[1], choice=r_[4], n1=r_[2], n2=r_[3], half1=r_[5], half2=r_[8], score=r_[0]) for r_ in res[:TOPN]],
          open(os.environ.get("TOP_JSON", "/tmp/screen_top.json"), "w"))
up = sum(1 for r_ in res if r_[8] > 0 and r_[5] > 0)
print(f"\nwallets up on both halves: {up} of {len(res)}")
w4 = [r_ for r_ in res if r_[1] == W4]
if w4: print("wallet 4:", w4[0][2:6], {e: round(v, 1) for e, v in w4[0][7].items()})
else: print(f"wallet 4: {len(by.get(W4, []))} copies (under {MINN} or one half short)")
# Chance: the same pick on pseudo-wallets (each real wallet's copy counts per half, drawn at random from the copies of
# that half of the wallets that passed the filters, not from every copy: speed traders and losers would set chance too
# low; NULL_DRAWS draws, 20 by default). As many pseudo-wallets "up on both halves" as real ones = nothing found.
rng = np.random.default_rng(7)
kept = [x for r_ in res for x in by[r_[1]]]
H1 = [x for x in kept if x[1] < mid]; H2 = [x for x in kept if x[1] >= mid]
ND = int(os.environ.get("NULL_DRAWS", 20))
null_up = []; null_top = []
for _ in range(ND):
    up_ = 0; h2s = []
    for u in [r_[1] for r_ in res]:
        xs = by[u]; n1 = sum(1 for x in xs if x[1] < mid); n2 = len(xs) - n1
        a = [H1[i] for i in rng.integers(0, len(H1), n1)]; b = [H2[i] for i in rng.integers(0, len(H2), n2)]
        # pseudo copies keep the real wallet's own sizes and coin kinds, so the tuning has the same room
        a = [(x[0], x[1], y[2], x[3], x[4], y[5]) for x, y in zip(a, [x for x in xs if x[1] < mid])]
        b = [(x[0], x[1], y[2], x[3], x[4], y[5]) for x, y in zip(b, [x for x in xs if x[1] >= mid])]
        t = tune(a, b)
        if t is None: continue
        h2s.append(t[6]); up_ += t[0] > 0 and t[6] > 0
    null_up.append(up_); null_top.append(sorted(h2s)[-30] if len(h2s) >= 30 else float("nan"))
print(f"chance (pseudo-wallets of random copies of the kept wallets, {ND} draws): up on both halves {np.mean(null_up):.0f} "
      f"(range {min(null_up)}-{max(null_up)}, real {up}; {sum(1 for v in null_up if v >= up)} of {ND} draws reach the real count); "
      f"the 30th best half 2 {np.mean(null_top):+.1f}% (real: {sorted(r_[8] for r_ in res)[-30] if len(res) > 29 else float('nan'):+.1f}%)")
# Linked wallets: among the top 60 of the list, pairs that bought the same coins (30%+ of the smaller one's coins): one
# trader with several wallets is one candidate, and its wallets together give more copies
coins_of = collections.defaultdict(set)
for x in out: coins_of[x[0]].add(x[4])
top = [r_[1] for r_ in res[:60]]; pairs = []
for i, a in enumerate(top):
    for b in top[i + 1:]:
        sh = len(coins_of[a] & coins_of[b])
        if sh and sh >= 0.3 * min(len(coins_of[a]), len(coins_of[b])): pairs.append((sh, a, b))
print(f"linked pairs among the top 60 (same coins, 30%+): {len(pairs)}")
for sh, a, b in sorted(pairs, reverse=True)[:15]:
    print(f"  {a[:8]} + {b[:8]}: {sh} coins in common ({len(coins_of[a])} / {len(coins_of[b])})")

# The method test (Nov 27; the owner: "do you think we should do a different approach to sss? like ... try to search
# wallet's that hit 2-3x 2 times a day and be able to filter the coins that they lose on ... i am sure there are other
# wallet 4's, we have all the data"). Wallet 4 itself shows why the lists above miss such wallets: all its copies lose
# (benchmark: up 0 of 7 days), its token coins of 1.3+ SOL win; and it is left out as a launch bundle. So the screen is
# turned on itself: each ranking method below ranks the wallets on ONE half of the tape only, its top 30 are scored on the
# OTHER half (both ways round), with the standard exit (tp 3x / 420 s / stall 240: what 9 of 11 units run). The method that
# picks wallets whose copies win on the half it did not see is the one to screen with. Wallets: 10+ copies, not speed
# traders, not jumpy, not late (the can't-copy filters only; launch-slot buyers stay in, as wallet 4 is one).
#   consistency      days up / (days + 2), days of 2+ copies, the 5-exit mean (the list above)
#   consistency std  the same, the standard exit
#   mean std         the standard exit's mean a copy, shrunk toward every copy's (30 copies of weight)
#   2x a day / 3x    copies whose price went 2x (3x) over our fill within 420 s, a day (the owner's idea)
#   2x share         the share of its copies that went 2x (shrunk: 30 copies of every copy's share)
#   own SOL          its own result on its sold-out coins
#   segment          each wallet's best part by consistency std: its SOL or token coins, under or over 1.3 SOL (5+ copies
#                    in the half); its top 30 are scored on that part only ("filter the coins they lose on")
#   random           30 wallets at random (20 draws): what no method gives
ELIG = [u for u, xs in by.items() if len(xs) >= MINN and hold_of(xs) >= MIN_HOLD and np.mean([x[3] == "refused" for x in xs]) <= 0.5 and prem_of(xs) <= MAX_PREM]
SEGS = {"SOL <1.3": lambda x: x[5] and x[2] < 1.3, "SOL 1.3+": lambda x: x[5] and x[2] >= 1.3,
        "token <1.3": lambda x: not x[5] and x[2] < 1.3, "token 1.3+": lambda x: not x[5] and x[2] >= 1.3}
vstd = lambda x: (x[3]["std"] if x[3] != "refused" else -0.0004) / STAKE * 100
v5 = lambda x: (np.mean([x[3][e] for e in EX]) if x[3] != "refused" else -0.0004) / STAKE * 100
pool_std = float(np.mean([vstd(x) for x in out])); pool_2x = float(np.mean([x[3] != "refused" and x[3]["_pk"] >= 2 for x in out]))
def consv(xs, f):
    d = collections.defaultdict(list)
    for x in xs: d[int(x[1] // 86400)].append(f(x))
    dd = [np.mean(v) for v in d.values() if len(v) >= 2]
    return (sum(v > 0 for v in dd) / (len(dd) + 2), float(np.mean([f(x) for x in xs]))) if xs else (0, 0)
def hits(xs, k, hours):
    return sum(1 for x in xs if x[3] != "refused" and x[3]["_pk"] >= k) / max(hours / 24, 1e-9)
def ownv(xs):
    oc = [own[(x[0], x[4])] for x in xs if (x[0], x[4]) in own]; return sum(o[1] - o[0] for o in oc if o[3] >= 0.99 * o[2])
def rank(method, H):
    """(score, wallet, segment or None) for the eligible wallets on the copies H(wallet) of one half"""
    r_ = []; hours = max(1.0, (mid - t_first) / 3600)
    for u in ELIG:
        xs = H(u)
        if len(xs) < 5: continue
        if method == "consistency": sc = consv(xs, v5)
        elif method == "consistency std": sc = consv(xs, vstd)
        elif method == "mean std": sc = (len(xs) * np.mean([vstd(x) for x in xs]) + 30 * pool_std) / (len(xs) + 30)
        elif method == "2x a day": sc = hits(xs, 2, hours)
        elif method == "3x a day": sc = hits(xs, 3, hours)
        elif method == "2x share":   # Nov 27: the share of its copies that went 2x, shrunk toward every copy's share (30 copies):
            # "2x a day" counts, so it ranks the busiest wallets first (23,000 copies in its top 30 on Nov 27)
            sc = (sum(1 for x in xs if x[3] != "refused" and x[3]["_pk"] >= 2) + 30 * pool_2x) / (len(xs) + 30)
        elif method == "own SOL": sc = ownv(xs)
        elif method == "segment":
            for sg, f in SEGS.items():
                ys = [x for x in xs if f(x)]
                if len(ys) >= 5: r_.append((consv(ys, vstd), u, sg))
            continue
        r_.append((sc, u, None))
    return sorted(r_, key=lambda z: z[0], reverse=True)
def score(top, H):
    ys = [x for sc, u, sg in top for x in H(u) if sg is None or SEGS[sg](x)]
    v = sorted(vstd(x) for x in ys); k = max(1, round(0.02 * len(v)))
    pos = sum(1 for sc, u, sg in top if np.mean([vstd(x) for x in H(u) if sg is None or SEGS[sg](x)] or [0]) > 0)
    return (float(np.mean(v)) if v else float("nan"), float(np.mean(v[:-k])) if len(v) > k else float("nan"), len(v), pos)
A = lambda u: [x for x in by[u] if x[1] < mid]; B = lambda u: [x for x in by[u] if x[1] >= mid]
print(f"\nmethod test: each method ranks on one half, its top 30 scored on the other with the standard exit (every copy {pool_std:+.1f}%); "
      f"{len(ELIG)} wallets; a copy % (without its best 2%), copies, of the 30 positive")
MS = ["consistency", "consistency std", "mean std", "2x a day", "3x a day", "2x share", "own SOL", "segment"]; best_m = None
for mth in MS + ["random"]:
    res_ = []
    for tr_, te_ in ((A, B), (B, A)):
        if mth == "random":
            rs = np.random.default_rng(3); draws = [score([(0, u, None) for u in rs.choice(ELIG, min(30, len(ELIG)), replace=False)], te_) for _ in range(20)]
            res_.append(tuple(float(np.nanmean([d[i] for d in draws])) for i in range(4)))
        else: res_.append(score(rank(mth, tr_)[:30], te_))
    (m1, w1, n1, p1), (m2, w2, n2, p2) = res_
    print(f"  {mth:16s} half 1 -> 2: {m1:+6.1f}% ({w1:+6.1f}%) {n1:5.0f} copies {p1:4.1f}/30   half 2 -> 1: {m2:+6.1f}% ({w2:+6.1f}%) {n2:5.0f} copies {p2:4.1f}/30")
    if mth != "random" and np.isfinite(w1 + w2) and (best_m is None or w1 + w2 > best_m[0]): best_m = (w1 + w2, mth)
if best_m:
    print(f"the method whose picks did best on the half they did not see (without their best 2%, both ways): {best_m[1]}; its top 15 on the whole tape:")
    for sc, u, sg in rank(best_m[1], lambda u: by[u])[:15]:
        xs = [x for x in by[u] if sg is None or SEGS[sg](x)]; c_ = consv(xs, vstd)
        print(f"  {u:44s} {sg or 'all coins':10s} {len(xs):4d} copies  std {np.mean([vstd(x) for x in xs]):+6.1f}%  days score {c_[0]:.2f}  "
              f"2x a day {hits(xs, 2, (t_last - t_first) / 3600):4.1f}  own {ownv(xs):+7.2f} SOL")
    print("TOPBEST30: " + ",".join(f"{u}" + (f":{sg.replace(' ', '')}" if sg else "") for sc, u, sg in rank(best_m[1], lambda u: by[u])[:30]))

# THE SLICE SEARCH (Nov 29; the owner: "qqq is our best gainer ... is it appearing on sss? ... if not, means we are missing
# some very good wallets"). Wallet 4 is not on any list above: all its copies lose, and only a slice of them wins (its
# token-priced coins of 1.3+ SOL, with its own exit), which a whole-wallet score never sees. Here every wallet that passes
# the can't-copy filters (launch-slot buyers in: ELIG) gets its best SLICE picked on one half of the tape and scored blind
# on the other, both ways round:
#   coins all | SOL-priced | token-priced (3) x its buy 0.5 | 1.0 | 1.3 | 2.0+ SOL (4) x exit w4 | std | tp2 | held | its | scalp (6)
#   = 72 slices; a slice needs 5+ copies in each half; the pick = the best mean a copy on the picking half, shrunk toward
#   every copy's mean under that exit (10 copies of weight); the blind score = its mean on the other half.
# Ranked by the WORSE of the two blind scores, shrunk (30 copies of weight): a slice must win on the half it did not see,
# both ways. The check: wallet 4's own slice (token 1.3+, w4) is printed, and where wallet 4 ranks.
SL_KINDS = {"all": lambda x: True, "SOL": lambda x: x[5], "token": lambda x: not x[5]}
SL_FLOORS = [0.5, 1.0, 1.3, 2.0]; SL_EX = EX + ["std"]
okx = [x for x in out if x[3] != "refused"]
pool_e = {e: float(np.mean([x[3][e] for x in okx])) / STAKE * 100 for e in SL_EX}
sv = lambda x, e: (x[3][e] if x[3] != "refused" else -0.0004) / STAKE * 100
def slice_pick(xs_a, xs_b):
    best = None
    for kn, f in SL_KINDS.items():
        for fl in SL_FLOORS:
            a = [x for x in xs_a if x[2] >= fl and f(x)]; b = [x for x in xs_b if x[2] >= fl and f(x)]
            if len(a) < 5 or len(b) < 5: continue
            for e in SL_EX:
                va = np.mean([sv(x, e) for x in a]); sc = (len(a) * va + 10 * pool_e[e]) / (len(a) + 10)
                if best is None or sc > best[0]:
                    best = (sc, f"{kn} {fl}+ {e}", len(a), float(va), len(b), float(np.mean([sv(x, e) for x in b])), kn, fl, e)
    return best
def slice_of(xs, kn, fl, e):
    return [sv(x, e) for x in xs if x[2] >= fl and SL_KINDS[kn](x)]
sl = []
for u in ELIG:
    xs = by[u]; a = [x for x in xs if x[1] < mid]; b = [x for x in xs if x[1] >= mid]
    p1 = slice_pick(a, b); p2 = slice_pick(b, a)
    if p1 is None or p2 is None: continue
    n_b = min(p1[4], p2[4]); worst = min(p1[5], p2[5])
    sc = (n_b * worst + 30 * float(np.mean(list(pool_e.values())))) / (n_b + 30)
    v = sorted(slice_of(xs, p1[6], p1[7], p1[8])); k = max(1, round(0.02 * len(v)))
    wo2 = float(np.mean(v[:-k])) if len(v) > k else float("nan")
    # Nov 29: what it makes a day (stakes a day = the mean a copy x copies a day), without its single best coin, and on how
    # many of its days a copy went 2x+ (the big coins must recur): a busy wallet with a modest edge, as wallet 4's is
    ys = [x for x in xs if x[2] >= p1[7] - 1e-9 and SL_KINDS[p1[6]](x)]
    tys = [x[1] for x in ys]; span_ = max(1.0, (max(tys) - min(tys)) / 86400) if ys else 1.0
    dy = lambda t_: __import__("datetime").datetime.fromtimestamp(t_, __import__("datetime").timezone.utc).strftime("%m-%d")
    alld_ = {dy(x[1]) for x in ys}; bigd_ = {dy(x[1]) for x in ys if sv(x, p1[8]) >= 100}
    wo1 = float(np.mean(v[:-1])) if len(v) > 1 else float("nan")
    sl.append((sc, u, p1, p2, len(v), float(np.mean(v)), wo2, ownv(xs), len(v) / span_, wo1, len(bigd_), len(alld_)))
sl.sort(key=lambda z: z[0], reverse=True)
print(f"\nthe slice search: each wallet's best slice (coin kind x buy size x exit, 72) picked on one half, scored blind on the other, "
      f"both ways; ranked by the worse blind score, shrunk ({len(sl)} wallets, launch-slot buyers in; every copy's mean by exit: "
      + ", ".join(f"{e} {v:+.1f}%" for e, v in pool_e.items()) + ")")
print(f"  {'wallet':44s} {'picked on half 1 -> blind on 2':>40s}   {'picked on half 2 -> blind on 1':>40s}   whole tape (half-1 pick): copies, mean, w/o best 2%, own SOL")
for sc, u, p1, p2, n, mv, wo2, o, *_ in sl[:20]:
    print(f"  {u:44s} {p1[1]:>18s} {p1[2]:3d}/{p1[4]:3d} {p1[3]:+6.1f}% -> {p1[5]:+6.1f}%   {p2[1]:>18s} {p2[2]:3d}/{p2[4]:3d} {p2[3]:+6.1f}% -> {p2[5]:+6.1f}%   "
          f"{n:4d} {mv:+6.1f}% {wo2:+6.1f}% {o:+8.2f}")
rank_sl = {z[1]: i + 1 for i, z in enumerate(sl)}
w4x = by.get(W4, [])
if w4x:
    a = [x for x in w4x if x[1] < mid]; b = [x for x in w4x if x[1] >= mid]
    fa, fb = slice_of(a, "token", 1.3, "w4"), slice_of(b, "token", 1.3, "w4")
    z = next((z for z in sl if z[1] == W4), None)
    print(f"  the check, wallet 4: its live slice (token 1.3+, w4 exit) half 1 {np.mean(fa) if fa else float('nan'):+.1f}% ({len(fa)}), "
          f"half 2 {np.mean(fb) if fb else float('nan'):+.1f}% ({len(fb)}); "
          + (f"the search picked {z[2][1]} -> {z[2][5]:+.1f}% blind and {z[3][1]} -> {z[3][5]:+.1f}% blind: rank #{rank_sl[W4]} of {len(sl)}" if z else "not ranked (too few copies in a slice)"))
for lab, w_, kind, mn in BENCH[1:]:
    if w_ in rank_sl:
        z = sl[rank_sl[w_] - 1]
        print(f"  {lab:14s} rank #{rank_sl[w_]:4d}: {z[2][1]} -> {z[2][5]:+.1f}%, {z[3][1]} -> {z[3][5]:+.1f}%")
print("TOPSLICE30: " + ",".join(f"{z[1]}:{z[2][6]}{z[2][7]}+{z[2][8]}" for z in sl[:30]))
# BY STAKES A DAY (Nov 29; the owner: "qqq is so profitable, but it isnt appearing on the screens, maybe we should be more
# logical and smart"): wallet 4's unit earns most because it is busy (about 23 copies a day in its test) at 1 SOL with a
# modest edge (+6% a copy live), and a ranking by % a copy never shows such a wallet. Each wallet's slice (the half-1 pick)
# over the whole tape, kept when it won blind on both halves, makes over +3% a copy, stays positive without its single best
# coin and had a 2x+ copy on at least half its days; ranked by stakes a day (the mean a copy x copies a day: at 0.5 SOL a copy,
# +1.0 stakes a day = +0.5 SOL a day). A busy wallet's trial is judged over 40-50 trades, not 20: its edge is lumpy.
sd = [z for z in sl if min(z[2][5], z[3][5]) > 0 and z[5] > 3 and z[9] > 0 and z[10] >= z[11] / 2]
sd.sort(key=lambda z: z[5] / 100 * z[8], reverse=True)
print(f"\nby stakes a day (the slice search's picks that won blind both ways, over +3% a copy, positive without the best coin, a 2x+ "
      f"copy on half its days; {len(sd)} wallets):")
print(f"  {'wallet':44s} {'slice':>18s} {'copies':>6s} {'a day':>6s} {'mean':>7s} {'w/o top1':>8s} {'2x+ days':>8s} {'stakes/day':>10s} {'own SOL':>8s}")
for z in sd[:20]:
    print(f"  {z[1]:44s} {z[2][1]:>18s} {z[4]:6d} {z[8]:6.1f} {z[5]:+6.1f}% {z[9]:+7.1f}% {z[10]:3d} of {z[11]:2d} {z[5] / 100 * z[8]:+10.2f} {z[7]:+8.2f}")
rank_sd = {z[1]: i + 1 for i, z in enumerate(sd)}
for lab, w_, kind, mn in BENCH:
    z = next((z for z in sl if z[1] == w_), None)
    if z: print(f"  {lab:14s} " + (f"rank #{rank_sd[w_]}" if w_ in rank_sd else "not on it") + f": {z[2][1]}, {z[4]} copies, {z[8]:.1f} a day, {z[5]:+.1f}% a copy, "
                f"w/o top1 {z[9]:+.1f}%, 2x+ on {z[10]} of {z[11]} days, blind {z[2][5]:+.1f}% / {z[3][5]:+.1f}% -> {z[5] / 100 * z[8]:+.2f} stakes a day")
print("TOPDAY30: " + ",".join(f"{z[1]}:{z[2][6]}{z[2][7]}+{z[2][8]}" for z in sd[:30]))

# THE FAST-FLIP CHECK (Nov 29; the owner: "can we prevent these in sss?"). Our stopped wallets lost live where the wallet sold
# within seconds and the price fell under our copy (bbb D9UiteKB: sold in 6-43 s; jjj 6K5GCZem 2-13 s; fff E5CLHHz6, www
# CqCAzte8 too), but iii's Bing35WC also sells in 1-2 s and wins. Two measures, checked here on the wallets we know before
# either becomes a filter: FAST = the share of its copies it sold within 15 s; LATE = our copy with the standard exit landing
# one slot later than the model's (std_late), against the model's (std).
def ff(xs):
    ok_ = [x for x in xs if x[3] != "refused"]
    if not ok_: return None
    fast = np.mean([x[3]["_its_hold"] < 15 for x in ok_]); a = np.mean([x[3]["std"] for x in ok_]) / STAKE * 100
    l = np.mean([x[3]["std_late"] for x in ok_]) / STAKE * 100
    fs = [x[3]["std"] for x in ok_ if x[3]["_its_hold"] < 15]; fl = [x[3]["std_late"] for x in ok_ if x[3]["_its_hold"] < 15]
    return len(ok_), fast, a, l, (np.mean(fs) / STAKE * 100 if fs else float("nan")), (np.mean(fl) / STAKE * 100 if fl else float("nan"))
KNOWN = [("loser", "www CqCAzte8", "CqCAzte8TwCDbCBrhjUpsfG6Au9pZPdrTXrVDidKHGAn"), ("loser", "fff E5CLHHz6", "E5CLHHz6"),
         ("loser", "ddd E2XwSeqe", "E2XwSeqewRHqBZQZAnSn6NyC9pF17E9KWcFQzquUwZMi"), ("loser", "ppp 3SiQo8MJ", "3SiQo8MJMzXaZcJexMivmk5CRgrNxDUh4bDbgb3wFAmW"),
         ("loser", "jjj 6K5GCZem", "6K5GCZemzLjpn8GMZ9T5NaESnp3RpUUMR9Cvv1keVCgj"), ("loser", "bbb D9UiteKB", "D9UiteKBjbVp8UYGRSKi4fJRsXYp8Csk7zcrnaCvq6LS"),
         ("loser", "fat FatoU1bj", "FatoU1bj"),
         ("winner", "qqq wallet 4", W4), ("winner", "iii Bing35WC", "Bing35WCqmhUwFBJ9xVNfMoNpECj8vdWEr5hD5wYyobc"),
         ("winner", "uuu GqWfqfG6", "GqWfqfG6Mt6RL8BKUWiBkirqzycUc15bgZVtFERQzxJ8"), ("winner", "rrr 3XeFcZKS", "3XeFcZKSn8WzqoDAm5vvgbdfkU82rMmhJfp1q4LXtnX6"),
         ("winner", "yyy 6nNzEg86", "6nNzEg86rbY4J1Z6euDn9iQoih8uaSj6ZVZHZVvFxjJf"), ("live", "kkk CNQQuavw", "CNQQuavwL3WgXfvV51gGcT36dCVYAW7CuAhPgDgqKmKk"),
         ("live", "xxx HLZ3wicH", "HLZ3wicHLAAj9adoAZtwKpRZvjmCdwVRZddsdN2hDUs7"), ("live", "vvv 45JhwE8F", "45JhwE8FLmmDG2y437sjVsWVVJ3jmJuqF78XCCK4AVQH"),
         ("loser", "eee CgyPomTG", "CgyPomTGt9BFqnjBdRS38BCBUZvtMJDf3aKQy8sMTVKX"), ("loser", "ooo HtHkKxYN", "HtHkKxYN43BdJ8QJU1srMa3bqjpncLFcZgVCX8yU3AJS")]
full = {u[:8]: u for u in by}
print("\nthe fast-flip check on the wallets we know (all their copies of 0.5+ SOL; std = the standard exit as modeled, late = landing a slot later):")
print(f"  {'':7s} {'wallet':14s} {'copies':>6s} {'fast':>5s} {'std':>7s} {'late':>7s}   on its fast-sold copies: std / late")
for kind_, lab, w_ in KNOWN:
    r_ = ff(by.get(full.get(w_[:8], w_), []))
    if r_ is None: print(f"  {kind_:7s} {lab:14s} no copies on the tape"); continue
    n, fast, a, l, fa, fl = r_
    print(f"  {kind_:7s} {lab:14s} {n:6d} {100 * fast:4.0f}% {a:+6.1f}% {l:+6.1f}%   {fa:+6.1f}% / {fl:+6.1f}%")
for lab, src in (("the slice list's top 20", [z[1] for z in sl[:20]]), ("the consistency list's top 15", [r_[2] for r_ in cr[:15]])):
    print(f"  {lab}:")
    for u in src:
        r_ = ff(by.get(u, []))
        if r_: n, fast, a, l, fa, fl = r_; print(f"          {u[:8]:14s} {n:6d} {100 * fast:4.0f}% {a:+6.1f}% {l:+6.1f}%   {fa:+6.1f}% / {fl:+6.1f}%")
if ALL:
    # Nov 30: the candidates of this screen, in order: the consistency list's top 15, the stakes-a-day list's top 10, the
    # slice list's top 10; our running units and the wallets stopped for losing live left out; at most 15
    SKIP8 = {w[:8] for w in OURS} | {"CqCAzte8", "3SiQo8MJ", "E2XwSeqe", "E5CLHHz6", "6K5GCZem", "FatoU1bj", "D9UiteKB", "CgyPomTG",
                                     "HtHkKxYN", "2AAyebZF", "wik1TBPz", "4S5L64Va"}   # 4S5L64Va: 8nNZEuuA's twin, loses itself
    cands = []
    for u in [r_[2] for r_ in cr[:15]] + [z[1] for z in sd[:10]] + [z[1] for z in sl[:10]]:
        if u[:8] not in SKIP8 and u not in cands: cands.append(u)
    cands = cands[:15]
    print(f"\nTHE CANDIDATES' TAPE VERDICTS (the consistency list's top 15, by stakes a day's top 10, the slice list's top 10; ours and"
          f" the stopped left out): {len(cands)}")
    vr = tape_verdicts(cands)
    nxt = []
    for W_, vd, r3, gap in vr:
        if not r3 or gap >= 2: continue
        if vd["std"][0]: nxt.append(f"{W_}:std")
        elif vd["w4"][0]: nxt.append(f"{W_}:w4")
    nxt = nxt[:4]
    print("\nTHE VERDICTS TOGETHER:")
    for W_, vd, r3, gap in vr:
        st = "PASS" if vd["std"][0] and r3 and gap < 2 else ("PASS on wallet 4's exit" if vd["w4"][0] and r3 and gap < 2 else "FAIL")
        print(f"  {W_[:8]}  {st:24s} std {vd['std'][1]:+6.1f}% a copy (w/o best coin {vd['std'][2]:+6.1f}%, {vd['std'][3]}/4 blocks)  w4 {vd['w4'][1]:+6.1f}%"
              + ("  QUIET" if gap >= 2 else "") + ("" if r3 else "  (R3: under 40 copies or 4 days)"))
    print("the exit and rule search next on: " + (", ".join(x[:8] + ":" + x.split(":")[1] for x in nxt) if nxt else "none (no candidate passed)"))
    try: open(os.environ.get("GRID_NEXT", "/tmp/tape_grid_next"), "w").write(",".join(nxt))
    except Exception: pass

