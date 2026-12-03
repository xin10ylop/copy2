#!/usr/bin/env python3
# forward.py (`sss find forward`; Dec 4, the owner: "build 4"): does `sss find`'s way of picking wallets work on days it never saw?
# The tape's days in thirds. On each part's saved raw coins (no tape read), each candidate exactly as sss find does it (slices.py CANDS:
# every buy size x coin kind x price cap x 201,600 exits, one copy at a time at 0.25 SOL, one open), but:
#   third 1 = where its setup is picked (sss find's half 1),
#   third 2 = where the pass rule is applied (sss find's half 2: both thirds positive without the best 2%, 20+ copies in each,
#             +5% of the stake a copy on third 2),
#   third 3 = days the pick and the pass never saw: the SOL each wallet's picked setup makes there.
# PASS wallets against the rest on third 3 says whether the method finds wallets or finds luck. Writes PART/fwd.json; fwdrank.py
# adds the parts up.
#   sudo /opt/rugsnipe/rvenv/bin/python -I forward.py PART_DIR [/etc/rugsnipe]
import glob, json, os, pickle, sys, time, tomllib
import numpy as np

OUT = sys.argv[1]; ETC = sys.argv[2] if len(sys.argv) > 2 else "/etc/rugsnipe"
T0 = time.time(); BIG = 10 ** 9; SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
STAKE_C, MO, MINN = 0.25, 1, 20


def say(s): print(s, flush=True)


with open(os.path.join(OUT, "copies.pkl"), "rb") as f: S = pickle.load(f)
C = S["copies"]; STAKE = S["stake"]
days = sorted({c["day"] for c in C if not c.get("refused")})
if len(days) < 6: sys.exit(f"{len(days)} days on the tape: too few for thirds")
D1, D2 = days[len(days) // 3], days[2 * len(days) // 3]   # (third 1: days < D1; third 2: D1 <= day < D2; third 3: day >= D2)
# (Dec 4, the owner: "keep 2 days and third block of unseen data": HOLD = the last HOLD days are block 3, the days before split in half)
HOLD = int(os.environ.get("HOLD") or 0)
# (Dec 4, the owner: "yes add it as a second run": TPMIN > 0 = the search allows only setups whose take profit sold TPMIN+ copies a day on
# block 1, counted one copy at a time as the bot; written to FWD_JSON instead of fwd.json)
TPMIN = float(os.environ.get("TPMIN") or 0); OUTF = os.environ.get("FWD_JSON") or "fwd.json"
if HOLD:
    D2 = days[-HOLD]; D1 = days[(len(days) - HOLD) // 2]
    if not days[0] < D1 < D2: sys.exit(f"{len(days)} days: too few for {HOLD} unseen days and two blocks before them")
# each coin's create time on the tape (born.py), for the coin's age at the wallet's buy
try: BORN = json.load(open(os.environ["BORN"])) if os.environ.get("BORN") else {}
except Exception: BORN = {}
ND1 = len([d for d in days if d < D1]) or 1   # (the days of block 1)
per = lambda d: 0 if d < D1 else 1 if d < D2 else 2
say(f"progress {(time.time() - T0) / 60:.1f} min: {len(C):,} copies, {len(days)} days: blocks of {D1 - days[0]} | {D2 - D1} | {days[-1] - D2 + 1} days")

# ---- the grid, as slices.py (no model)
TPS = (1.5, 2.0, 2.5, 3.0, 4.0, 5.0, None)
TRAILS = (None, (1.5, 0.3), (1.5, 0.4), (2.0, 0.3), (2.0, 0.4), (3.0, 0.4))
TIMERS = (None, 120, 300, 420, 600)
STALLS = (None, 60, 180, 240)
if not any("od" in c for c in C[:5000] if "pr" in c): sys.exit("copies without each trade's side: sell pressure would never fire")
PRESS = (None, (5, 60, 30), (3, 60, 30), (8, 60, 30), (10, 60, 30), (5, 120, 30), (10, 120, 30), (5, 30, 30))
FOLLOW = ("never", "always", "early", "60s", "after60", "under1.5")
STOPS = (None, 0.8, 0.7, 0.6, 0.5)
DIMS = ([None], TPS, TRAILS, TIMERS, STALLS, PRESS, FOLLOW, STOPS); SHAPE = tuple(len(d) for d in DIMS); NV = int(np.prod(SHAPE))
DNAME = ("model", "take profit", "trail", "timer", "stall", "sell pressure", "its sale followed", "stop loss")
FLOORS = (0.5, 0.75, 1.0, 1.3, 2.0, 3.0, 5.0); KINDS = ("token", "SOL", "both"); CAPS = (1.1, 1.25, 1.5)


def lab(dim, x):
    if dim == 1: return "none" if x is None else f"{x:g}x"
    if dim == 2: return "none" if x is None else f"{x[0]:g}x/{int(x[1] * 100)}%"
    if dim in (3, 4): return "none" if x is None else f"{x} s"
    if dim == 5: return "off" if x is None else f"{x[0]} in {x[1]} s"
    if dim == 7: return "none" if x is None else f"{x:g}x"
    return {"never": "never", "always": "always", "early": "early (30-290 s, <1.5x)", "60s": "within 60 s", "after60": "after 60 s",
            "under1.5": "under 1.5x"}[x]


def vname(vi):
    ix = np.unravel_index(vi, SHAPE); return "; ".join(f"{DNAME[k]} {lab(k, DIMS[k][ix[k]])}" for k in range(1, 8))


def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None


def grid(c):
    pr, ar, slr, nr, d_ = c["pr"], c["ar"], c["slr"], c["nr"], c.get("dec") or {}; end = nr - 1; prem = float(c.get("prem") or 1.0)

    def ex(i):
        if i is None: return BIG
        return min(int(np.searchsorted(slr, slr[i] + 1, "left")), end)
    pk = np.maximum.accumulate(pr); newhi = np.concatenate([[True], pk[1:] > pk[:-1]]); lasthi = np.maximum.accumulate(np.where(newhi, ar, -1e9))
    od = c.get("od"); net = None
    if od is not None and len(od) == nr: net = np.concatenate([[0], np.cumsum(od < 0) - np.cumsum(od > 0)])

    def pcut(x):
        if x is None: return BIG
        if net is None: return ex(d_.get("press"))
        lo = np.searchsorted(ar, ar - x[1], side="left")
        return ex(first((net[1:] - net[lo] >= x[0]) & (ar >= x[2])))
    fi = d_.get("its")
    fo = {"never": BIG, "always": ex(fi)}
    fo["early"] = ex(fi) if fi is not None and 30 <= ar[fi] < 290 and pr[fi] < 1.5 else BIG
    fo["60s"] = ex(fi) if fi is not None and ar[fi] < 60 else BIG
    fo["after60"] = ex(fi) if fi is not None and ar[fi] >= 60 else BIG
    fo["under1.5"] = ex(fi) if fi is not None and pr[fi] < 1.5 else BIG
    return [np.array([BIG], np.int64),
            np.array([BIG if x is None else ex(first(pr >= x)) for x in TPS], np.int64),
            np.array([BIG if x is None else ex(first((pk >= x[0]) & (pr <= (1 - x[1]) * pk))) for x in TRAILS], np.int64),
            np.array([BIG if x is None else ex(first(ar >= x)) for x in TIMERS], np.int64),
            np.array([BIG if x is None else ex(first((pk >= prem) & (ar - lasthi >= x))) for x in STALLS], np.int64),
            np.array([pcut(x) for x in PRESS], np.int64),
            np.array([fo[x] for x in FOLLOW], np.int64),
            np.array([BIG if x is None else ex(first(pr <= x)) for x in STOPS], np.int64)], end


def all_idx(g, end):
    m_ = np.ix_(*g); idx = m_[0]
    for k in range(1, 8): idx = np.minimum(idx, m_[k])
    return np.minimum(idx.ravel(), end)


def all_idx_tp(g, end):
    """as all_idx, and whether the take profit is what sold it, for every exit"""
    m_ = np.ix_(*g); idx = m_[0]
    for k in range(1, 8): idx = np.minimum(idx, m_[k])
    idx = np.minimum(idx, end); tpi = np.broadcast_to(m_[1], idx.shape)
    return idx.ravel(), ((tpi == idx) & (tpi < BIG)).ravel()


def one_idx(g, end, vi):
    ix = np.unravel_index(vi, SHAPE); return min(min(int(g[k][ix[k]]) for k in range(8)), end)


def wo2(v):   # (as slices.py: without its best 2% of copies, 1 to 5 coins)
    v = sorted(v); k = min(5, max(1, round(0.02 * len(v)))); return sum(v[:-k]) if len(v) > k else float("nan")


def sim3(items, tps=None):
    """one at a time as the bot: (time, hold s, SOL, third, take profit sold it) by time; each bought copy's SOL by third (and, given
    tps = [0, 0, 0], how many of them the take profit sold, by third)"""
    held = []; V = [[], [], []]
    for t, h, v, p, tp in sorted(items):
        held = [e for e in held if e > t]
        if len(held) >= MO: continue
        held.append(t + max(h, 1.0)); V[p].append(v)
        if tps is not None and tp: tps[p] += 1
    return V


# ---- the quote tokens our routes reach (as slices.py)
REACHED = {SOLQ, WSOL}
for f in sorted(glob.glob(os.path.join(ETC, "long*.toml"))):
    try: cf = tomllib.load(open(f, "rb"))
    except Exception: continue
    n = os.path.basename(f)[:-5]; REACHED.update(cf.get("floats") or [])
    try:
        for l in open(os.path.join(cf.get("state_dir") or f"/var/lib/rugsnipe-{n}", "closed.jsonl")):
            try: p = json.loads(l)
            except Exception: continue
            if not p.get("paper") and p.get("quote_mint"): REACHED.add(p["quote_mint"])
    except OSError: pass
try: QUOTE = json.load(open(os.path.join(OUT, "quotes.json")))
except Exception: QUOTE = {}
buyable = lambda c: bool(c.get("solcoin")) or QUOTE.get(c["mint"]) in REACHED

W = json.load(open(os.path.join(OUT, "cands.json")))
BY = {}
for c in C:
    if "pr" in c and not c.get("refused") and c.get("solcoin") is not None and buyable(c): BY.setdefault(c["wallet"], []).append(c)
SL = [(fl, kd, cap) for fl in FLOORS for kd in KINDS for cap in CAPS]
RES = []
for wi, w in enumerate(W):
    rows = BY.get(w, [])
    cnt = [sum(per(c["day"]) == p for c in rows) for p in range(3)]
    r0 = dict(wallet=w, buys=cnt)
    if min(cnt[0], cnt[1]) < MINN:   # (no slice can buy 20 in third 1 and third 2: FAIL without a search)
        RES.append(dict(r0, ok=False, why="too few copies", n=[0, 0, 0], s=[0.0, 0.0, 0.0], wo=[float("nan")] * 3)); continue
    acc = {s: [np.zeros(NV), np.zeros(NV)] for s in SL}; keep = []; atp = {s: np.zeros(NV, np.float32) for s in SL} if TPMIN else {}
    for c in rows:
        g, end = grid(c); p = per(c["day"]); keep.append((c, g, end, p))
        if p == 2: continue
        if TPMIN and p == 0: ix_, tpf = all_idx_tp(g, end)
        else: ix_, tpf = all_idx(g, end), None
        v = c["vr"][ix_].astype(np.float64) / STAKE * STAKE_C; sc_ = bool(c["solcoin"]); prem = float(c.get("prem") or 1.0)
        for s in SL:
            fl, kd, cap = s
            if c["sol"] >= fl - 1e-9 and (kd == "both" or (kd == "SOL") == sc_) and prem <= cap + 1e-9:
                acc[s][p] += v
                if tpf is not None: atp[s] += tpf

    def items(s, vi):
        fl, kd, cap = s; out = []
        for c, g, end, p in keep:
            sc_ = bool(c["solcoin"]); prem = float(c.get("prem") or 1.0)
            if not (c["sol"] >= fl - 1e-9 and (kd == "both" or (kd == "SOL") == sc_) and prem <= cap + 1e-9): continue
            i = one_idx(g, end, vi); ktp = int(np.unravel_index(vi, SHAPE)[1])
            out.append((c["t"], float(c["ar"][i]), float(c["vr"][i]) / STAKE * STAKE_C, p, TPS[ktp] is not None and int(g[1][ktp]) == i))
        return out
    best = None   # (as slices.py c): each slice's best exit on third 1 (every buy counted), then the slices one at a time on third 1
    for s in SL:
        if TPMIN:   # (only the exits whose take profit sold TPMIN+ a day on block 1, every buy counted; then checked one at a time)
            ok_ = np.flatnonzero(atp[s] >= TPMIN * ND1)
            if not len(ok_): continue
            vi = int(ok_[np.argmax(acc[s][0][ok_])]); t1 = [0, 0, 0]; V = sim3(items(s, vi), t1)
            k1 = sum(V[0]) if len(V[0]) >= MINN and t1[0] >= TPMIN * ND1 else -1e18
        else:
            vi = int(np.argmax(acc[s][0])); V = sim3(items(s, vi)); k1 = sum(V[0]) if len(V[0]) >= MINN else -1e18
        if best is None or k1 > best[0]: best = (k1, s, vi, V)
    if best is None or best[0] <= -1e17:
        RES.append(dict(r0, ok=False, why="too few copies" if not TPMIN else f"no setup whose take profit hits {TPMIN:g}+ a day",
                        n=[0, 0, 0], s=[0.0, 0.0, 0.0], wo=[float("nan")] * 3)); continue
    _, s_, vi, V = best
    tps = [0, 0, 0]; sim3(items(s_, vi), tps)
    # (the wallet itself on its coins in blocks 1-2, every buyable buy of 0.5+ SOL: the coin's age at its buy, its own SOL on the coin
    # within the 30 min the copy keeps (its buys against its sales; coins it sold out of in that time), how often it sold within 10 s)
    seen = [c for c in rows if per(c["day"]) < 2]; nd12 = len({c["day"] for c in seen}) or 1
    ages = sorted(c["t"] - BORN[c["mint"]] for c in seen if c["mint"] in BORN)
    own = []; fast = 0
    for c in seen:
        rw = c.get("raw"); fi = (c.get("dec") or {}).get("its")
        if fi is not None and c["ar"][fi] <= 10: fast += 1
        if not rw: continue
        m1 = rw["who"] == 1; bb = rw["buy"] == 1
        sp = c["sol"] + float(rw["sol"][m1 & bb].sum()); bk = float(rw["sol"][m1 & ~bb].sum())
        if bk > 0: own.append((bk - sp, sp))
    wo = [wo2(V[0]), wo2(V[1]), wo2(V[2])]; n = [len(x) for x in V]; sm = [sum(x) for x in V]
    pc = sm[1] / max(1, n[1]) / STAKE_C
    ok = min(n[0], n[1]) >= MINN and wo[0] > 0 and wo[1] > 0 and pc >= 0.05
    why = "PASS" if ok else ("too few copies" if min(n[0], n[1]) < MINN else "loses on third 2" if not wo[1] > 0 else
                             "loses on third 1" if not wo[0] > 0 else "under +5% a copy on third 2")
    RES.append(dict(r0, ok=ok, why=why, n=n, s=sm, wo=wo, tps=tps, tpd=(tps[0] + tps[1]) / nd12, perday=len(seen) / nd12,
                    agemed=(ages[len(ages) // 2] if ages else None), a10=(sum(a <= 10 for a in ages) / len(ages) if ages else None),
                    ownsol=sum(x for x, _ in own), ownpct=(sum(x for x, _ in own) / sum(y for _, y in own) * 100 if own else None),
                    nown=len(own), fast=fast / max(1, len(seen)), slice=f"buys of {s_[0]:g}+ SOL, {s_[1]} coins, our price at most {s_[2]:g}x its",
                    exit=vname(vi)))
    say(f"progress {(time.time() - T0) / 60:.1f} min: {wi + 1} of {len(W)}: {w[:8]} {why}; third 3 {sm[2]:+.3f} SOL on {n[2]}")
json.dump(dict(thirds=[days[0], D1, D2, days[-1]], tpmin=TPMIN, rows=RES), open(os.path.join(OUT, OUTF), "w"))
say(f"done in {(time.time() - T0) / 60:.0f} min")
