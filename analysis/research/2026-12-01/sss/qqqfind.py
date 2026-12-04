#!/usr/bin/env python3
# qqqfind.py (`sss qqq find`; Dec 5, the owner: "when the tape produces exactly what the live trades on QQQ produce, then we are ready
# to search ... find other wallets like QQQ. Maybe not a lot, but good quality"). The search with the replay that reproduced qqq
# (qqqtrades.py v2 on its 176 real trades: the bot's rules from our real fill, the sale at the end of the decision's slot, +6.61 SOL
# against live's +6.75 on the 172 that did not graduate, the live exit rule on 171 of 176; with nothing of ours known, bought at the
# end of its slot: +6.06, every exit reason within 0.4 SOL):
#   - bought at the END of its slot (the price qqq really fills at on average: 1.044 live against 1.048), refused over 1.5x its price;
#   - qqq's own rules as engine.rs runs them: the take profit 4x, the timer 600 s and the stall 180 s ON THE CLOCK, the others' sell
#     pressure [5, 60, 30], its early sale (30-290 s under 1.5x), the trail [1.5, 0.4];
#   - the sale at the end of the decision's slot (a clock decision: the state it saw);
#   - a coin that graduates is valued on its last curve state (live got 15-35% more on the pool: conservative).
# THE MEASURE. qqq's SOL is in its runners (7 take profits and 4 graduations +16.7 SOL, the other 165 trades -7.6): "positive without
# its best 5", the bar of every search before, fails qqq itself and removes the edge by construction. Here: the RUNNER RATE (copies
# that make +100% or more), what the other copies cost, and the mean, in BOTH halves, wallet 4 on the same lines as the ruler.
# Reads sss find clean's saved copies (every copyable wallet's buys of 0.5+ SOL, raw), no tape read; 4 parts at a time, 15-30 minutes.
#   sudo /opt/rugsnipe/rvenv/bin/python -I qqqfind.py /var/lib/rugsnipe-screen/findclean
import collections, datetime as dt, glob, math, multiprocessing, os, pickle, sys
import numpy as np

FC = sys.argv[1]; W4 = "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"
TP, HOLD, STALL, PRESS, EARLY, EARLY_PX, TRAIL, PMAX, RUN = 4.0, 600.0, 180.0, (5, 60.0, 30.0), (30.0, 290.0), 1.5, (1.5, 0.4), 1.5, 1.0


def replay(c):
    """qqq's rules on one saved copy: the index of the row our sale fills on"""
    pr = c["pr"].tolist(); ar = c["ar"].tolist(); slr = c["slr"]; n = c["nr"]; od = c.get("od"); od = od.tolist() if od is not None and len(od) == n else [0] * n
    its = (c.get("dec") or {}).get("its"); entry = float(c.get("prem") or 1.0); hi = 0.0; hi_t = 0.0; flow = collections.deque(); net = 0; last = None
    for k in range(n):
        t = ar[k]; Ts = hi_t + STALL if hi >= entry else math.inf
        if min(HOLD, Ts) < t: return max(k - 1, 0)          # (on the clock: the state the decision saw)
        p = pr[k]
        if p > hi: hi = p; hi_t = t
        o = od[k]
        if o:
            sl = o < 0; flow.append((t, sl)); net += 1 if sl else -1; last = t
            while flow and last - flow[0][0] > PRESS[1]: net -= 1 if flow.popleft()[1] else -1
        if (k == its and EARLY[0] <= t < EARLY[1] and p < EARLY_PX) or p >= TP or t >= HOLD or (last is not None and last >= PRESS[2] and net >= PRESS[0]) \
                or (hi >= entry and t - hi_t >= STALL) or (hi >= TRAIL[0] and p <= hi * (1 - TRAIL[1])):
            return int(np.searchsorted(slr, slr[k], "right")) - 1   # (at a trade: the end of that trade's slot)
    return n - 1


def part(d):
    try:
        with open(os.path.join(d, "copies.pkl"), "rb") as fh: S = pickle.load(fh)
    except Exception: return []
    st = S["stake"]; out = []
    for c in S["copies"]:
        if c.get("refused") or "pr" not in c or c.get("solcoin") is None or c.get("sol", 0) < 0.5 - 1e-9 or c["nr"] < 2: continue
        if float(c.get("prem") or 1.0) > PMAX: continue
        i = replay(c); fi = (c.get("dec") or {}).get("its")
        out.append((c["wallet"], float(c["t"]), not c["solcoin"], float(c["sol"]), float(c["vr"][i]) / st, float(c["ar"][fi]) if fi is not None else 1800.0))
    return out


if __name__ == "__main__":
    parts = sorted(glob.glob(os.path.join(FC, "part_*"))); C = collections.defaultdict(list); done = 0
    with multiprocessing.Pool(int(os.environ.get("PROCS", 4))) as pool:
        for L in pool.imap_unordered(part, parts):
            for x in L: C[x[0]].append(x[1:])
            done += 1; print(f"   {done} of {len(parts)} parts", file=sys.stderr, flush=True)
    ts = sorted(x[0] for v in C.values() for x in v); T0, TM, T1 = ts[0], ts[len(ts) // 2], ts[-1]
    days = sorted({int(t // 86400) for t in ts}); TM = (days[len(days) // 2]) * 86400.0   # (the halves split at a day's start)
    utc = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc)

    def stat(L):
        a = np.array([x[3] for x in L]); n = len(a)
        if not n: return dict(n=0, mean=0.0, run=0, rest=0.0, med=0.0)
        r = a >= RUN
        return dict(n=n, mean=float(a.mean()), run=int(r.sum()), rest=float(a[~r].mean()) if (~r).any() else 0.0, med=float(np.median(a)))

    def line(w, kind, minsol=0.5):
        L = [x for x in C[w] if (kind == "all" or x[1] == (kind == "tok")) and x[2] >= minsol - 1e-9]
        if not L: return None
        h1 = stat([x for x in L if x[0] < TM]); h2 = stat([x for x in L if x[0] >= TM]); al = stat(L); hold = np.array([x[4] for x in L])
        nd = len({int(x[0] // 86400) for x in L})
        return dict(w=w, kind=kind, h1=h1, h2=h2, al=al, fast=float(np.mean(hold <= 10)), hold=float(np.median(hold)), cpd=len(L) / max(1, nd),
                    lastday=max(x[0] for x in L), nd=nd)

    def fmt(r):
        h1, h2, al = r["h1"], r["h2"], r["al"]
        return (f"{r['w'][:8]:9s} {r['kind']:3s} | {h1['n']:4d} {h1['mean'] * 100:+6.1f}% {h1['run']:3d} ({h1['run'] / max(1, h1['n']) * 100:4.1f}%) | "
                f"{h2['n']:4d} {h2['mean'] * 100:+6.1f}% {h2['run']:3d} ({h2['run'] / max(1, h2['n']) * 100:4.1f}%) | {al['n']:5d} {al['mean'] * 100:+6.1f}% {al['med'] * 100:+6.1f}% "
                f"{al['run'] / max(1, al['n']) * 100:4.1f}% {al['rest'] * 100:+6.1f}% | {r['hold']:5.0f}s {r['fast'] * 100:3.0f}% {r['cpd']:5.1f} {utc(r['lastday']):%m-%d}")

    HDR = (f"{'wallet':9s} {'':3s} | {'h1 n':>4s} {'mean':>7s} {'runners':>11s} | {'h2 n':>4s} {'mean':>7s} {'runners':>11s} | {'all n':>5s} {'mean':>7s} {'median':>7s} "
           f"{'run%':>5s} {'rest':>7s} | {'hold':>6s} {'<10s':>4s} {'a day':>5s} last")
    print(f"WALLETS LIKE WALLET 4, by the replay that reproduced qqq's live trades: {len(C):,} copyable wallets, {sum(len(v) for v in C.values()):,} copies of buys of 0.5+ SOL "
          f"({utc(T0):%b %d} to {utc(T1):%b %d}; half 1 before {utc(TM):%b %d}, half 2 from it). Each copy at the END of its slot (refused over 1.5x its price), QQQ'S RULES "
          f"(tp 4x, timer 600 s and stall 180 s on the clock, sell pressure [5, 60, 30], its early sale, trail [1.5, 0.4]), sold at the end of the decision's slot; % of the "
          f"stake after the round trip's fees; every copy counted (no limit on copies open). runners = copies that made +100% or more; rest = the mean of the others; hold = "
          f"the wallet's own median time to its first sale, <10s = sold within 10 s.")
    print(f"\n1. THE RULER: wallet 4 on this search's own lines (its real qqq trades made +8.2% a trade live; the trade-by-trade replay of its 244 qualifying buys: +5.6% "
          f"a copy, 16 runners, 6.6%):\n   {HDR}")
    for kind, ms, lab in (("tok", 1.3, "as qqq copies it: token coins, its buys of 1.3+ SOL"), ("tok", 0.5, "its token coins of 0.5+ SOL"), ("sol", 0.5, "its SOL-priced coins"), ("all", 0.5, "all")):
        r = line(W4, kind, ms)
        if r: print(f"   {fmt(r)}   <- {lab}")
    R = [r for w in C for kind in ("tok", "sol", "all") if (r := line(w, kind)) is not None]
    BIG = [r for r in R if r["h1"]["n"] >= 25 and r["h2"]["n"] >= 25]
    print(f"\n2. DOES IT REPEAT? (the method's own check, before any list: the wallets with 25+ copies in each half, ranked on HALF 1 only, and what the same wallets' copies "
          f"did in the UNSEEN half 2)")
    for kind in ("tok", "sol", "all"):
        B = [r for r in BIG if r["kind"] == kind]
        if len(B) < 40: print(f"   {kind}: only {len(B)} wallets with 25+ copies in each half"); continue
        allm = np.mean([r["h2"]["mean"] for r in B]); allr = sum(r["h2"]["run"] for r in B) / max(1, sum(r["h2"]["n"] for r in B))
        txt = []
        for lab, key in (("half-1 mean", lambda r: r["h1"]["mean"]), ("half-1 runner rate", lambda r: r["h1"]["run"] / r["h1"]["n"])):
            o = sorted(B, key=key, reverse=True)
            for N in (10, 20, 50):
                t = o[:N]; txt.append(f"top {N} by {lab}: half 2 mean {np.mean([r['h2']['mean'] for r in t]) * 100:+.1f}%, runners {sum(r['h2']['run'] for r in t) / max(1, sum(r['h2']['n'] for r in t)) * 100:.1f}%, "
                                      f"up {sum(r['h2']['mean'] > 0 for r in t)} of {len(t)}")
        rr = np.corrcoef([r["h1"]["run"] / r["h1"]["n"] for r in B], [r["h2"]["run"] / r["h2"]["n"] for r in B])[0, 1]
        print(f"   {kind}: {len(B):,} wallets; all of them in half 2: mean {allm * 100:+.1f}% a copy, runners {allr * 100:.1f}%; runner rate half 1 against half 2, correlation {rr:+.2f}\n      "
              + "\n      ".join(txt))
    ok = lambda r: (r["h1"]["n"] >= 25 and r["h2"]["n"] >= 25 and r["h1"]["run"] >= 2 and r["h2"]["run"] >= 2 and r["al"]["run"] / r["al"]["n"] >= 0.04
                    and r["h1"]["mean"] > 0 and r["h2"]["mean"] > 0 and r["al"]["mean"] >= 0.05 and r["al"]["rest"] >= -0.12 and r["fast"] <= 0.15)
    P = sorted([r for r in R if ok(r) and r["w"] != W4], key=lambda r: -min(r["h1"]["mean"], r["h2"]["mean"]))
    print(f"\n3. THE LIST (fixed before the run, wallet 4 passes it on its token coins): in EACH half 25+ copies, 2+ runners and a mean above 0; over both: runners 4%+ of the "
          f"copies, +5% a copy or more, the non-runners no worse than -12%, at most 15% of its coins sold within 10 s. {len(P)} wallet x coin-kind lines pass "
          f"({len({r['w'] for r in P})} wallets), by their weaker half:\n   {HDR}")
    for r in P[:60]: print(f"   {fmt(r)}" + ("   QUIET 2+ days" if T1 - r["lastday"] > 2 * 86400 else ""))
    N1 = sorted([r for r in BIG if r["w"] != W4 and r["fast"] <= 0.15 and r["h1"]["run"] >= 2 and r["h2"]["run"] >= 2], key=lambda r: -r["al"]["run"] / r["al"]["n"])[:25]
    print(f"\n4. THE HIGHEST RUNNER RATES (25+ copies and 2+ runners in each half, at most 15% sold within 10 s), whatever the rest cost:\n   {HDR}")
    for r in N1: print(f"   {fmt(r)}")
    print("\n   READ IT: part 1 must look like qqq (about +5% a copy, runners 5-7% on its token coins), or this search is not the replay that matched live. Part 2 says "
          "whether a wallet's first half tells anything about its second: if the top of half 1 is not above everyone in half 2, no list below means anything. A wallet "
          "in part 3 is a CANDIDATE: then its style (does it buy at the coin's creation, as wallet 4), sss recent 24, and a 0.25 SOL trial on qqq's exact settings.")
