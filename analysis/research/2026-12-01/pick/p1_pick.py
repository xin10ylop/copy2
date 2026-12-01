#!/usr/bin/env python3
# p1_pick.py: how should the portfolio of copied wallets be picked? (Dec 1; the owner, after a -5 SOL day: "you are not knowing
# how to pick our portfolio of wallets, should we pick everyday? every morning? test that")
#
# Today the units are picked once on a screen of the whole tape and kept until they are plainly bad. The test: EVERY MORNING
# (00:00 UTC), or every 2nd / 3rd morning, or once, pick the K best wallets using ONLY the days before (the last L days), then
# score their copies on the next day(s), which the pick never saw. Every variant below was fixed before any result:
#   look back L = 1, 2, 3, 5 days | re-pick every 1, 2, 3 days, or once (the first morning) | K = 5, 10, 20 wallets
#   rank by: mean % a copy | mean without its best copy | stakes made a day (mean x copies a day: a busy good wallet first)
#   a wallet's day stop (the owner: "we shouldnt pick on their bad day"): none, or skip a picked wallet's later copies that
#   UTC day once its copies closed so far that day are -1 / -2 stakes (a copy counts as closed 600 s after its buy)
#   a wallet qualifies only with 2+ copies a day in the window, positive without its best copy, positive on half its days
#   (L >= 2), not a launch bundle (half its copies in the coin's create slot), not a speed trader (median sale under 20 s)
# Each copy is one stake with the standard exit (tp 3x, 420 s, stall 240) at our fill (the end of its own slot, as the
# screen). The reference lines: every qualifying wallet (no pick), our running units' wallets (as they are now), and a
# random K of the qualifying wallets (the same count, 20 draws: what picking is worth over luck).
# THE META-TEST: the variant that did best on the first half of the scored days, scored on the second half; a variant is only
# worth using if it beats our units and the random pick there too.
#   python3 p1_pick.py copies.npz        (copies.npz: `sss pick` saves every copy of the tape once)
import collections, datetime as dt, itertools, sys
import numpy as np

d = np.load(sys.argv[1], allow_pickle=False)
W, T, V, CS, HOLD = d["wallet"], d["t"], d["std"], d["cslot"], d["hold"]
NAMES = list(d["names"]); OURS = set(d["ours"].tolist())
DAY = (T // 86400).astype(np.int64); days = sorted(set(DAY.tolist()))
lab = lambda dd: dt.datetime.fromtimestamp(dd * 86400, dt.timezone.utc).strftime("%m-%d")
# per wallet: launch bundle / speed trader flags over the whole tape (a style, not a result)
nw = len(NAMES)
bund = np.bincount(W, weights=CS.astype(float), minlength=nw) / np.maximum(1, np.bincount(W, minlength=nw)) >= 0.5
med_hold = np.full(nw, np.inf)
order = np.argsort(W, kind="stable"); ws, starts = np.unique(W[order], return_index=True); ends = np.r_[starts[1:], len(order)]
for w, a, b in zip(ws, starts, ends):
    hh = HOLD[order[a:b]]; hh = hh[hh < 9e8]
    if len(hh): med_hold[w] = np.median(hh)
style_ok = ~bund & (med_hold >= 20)
print(f"the portfolio test: {len(V):,} copies of {nw:,} wallets, days {lab(days[0])} to {lab(days[-1])} (UTC); "
      f"{int(style_ok.sum()):,} wallets are neither launch bundles nor speed traders; our units' wallets: {len(OURS & set(range(nw)))}")
by_day = {dd: np.flatnonzero(DAY == dd)[np.argsort(T[DAY == dd], kind="stable")] for dd in days}


def day_sel(dd, pick, stop):
    """the picked wallets' copies on day dd, without those after a wallet's day stop"""
    idx = by_day[dd]; sel = idx[np.isin(W[idx], list(pick))] if pick else idx[:0]
    if stop is None or not len(sel): return sel
    keep = []; done = collections.defaultdict(list); out_ = set()
    for i in sel:
        w = W[i]
        if w in out_: continue
        if sum(V[j] for j in done[w] if T[j] + 600 <= T[i]) / 100 <= -stop: out_.add(w); continue
        keep.append(i); done[w].append(i)
    return np.array(keep, dtype=np.int64)


_SC = {}


def scores(idx, L, rank):
    """per qualifying wallet in the window idx: the rank score (cached: the same window and rank recur in many variants)"""
    key = (int(idx[0]) if len(idx) else -1, len(idx), L, rank)
    if key not in _SC: _SC[key] = _scores(idx, L, rank)
    return _SC[key]


def _scores(idx, L, rank):
    w, v, dy = W[idx], V[idx], DAY[idx]
    out = {}
    order_ = np.argsort(w, kind="stable"); ws_, st_ = np.unique(w[order_], return_index=True); en_ = np.r_[st_[1:], len(order_)]
    for wid, a, b in zip(ws_, st_, en_):
        if not style_ok[wid]: continue
        vv = v[order_[a:b]]; n = len(vv)
        if n < 2 * L: continue
        s_ = np.sort(vv); wo1 = s_[:-1].mean() if n > 1 else -1e9
        if wo1 <= 0: continue
        if L >= 2:
            dd_ = dy[order_[a:b]]; per = [vv[dd_ == x].mean() for x in set(dd_.tolist())]
            if sum(1 for p in per if p > 0) < len(per) / 2: continue
        out[wid] = {"mean": vv.mean(), "wo1": wo1, "stakes": vv.mean() * n / L}[rank]
    return out


def run_variant(L, every, K, rank, score_days, stop=None):
    """the picked wallets' copies on each scored day: (day, % a copy, stakes, copies)"""
    res = []; pick = None; last = None
    for k_, dd in enumerate(score_days):
        if pick is None or (every != "once" and (dd - last) >= every):
            win = np.flatnonzero((DAY >= dd - L) & (DAY < dd))
            sc = scores(win, L, rank); pick = set(sorted(sc, key=sc.get, reverse=True)[:K]); last = dd
        sel = day_sel(dd, pick, stop)
        res.append((dd, V[sel].mean() if len(sel) else 0.0, V[sel].sum() / 100, len(sel)))
    return res


def summary(res):
    pcts = [r[1] for r in res if r[3]]; st = sum(r[2] for r in res); n = sum(r[3] for r in res)
    up = sum(1 for r in res if r[3] and r[2] > 0)
    return st, (st * 100 / n if n else float("nan")), n, up, len(res)


score_days = [dd for dd in days if dd - days[0] >= 2]   # the first two days are only look-back
half = len(score_days) // 2; S1, S2 = score_days[:half], score_days[half:]
print(f"scored days: {', '.join(lab(x) for x in score_days)}; the meta-test picks on {', '.join(lab(x) for x in S1)} and scores on "
      f"{', '.join(lab(x) for x in S2)}")

# reference lines
def fixed_set(ws_set, sdays, stop=None):
    return [(dd, V[i_].mean() if len(i_) else 0.0, V[i_].sum() / 100, len(i_)) for dd in sdays for i_ in [day_sel(dd, ws_set, stop)]]
everyone = set(np.flatnonzero(style_ok).tolist())
refs = {"every qualifying wallet (no pick)": fixed_set(everyone, score_days), "our running units' wallets": fixed_set(OURS, score_days),
        "our units, a wallet's day stop at -1 stake": fixed_set(OURS, score_days, 1.0), "our units, a wallet's day stop at -2 stakes": fixed_set(OURS, score_days, 2.0)}
print("\nREFERENCE (stakes made over the scored days, % a copy, copies, days up):")
for k_, r_ in refs.items():
    st, pc, n, up, nd = summary(r_)
    print(f"   {k_:40s} {st:+9.2f} stakes  {pc:+6.1f}% a copy  {n:7,} copies  up {up} of {nd} days   by day: "
          + "  ".join(f"{lab(x[0])} {x[2]:+.1f}" for x in r_))

VARS = list(itertools.product((1, 2, 3, 5), (1, 2, 3, "once"), (5, 10, 20), ("mean", "wo1", "stakes"), (None, 1.0, 2.0)))
print(f"\nTHE VARIANTS ({len(VARS)}), all scored days | first half | second half (stakes, % a copy, up days):")
rows = []
for L, every, K, rank, stop in VARS:
    r_ = run_variant(L, every, K, rank, score_days, stop)
    a = summary(r_); b = summary([x for x in r_ if x[0] in S1]); c = summary([x for x in r_ if x[0] in S2])
    rows.append(((L, every, K, rank, stop), a, b, c, r_))
rows.sort(key=lambda r: -r[1][0])
for (L, every, K, rank, stop), a, b, c, r_ in rows[:25]:
    print(f"   look back {L} d, re-pick {str(every):>4s}, top {K:2d} by {rank:6s}, day stop {str(stop):>4s}: {a[0]:+8.2f} ({a[1]:+5.1f}%, up {a[3]}/{a[4]}) | "
          f"{b[0]:+7.2f} | {c[0]:+7.2f}   by day: " + " ".join(f"{x[2]:+.1f}" for x in r_))
print(f"   ... the worst: " + "; ".join(f"{v[0]} d, re-pick {v[1]}, top {v[2]} by {v[3]}, stop {v[4]}: {a[0]:+.1f}" for v, a, b, c, r_ in rows[-3:]))
# the day stop on its own: every variant with and without it (does stopping a wallet on its bad day help in general?)
byk = {r[0]: r for r in rows}
for stp in (1.0, 2.0):
    pairs = [(byk[k[:4] + (stp,)][3][0], byk[k[:4] + (None,)][3][0]) for k in byk if k[4] is None]
    print(f"   a wallet's day stop at -{stp:g}: better on the second half in {sum(1 for a_, b_ in pairs if a_ > b_)} of {len(pairs)} "
          f"variants (mean {np.mean([a_ - b_ for a_, b_ in pairs]):+.2f} stakes)")

# the meta-test: the best on the first half, scored on the second half, against the references there
best = max(rows, key=lambda r: r[2][0]); (L, every, K, rank, stop) = best[0]
rng = np.random.default_rng(1); rnd = []
for _ in range(20):   # a random K of the qualifying wallets, re-drawn on the same schedule
    res = []; pick = None; last = None
    for dd in S2:
        if pick is None or (every != "once" and (dd - last) >= every):
            win = np.flatnonzero((DAY >= dd - L) & (DAY < dd)); el = [w for w in set(W[win].tolist()) if style_ok[w]]
            pick = set(rng.choice(el, min(K, len(el)), replace=False).tolist()) if el else set(); last = dd
        i_ = day_sel(dd, pick, stop); res.append((dd, 0, V[i_].sum() / 100, len(i_)))
    rnd.append(summary(res)[0])
ou = summary(fixed_set(OURS, S2)); ev = summary(fixed_set(everyone, S2))
print(f"\nTHE META-TEST: the best variant on the first half (look back {L} d, re-pick {every}, top {K} by {rank}, day stop {stop}; first half "
      f"{best[2][0]:+.2f} stakes) scored on the second half: {best[3][0]:+.2f} stakes ({best[3][1]:+.1f}% a copy, up {best[3][3]} of {best[3][4]} days)")
print(f"   against our running units' wallets {ou[0]:+.2f} stakes ({ou[1]:+.1f}%), every qualifying wallet {ev[0]:+.2f} ({ev[1]:+.1f}%), "
      f"a random {K} on the same schedule {np.mean(rnd):+.2f} (20 draws, best {max(rnd):+.2f})")
verdict = best[3][0] > ou[0] and best[3][0] > max(rnd)
print("   VERDICT: " + ("the daily pick BEATS our units and every random pick on days it never saw: worth building as the morning pick"
                       if verdict else "the pick does not beat our units AND luck on days it never saw: the morning pick is not worth building yet"))
