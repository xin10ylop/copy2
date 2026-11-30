# features_lib.py: which facts about a coin, at the moment a wallet buys it, tell a good copy from a bad one? (Nov 30; the
# owner: "maybe there are other metrics we never tested that might be super important, how can we discover? idk candles,
# orderbooks, kol wallets...")
#
# Used by ../../2026-11-20/tape_screen/s1_screen.py with FEAT=1 (`sss features`): one pass over the box's tape keeps a small
# state per coin (its trades, buyers, flow, price path, its creator's buys and sales) and, at every copied buy (a wallet's
# first buy of a coin of MIN_SOL+), takes ~20 measurements from what was on the chain BEFORE that buy: nothing from after
# it. A pump.fun curve has no order book: the curve's reserves are the book (the market cap, how far along the curve), and
# the trades are its flow (buys against sales, the last 30 / 120 s). The candles are the price path (momentum, the fall
# from the coin's high). The "KOL" wallets are found on the tape itself: wallets that made money on their own coins in the
# FIRST half (sold out, +1 SOL or more, 5+ coins), counted among a coin's earlier buyers in the SECOND half only, so the
# list never sees the half it is scored on.
#
# The test (fixed before any run; `report()`): every copy of every wallet on the tape, the result with the standard exit
# (% of the stake). Each measurement cut into five equal groups on half 1; each group's result on half 1 and on half 2,
# raw and "within the wallet" (the copy's result minus its wallet's mean in that half: does the measurement pick better
# coins of the same wallet, or only better wallets?). A measurement COUNTS only if the group best on half 1 (within the
# wallet) is again 3+ points over the average on half 2, or the group worst on half 1 again 3+ under: then skipping that
# group, or buying only it, would have helped on data it never saw. Then the same groups on our running units' slices.
import array, collections, heapq, zlib
import numpy as np

NAMES = ["coin_age_s", "mcap_sol", "trades", "buyers", "buy_share", "flow30_sol", "flow120_sol", "buys30", "mom30",
         "mom120", "from_high", "dev_sold", "dev_buy_sol", "max_buy_sol", "its_sol", "its_vs_mcap", "known_before",
         "big_before", "new_coins_10m", "tape_trades_60s", "hour_utc", "its_buys_10m",
         # v2 (the owner: "holders, topholders, wallets transferring buying and selling to itself on the same coin"): the
         # holders as the tape's trades leave them (tokens bought minus sold by each wallet; transfers between wallets are
         # not trades and not seen), the round trips (a wallet selling within 60 s of its own buy: wash or a flipper bot),
         # the launch bundle (the different buyers in the coin's first slot) and repeat buyers
         "holders", "top10_share", "dev_share", "sellers_share", "wash_trips", "wash_share", "bundle_n", "bundle_held",
         "repeat_buyers"]
WHAT = {"coin_age_s": "seconds since the coin's first trade on the tape", "mcap_sol": "the curve's SOL (how far along)",
        "trades": "trades in the coin so far", "buyers": "different buyers so far (to 300)", "buy_share": "buys / trades",
        "flow30_sol": "SOL bought minus sold, last 30 s", "flow120_sol": "the same, last 120 s", "buys30": "buys, last 30 s",
        "mom30": "price now / 30 s ago", "mom120": "price now / 120 s ago", "from_high": "price now / its high so far",
        "dev_sold": "share of its creator's tokens sold", "dev_buy_sol": "its creator's first buy (SOL)",
        "max_buy_sol": "the biggest buy so far (SOL)", "its_sol": "the copied buy (SOL)", "its_vs_mcap": "the copied buy / the curve's SOL",
        "known_before": "our screened wallets that bought it before", "big_before": "buys of 0.5+ SOL before",
        "new_coins_10m": "new coins on the tape, last 10 min", "tape_trades_60s": "trades on the tape, last 60 s",
        "hour_utc": "hour of the day (UTC)", "its_buys_10m": "the wallet's first buys, last 10 min",
        "holders": "wallets holding it (by the tape's trades)", "top10_share": "the 10 biggest holders' share of what wallets hold",
        "dev_share": "its creator's share of what wallets hold", "sellers_share": "traders who sold some / all traders",
        "wash_trips": "sales within 60 s of the same wallet's buy", "wash_share": "the SOL of those round trips / all SOL traded",
        "bundle_n": "different buyers in the coin's first slot", "bundle_held": "their share of what wallets hold",
        "repeat_buyers": "wallets with 3+ buys of it",
        "smart_before": "first-half winners among its earlier buyers (half 2 only)"}

FS = {}                                  # coin -> state
TAPE = collections.deque()               # (ts) of every trade, last 60 s
NEWC = collections.deque()               # (ts) of each new coin, last 10 min
WB = collections.defaultdict(collections.deque)   # wallet -> its first buys' times, last 10 min
# compact, for ~2 million copies under the screen's 8 GB: one flat float array, one flat int array of earlier buyers
FEATS = {}                               # (wallet, coin) -> its row
FLAT = array.array("f"); EOFF = array.array("i"); ELEN = array.array("i"); EFLAT = array.array("i")
NF = len(NAMES)
WID = {}
KNOWN = set()
TOPS = {}                                # (wallet, coin) -> its 5 biggest other holders at the buy (the exits' copies only)
# v3 (the owner: "maybe it can discover stuff we never ever thought of"): ~85 automatic measurements over 6 windows, the
# creator's earlier coins and the trade rhythm, for the copies of our units and screened wallets and a fixed 25% of the
# other coins, saved with every other measurement and the exits' results to FEAT_OUT for a model (d2_learn.py) to search
CRE = {}                                 # creator -> its coins on the tape (to 50)
RECENTW = {}                             # wallet -> its last trade on the tape, within 2 h ("fresh" = not seen for 2 h)
AIDX = {}; AFLAT = array.array("f")
WINS = (5, 15, 30, 60, 120, 300)
AUTO_STATS = ["buys", "sells", "buy_sol", "sell_sol", "uniq_buyers", "uniq_sellers", "price_chg", "max_trade_sol", "buy_size_cv",
              "same_size_share", "same_slot_share", "fresh_buyer_share", "trades"]
ANAMES = [f"w{w}_{st}" for w in WINS for st in AUTO_STATS] + ["creator_prev_coins", "creator_best_prev_mcap", "creator_since_last_s",
                                                              "gap_last_trade_s", "gap_median_60s", "coin_best_mcap_so_far"]
# (Dec 1, v4: the entry measurements are done; 10% of the coins keeps the run's memory for the saved trade paths)
EXT2 = lambda u, m: u in KNOWN or u in GOODW or zlib.crc32(m.encode()) % 100 < 10


def auto(s, t, m):
    nan = float("nan"); rec = s["rec"]; out = []
    T = np.array([x[0] for x in rec], float); Q = np.array([x[1] for x in rec], float); P = np.array([x[2] for x in rec], float)
    U = [x[3] for x in rec]; SL = np.array([x[4] for x in rec]); FR = np.array([x[5] for x in rec], bool)
    for w in WINS:
        k = T >= t - w; n = int(k.sum())
        if not n: out += [0, 0, 0.0, 0.0, 0, 0, 1.0, 0.0, nan, nan, nan, nan, 0]; continue
        q, b = Q[k], Q[k] > 0; idx = np.flatnonzero(k); bq = q[b]
        sizes = np.round(np.abs(q), 3); _, cnt = np.unique(sizes, return_counts=True)
        _, scnt = np.unique(SL[k], return_counts=True)
        out += [int(b.sum()), int((~b).sum()), float(bq.sum()), float(-q[~b].sum()), len({U[i] for i in idx if Q[i] > 0}),
                len({U[i] for i in idx if Q[i] <= 0}), float(s["px"] / P[idx[0]]) if P[idx[0]] else nan, float(np.abs(q).max()),
                float(bq.std() / bq.mean()) if len(bq) > 1 and bq.mean() > 0 else nan, float(cnt[cnt > 1].sum() / n),
                float(scnt[scnt > 1].sum() / n), float(FR[k][b].mean()) if b.any() else nan, n]
    prev = [x for x in CRE.get(s["dev"], []) if x != m and x in FS]
    out += [len(prev), max((FS[x]["hm"] for x in prev), default=nan), t - max((FS[x]["t0"] for x in prev), default=nan),
            t - T[-1] if len(T) else nan, float(np.median(np.diff(T[T >= t - 60]))) if (T >= t - 60).sum() > 2 else nan, s["hm"]]
    return out
CUR = None                               # set by s1_screen's settle() before each model(): (creator, top holders, exits on)
# the exits on the coin's behaviour are computed for our running units' and screened wallets' copies and a fixed 3% of
# the other coins (by the coin's address), to stay inside the screen's memory
EXT = lambda u, m: u in KNOWN or zlib.crc32(m.encode()) % 100 < 3


def cur(u, m, t0=None):
    s = FS.get(m)
    return (s["dev"] if s else None, set(TOPS.get((u, m), ())), EXT(u, m), EXT3(u, m), (u, m, t0), EXT4(u, m))


# v4, THE TRADE PATHS (Dec 1; the owner: "there is something i am sure, when i look at the candles and the order book i feel
# it"; "i feel like the bot is so late to sell"). The first models asked "does waiting gain on average" and learned to cut
# the runners our whole profit comes from. v4 saves, once, every trade of the coin from the copied wallet's buy to ~30 min
# (or 1,500 trades) for the copies of the good wallets (the screen's top list, our units, the watched slices) and 1% of the
# other coins, with the holders at the buy (the 50 biggest by the tape's trades, the launch bundle, the creator), each
# trade's slot (for the sale's delay), its trader (hashed), whether that trader was fresh (not seen on the tape for 2 h)
# and known (ours / good), and our copy's value if sold at that trade. d4_paths.py builds everything from these offline,
# in minutes: snapshots at every event, ~80 measurements of the candles, the flow and the holders, the run-or-dump target.
GOODW = set()
EXT4 = lambda u, m: u in GOODW or u in KNOWN or zlib.crc32(m.encode()) % 100 < 1
H = lambda w: hash(w) & 0x7FFFFFFFFFFFFFFF      # a wallet as a number (no names kept; one run's hashes only)
P = {k_: array.array(t_) for k_, t_ in (("slot", "q"), ("age", "f"), ("uid", "q"), ("isb", "b"), ("sol", "f"), ("tok", "f"),
                                         ("pxi", "f"), ("val", "f"), ("fresh", "b"), ("kf", "b"))}
PC = []                                   # per copy: (offset, length, entry index, wallet, buy time, std, w4, prem, ctx...)
CT_U = array.array("q"); CT_T = array.array("f"); BU = array.array("q")
CTX = {}                                  # (wallet, coin) -> (holders offset, count, tokens held, creator, bundle offset, count)


def is_fresh(u, t):
    lt = RECENTW.get(u); return lt is None or lt < t - 7200


def save_path(tr, k, j, n, age, val, prem, rate, std_v, w4_v):
    key = CUR[4]; ctx = CTX.pop((key[0], key[1]), None)
    s0, t0, vta = tr[k][0], tr[k][1], tr[k][5]
    L = min(n, int(np.searchsorted(age, 1800, side="right")), 1500)
    seg = tr[k:j + 1 + L]; npre = j + 1 - k
    off = len(P["age"])
    for i_, e in enumerate(seg):
        P["slot"].append(e[0] - s0); P["age"].append(e[1] - t0); P["uid"].append(H(e[2])); P["isb"].append(1 if e[3] else 0)
        P["sol"].append(e[4] * rate / 1e9); pv = tr[k + i_ - 1][5] if k + i_ >= 1 else e[5]; P["tok"].append(abs(pv - e[5]))
        P["pxi"].append((vta / e[5]) ** 2 if e[5] else float("nan")); P["fresh"].append(1 if len(e) > 8 and e[8] else 0)
        P["kf"].append((1 if e[2] in KNOWN else 0) | (2 if e[2] in GOODW else 0))
    P["val"].extend([float("nan")] * npre); P["val"].extend(np.asarray(val[:L], dtype=np.float32).tolist())
    PC.append((off, len(seg), npre, H(key[0]), key[2] or 0, std_v, w4_v, prem) + (ctx or (len(CT_U), 0, 0.0, -1, len(BU), 0)))


def save_paths(path, units_):
    if not PC: return
    C = np.array([c[:8] for c in PC], dtype=np.float64); X_ = np.array([c[8:] for c in PC], dtype=np.float64)
    np.savez_compressed(path, **{k_: np.frombuffer(v_, dtype={"q": np.int64, "f": np.float32, "b": np.int8}[v_.typecode]) for k_, v_ in P.items()},
                        c_off=C[:, 0].astype(np.int64), c_n=C[:, 1].astype(np.int64), c_entry=C[:, 2].astype(np.int64),
                        c_wallet=np.array([c[3] for c in PC], np.int64), c_t=C[:, 4], c_std=C[:, 5], c_w4=C[:, 6], c_prem=C[:, 7],
                        h_off=X_[:, 0].astype(np.int64), h_n=X_[:, 1].astype(np.int64), h_held=X_[:, 2], c_dev=np.array([c[11] for c in PC], np.int64),
                        b_off=X_[:, 4].astype(np.int64), b_n=X_[:, 5].astype(np.int64),
                        ct_u=np.frombuffer(CT_U, np.int64), ct_t=np.frombuffer(CT_T, np.float32), bu=np.frombuffer(BU, np.int64),
                        good=np.array([H(w) for w in GOODW], np.int64), known=np.array([H(w) for w in KNOWN], np.int64),
                        units=np.array([u[0] for u in units_] or ["-"]), unit_w=np.array([H(u[1]) for u in units_] or [0], np.int64),
                        unit_exit=np.array([u[4] for u in units_] or ["-"]))
    print(f"saved the trade paths: {len(PC):,} copies, {len(P['age']):,} trades: {path} (sss paths)")


# THE EXIT MODEL'S DATA (Nov 30; the owner: "NO WE DONT WANT LUCK, we need the features that let us know when to exit"):
# for our units' and screened wallets' copies and a fixed 1% of the other coins, a checkpoint every 10 s of the hold (to
# 900 s): what the coin shows at that moment (only trades up to it) and what waiting 60 s more would have done to the copy's
# value against selling now. d3_exit.py teaches a model on half 1 and runs the exit it implies on half 2.
EXT3 = lambda u, m: u in KNOWN or zlib.crc32(m.encode()) % 100 < 1
XF = ["age_s", "px_vs_fill", "peak_vs_fill", "px_vs_peak", "since_peak_s", "value_now_pct"] + \
     [f"{k}_{w}s" for w in (10, 30, 60, 120) for k in ("flow_sol", "buys", "sells", "price_chg")] + \
     ["max_sell_60s_sol", "sellers_60s", "same_size_60s", "rate_30_vs_120", "dev_sold", "top_holder_sells", "known_sells",
      "its_sold", "since_its_sale_s", "big_sells_2sol", "buys_since_peak", "sells_since_peak"] + \
     [f"buy_pressure_{w}s" for w in (10, 30, 60, 120)] + ["buy_pressure_30s_change", "flow_30s_change", "new_buyers_60s"]
# Nov 30 (the owner: "even buy pressure we never tested ... if candle or orderbook or buy pressure is strong, keep raising tp,
# when it drops sell, this is only an example"): buy pressure = SOL bought / SOL sold over the window (the change against 30 s
# before), new buyers since our buy; checkpoints every 15 s to 1800 s (the tape's ~30 min); two outcomes: waiting 60 s and
# waiting 180 s; each copy also keeps its value at tp 3x, tp 5x and the end, so the model's exit can run with no tp at all
EXROWS = array.array("f"); EXY = array.array("f"); EXY3 = array.array("f"); EXSELL = array.array("f"); EXAGE = array.array("f"); EXC = array.array("i")
EXCOPY = []      # (wallet, coin, buy time, tp3 age, value at tp3 or the end, std value, w4 value, tp5 age, tp5 value, end value)


def exit_rows(rest, user, age, px, pk, lasthi, prem, val, n, tp3, end, its_sell, std_v, w4_v, tp5):
    dev, tops, _, on3, key = CUR[:5]
    if not on3 or n < 3: return
    users = [e[2] for e in rest]; isb = np.array([e[3] for e in rest], bool); sell = ~isb
    qa = np.array([e[4] for e in rest], float) * key_rate[0] / 1e9
    cf = np.concatenate([[0], np.cumsum(np.where(isb, qa, -qa))]); cb = np.concatenate([[0], np.cumsum(isb)]); cs = np.concatenate([[0], np.cumsum(sell)])
    cbs = np.concatenate([[0], np.cumsum(np.where(isb, qa, 0.0))]); css = np.concatenate([[0], np.cumsum(np.where(sell, qa, 0.0))])
    seenb = set(); newb = np.zeros(n, int)
    for j_, (x, b_) in enumerate(zip(users, isb)):
        newb[j_] = b_ and x not in seenb
        if b_: seenb.add(x)
    cnb = np.concatenate([[0], np.cumsum(newb)])
    def bp(i, w):
        lo = int(np.searchsorted(age, age[i] - w, side="left")); return (cbs[i + 1] - cbs[lo]) / max(0.01, css[i + 1] - css[lo])
    dv = np.cumsum(sell & np.array([x == dev for x in users])); tp_ = np.cumsum(sell & np.array([x in tops for x in users]))
    kn = np.cumsum(sell & np.array([x in KNOWN and x != user for x in users])); big = np.cumsum(sell & (qa >= 2))
    isf = np.flatnonzero(its_sell); its_t = age[isf[0]] if len(isf) else np.inf
    ci = len(EXCOPY); EXCOPY.append((key[0], key[1], key[2], float(age[min(tp3, end)]), float(val[min(tp3, end)]), std_v, w4_v,
                                     float(age[min(tp5, end)]), float(val[min(tp5, end)]), float(val[end])))
    idx = np.unique(np.searchsorted(age, np.arange(15, 1800, 15), side="left")); idx = idx[idx < n - 1]
    for i in idx:
        a = age[i]; row = [a, px[i] / prem, pk[i] / prem, px[i] / pk[i] if pk[i] else np.nan, a - lasthi[i], (val[i + 1]) * 200]
        for w in (10, 30, 60, 120):
            lo = int(np.searchsorted(age, a - w, side="left"))
            row += [cf[i + 1] - cf[lo], cb[i + 1] - cb[lo], cs[i + 1] - cs[lo], px[i] / px[lo] if px[lo] else np.nan]
        lo = int(np.searchsorted(age, a - 60, side="left")); sl = range(lo, i + 1)
        sq = [qa[j] for j in sl if sell[j]]; sizes = np.round(qa[lo:i + 1], 3); _, cnt = np.unique(sizes, return_counts=True)
        l30 = int(np.searchsorted(age, a - 30, side="left")); l120 = int(np.searchsorted(age, a - 120, side="left"))
        pki = int(np.searchsorted(age, lasthi[i], side="left"))
        row += [max(sq) if sq else 0.0, len({users[j] for j in sl if sell[j]}), cnt[cnt > 1].sum() / max(1, i + 1 - lo),
                (i + 1 - l30) / max(1.0, (i + 1 - l120) / 4), float(dv[i]), float(tp_[i]), float(kn[i]), float(a >= its_t),
                a - its_t if a >= its_t else -1.0, float(big[i]), cb[i + 1] - cb[pki], cs[i + 1] - cs[pki]]
        i30 = int(np.searchsorted(age, a - 30, side="left")); i30 = max(0, min(i30, i))
        lo30 = int(np.searchsorted(age, age[i30] - 30, side="left"))
        row += [bp(i, w) for w in (10, 30, 60, 120)] + [bp(i, 30) - bp(i30, 30), (cf[i + 1] - cf[l30]) - (cf[i30 + 1] - cf[lo30]),
                cnb[i + 1] - cnb[lo]]
        j = int(np.searchsorted(age, a + 60, side="left")); j = min(j + 1, n - 1)   # waiting 60 s: we sell at the next trade then
        j3 = int(np.searchsorted(age, a + 180, side="left")); j3 = min(j3 + 1, n - 1)
        EXROWS.extend(row); EXY.append(float(val[j] - val[i + 1])); EXY3.append(float(val[j3] - val[i + 1]))
        EXSELL.append(float(val[i + 1])); EXAGE.append(float(a)); EXC.append(ci)


key_rate = [1.0]


# the exits on the coin's behaviour (v2): each signal alone with tp 3x and no timer (to the tape's ~30 min after the buy),
# and the same with the stall rule (240 s without a new high above our fill)
SIGNALS = ([("dev_sells", None), ("top_holder_sells", None), ("known_wallet_sells", None)]
           + [(f"big_sell_{x}", x) for x in (1, 2, 5)] + [(f"no_buy_{x}s", x) for x in (30, 60, 120)]
           + [(f"net_sell_{w}s_{x}", (w, x)) for w in (30, 60, 120) for x in (0.5, 1, 2)]
           + [(f"trail_{a}x_{int(d * 100)}", (a, d)) for a in (1.3, 1.5, 2.0) for d in (0.2, 0.3, 0.4)]
           + [(f"sells_60s_{x}", x) for x in (5, 10)]
           # the owner's example: hold while buyers outweigh sellers, sell when the buy pressure (SOL bought / sold) falls under r
           + [(f"pressure_fades_{w}s_{r}", (w, r)) for w in (30, 60) for r in (1.0, 1.5, 2.0)])
XNAMES = [n + sfx for n, _ in SIGNALS for sfx in ("", "+stall", "+no_tp")]   # "+no_tp": the signal alone, no take profit (the tp rises forever)


def xexits(rest, user, age, px, pk, prem, val, trig, first, tp3, st240, end, rate):
    dev, tops = CUR[0], CUR[1]
    users = [e[2] for e in rest]; isb = np.array([e[3] for e in rest], bool); sell = ~isb
    qa = np.array([e[4] for e in rest], float) * rate / 1e9
    cf = np.concatenate([[0], np.cumsum(np.where(isb, qa, -qa))]); cs = np.concatenate([[0], np.cumsum(sell)])
    cbs = np.concatenate([[0], np.cumsum(np.where(isb, qa, 0.0))]); css = np.concatenate([[0], np.cumsum(np.where(sell, qa, 0.0))])
    lastbuy = np.maximum.accumulate(np.where(isb, age, 0.0)); lbp = np.concatenate([[0.0], lastbuy[:-1]])
    lo = {w: np.searchsorted(age, age - w, side="left") for w in (30, 60, 120)}
    out = []
    for name, a in SIGNALS:
        if name == "dev_sells": c = sell & np.array([x == dev for x in users])
        elif name == "top_holder_sells": c = sell & np.array([x in tops for x in users])
        elif name == "known_wallet_sells": c = sell & np.array([x in KNOWN and x != user for x in users])
        elif name.startswith("big_sell"): c = sell & (qa >= a)
        elif name.startswith("no_buy"): c = (age >= 30) & (age - lbp >= a)
        elif name.startswith("net_sell"): c = (age >= 30) & (cf[1:] - cf[lo[a[0]]] <= -a[1])
        elif name.startswith("trail"): c = (pk >= a[0] * prem) & (px <= (1 - a[1]) * pk)
        elif name.startswith("pressure"): c = (age >= 30) & ((cbs[1:] - cbs[lo[a[0]]]) < a[1] * np.maximum(0.01, css[1:] - css[lo[a[0]]]))
        else: c = (cs[1:] - cs[lo[60]]) >= a
        i = trig(first(c))
        out += [val[min(i, tp3, end)], val[min(i, tp3, st240, end)], val[min(i, end)]]
    return np.array(out, dtype=np.float32)


def _st(m, t, user):
    s = FS.get(m)
    if s is None:
        s = FS[m] = {"t0": t, "n": 0, "nu": 0, "buyers": {}, "nbuy": 0, "dev": user, "devtok": 0.0, "devsold": 0.0,
                     "devsol": 0.0, "hi": 0.0, "px": 0.0, "vq": 0.0, "rate": 1.0, "maxb": 0.0, "big": [], "rec": collections.deque(),
                     "slot0": None, "bund": set(), "rt": 0, "rtvol": 0.0, "vol": 0.0, "rep": 0, "tl": t, "hm": 0.0}
        if m in GONE: s["reborn"] = True
        else: NEWC.append(t)
        c = CRE.setdefault(user, [])
        if len(c) < 50: c.append(m)
    return s


GONE = set()                             # coins dropped after 6 quiet hours (a later buy sees them as new: no age, no holders)


def feat(r, sol, rate, t_first):
    if (r["user"], r["mint"]) in FEATS: return
    if not EXT2(r["user"], r["mint"]):   # Nov 30: the measurements on our units' and screened wallets' copies and a fixed 25% of
        WB[r["user"]].append(r["ts"]); return   # the other coins (every copy ran the 8 GB screen out of memory after 47 min)
    """the measurements for a copied buy (r = the wallet's buy), from the coin's state before it"""
    m, t, u = r["mint"], r["ts"], r["user"]
    s = FS.get(m)
    while NEWC and NEWC[0] < t - 600: NEWC.popleft()
    while TAPE and TAPE[0] < t - 60: TAPE.popleft()
    wb = WB[u]
    while wb and wb[0] < t - 600: wb.popleft()
    nan = float("nan")
    if s is None:   # its buy is the coin's first trade on the tape (the creator's own, or the tape's start)
        f = [0.0 if t > t_first + 1800 else nan, nan, 0, 0, nan, 0.0, 0.0, 0, nan, nan, nan, nan, nan, 0.0, sol, nan, 0, 0,
             len(NEWC), len(TAPE), (t // 3600) % 24, len(wb)] + [nan] * 9
        early = []; tops = ()
    else:
        rec = s["rec"]
        while rec and rec[0][0] < t - 300: rec.popleft()
        f30 = sum(x[1] for x in rec if x[0] >= t - 30); f120 = sum(x[1] for x in rec if x[0] >= t - 120)
        b30 = sum(1 for x in rec if x[0] >= t - 30 and x[1] > 0)
        p30 = next((x[2] for x in rec if x[0] >= t - 30), s["px"]); p120 = next((x[2] for x in rec if x[0] >= t - 120), s["px"])
        mcap = s["vq"] * s["rate"] / 1e9
        f = [t - s["t0"] if s["t0"] > t_first + 1800 and not s.get("reborn") else nan, mcap, s["n"], s["nu"], s["nbuy"] / max(1, s["n"]),
             f30, f120, b30, s["px"] / p30 if p30 else nan, s["px"] / p120 if p120 else nan, s["px"] / s["hi"] if s["hi"] else nan,
             s["devsold"] / s["devtok"] if s["devtok"] else nan, s["devsol"], s["maxb"], sol, sol / mcap if mcap else nan,
             sum(1 for w in set(s["big"]) if w in KNOWN), len(s["big"]), len(NEWC), len(TAPE), (t // 3600) % 24, len(wb)]
        h = s["buyers"]; whole = s["t0"] > t_first + 1800 and not s.get("reborn")   # holders only for coins seen from their start
        if h is not None and whole:
            pos = [v[0] for v in h.values() if v[0] > 0]; held = sum(pos)
            top = heapq.nlargest(10, pos)
            f += [len(pos), sum(top) / held if held else nan, max(0.0, h.get(s["dev"], (0,))[0]) / held if held else nan,
                  sum(1 for v in h.values() if v[2]) / len(h) if h else nan, s["rt"], s["rtvol"] / s["vol"] if s["vol"] else nan,
                  len(s["bund"]), sum(max(0.0, h[w][0]) for w in s["bund"] if w in h) / held if held else nan, s["rep"]]
            tops = tuple(w for w, v in heapq.nlargest(6, h.items(), key=lambda kv: kv[1][0]) if w != u)[:5] if EXT(u, m) else ()
        else:
            f += [nan] * 9; tops = ()
        early = [WID.setdefault(w, len(WID)) for w in s["big"][:30]]
    if tops: TOPS[(u, m)] = tops
    if EXT4(u, m):   # v4: the holders at the buy, for the trade paths
        h4 = s["buyers"] if s is not None else None
        if h4 is not None and s["t0"] > t_first + 1800 and not s.get("reborn"):
            big50 = heapq.nlargest(50, ((v[0], w) for w, v in h4.items() if v[0] > 0)); co = len(CT_U)
            for tk_, w in big50: CT_U.append(H(w)); CT_T.append(tk_)
            bo = len(BU)
            for w in s["bund"]: BU.append(H(w))
            CTX[(u, m)] = (co, len(big50), float(sum(v[0] for v in h4.values() if v[0] > 0)), H(s["dev"]), bo, len(s["bund"]))
        else:
            CTX[(u, m)] = (len(CT_U), 0, 0.0, H(s["dev"]) if s is not None else -1, len(BU), 0)
    if EXT2(u, m):
        AIDX[(u, m)] = len(AFLAT) // len(ANAMES)
        AFLAT.extend(auto(s, t, m) if s is not None else [nan] * len(ANAMES))
    FEATS[(u, m)] = len(EOFF)
    FLAT.extend(f); EOFF.append(len(EFLAT)); ELEN.append(len(early)); EFLAT.extend(early)
    wb.append(t)


def upd(r, rate):
    """the coin's state after this trade"""
    m, t, u = r["mint"], r["ts"], r["user"]
    TAPE.append(t)
    s = _st(m, t, u)
    q = (r["quote_amount"] or 0) * (rate or 0) / 1e9; tok = r["tok"] or 0
    vt, vq = r["vtok"] or 0, r["vquote"] or 0
    s["n"] += 1; s["vq"] = vq; s["rate"] = rate or s["rate"]
    if vt: s["px"] = vq / vt; s["hi"] = max(s["hi"], s["px"])
    if s["slot0"] is None: s["slot0"] = r["slot"]
    s["vol"] += q
    b = s["buyers"]   # wallet -> [tokens held by the tape's trades, its last buy's time, sold any, buys]
    if r["is_buy"]:
        s["nbuy"] += 1
        if r["slot"] == s["slot0"]: s["bund"].add(u)
        if b is None: s["nu"] += 1                     # (after a prune: counted, maybe twice)
        else:
            v = b.get(u)
            if v is None: v = b[u] = [0.0, t, False, 0]; s["nu"] += 1
            v[0] += tok; v[1] = t; v[3] += 1
            if v[3] == 3: s["rep"] += 1
        s["maxb"] = max(s["maxb"], q)
        if q >= 0.5 and len(s["big"]) < 60: s["big"].append(u)
        if u == s["dev"]:
            s["devtok"] += tok
            if s["devsol"] == 0: s["devsol"] = q
    else:
        if u == s["dev"]: s["devsold"] += tok
        if b is not None:
            v = b.get(u)
            if v is None: v = b[u] = [0.0, 0.0, False, 0]
            v[0] -= tok; v[2] = True
            if v[3] and t - v[1] <= 60: s["rt"] += 1; s["rtvol"] += q
    lt = RECENTW.get(u); RECENTW[u] = t
    s["rec"].append((t, q if r["is_buy"] else -q, s["px"], u, r["slot"], lt is None or lt < t - 7200))
    s["tl"] = t; s["hm"] = max(s["hm"], vq * (rate or s["rate"]) / 1e9)
    if s["n"] % 2000 == 0:   # an old busy coin: keep its counts, let its older trades go
        while s["rec"] and s["rec"][0][0] < t - 300: s["rec"].popleft()


def prune(t):
    """coins quiet for 2 hours keep only what a later buy needs"""
    for m in [m for m, s in FS.items() if s["buyers"] is not None and s["tl"] < t - 7200]:
        s = FS[m]; s["rec"] = collections.deque(); s["buyers"] = None; s["big"] = s["big"][:30]
    for w in [w for w, lt in RECENTW.items() if lt < t - 7200]: del RECENTW[w]
    for m in [m for m, s in FS.items() if s["tl"] < t - 6 * 3600]: del FS[m]; GONE.add(m)   # 300,000+ coins in 9 days


EXITS = [("std", "today's standard: tp 3x, 420 s, stall 240"), ("w4", "wallet 4's: tp 4x, 600 s, sell pressure, stall 180, its early sale"),
         ("x_std900", "tp 3x, 900 s, stall 240"), ("x_std1800", "tp 3x, 1800 s (about no timer), stall 240"),
         ("x_tp3_only", "tp 3x, no timer, no stall (to ~30 min)"), ("x_trail", "no timer: trailing (from 1.5x, sell 30% under the peak), stall 240"),
         ("x_trail_nostall", "no timer: trailing (from 1.5x, 30% under the peak), tp 3x"),
         ("x_flow", "no timer: sell when the last 60 s are 1+ SOL net selling (after 30 s), tp 3x"),
         ("x_flow_stall", "the same and stall 240")]


def exits(ok, by, mid, STAKE, units):
    """the exits without the clock against today's, on every copy and on our units' slices, by half"""
    kinds = {"all": lambda x: True, "SOL": lambda x: x[5], "token": lambda x: not x[5]}
    def line(xs, e):
        v = np.array([x[3][e] / STAKE * 100 for x in xs if e in x[3]]); h = np.array([x[1] >= mid for x in xs if e in x[3]])
        if not len(v): return "-"
        def m(a):
            if not len(a): return "    -"
            a = np.sort(a); k = max(1, round(0.02 * len(a))); return f"{a.mean():+6.1f} (w/o 2% {a[:-k].mean():+6.1f})"
        return f"{m(v[~h])} | {m(v[h])}"
    print("\nTHE EXITS WITHOUT THE CLOCK (% a copy, half 1 | half 2; w/o 2% = without the best 2%; the tape keeps ~30 min after the buy)")
    ours = [x for cmd, W_, kn, fl, e in units for x in by.get(W_, []) if x[3] != "refused" and x[2] >= fl - 1e-9 and kinds[kn](x)]
    print(f"  {'exit':16s} {'every copy on the tape (' + str(len(ok)) + ')':>44s}   {'our running units slices (' + str(len(ours)) + ')':>44s}")
    for e, what in EXITS:
        print(f"  {e:16s} {line(ok, e):>44s}   {line(ours, e):>44s}   {what}")


def xreport(ok, by, mid, STAKE, units):
    """v2: the exits on the coin's behaviour, every signal with and without the stall rule, against today's exits on the
    same copies; the pick on half 1 scored on half 2 (walk-forward), on our running units' slices and on the 3% sample"""
    kinds = {"all": lambda x: True, "SOL": lambda x: x[5], "token": lambda x: not x[5]}
    ours = [x for cmd, W_, kn, fl, e in units for x in by.get(W_, []) if x[3] != "refused" and x[2] >= fl - 1e-9 and kinds[kn](x) and "_xs" in x[3]]
    uw = {W_ for cmd, W_, kn, fl, e in units}
    samp = [x for x in ok if "_xs" in x[3] and x[0] not in uw and x[0] not in KNOWN]
    names = ["std", "w4"] + XNAMES
    def mat(xs):
        if not xs: return None, None
        M = np.array([[x[3]["std"], x[3]["w4"]] + list(x[3]["_xs"]) for x in xs], float) / STAKE * 100
        return np.minimum(M, 1000), np.array([x[1] >= mid for x in xs])
    def wo(a):
        a = np.sort(a); k = max(1, round(0.02 * len(a))); return a[:-k].mean() if len(a) > k else float("nan")
    print("\nTHE EXITS ON THE COIN'S BEHAVIOUR (v2; % a copy; no timer: each signal with tp 3x, '+stall' adds the stall rule)")
    for lab, xs in (("our running units' slices", ours), ("a 3% sample of every other wallet's copies", samp)):
        M, h = mat(xs)
        if M is None or (~h).sum() < 20 or h.sum() < 20: print(f"  {lab}: too few copies"); continue
        m1, m2 = M[~h].mean(0), M[h].mean(0); w1 = np.array([wo(M[~h][:, j]) for j in range(len(names))]); w2 = np.array([wo(M[h][:, j]) for j in range(len(names))])
        print(f"\n  {lab}: {(~h).sum()} copies in half 1, {h.sum()} in half 2;  exit: half 1 (w/o 2%) | half 2 (w/o 2%)")
        order = np.argsort(-m1)
        for j in list(range(2)) + [j for j in order if j >= 2][:12]:
            print(f"    {names[j]:28s} {m1[j]:+7.1f} ({w1[j]:+6.1f}) | {m2[j]:+7.1f} ({w2[j]:+6.1f})" + ("   (today's)" if j < 2 else ""))
        b = int(np.argmax(np.where(np.arange(len(names)) >= 2, m1, -1e9))); bw = int(np.argmax(np.where(np.arange(len(names)) >= 2, w1, -1e9)))
        for tag, j in (("best on half 1", b), ("best on half 1 without the best 2%", bw)):
            ok_ = m2[j] > m2[0] and m2[j] > m2[1] and w2[j] > w2[0] and w2[j] > w2[1]
            print(f"  walk-forward, {tag}: {names[j]}: on half 2 {m2[j]:+.1f} (w/o 2% {w2[j]:+.1f}) against std {m2[0]:+.1f} ({w2[0]:+.1f}), "
                  f"w4 {m2[1]:+.1f} ({w2[1]:+.1f})  -> " + ("BEATS today's exits on the half it never saw" if ok_ else "does not beat today's exits on half 2"))
    if ours:
        M, h = mat(ours); j = int(np.argmax(np.where(np.arange(len(names)) >= 2, M[~h].mean(0), -1e9)))
        print(f"\n  each unit on half 2, its own exit against the units' half-1 pick ({names[j]}):")
        for cmd, W_, kn, fl, e in units:
            xs = [x for x in ours if x[0] == W_ and x[1] >= mid]
            if len(xs) < 5: continue
            own_ = np.mean([x[3][e] for x in xs]) / STAKE * 100; pk_ = np.mean([min(1000, x[3]["_xs"][j - 2] / STAKE * 100) for x in xs])
            print(f"    {cmd:4s} {W_[:8]} {len(xs):4d} copies: its exit ({e}) {own_:+6.1f}%, the pick {pk_:+6.1f}%")


def save(out, own, by, mid, STAKE, units, path):
    """every sampled copy's measurements and results, for d2_learn.py"""
    kinds = {"all": lambda x: True, "SOL": lambda x: x[5], "token": lambda x: not x[5]}
    uof = {}
    for i, (cmd, W_, kn, fl, e) in enumerate(units):
        for x in by.get(W_, []):
            if x[3] != "refused" and x[2] >= fl - 1e-9 and kinds[kn](x): uof[(x[0], x[4])] = (i, e)
    xs = [x for x in out if x[3] != "refused" and (x[0], x[4]) in AIDX and (x[0], x[4]) in FEATS]
    if not xs: return
    AF = np.frombuffer(FLAT, dtype=np.float32).reshape(-1, NF); AA = np.frombuffer(AFLAT, dtype=np.float32).reshape(-1, len(ANAMES))
    X = np.hstack([AF[[FEATS[(x[0], x[4])] for x in xs]], AA[[AIDX[(x[0], x[4])] for x in xs]]])
    wl = {}; wi = np.array([wl.setdefault(x[0], len(wl)) for x in xs], np.int32)
    ui = np.array([uof.get((x[0], x[4]), (-1, None))[0] for x in xs], np.int16)
    yu = np.array([x[3][uof[(x[0], x[4])][1]] / STAKE * 100 if (x[0], x[4]) in uof else np.nan for x in xs], np.float32)
    nx = len(XNAMES); XS = np.array([x[3]["_xs"] if "_xs" in x[3] else np.full(nx, np.nan, np.float32) for x in xs], np.float32) / STAKE * 100
    np.savez_compressed(path, X=X.astype(np.float32), names=np.array(NAMES + ANAMES), t=np.array([x[1] for x in xs], np.float64),
                        y_std=np.array([x[3]["std"] / STAKE * 100 for x in xs], np.float32), y_w4=np.array([x[3]["w4"] / STAKE * 100 for x in xs], np.float32),
                        y_unit=yu, unit=ui, units=np.array([u[0] for u in units] or ["-"]), wallet=wi, sol=np.array([x[2] for x in xs], np.float32),
                        solcoin=np.array([x[5] for x in xs], bool), xs=XS, xnames=np.array(XNAMES), mid=np.float64(mid))
    print(f"\nsaved {len(xs):,} copies x {X.shape[1]} measurements for the model: {path} (sss discover)")


def save_exit(by, mid, STAKE, units, path):
    if not EXCOPY: return
    kinds = {"all": lambda x: True, "SOL": lambda x: x[5], "token": lambda x: not x[5]}
    uof = {}
    for i, (cmd, W_, kn, fl, e) in enumerate(units):
        for x in by.get(W_, []):
            if x[3] != "refused" and x[2] >= fl - 1e-9 and kinds[kn](x): uof[(x[0], x[4])] = (i, x[3][e])
    wl = {}
    np.savez_compressed(path, X=np.frombuffer(EXROWS, np.float32).reshape(-1, len(XF)), names=np.array(XF), y=np.frombuffer(EXY, np.float32) / STAKE * 100,
                        sell=np.frombuffer(EXSELL, np.float32) / STAKE * 100, age=np.frombuffer(EXAGE, np.float32), copy=np.frombuffer(EXC, np.int32),
                        c_wallet=np.array([wl.setdefault(c[0], len(wl)) for c in EXCOPY], np.int32), c_t=np.array([c[2] or 0 for c in EXCOPY], np.float64),
                        c_tp3_age=np.array([c[3] for c in EXCOPY], np.float32), c_tp3_val=np.array([c[4] for c in EXCOPY], np.float32) / STAKE * 100,
                        c_std=np.array([c[5] for c in EXCOPY], np.float32) / STAKE * 100, c_w4=np.array([c[6] for c in EXCOPY], np.float32) / STAKE * 100,
                        c_unit=np.array([uof.get((c[0], c[1]), (-1, 0))[0] for c in EXCOPY], np.int16),
                        c_unitval=np.array([uof.get((c[0], c[1]), (-1, np.nan))[1] for c in EXCOPY], np.float32) / STAKE * 100,
                        y180=np.frombuffer(EXY3, np.float32) / STAKE * 100, c_tp5_age=np.array([c[7] for c in EXCOPY], np.float32),
                        c_tp5_val=np.array([c[8] for c in EXCOPY], np.float32) / STAKE * 100, c_end_val=np.array([c[9] for c in EXCOPY], np.float32) / STAKE * 100,
                        units=np.array([u[0] for u in units] or ["-"]), mid=np.float64(mid))
    print(f"saved the exit model's data: {len(EXCOPY):,} copies, {len(EXY):,} checkpoints: {path} (sss discover)")


def report(out, own, by, mid, t_first, STAKE, units):
    """units: [(cmd, wallet, kind filter, floor, exit)]"""
    import os
    try: save_paths(os.environ.get("FEAT_OUT", "/tmp/features.npz").replace("features.npz", "paths.npz"), units)
    except Exception as ex: print(f"\n(the trade paths were not saved: {ex!r})")
    try: save_exit(by, mid, STAKE, units, os.environ.get("FEAT_OUT", "/tmp/features.npz").replace("features.npz", "exits.npz"))
    except Exception as ex: print(f"\n(the exit data was not saved: {ex!r})")
    try: save(out, own, by, mid, STAKE, units, os.environ.get("FEAT_OUT", "/tmp/features.npz"))
    except Exception as ex: print(f"\n(the matrix was not saved: {ex!r})")
    exits([x for x in out if x[3] != "refused"], by, mid, STAKE, units)
    xreport([x for x in out if x[3] != "refused"], by, mid, STAKE, units)
    ok = [x for x in out if x[3] != "refused" and (x[0], x[4]) in FEATS]
    print(f"\nthe feature test: {len(ok):,} copies of every wallet on the tape with their measurements, % of the stake with the "
          f"standard exit; halves split at {__import__('datetime').datetime.fromtimestamp(mid, __import__('datetime').timezone.utc):%m-%d %H:%M} UTC")
    # the first half's winners (own money, sold out): the "KOL" list for half 2
    pnl = collections.defaultdict(lambda: [0.0, 0])
    for x in ok:
        if x[1] < mid:
            o = own.get((x[0], x[4]))
            if o and o[2] and o[3] >= 0.99 * o[2]: p = pnl[x[0]]; p[0] += o[1] - o[0]; p[1] += 1
    smart = {WID[w] for w, (v, n) in pnl.items() if n >= 5 and v >= 1.0 and w in WID}
    print(f"first-half winners (5+ coins sold out, +1 SOL or more themselves): {sum(1 for v, n in pnl.values() if n >= 5 and v >= 1.0):,}")
    names = NAMES + ["smart_before"]
    AF = np.frombuffer(FLAT, dtype=np.float32).reshape(-1, NF)
    rid = np.array([FEATS[(x[0], x[4])] for x in ok], dtype=np.int64)
    sm = np.array([sum(1 for i in EFLAT[EOFF[k]:EOFF[k] + ELEN[k]] if i in smart) if x[1] >= mid else np.nan for k, x in zip(rid, ok)], dtype=np.float32)
    F = np.column_stack([AF[rid], sm])
    y = np.array([x[3]["std"] / STAKE * 100 for x in ok]); h2 = np.array([x[1] >= mid for x in ok]); w = [x[0] for x in ok]
    # within the wallet: minus the wallet's mean in the same half
    acc = collections.defaultdict(list)
    for i, (u, hh) in enumerate(zip(w, h2)): acc[(u, hh)].append(i)
    yw = y.copy()
    for idx in acc.values(): yw[idx] -= y[idx].mean()
    # a copy's result is clipped at +300% for the means (a few 10x coins would carry a whole group)
    yc = np.minimum(y, 300); ywc = np.minimum(yw, 300)
    counted = []
    print(f"{'measurement':16s} {'groups (half 1 edges)':>32s}   within the wallet, % a copy: half 1 | half 2 (n half 2)      raw half 2      verdict")
    for j, nm in enumerate(names):
        col = F[:, j]; good = ~np.isnan(col)
        base = good & (~h2 if nm != "smart_before" else h2)
        if base.sum() < 500: print(f"{nm:16s} too few"); continue
        if nm == "smart_before":   # scored on half 2 only, by its count
            g = np.clip(col, 0, 3)
            row = []
            for k in range(4):
                s2 = good & h2 & (g == k)
                row.append((k, ywc[s2].mean() if s2.sum() else float("nan"), yc[s2].mean() if s2.sum() else float("nan"), int(s2.sum())))
            print(f"{nm:16s} 0 / 1 / 2 / 3+ earlier first-half winners: " + "  ".join(f"{k}: {a:+5.1f} raw {b:+5.1f} ({n})" for k, a, b, n in row))
            hit = [r_ for r_ in row[1:] if r_[3] >= 100 and r_[1] >= 3]
            if hit: counted.append((nm, "1+ earlier winners", hit[0][1])); print(f"{'':16s} -> COUNTS (half 2 only, never seen by the list)")
            continue
        edges = np.unique(np.quantile(col[base], [.2, .4, .6, .8]))
        g = np.searchsorted(edges, col, side="right")
        k_ = len(edges) + 1
        m1 = [ywc[good & ~h2 & (g == k)].mean() if (good & ~h2 & (g == k)).sum() >= 50 else np.nan for k in range(k_)]
        m2 = [ywc[good & h2 & (g == k)].mean() if (good & h2 & (g == k)).sum() >= 50 else np.nan for k in range(k_)]
        r2 = [yc[good & h2 & (g == k)].mean() if (good & h2 & (g == k)).sum() >= 50 else np.nan for k in range(k_)]
        n2 = [int((good & h2 & (g == k)).sum()) for k in range(k_)]
        if np.all(np.isnan(m1)) or np.all(np.isnan(m2)): print(f"{nm:16s} too few"); continue
        b1, w1 = int(np.nanargmax(m1)), int(np.nanargmin(m1))
        verdict = []
        if m2[b1] == m2[b1] and m2[b1] >= 3: verdict.append(f"best group again +{m2[b1]:.1f}"); counted.append((nm, f"group {b1 + 1} of {k_} (buy only)", m2[b1]))
        if m2[w1] == m2[w1] and m2[w1] <= -3: verdict.append(f"worst group again {m2[w1]:.1f}"); counted.append((nm, f"group {w1 + 1} of {k_} (skip it)", m2[w1]))
        ed = "/".join(f"{e:.3g}" for e in edges)
        print(f"{nm:16s} {ed:>32s}   " + " ".join(f"{a:+5.1f}" for a in m1) + " | " + " ".join(f"{a:+5.1f}" for a in m2)
              + f" ({'/'.join(str(n) for n in n2)})   " + " ".join(f"{a:+5.1f}" for a in r2) + "   " + ("COUNTS: " + "; ".join(verdict) if verdict else "-"))
    print("\nwhat each measurement is: " + "; ".join(f"{k} = {v}" for k, v in WHAT.items()))
    print(f"\nTHE MEASUREMENTS THAT COUNT ({len(counted)}): " + ("; ".join(f"{nm} {lab} ({v:+.1f} points on half 2)" for nm, lab, v in counted) if counted else "none"))
    # on our running units' slices: the same groups (half 1 edges of the pooled copies), % a copy with each unit's exit
    if units and counted:
        kinds = {"all": lambda x: True, "SOL": lambda x: x[5], "token": lambda x: not x[5]}
        print("\non our running units' slices (both halves together; each unit's own exit): the counted groups against the rest")
        for nm, lab, _ in counted:
            j = names.index(nm)
            if nm == "smart_before": continue
            col = F[:, j]; base = ~np.isnan(col) & ~h2; edges = np.unique(np.quantile(col[base], [.2, .4, .6, .8]))
            k = int(lab.split()[1]) - 1
            ins, rest = [], []
            for cmd, W_, kn, fl, e in units:
                for x in by.get(W_, []):
                    if x[3] == "refused" or x[2] < fl - 1e-9 or not kinds[kn](x) or (x[0], x[4]) not in FEATS: continue
                    v = AF[FEATS[(x[0], x[4])], j]
                    if v != v: continue
                    (ins if np.searchsorted(edges, v, side="right") == k else rest).append(min(300, x[3][e] / STAKE * 100))
            mm = lambda a: f"{np.mean(a):+6.1f}% on {len(a)}" if a else "-"
            print(f"  {nm} {lab}: in the group {mm(ins)}, the rest {mm(rest)}")
