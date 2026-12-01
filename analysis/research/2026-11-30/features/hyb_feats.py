# hyb_feats.py: the hybrid exit's measurements, ONE copy of the code for the test and the live helper (Dec 1).
# d4_paths.py's copy_data() computed these offline; `rugsnipe-hybrid` (the box's helper that sells live) computes them
# here, and check_parity.py proves the two give the same numbers on the saved paths, so the live model sees what it was
# taught on. The arrays are a copy's path from the copied wallet's buy (index 0): a = seconds since its buy, b = buy, q =
# SOL, tk = tokens, p = price over its price, v = our copy's value if sold there (SOL at a 0.5 stake), fr = a fresh trader,
# kf = a known / good wallet, u = the trader (any number, compared only); e = the first index after its slot (our entry).
import heapq
import numpy as np

WINS = (5, 15, 30, 60, 120)
NAMES = (["age_s", "since_entry_s", "px_vs_fill", "peak_vs_fill", "px_vs_peak", "since_peak_s", "value_now_pct"]
         + [f"{k}_{w}s" for w in WINS for k in ("buys", "sells", "buy_sol", "sell_sol", "pressure", "price_chg", "fresh_buys",
                                                 "new_buyers", "full_exits", "big_sells_1sol")]
         + ["max_sell_30s", "max_sell_120s", "trade_rate_15_vs_60", "pressure_15_vs_60"]
         + [f"candle{c}_{k}" for c in (1, 2) for k in ("body", "upper_wick", "range", "vol_sol")]
         + ["holders_vs_entry", "top10_sold_share", "top10_full_exits", "dev_sold_share", "bundle_sold_share", "its_sold_share",
            "known_sells_since", "sold_frac_60s", "full_exit_share_60s"])
STAKE = 0.5
pc = lambda v: v / STAKE * 100


def replay(u, b, tk, e, bal0, bund, dev, itsw):
    """the holders, replayed trade by trade from the 50 biggest at the copied wallet's buy (bal0: trader -> tokens)"""
    n = len(u); bal = dict(bal0)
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
    return dict(full=full, frac=frac, newb=newb, hca=hca, t10s=t10s, devs=devs, bunds=bunds, itss=itss, t10full=t10full,
                top10=top10, t10tok=t10tok, devtok=devtok, bundtok=bundtok, itstok=itstok)


def events(a, b, q, p, kf, u, e, rp, dev, itsw):
    """the snapshot moments after our entry: a sale of 0.5+ SOL, a sale by a top-10 holder at our entry / the creator / the
    copied wallet / a known wallet, a 3%+ one-trade drop; and the grid (the first trade at or after every 2 s for 2 min, 10 s
    after)"""
    n = len(a); sell = ~b; ia = np.arange(n)
    ev = (sell & (q >= 0.5)) | (sell & np.isin(u, list(rp["top10"] | {dev, itsw}))) | (sell & (kf > 0))
    ev[1:] |= p[1:] < 0.97 * p[:-1]
    grid = np.unique(np.concatenate([np.searchsorted(a, a[e] + np.arange(0, 120, 2)), np.searchsorted(a, a[e] + np.arange(120, 1800, 10))]))
    return ev, grid


def prepare(a, b, q, p, fr, kf, e, rp):
    """the running sums every measurement reads"""
    n = len(a); sell = ~b; ia = np.arange(n)
    cum = lambda x: np.concatenate([[0.0], np.cumsum(x)])
    return dict(sell=sell, cb=cum(b), cs=cum(sell), cbq=cum(np.where(b, q, 0.0)), csq=cum(np.where(sell, q, 0.0)),
                cfr=cum(b & (fr > 0)), cnb=cum(rp["newb"]), cfu=cum(rp["full"] & sell), cbig=cum(sell & (q >= 1)),
                ckn=cum(sell & (kf > 0) & (ia >= e)), cfrac=cum(np.nan_to_num(rp["frac"])), cfn=cum(~np.isnan(rp["frac"])),
                pkp=np.maximum.accumulate(np.where(ia >= e, p, 0.0)), hent=max(1.0, rp["hca"][e]))


def row_at(i, a, q, p, v, e, prem, rp, cs_):
    """the ~90 measurements at trade i (only trades up to i are read)"""
    cb, cs, cbq, csq, cfr, cnb, cfu, cbig = (cs_[k] for k in ("cb", "cs", "cbq", "csq", "cfr", "cnb", "cfu", "cbig"))
    ckn, cfrac, cfn, pkp, sell = cs_["ckn"], cs_["cfrac"], cs_["cfn"], cs_["pkp"], cs_["sell"]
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
    hca, t10s, t10full, devs, bunds, itss = (rp[k] for k in ("hca", "t10s", "t10full", "devs", "bunds", "itss"))
    row += [hca[i] / cs_["hent"], t10s[i] / rp["t10tok"] if rp["t10tok"] else np.nan, t10full[i], devs[i] / rp["devtok"] if rp["devtok"] else np.nan,
            bunds[i] / rp["bundtok"] if rp["bundtok"] else np.nan, itss[i] / rp["itstok"] if rp["itstok"] else np.nan, ckn[i + 1],
            (cfrac[i + 1] - cfrac[lo[60]]) / nf if nf else np.nan, (cfu[i + 1] - cfu[lo[60]]) / nf if nf else np.nan]
    return row
