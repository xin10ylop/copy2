#!/usr/bin/env python3
# risk_rules.py: can a rule cut the bad days without cutting the good ones? (Nov 30; the owner, after qqq -2.42 and uuu
# -2.47 SOL on one day: "find a solution ... to no longer lose this much and not affect the winnings, a stop loss would do
# that if a wallet recovers".)
#
# The idea tested: a SHADOW PAUSE. When a unit (or the whole book) is losing, it stops buying with money but keeps
# following every buy on paper (the shadow); it buys again as soon as the shadow is back in profit. A plain stop loss
# stays out while the wallet recovers; the shadow pause sees the recovery and is back in on the next buy. Whether it
# works depends on one thing only: do losses come in runs? If a losing run says nothing about the next trade, any rule
# that pauses after losses skips winners as often as losers, and the winnings shrink with the losses. So the test
# prints that first (the runs), then the rules.
#
# Every rule and the pass mark were written down before any result was seen (below, RULES and verdict()). A rule
# PASSES only if, on BOTH halves of the record (split at the middle trade):
#   its total is at least the plain copy's minus 5% of the plain copy's size (the winnings kept), AND
#   its deepest drawdown is at most 75% of the plain copy's (the bad stretches cut by a quarter or more).
# Run on the live trades (the money, exact: each trade's real net, buy and close time) and, from s1_screen.py RISK=1,
# on the box's tape (the units' slices with their exits, more copies, the close time taken as the buy + 600 s).
#   sudo python3 -I risk_rules.py /var/lib/rugsnipe-long*/closed.jsonl        (the live trades, seconds)
import collections, datetime as dt, json, os, sys

DAY = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%m-%d")


def load_live(paths):
    """every REAL closed trade of every unit: (unit, buy time, close time, stake SOL, net SOL)"""
    tr = []
    for p in paths:
        u = os.path.basename(os.path.dirname(p)).replace("rugsnipe-", "") or p
        try:
            f = open(p)
        except OSError:
            continue
        for l in f:
            try:
                q = json.loads(l)
            except Exception:
                continue
            if q.get("paper") or q.get("state") != "closed" or not q.get("closed_ms"):
                continue
            tr.append((u, q["seen_ms"] / 1000, q["closed_ms"] / 1000, q["stake_lamports"] / 1e9, q["net_lamports"] / 1e9))
    return sorted(tr, key=lambda x: x[1])


# ---- the rules (fixed Nov 30, before any run) ----
# scope "unit": each unit on its own; "book": all units together (one state, in SOL)
# trigger: (kind, args)   resume: how a paused scope comes back
RULES = [
    ("plain copy (today's units)", None),
    ("daily stop -2 stakes a unit, back the next UTC day", ("daily", 2.0)),
    ("daily stop -3 stakes a unit", ("daily", 3.0)),
    ("at most 3 buys an hour a unit", ("burst", 3)),
    ("at most 4 buys an hour a unit", ("burst", 4)),
    ("shadow pause a unit: -1.5 stakes in 6 h", ("shadow", "unit", "sum", 1.5, 6)),
    ("shadow pause a unit: -2 stakes in 6 h", ("shadow", "unit", "sum", 2.0, 6)),
    ("shadow pause a unit: -3 stakes in 6 h", ("shadow", "unit", "sum", 3.0, 6)),
    ("shadow pause a unit: -2 stakes in 24 h", ("shadow", "unit", "sum", 2.0, 24)),
    ("shadow pause a unit: 3 losses in a row", ("shadow", "unit", "run", 3, 0)),
    ("shadow pause a unit: 4 losses in a row", ("shadow", "unit", "run", 4, 0)),
    ("shadow pause the book: -2 SOL in 6 h", ("shadow", "book", "sum", 2.0, 6)),
    ("shadow pause the book: -3 SOL in 6 h", ("shadow", "book", "sum", 3.0, 6)),
    ("shadow pause the book: -4 SOL in 6 h", ("shadow", "book", "sum", 4.0, 6)),
    ("half stake a unit while -2 stakes in 6 h", ("half", "unit", "sum", 2.0, 6)),
]


def simulate(tr, rule):
    """the trades (sorted by buy time) under a rule -> list of (close time, net SOL taken, unit, buy time)"""
    if rule is None:
        return [(c, v, u, b) for u, b, c, s, v in tr]
    kind = rule[0]
    taken = []
    if kind == "daily":
        lim = rule[1]
        for u, b, c, s, v in tr:
            lost = sum(x for cc, x, uu, bb in taken if uu == u and DAY(cc) == DAY(b) and cc <= b)
            if lost <= -lim * s:
                continue
            taken.append((c, v, u, b))
        return taken
    if kind == "burst":
        cap = rule[1]
        for u, b, c, s, v in tr:
            if sum(1 for cc, x, uu, bb in taken if uu == u and b - 3600 < bb <= b) >= cap:
                continue
            taken.append((c, v, u, b))
        return taken
    # shadow pause / half stake: the state of each scope; every trade (real or shadow) is information once closed
    _, scope, trig, lim, hours = rule
    seen = []                                  # (close, net in SOL, net in its stakes, scope key, buy) of every trade, real or not
    paused = {}                                # scope key -> the pause's start (buy time)
    since = collections.defaultdict(float)     # scope key -> the trades counted from (the last resume)
    for u, b, c, s, v in tr:
        key = u if scope == "unit" else "book"
        closed = [x for x in seen if x[3] == key and x[0] <= b and x[0] > since[key]]
        if key in paused:
            sh = [x for x in closed if x[4] >= paused[key]]  # the shadow: trades bought since the pause began, closed by now
            if sh and sum(x[1] for x in sh) > 0:            # the shadow is back in profit: in again
                del paused[key]
                since[key] = b
                closed = []
        if key not in paused:
            if trig == "sum":
                w = [x for x in closed if x[0] > b - hours * 3600]
                bad = (sum(x[2] for x in w) <= -lim) if scope == "unit" else (sum(x[1] for x in w) <= -lim)
            else:   # a run of losses
                last = sorted(closed)[-int(lim):]
                bad = len(last) >= lim and all(x[1] < 0 for x in last)
            if bad:
                paused[key] = b
        seen.append((c, v, v / s if s else 0.0, key, b))
        if key in paused:
            if kind == "half":
                taken.append((c, v / 2, u, b))
            continue
        taken.append((c, v, u, b))
    return taken


def stats(taken):
    tot = sum(v for c, v, u, b in taken)
    eq = 0.0; pk = 0.0; dd = 0.0
    for c, v, u, b in sorted(taken):
        eq += v; pk = max(pk, eq); dd = min(dd, eq - pk)
    days = collections.defaultdict(float)
    for c, v, u, b in taken:
        days[DAY(c)] += v
    vs = sorted(v for c, v, u, b in taken); k = max(1, round(0.02 * len(vs)))
    return dict(n=len(taken), tot=tot, wo=sum(vs[:-k]) if len(vs) > k else float("nan"), dd=dd,
                worst=min(days.values()) if days else 0.0, wd=min(days, key=days.get) if days else "-")


def runs(tr):
    """do losses come in runs? the next trade of a unit after k losses in a row (closed before its buy) against all"""
    print("do losses come in runs? (a unit's next trade, by what its last closed trades did; % a copy = net / stake)")
    by = collections.defaultdict(list)
    for u, b, c, s, v in tr:
        by[u].append((b, c, s, v))
    for k in (1, 2, 3, 4):
        after, other = [], []
        for u, xs in by.items():
            for i, (b, c, s, v) in enumerate(xs):
                prev = sorted((cc, vv) for bb, cc, ss, vv in xs[:i] if cc <= b)[-k:]
                pct = 100 * v / s if s else 0.0
                (after if len(prev) == k and all(vv < 0 for cc, vv in prev) else other).append(pct)
        m = lambda a: f"{sum(a) / len(a):+6.1f}% won {sum(1 for x in a if x > 0) / len(a):4.0%}" if a else "   -"
        print(f"  after {k} loss{'es' if k > 1 else ''} in a row: {len(after):4d} trades {m(after)}   the rest: {len(other):4d} {m(other)}")
    # the book: an hour's result against the next hour's (all units together)
    hrs = collections.defaultdict(float)
    for u, b, c, s, v in tr:
        hrs[int(c // 3600)] += v
    hs = sorted(hrs)
    pairs = [(hrs[h], hrs.get(h + 1, 0.0)) for h in hs]
    bad = [n for p, n in pairs if p <= -1.0]; rest = [n for p, n in pairs if p > -1.0]
    mm = lambda a: f"{sum(a) / len(a):+.3f} SOL" if a else "-"
    print(f"  the book: the hour after an hour of -1 SOL or worse: {len(bad)} hours, {mm(bad)} an hour; after the other hours: {len(rest)}, {mm(rest)}")


def verdict(tr, label):
    print(f"\n{label}: {len(tr)} trades, {DAY(tr[0][1])} to {DAY(tr[-1][2])}, units: " +
          ", ".join(f"{u} {n}" for u, n in collections.Counter(x[0] for x in tr).most_common()))
    runs(tr)
    mid = tr[len(tr) // 2][1]
    halves = [[x for x in tr if x[1] < mid], [x for x in tr if x[1] >= mid]]
    base = [stats(simulate(h, None)) for h in halves]
    print(f"\nthe rules (SOL; halves split at {dt.datetime.fromtimestamp(mid, dt.timezone.utc):%m-%d %H:%M} UTC; dd = the deepest drawdown; "
          f"PASS = on both halves the total >= the plain copy's - 5% of its size AND dd <= 75% of the plain copy's)")
    print(f"  {'rule':46s} {'trades':>6s} {'total':>8s} {'w/o 2%':>8s} {'dd':>7s} {'worst day':>15s}   {'half 1: total / dd':>20s}   {'half 2: total / dd':>20s}  verdict")
    for name, rule in RULES:
        a = stats(simulate(tr, rule)); hs = [stats(simulate(h, rule)) for h in halves]
        ok = all(h["tot"] >= b["tot"] - 0.05 * abs(b["tot"]) and h["dd"] >= 0.75 * b["dd"] for h, b in zip(hs, base))
        print(f"  {name:46s} {a['n']:6d} {a['tot']:+8.2f} {a['wo']:+8.2f} {a['dd']:+7.2f} {a['worst']:+7.2f} ({a['wd']})   "
              f"{hs[0]['tot']:+8.2f} / {hs[0]['dd']:+6.2f}   {hs[1]['tot']:+8.2f} / {hs[1]['dd']:+6.2f}  "
              + ("-" if rule is None else ("PASS" if ok else "no")))


if __name__ == "__main__":
    tr = load_live(sys.argv[1:])
    if not tr:
        sys.exit("no closed REAL trades in " + " ".join(sys.argv[1:]))
    verdict(tr, "THE LIVE TRADES (the money)")
