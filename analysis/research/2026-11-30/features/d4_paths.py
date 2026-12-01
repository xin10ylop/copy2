#!/usr/bin/env python3
# d4_paths.py: RUN OR DUMP, from the saved trade paths (Dec 1; the owner: "there is something i am sure, when i look at the
# candles and the order book i feel it"; "it is late when it decides it should sell").
#
# The first exit models asked "does waiting gain on average?" and learned to cut, which cuts the few runners our profit comes
# from. This one asks what a trader watching the chart asks: FROM HERE, DOES IT GO UP x MORE BEFORE IT FALLS y, OR FALL
# FIRST? Built offline from paths.npz (`sss features` saves it: every trade from the copied wallet's buy to ~30 min, for the
# good wallets' copies (the screen's top list, our units, the watched slices) and 1% of the other coins).
#   - snapshots AT EVENTS: every sale of 0.5+ SOL, every sale by the creator / a top-10 holder at our buy / a known or good
#     wallet / the copied wallet, every 3%+ one-trade drop, and a 2 s grid in the first 2 min, 10 s after (to 100 a copy)
#   - ~70 measurements at each: the candles (the last two 10 s candles: body, wick, range, volume), the flow over 5-120 s
#     (buys, sales, SOL, buy pressure, the price change, fresh and new buyers, the biggest sale), the holders replayed trade
#     by trade from the 50 biggest at the buy (holders now against then, full exits against trims, the share of a seller's
#     position sold, the top 10's / the creator's / the bundle's / the copied wallet's tokens sold since our buy), the price
#     against our fill and its peak, time since the peak
#   - the model (gradient-boosted trees, 3 outcomes: run / dump / neither) taught on the good wallets' copies of HALF 1; its
#     exit sells at the first snapshot where P(dump) - P(run) passes a threshold; the barriers (2x / 0.7x or 1.5x / 0.8x), the
#     threshold and the take profit (3x / 5x / none) picked inside half 1; the sale lands 1 slot after the decision
# Judged on HALF 2 only: the good wallets' copies and our units one by one against their own exits, without the best 2%, by
# day, against the same procedure on shuffled outcomes, walk-forward by day. Then: HOW LATE each exit sells (seconds after
# the peak, what it gives back from the peak), WHAT EACH SLOT OF DELAY COSTS (the sale 0 / 1 / 2 / 4 slots after the
# decision), what the model leans on, and a 3-level decision tree a person can read.
#   python3 d4_paths.py paths.npz
import collections, datetime as dt, heapq, sys
import numpy as np

try:
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.inspection import permutation_importance
    from sklearn.tree import DecisionTreeClassifier, export_text
except ImportError:
    sys.exit("scikit-learn is missing: sss discover installs it in its own environment (/opt/rugsnipe/rvenv)")

d = np.load(sys.argv[1], allow_pickle=False)
SLOT, AGE, UID, ISB, SOL, TOK, PXI, VAL, FRESH, KF = (d[k] for k in ("slot", "age", "uid", "isb", "sol", "tok", "pxi", "val", "fresh", "kf"))
NC = len(d["c_off"]); STAKE = 0.5
GOOD = set(d["good"].tolist()) | set(d["known"].tolist()); UW = list(d["unit_w"]); UN = list(d["units"]); UX = list(d["unit_exit"])
cw = d["c_wallet"]; ct = d["c_t"]; mid = float(np.median(ct)) if NC else 0.0
isgood = np.array([w in GOOD for w in cw]); unit_of = np.array([UW.index(w) if w in UW else -1 for w in cw])
day = np.array([dt.datetime.fromtimestamp(v, dt.timezone.utc).strftime("%m-%d") for v in ct])
print(f"the trade paths: {NC:,} copies ({int(isgood.sum()):,} of good wallets, {int((unit_of >= 0).sum()):,} of our units), "
      f"{len(AGE):,} trades; halves split at {dt.datetime.fromtimestamp(mid, dt.timezone.utc):%m-%d %H:%M} UTC")
pc = lambda v: v / STAKE * 100
first = lambda m: (int(np.flatnonzero(m)[0]) if m.any() else None)
WINS = (5, 15, 30, 60, 120)
NAMES = (["age_s", "since_entry_s", "px_vs_fill", "peak_vs_fill", "px_vs_peak", "since_peak_s", "value_now_pct"]
         + [f"{k}_{w}s" for w in WINS for k in ("buys", "sells", "buy_sol", "sell_sol", "pressure", "price_chg", "fresh_buys",
                                                 "new_buyers", "full_exits", "big_sells_1sol")]
         + ["max_sell_30s", "max_sell_120s", "trade_rate_15_vs_60", "pressure_15_vs_60"]
         + [f"candle{c}_{k}" for c in (1, 2) for k in ("body", "upper_wick", "range", "vol_sol")]
         + ["holders_vs_entry", "top10_sold_share", "top10_full_exits", "dev_sold_share", "bundle_sold_share", "its_sold_share",
            "known_sells_since", "sold_frac_60s", "full_exit_share_60s"])
BARRIERS = ((2.0, 0.7), (1.5, 0.8))


def copy_data(c):
    """per copy: the rest (from our entry) arrays, its exits, its snapshots' measurements and outcomes"""
    o, n, e = int(d["c_off"][c]), int(d["c_n"][c]), int(d["c_entry"][c])
    sl, a, u, b, q, tk, p, v, fr, kf = (x[o:o + n] for x in (SLOT, AGE, UID, ISB, SOL, TOK, PXI, VAL, FRESH, KF))
    b = b.astype(bool); prem = float(d["c_prem"][c])
    if n - e < 3: return None
    # the holders, replayed trade by trade from the 50 biggest at the copied wallet's buy
    ho, hn = int(d["h_off"][c]), int(d["h_n"][c]); bal = dict(zip(d["ct_u"][ho:ho + hn].tolist(), d["ct_t"][ho:ho + hn].tolist()))
    bund = set(d["bu"][int(d["b_off"][c]):int(d["b_off"][c]) + int(d["b_n"][c])].tolist()); dev = int(d["c_dev"][c]); itsw = int(cw[c])
    seen = set(bal); hc = sum(1 for x in bal.values() if x > 0)
    full = np.zeros(n, bool); frac = np.full(n, np.nan); newb = np.zeros(n, bool); hca = np.zeros(n)
    t10s = np.zeros(n); devs = np.zeros(n); bunds = np.zeros(n); itss = np.zeros(n); t10full = np.zeros(n)
    top10 = set(); t10tok = devtok = bundtok = itstok = 0.0; acc = [0.0, 0.0, 0.0, 0.0, 0.0]
    for j in range(n):
        if j == e:   # at our entry: who the top 10 are, and what each group holds
            top10 = {w for w, x in heapq.nlargest(10, bal.items(), key=lambda kv: kv[1]) if x > 0}
            t10tok = sum(bal[w] for w in top10); devtok = max(0.0, bal.get(dev, 0.0)); bundtok = sum(max(0.0, bal.get(w, 0.0)) for w in bund)
            itstok = max(0.0, bal.get(itsw, 0.0))
        w, t_ = int(u[j]), float(tk[j])
        if b[j]:
            x0 = bal.get(w, 0.0); bal[w] = x0 + t_
            if x0 <= 0 and bal[w] > 0: hc += 1
            if w not in seen: newb[j] = True; seen.add(w)
        else:
            x0 = bal.get(w, 0.0); sold = min(t_, x0) if x0 > 0 else 0.0
            if x0 > 0:
                frac[j] = min(1.0, t_ / x0); full[j] = t_ >= 0.9 * x0
                bal[w] = max(0.0, x0 - t_)
                if bal[w] <= 0: hc -= 1
            if j >= e:
                if w in top10: acc[0] += sold; acc[4] += 1 if full[j] else 0
                if w == dev: acc[1] += sold
                if w in bund: acc[2] += sold
                if w == itsw: acc[3] += sold
        hca[j] = hc; t10s[j], devs[j], bunds[j], itss[j], t10full[j] = acc
    # exits on the rest (from our entry), as the screen's model computes them (trig = the next trade)
    R = slice(e, n); ar, pr_, vr, slr = a[R] - a[e] + a[e], p[R], v[R].astype(float), sl[R]; nr = n - e
    trig = lambda i: nr - 1 if i is None else min(i + 1, nr - 1)
    tm = lambda h: nr - 1 if first(ar >= h) is None else first(ar >= h)
    pk = np.maximum.accumulate(pr_); newhi = np.concatenate([[True], pk[1:] > pk[:-1]]); lasthi = np.maximum.accumulate(np.where(newhi, ar, -1e9))
    tp3i, tp5i = first(pr_ >= 3), first(pr_ >= 5); sti = first((pk >= prem) & (ar - lasthi >= 240)); t420 = tm(420)
    dec = [(tp3i, True), (sti, True), (t420 if first(ar >= 420) is not None else None, False)]
    def exec_at(i_dec, trg, dslot):
        """the sale's index for a decision at i_dec: the next trade (0) or the first trade dslot+ slots later"""
        if dslot == 0: return trig(i_dec) if trg else i_dec
        k_ = first(slr[i_dec + 1:] >= slr[i_dec] + dslot)
        return nr - 1 if k_ is None else i_dec + 1 + k_
    def std_at(dslot):
        cand = [exec_at(i, trg, dslot) for i, trg in dec if i is not None]
        return min(cand + [nr - 1])
    # Dec 1 (the owner: "in sell pressure ... not the amount of sells but the size of the sells, 1 can sell a big amount which
    # is more than 10 small sells"): today's rule counts the other wallets' sales minus buys over 60 s (from 30 s); against
    # it, the SOL they sold minus bought over 60 s, and one sale of X+ SOL; each added to the standard exit, sold 1 slot later
    oth = u[R] != itsw; br, qr = b[R], q[R]
    lo60 = np.searchsorted(ar, ar - 60, side="left"); c_s = np.concatenate([[0], np.cumsum(oth & ~br)]); c_b = np.concatenate([[0], np.cumsum(oth & br)])
    c_ns = np.concatenate([[0.0], np.cumsum(np.where(oth & ~br, qr, 0.0) - np.where(oth & br, qr, 0.0))])
    cnt = (c_s[1:] - c_s[lo60]) - (c_b[1:] - c_b[lo60]); nsol = c_ns[1:] - c_ns[lo60]; late30 = ar - ar[0] >= 30
    spv = {"count 5 (today's)": first(late30 & (cnt >= 5)), "count 10": first(late30 & (cnt >= 10))}
    for x_ in (0.5, 1.0, 2.0, 3.0, 5.0): spv[f"net {x_} SOL sold"] = first(late30 & (nsol >= x_))
    for x_ in (1.0, 2.0, 3.0): spv[f"one sale of {x_}+ SOL"] = first(late30 & oth & ~br & (qr >= x_))
    sp_idx = {k_: min(std_at(1), exec_at(i_, True, 1)) if i_ is not None else std_at(1) for k_, i_ in spv.items()}
    # snapshots at events
    sell = ~b; ia = np.arange(n)
    ev = (sell & (q >= 0.5)) | (sell & np.isin(u, list(top10 | {dev, itsw}))) | (sell & (kf > 0))
    ev[1:] |= p[1:] < 0.97 * p[:-1]
    grid = np.unique(np.concatenate([np.searchsorted(a, a[e] + np.arange(0, 120, 2)), np.searchsorted(a, a[e] + np.arange(120, 1800, 10))]))
    snaps = np.unique(np.concatenate([ia[ev & (ia >= e)], grid[(grid >= e) & (grid < n - 1)]]))
    snaps = snaps[snaps < n - 1]
    if len(snaps) > 100: snaps = np.unique(np.concatenate([snaps[ev[snaps]][:70], snaps[~ev[snaps]][:: max(1, len(snaps) // 30)]]))[:100]
    if not len(snaps): return None
    # measurements at the snapshots
    cum = lambda x: np.concatenate([[0.0], np.cumsum(x)])
    cb, cs, cbq, csq = cum(b), cum(sell), cum(np.where(b, q, 0.0)), cum(np.where(sell, q, 0.0))
    cfr, cnb, cfu, cbig = cum(b & (fr > 0)), cum(newb), cum(full & sell), cum(sell & (q >= 1))
    ckn = cum(sell & (kf > 0) & (ia >= e)); cfrac, cfn = cum(np.nan_to_num(frac)), cum(~np.isnan(frac))
    pkp = np.maximum.accumulate(np.where(ia >= e, p, 0.0)); X = []
    hent = max(1.0, hca[e])
    for i in snaps:
        ai = a[i]; row = [ai, ai - a[e], p[i] / prem, pkp[i] / prem, p[i] / pkp[i] if pkp[i] else np.nan,
                          ai - a[e + int(np.argmax(p[e:i + 1]))], pc(v[i]) if v[i] == v[i] else np.nan]
        lo = {w: int(np.searchsorted(a, ai - w, side="left")) for w in WINS}
        for w in WINS:
            l_ = lo[w]; bs, ss = cbq[i + 1] - cbq[l_], csq[i + 1] - csq[l_]
            row += [cb[i + 1] - cb[l_], cs[i + 1] - cs[l_], bs, ss, bs / max(0.01, ss), p[i] / p[l_] if p[l_] else np.nan,
                    cfr[i + 1] - cfr[l_], cnb[i + 1] - cnb[l_], cfu[i + 1] - cfu[l_], cbig[i + 1] - cbig[l_]]
        for w in (30, 120):
            sq = q[lo[w]:i + 1][sell[lo[w]:i + 1]]; row.append(float(sq.max()) if len(sq) else 0.0)
        t15, t60 = i + 1 - lo[15], i + 1 - lo[60]
        p15 = (cbq[i + 1] - cbq[lo[15]]) / max(0.01, csq[i + 1] - csq[lo[15]]); p60 = (cbq[i + 1] - cbq[lo[60]]) / max(0.01, csq[i + 1] - csq[lo[60]])
        row += [t15 / max(1.0, t60 / 4), p15 / max(0.01, p60)]
        for c_ in (1, 2):
            l0 = int(np.searchsorted(a, ai - 10 * c_, side="left")); l1 = int(np.searchsorted(a, ai - 10 * (c_ - 1), side="right")) - 1
            if l1 >= l0:
                seg = p[l0:l1 + 1]; op, cl = seg[0], seg[-1]
                row += [cl / op if op else np.nan, seg.max() / max(op, cl) if max(op, cl) else np.nan, seg.max() / seg.min() if seg.min() else np.nan,
                        float(q[l0:l1 + 1].sum())]
            else: row += [1.0, 1.0, 1.0, 0.0]
        nf = cfn[i + 1] - cfn[lo[60]]
        row += [hca[i] / hent, t10s[i] / t10tok if t10tok else np.nan, t10full[i], devs[i] / devtok if devtok else np.nan,
                bunds[i] / bundtok if bundtok else np.nan, itss[i] / itstok if itstok else np.nan, ckn[i + 1],
                (cfrac[i + 1] - cfrac[lo[60]]) / nf if nf else np.nan, (cfu[i + 1] - cfu[lo[60]]) / nf if nf else np.nan]
        X.append(row)
    # outcomes: from each snapshot, up U x before down D x (run, 2), down first (dump, 0), neither (1)
    Ys = []
    for U, D in BARRIERS:
        y = np.ones(len(snaps), np.int8)
        for k_, i in enumerate(snaps):
            f_ = p[i + 1:]; up = first(f_ >= U * p[i]); dn = first(f_ <= D * p[i])
            if up is not None and (dn is None or up < dn): y[k_] = 2
            elif dn is not None: y[k_] = 0
        Ys.append(y)
    ends = {"tp 3x": None if tp3i is None else trig(tp3i), "tp 5x": None if tp5i is None else trig(tp5i), "no tp": None}
    # how late: the sale's seconds after the peak and what it gave back from the peak (% of the stake), for an exit index
    return dict(X=np.array(X, np.float32), Y=Ys, snap=snaps - e, vr=vr, slr=slr, ar=ar, nr=nr, ends=ends, std={ds: std_at(ds) for ds in (0, 1, 2, 4)},
                sp=sp_idx)


def late_(x, i):
    """the sale at index i: seconds after the copy's best moment before it, and what it gave back from there (% of the stake)"""
    k_ = int(np.argmax(x["vr"][:i + 1])); return x["ar"][i] - x["ar"][k_], pc(x["vr"][k_] - x["vr"][i])


def exec_at_(x, i_dec, dslot):
    """the sale's index for a decision at i_dec: the next trade (0) or the first trade dslot+ slots later"""
    if dslot == 0: return min(i_dec + 1, x["nr"] - 1)
    k_ = first(x["slr"][i_dec + 1:] >= x["slr"][i_dec] + dslot)
    return x["nr"] - 1 if k_ is None else i_dec + 1 + k_


# Dec 1: the built snapshots are saved beside the paths (the build is ~30 of the run's ~35 min) and reused while the paths
# and this builder are unchanged; delete paths_built.pkl to force a rebuild
import os, pickle
BUILT = sys.argv[1].replace(".npz", "_built.pkl"); BVER = "v4.1"
CD = None
try:
    if os.path.getmtime(BUILT) > os.path.getmtime(sys.argv[1]):
        with open(BUILT, "rb") as f_:
            ver_, CD = pickle.load(f_)
        if ver_ != BVER or len(CD) != NC: CD = None
        else: print("the snapshots built before are reused (paths_built.pkl)", flush=True)
except Exception: CD = None
if CD is None:
    print("building the snapshots and the holders from the paths (about 30 minutes)...", flush=True)
    CD = [None] * NC
    for c in range(NC):
        try: CD[c] = copy_data(c)
        except Exception as ex: CD[c] = None
    try:
        with open(BUILT, "wb") as f_: pickle.dump((BVER, CD), f_, protocol=pickle.HIGHEST_PROTOCOL)
    except Exception as ex: print(f"(the built snapshots were not saved: {ex!r})")
ok = np.array([x is not None for x in CD])
# the check that the offline replay is the screen's own model: today's standard exit recomputed against the saved value
cmp = [(pc(CD[c]["vr"][CD[c]["std"][0]]), pc(d["c_std"][c])) for c in range(NC) if ok[c] and CD[c]["std"][0] < CD[c]["nr"] - 1]
match = np.mean([abs(x - y) < 0.5 for x, y in cmp]) if cmp else float("nan")
print(f"check: the standard exit replayed from the paths equals the screen's on {match:.0%} of {len(cmp):,} copies (exits inside the saved path)")


def rows_of(cs_, bi):
    Xs, Ys, Cs = [], [], []
    for c in cs_:
        Xs.append(CD[c]["X"]); Ys.append(CD[c]["Y"][bi]); Cs.append(np.full(len(CD[c]["X"]), c))
    return (np.vstack(Xs), np.concatenate(Ys), np.concatenate(Cs)) if Xs else (np.zeros((0, len(NAMES)), np.float32), np.zeros(0), np.zeros(0))


_NFIT = [0]


def fit(X, y):
    if len(y) > 1_200_000:
        k_ = np.random.default_rng(3).choice(len(y), 1_200_000, replace=False); X, y = X[k_], y[k_]
    m = HistGradientBoostingClassifier(max_iter=250, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=200, l2_regularization=1.0,
                                       early_stopping=True, validation_fraction=0.15, random_state=1)
    X = X.copy()
    for j in range(X.shape[1]):   # (a measurement empty or constant on these rows: the trees' binning fails on it; zeros, never split on)
        col = X[:, j]; v_ = col[~np.isnan(col)]
        if v_.size == 0 or np.unique(v_[:5000]).size < 2 and np.unique(v_).size < 2: X[:, j] = 0.0
    m.fit(X, y); _NFIT[0] += 1; m._sid = _NFIT[0]; return m


def score(m, X):
    pr = m.predict_proba(X); cl = list(m.classes_)
    g = lambda k_: pr[:, cl.index(k_)] if k_ in cl else 0.0
    return g(0) - g(2)


_SCORES = {}


def scores_of(m, cs_):
    """P(dump) - P(run) at every snapshot of these copies, predicted ONCE per model and copy (Dec 1: the first box run asked
    the model again for every threshold, take profit and day, hundreds of thousands of small calls)"""
    need = [c for c in cs_ if (m._sid, c) not in _SCORES]
    if need:
        X_ = np.vstack([CD[c]["X"] for c in need]); sc_ = score(m, X_); o_ = 0
        for c in need:
            k_ = len(CD[c]["X"]); _SCORES[(m._sid, c)] = sc_[o_:o_ + k_]; o_ += k_
    return {c: _SCORES[(m._sid, c)] for c in cs_}


def run(m, cs_, thr, cap, dslot=1):
    out = []; SC = scores_of(m, cs_)
    for c in cs_:
        x = CD[c]; sc = SC[c]; end = x["ends"][cap]; val = None
        for k_, i in enumerate(x["snap"]):
            if end is not None and i >= end: break
            if sc[k_] > thr: val = x["vr"][exec_at_(x, int(i), dslot)]; break
        out.append(pc(val if val is not None else x["vr"][end if end is not None else x["nr"] - 1]))
    return np.array(out)


def wo(v):
    v = np.sort(v); k_ = max(1, round(0.02 * len(v))); return v[:-k_].mean() if len(v) > k_ else float("nan")


THRS = (-0.2, 0.0, 0.1, 0.2, 0.35, 0.5)
h1 = np.flatnonzero(ok & isgood & (ct < mid)); h2 = np.flatnonzero(ok & isgood & (ct >= mid)); u2 = np.flatnonzero(ok & (unit_of >= 0) & (ct >= mid))
print(f"taught on {len(h1):,} good wallets' copies of half 1; judged on {len(h2):,} of half 2 ({len(u2)} of our units)")
if len(h1) < 50 or len(h2) < 50: sys.exit("too few copies with paths: is the screen's top list (screen_top.json) on the box? run sss all first")


def procedure(shuffle=False):
    cut = np.quantile(ct[h1], 0.7); ha, hb = h1[ct[h1] < cut], h1[ct[h1] >= cut]
    best, bv = None, -1e18
    for bi in range(len(BARRIERS)):
        X, y, _ = rows_of(ha, bi)
        if shuffle: y = np.random.default_rng(5).permutation(y)
        m = fit(X, y)
        for cap in ("tp 3x", "tp 5x", "no tp"):
            for th in THRS:
                v_ = run(m, hb, th, cap).mean()
                if v_ > bv: bv, best = v_, (bi, cap, th)
    X, y, _ = rows_of(h1, best[0])
    if shuffle: y = np.random.default_rng(5).permutation(y)
    return fit(X, y), best


# 11. SELLERS AT A NEW ALL-TIME HIGH (Dec 1; the owner: "i think when a coin reaches all time high ppl start selling"): sell when,
# within W s of the coin's latest new high (its peak since our buy, at A x our fill or more), the other wallets have sold X SOL
# more than they bought, or K more sales than buys, since that high; added to the standard exit (the earlier wins), the sale
# one slot after the decision. Every setting fixed before the run; the pick on half 1 (the good wallets' copies), half 2 per
# unit. `d4_paths.py paths.npz ath` runs this alone, in minutes (no model).
# (the owner: "you have excluded timers correct?") each rule also with NO TIMER (tp 3x and the stall as the only backstops,
# to ~30 min) and ALONE (nothing else: held until the rule fires or ~30 min); and its sale at the very next trade (faster
# than a bot can be: an upper bound) besides one slot after the deciding trade
BASES = ("standard (tp 3x, 420 s, stall 240)", "no timer (tp 3x, stall 240)", "the rule alone (no tp, no timer, no stall)")


def ath_exits(c, rules, dslot=1):
    o, n, e = int(d["c_off"][c]), int(d["c_n"][c]), int(d["c_entry"][c]); x = CD[c]
    a, b_, q, p, u = AGE[o + e:o + n], ISB[o + e:o + n].astype(bool), SOL[o + e:o + n], PXI[o + e:o + n], UID[o + e:o + n]
    prem = float(d["c_prem"][c]); oth = u != int(cw[c]); nr = len(a)
    pk = np.maximum.accumulate(p); newhi = np.concatenate([[True], pk[1:] > pk[:-1]]); ia = np.arange(nr)
    h = np.maximum.accumulate(np.where(newhi, ia, 0))
    C = np.concatenate([[0.0], np.cumsum(np.where(oth & ~b_, q, 0.0) - np.where(oth & b_, q, 0.0))])
    K = np.concatenate([[0], np.cumsum((oth & ~b_).astype(int) - (oth & b_).astype(int))])
    net = C[ia + 1] - C[h + 1]; cnt = K[ia + 1] - K[h + 1]; since = a - a[h]; out = []
    lasthi = np.maximum.accumulate(np.where(newhi, a, -1e9)); tp3 = first(p >= 3); stl = first((pk >= prem) & (a - lasthi >= 240))
    bk = [x["std"][dslot], min([exec_at_(x, i_, dslot) for i_ in (tp3, stl) if i_ is not None] + [nr - 1]), nr - 1]
    for W, kind, X, A in rules:
        cond = (since <= W) & (pk / prem >= A) & ((net >= X) if kind == "sol" else (cnt >= X)) & (ia > h)
        i = first(cond); ri = exec_at_(x, i, dslot) if i is not None else None
        out += [pc(x["vr"][min(ri, b0) if ri is not None else b0]) for b0 in bk]
    return out


RULES = [(W, kind, X, A) for W in (10, 30, 60) for kind, Xs in (("sol", (0.5, 1.0, 2.0)), ("count", (3, 5, 10))) for X in Xs
         for A in (1.0, 1.3, 1.5, 2.0)]
if len(sys.argv) > 2 and sys.argv[2] == "ath":
    print(f"\n11. SELLERS AT A NEW ALL-TIME HIGH ({len(RULES)} rules x {len(BASES)} backstops: {'; '.join(BASES)}; checked at every trade, "
          f"the sale one slot after the deciding trade; % a copy, without the best 2%):")
    R1 = np.array([ath_exits(c, RULES) for c in h1]); R2 = np.array([ath_exits(c, RULES) for c in h2]); RU = np.array([ath_exits(c, RULES) for c in u2])
    RULES_ = [(r, b0) for r in RULES for b0 in range(len(BASES))]
    s1_ = np.array([pc(CD[c]["vr"][CD[c]["std"][1]]) for c in h1]); s2_ = np.array([pc(CD[c]["vr"][CD[c]["std"][1]]) for c in h2])
    su_ = np.array([pc(CD[c]["vr"][CD[c]["std"][1]]) for c in u2])
    lab_ = lambda rb: (f"within {rb[0][0]:2d} s of a new high at {rb[0][3]}x+: {'net ' + str(rb[0][2]) + ' SOL sold' if rb[0][1] == 'sol' else str(rb[0][2]) + ' more sales than buys'}"
                       + ["", ", no timer", ", ALONE"][rb[1]])
    print(f"   {'the standard alone':68s} half 1 {s1_.mean():+6.1f} ({wo(s1_):+6.1f}) | half 2 {s2_.mean():+6.1f} ({wo(s2_):+6.1f}) | our units {su_.mean():+6.1f}")
    for j in np.argsort(-R1.mean(0))[:15]:
        print(f"   {lab_(RULES_[j]):68s} half 1 {R1[:, j].mean():+6.1f} ({wo(R1[:, j]):+6.1f}) | half 2 {R2[:, j].mean():+6.1f} ({wo(R2[:, j]):+6.1f}) | our units {RU[:, j].mean():+6.1f}")
    jb = int(np.argmax(R1.mean(0)))
    for b0 in range(len(BASES)):   # the best rule of each backstop, picked on half 1
        jj = max((j for j in range(len(RULES_)) if RULES_[j][1] == b0), key=lambda j: R1[:, j].mean())
        print(f"   best with backstop '{BASES[b0]}' on half 1: {lab_(RULES_[jj])}: half 2 {R2[:, jj].mean():+.1f} ({wo(R2[:, jj]):+.1f}), our units {RU[:, jj].mean():+.1f}")
    print(f"   the pick on half 1: {lab_(RULES_[jb])}: half 2 {R2[:, jb].mean():+.1f} ({wo(R2[:, jb]):+.1f}) against the standard {s2_.mean():+.1f} ({wo(s2_):+.1f}); "
          f"better on {sum(1 for x_ in sorted(set(day[h2])) if R2[day[h2] == x_, jb].mean() > s2_[day[h2] == x_].mean())} of {len(set(day[h2]))} days; "
          f"rules better than the standard on half 2: {int((R2.mean(0) > s2_.mean()).sum())} of {len(RULES_)}")
    own_u = np.array([pc(d["c_w4"][c]) if UX[unit_of[c]] == "w4" else su_[k_] for k_, c in enumerate(u2)])
    print("   our units by day, stakes (the pick / their own exits): " + "  ".join(
        f"{x} {RU[day[u2] == x, jb].sum() / 100:+.1f}/{own_u[day[u2] == x].sum() / 100:+.1f} ({int((day[u2] == x).sum())})" for x in sorted(set(day[u2]))))
    r0 = np.array([ath_exits(c, [RULES_[jb][0]], dslot=0)[RULES_[jb][1]] for c in h2])
    print(f"   the same pick with its sale at the very next trade (faster than a bot can be): half 2 {r0.mean():+.1f} ({wo(r0):+.1f})")
    print("   our units one by one, half 2 (the half-1 pick against each unit's own exit):")
    for i_, un in enumerate(UN):
        cc = [k_ for k_, c in enumerate(u2) if unit_of[c] == i_]
        if len(cc) < 5: continue
        own = pc(d["c_w4"][u2[cc]]) if UX[i_] == "w4" else su_[cc]
        print(f"   {un:4s} {len(cc):4d} copies: the rule {RU[cc, jb].mean():+6.1f}% (w/o 2% {wo(RU[cc, jb]):+6.1f}), its own ({UX[i_]}) {own.mean():+6.1f}% (w/o 2% {wo(own):+6.1f})")
    sys.exit()

m, (bi, cap, thr) = procedure()
mine = run(m, h2, thr, cap); std2 = np.array([pc(CD[c]["vr"][CD[c]["std"][1]]) for c in h2]); w42 = pc(d["c_w4"][h2])
print(f"\n1. HALF 2, the good wallets' copies (chosen inside half 1: barriers {BARRIERS[bi][0]}x / {BARRIERS[bi][1]}x, {cap}, "
      f"threshold {thr}; every sale 1 slot after its decision), % a copy (without the best 2%):")
for lab, v_ in (("the run-or-dump exit", mine), ("today's standard, its sale 1 slot later", std2), ("wallet 4's (as the screen counts it)", w42)):
    print(f"   {lab:44s} {v_.mean():+7.1f}  ({wo(v_):+7.1f})")
dd = sorted(set(day[h2]))
print("   by day (model / standard): " + "  ".join(f"{x} {mine[day[h2] == x].mean():+.0f}/{std2[day[h2] == x].mean():+.0f} ({int((day[h2] == x).sum())})" for x in dd))
print(f"   the model beats the standard on {sum(1 for x in dd if mine[day[h2] == x].mean() > std2[day[h2] == x].mean())} of {len(dd)} days")

# Dec 1: `d4_paths.py paths.npz hybrid` skips 2-8 (printed by the full run) and checks the hybrid (9, 10) only
HYB = len(sys.argv) > 2 and sys.argv[2] == "hybrid"
if not HYB:
    ms, (bs_, cs_, ts_) = procedure(shuffle=True); sh = run(ms, h2, ts_, cs_)
    print(f"\n2. LUCK CHECK: the same procedure on shuffled outcomes: {sh.mean():+.1f}% a copy ({wo(sh):+.1f}); the real model "
          f"{mine.mean() - sh.mean():+.1f} points over it ({wo(mine) - wo(sh):+.1f} without the best 2%)")

    print("\n3. WALK-FORWARD by day (a model taught on the good wallets' copies of the days before only):")
    wins = 0; nd = 0
    for x in sorted(set(day[ok & isgood]))[2:]:
        trc = np.flatnonzero(ok & isgood & (day < x)); tec = np.flatnonzero(ok & isgood & (day == x))
        if len(trc) < 100 or len(tec) < 20: continue
        X, y, _ = rows_of(trc, bi); mm = fit(X, y); v_ = run(mm, tec, thr, cap); s_ = np.array([pc(CD[c]["vr"][CD[c]["std"][1]]) for c in tec])
        nd += 1; wins += v_.mean() > s_.mean()
        print(f"   {x}: model {v_.mean():+6.1f}  standard {s_.mean():+6.1f}  ({len(tec)} copies)")
    print(f"   the model beats the standard on {wins} of {nd} days")

    print("\n4. OUR UNITS on half 2, the model against each unit's own exit:")
    mu_all, own_all = [], []
    for i_, un in enumerate(UN):
        cc = u2[unit_of[u2] == i_]
        if len(cc) < 5: continue
        v_ = run(m, cc, thr, cap); own = pc(d["c_w4"][cc]) if UX[i_] == "w4" else np.array([pc(CD[c]["vr"][CD[c]["std"][1]]) for c in cc])
        mu_all += list(v_); own_all += list(own)
        print(f"   {un:4s} {len(cc):4d} copies: the model {v_.mean():+6.1f}% (w/o 2% {wo(v_):+6.1f}), its own ({UX[i_]}) {own.mean():+6.1f}% (w/o 2% {wo(own):+6.1f})")
    if mu_all:
        print(f"   all our units: the model {np.mean(mu_all):+.1f}% (w/o 2% {wo(np.array(mu_all)):+.1f}), their own {np.mean(own_all):+.1f}% (w/o 2% {wo(np.array(own_all)):+.1f})")

    print("\n5. HOW LATE THE STANDARD EXIT DECIDES (half 2, good wallets' copies): its sale against the copy's best moment before it")
    lt = np.array([late_(CD[c], CD[c]["std"][1]) for c in h2])
    print(f"   it sells a median {np.median(lt[:, 0]):.0f} s after the copy's peak, giving back a mean {lt[:, 1].mean():.1f}% of the stake from that peak "
          f"(median {np.median(lt[:, 1]):.1f}%)")
    print("   WHAT EACH SLOT OF DELAY COSTS (the same decisions, the sale landing later):")
    for ds in (0, 1, 2, 4):
        v_ = np.array([pc(CD[c]["vr"][CD[c]["std"][ds]]) for c in h2]); vm = run(m, h2, thr, cap, dslot=ds)
        print(f"   {ds} slot{'s' if ds != 1 else ''} after the decision{' (the next trade)' if ds == 0 else ''}: standard {v_.mean():+6.1f}%, the model {vm.mean():+6.1f}%")

    X2, y2, _ = rows_of(h2, bi); sub = np.random.default_rng(9).choice(len(y2), min(60000, len(y2)), replace=False)
    pi = permutation_importance(m, X2[sub], y2[sub], n_repeats=3, random_state=4, scoring="neg_log_loss")
    print("\n6. WHAT THE MODEL LEANS ON (half 2), each with the share of snapshots that dumped first at its five levels (edges from half 1):")
    X1, y1, _ = rows_of(h1, bi)
    for j in np.argsort(-pi.importances_mean)[:15]:
        col1, col2 = X1[:, j], X2[:, j]; ok1 = ~np.isnan(col1)
        e_ = np.unique(np.quantile(col1[ok1], [.2, .4, .6, .8])) if ok1.sum() > 50 else np.array([])
        g = np.searchsorted(e_, col2, side="right"); ok2 = ~np.isnan(col2)
        cells = [f"{(y2[ok2 & (g == k)] == 0).mean():4.0%}" if (ok2 & (g == k)).sum() >= 100 else "   -" for k in range(len(e_) + 1)]
        print(f"   {NAMES[j]:24s} {pi.importances_mean[j]:+.4f}   edges {'/'.join(f'{v:.3g}' for v in e_):>30s}   dumped first: " + " ".join(cells))

    print(f"\n7. A RULE A PERSON CAN READ: a 3-level tree for 'it dumps {BARRIERS[bi][1]}x before it runs {BARRIERS[bi][0]}x', taught on half 1; "
          "each leaf with its share on half 2")
    okr = ~np.isnan(X1).any(axis=1)
    tree = DecisionTreeClassifier(max_depth=3, min_samples_leaf=500, random_state=1).fit(np.nan_to_num(X1, nan=-1), (y1 == 0).astype(int))
    print("   " + export_text(tree, feature_names=NAMES, decimals=3).replace("\n", "\n   "))
    lv1, lv2 = tree.apply(np.nan_to_num(X1, nan=-1)), tree.apply(np.nan_to_num(X2, nan=-1))
    for leaf in sorted(set(lv1)):
        a1, a2 = (y1[lv1 == leaf] == 0), (y2[lv2 == leaf] == 0)
        print(f"   leaf {leaf}: dumped first {a1.mean():.0%} of {a1.size} on half 1, {a2.mean() if a2.size else float('nan'):.0%} of {a2.size} on half 2")
    print(f"   (all snapshots: dumped first {(y1 == 0).mean():.0%} on half 1, {(y2 == 0).mean():.0%} on half 2)")
    print("\n8. SELL PRESSURE BY COUNT OR BY SIZE (added to the standard exit; % a copy, half 1 | half 2, without the best 2%; the "
          "good wallets' copies, then our units):")
    spk = list(CD[h1[0]]["sp"].keys()); g1, g2 = h1, h2
    base = {lab: (np.array([pc(CD[c]["vr"][CD[c]["std"][1]]) for c in cs_]) ) for lab, cs_ in (("h1", g1), ("h2", g2), ("u2", u2))}
    print(f"   {'standard alone':26s} {base['h1'].mean():+6.1f} ({wo(base['h1']):+6.1f}) | {base['h2'].mean():+6.1f} ({wo(base['h2']):+6.1f})   units {base['u2'].mean():+6.1f} ({wo(base['u2']):+6.1f})")
    bestk, bestv = None, -1e18
    for k_ in spk:
        v1 = np.array([pc(CD[c]["vr"][CD[c]["sp"][k_]]) for c in g1]); v2 = np.array([pc(CD[c]["vr"][CD[c]["sp"][k_]]) for c in g2])
        vu = np.array([pc(CD[c]["vr"][CD[c]["sp"][k_]]) for c in u2]) if len(u2) else np.zeros(0)
        if v1.mean() > bestv: bestv, bestk = v1.mean(), k_
        print(f"   {k_:26s} {v1.mean():+6.1f} ({wo(v1):+6.1f}) | {v2.mean():+6.1f} ({wo(v2):+6.1f})   units {vu.mean() if len(vu) else float('nan'):+6.1f} ({wo(vu) if len(vu) else float('nan'):+6.1f})")
    print(f"   the pick on half 1: {bestk}")
    # the units that run a sell-pressure rule today (qqq and nnn: 5 in 60 s from 30 s; ttt and hhh's SOL coins: 10 in 120 s) and
    # every other unit, half 2, today's count against the sizes (each added to the standard exit here, the same for all)
    print("   our units one by one, half 2 (standard + count 5 / + net 1, 2, 3 SOL sold / + one sale of 2+ SOL):")
    for i_, un in enumerate(UN):
        cc = u2[unit_of[u2] == i_]
        if len(cc) < 5: continue
        cells = [np.mean([pc(CD[c]["vr"][CD[c]["sp"][k_]]) for c in cc]) for k_ in ("count 5 (today's)", "net 1.0 SOL sold", "net 2.0 SOL sold", "net 3.0 SOL sold", "one sale of 2.0+ SOL")]
        print(f"   {un:4s} {len(cc):4d} copies: " + " / ".join(f"{v_:+6.1f}" for v_ in cells) + f"   (standard alone {np.mean([pc(CD[c]['vr'][CD[c]['std'][1]]) for c in cc]):+6.1f})")
# 9. THE HYBRID (Dec 1, after the first full run: the model cut the losers on 7 of 8 days but sold our best wallets' runners
# early, xxx / nnn / kkk / rrr): the model may only cut a copy that has NOT yet reached A x our fill (its peak so far); once a
# copy has reached A, it is the standard exit's. A and the threshold picked on half 1 (the good wallets' copies), half 2 per unit.
PKI = NAMES.index("peak_vs_fill")


def hybrid(m, cs_, thr, A, dslot=1):
    out = []; SC = scores_of(m, cs_)
    for c in cs_:
        x = CD[c]; sc = SC[c]; std_i = x["std"][dslot]; cut = None
        for k_, i in enumerate(x["snap"]):
            if i >= std_i: break
            if x["X"][k_, PKI] >= A: break          # it has taken off: the standard exit's from here
            if sc[k_] > thr: cut = exec_at_(x, int(i), dslot); break
        out.append(pc(x["vr"][min(cut, std_i) if cut is not None else std_i]))
    return np.array(out)


grid = [(A, th) for A in (1.1, 1.2, 1.5, 2.0) for th in (0.0, 0.2, 0.35, 0.5, 0.65)]
bestA, bestth = max(grid, key=lambda g_: hybrid(m, h1, g_[1], g_[0]).mean())
print(f"\n9. THE HYBRID: the model may only cut a copy that has not yet reached A x our fill; after that the standard exit "
      f"(picked on half 1: A = {bestA}x, threshold {bestth}); half 2, % a copy (without the best 2%):")
hy2 = hybrid(m, h2, bestth, bestA)
print(f"   good wallets' copies: the hybrid {hy2.mean():+.1f} ({wo(hy2):+.1f}), the standard {std2.mean():+.1f} ({wo(std2):+.1f}), "
      f"the model alone {mine.mean():+.1f} ({wo(mine):+.1f}); the hybrid beats the standard on "
      f"{sum(1 for x in dd if hy2[day[h2] == x].mean() > std2[day[h2] == x].mean())} of {len(dd)} days")
hu, ou_ = [], []
for i_, un in enumerate(UN):
    cc = u2[unit_of[u2] == i_]
    if len(cc) < 5: continue
    v_ = hybrid(m, cc, bestth, bestA); own = pc(d["c_w4"][cc]) if UX[i_] == "w4" else np.array([pc(CD[c]["vr"][CD[c]["std"][1]]) for c in cc])
    hu += list(v_); ou_ += list(own)
    print(f"   {un:4s} {len(cc):4d} copies: the hybrid {v_.mean():+6.1f}% (w/o 2% {wo(v_):+6.1f}), its own ({UX[i_]}) {own.mean():+6.1f}% (w/o 2% {wo(own):+6.1f})")
if hu:
    print(f"   all our units: the hybrid {np.mean(hu):+.1f}% (w/o 2% {wo(np.array(hu)):+.1f}), their own {np.mean(ou_):+.1f}% (w/o 2% {wo(np.array(ou_)):+.1f})")
    # (the owner: "if the new additions were today, would we have lost less?") our units' copies by day: the hybrid against
    # each unit's own exit, in stakes (each copy one stake)
    hyu = hybrid(m, u2, bestth, bestA)
    own_u = np.array([pc(d["c_w4"][c]) if UX[unit_of[c]] == "w4" else pc(CD[c]["vr"][CD[c]["std"][1]]) for c in u2])
    print("   our units by day, stakes (the hybrid / their own exits): " + "  ".join(
        f"{x} {hyu[day[u2] == x].sum() / 100:+.1f}/{own_u[day[u2] == x].sum() / 100:+.1f} ({int((day[u2] == x).sum())})" for x in sorted(set(day[u2]))))
print("   every A and threshold on half 2, all our units (the pick marked *):")
for A in (1.1, 1.2, 1.5, 2.0):
    print("   " + f"A {A}x: " + "  ".join(f"thr {th}: {hybrid(m, u2, th, A).mean():+5.1f}{'*' if (A, th) == (bestA, bestth) else ' '}" for th in (0.0, 0.2, 0.35, 0.5, 0.65)))

# 10. THE HYBRID'S CHECKS (Dec 1): speed (its sale 0 / 1 / 2 / 4 slots after the decision), walk-forward by day (a model taught
# on the days before only, A and the threshold as picked), and luck (the same hybrid on the model taught on shuffled outcomes)
print(f"\n10. THE HYBRID'S CHECKS (A = {bestA}x, threshold {bestth}):")
print("   speed, half 2 (good wallets' copies | our units): the hybrid against the standard, the sale N slots after the decision")
for ds in (0, 1, 2, 4):
    hg = hybrid(m, h2, bestth, bestA, ds); sg = np.array([pc(CD[c]["vr"][CD[c]["std"][ds]]) for c in h2])
    hu_ = hybrid(m, u2, bestth, bestA, ds); su_ = np.array([pc(CD[c]["vr"][CD[c]["std"][ds]]) for c in u2])
    print(f"   {ds} slot{'s' if ds != 1 else ' '}: good wallets hybrid {hg.mean():+5.1f} ({wo(hg):+5.1f}) standard {sg.mean():+5.1f} ({wo(sg):+5.1f})"
          f" | units hybrid {hu_.mean():+5.1f} standard {su_.mean():+5.1f}")
print("   walk-forward by day (good wallets' copies; a model taught on the days before only):")
wfw = 0; wfn = 0; wfh, wfs = [], []
for x in sorted(set(day[ok & isgood]))[2:]:
    trc = np.flatnonzero(ok & isgood & (day < x)); tec = np.flatnonzero(ok & isgood & (day == x))
    if len(trc) < 100 or len(tec) < 20: continue
    X_, y_, _ = rows_of(trc, bi); mm = fit(X_, y_); v_ = hybrid(mm, tec, bestth, bestA); s_ = np.array([pc(CD[c]["vr"][CD[c]["std"][1]]) for c in tec])
    wfn += 1; wfw += v_.mean() > s_.mean(); wfh += list(v_); wfs += list(s_)
    print(f"   {x}: hybrid {v_.mean():+6.1f}  standard {s_.mean():+6.1f}  ({len(tec)} copies)")
print(f"   the hybrid beats the standard on {wfw} of {wfn} days; all those days: {np.mean(wfh):+.1f} (w/o 2% {wo(np.array(wfh)):+.1f}) against "
      f"{np.mean(wfs):+.1f} ({wo(np.array(wfs)):+.1f})")
X_, y_, _ = rows_of(h1, bi); ysh = np.random.default_rng(5).permutation(y_); msh = fit(X_, ysh)
hs_ = hybrid(msh, h2, bestth, bestA); hr_ = hybrid(m, h2, bestth, bestA)
print(f"   luck: the same hybrid on a model taught on shuffled outcomes {hs_.mean():+.1f} ({wo(hs_):+.1f}) against the real {hr_.mean():+.1f} "
      f"({wo(hr_):+.1f}), half 2")

print("\nREAD IT: worth building only if 1 beats the standard with and without the best 2%, on most days, 3 (walk-forward) too, far "
      "over 2 (shuffled), and 4 holds for our units. 5 says how late today's exit is and what speed is worth; 6 and 7 say what "
      "the chart shows before a dump.")
