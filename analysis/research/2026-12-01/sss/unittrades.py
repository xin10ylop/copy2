#!/usr/bin/env python3
# unittrades.py (`sss replay`; Dec 5, the owner on ppp (3SiQo8MJ) and kkk (CNQQuavw), copied before and now back in p06 / p02: "check,
# our live trades of them match the tape? ... the live trades at our exit now, how would it have changed"). qqqtrades.py's method for
# any stopped or running unit: its REAL closed trades from its own book, the raw tape of each coin read once, and per trade:
#   LIVE  what the bot did (reason, seconds, % of what the buy cost on the curve, the book's net SOL);
#   OLD   the unit's own exit as its config has it, replayed from our real fill (engine.rs's rules: the price without our tokens, stall
#         and timer on the clock, the others' sell pressure since our fill, its sale, the trail, the stop), the sale at the end of the
#         decision's slot: does the tape reproduce what the bot really did?
#   NEW   the exit the wallet runs NOW, from the same real fill: what these same trades would have made on it;
#   NEW-1 the same, bought a full slot late (nothing of ours known: the tests' way, to set beside NEW).
#   sudo /opt/rugsnipe/rvenv/bin/python -I unittrades.py /var/lib/rugsnipe-tape /etc/rugsnipe UNIT 'EXIT' [UNIT 'EXIT' ...]
#   EXIT = 'qqq' (tp 4x / 600 s / stall 180 / pressure [5, 60, 30] / trail [1.5, 0.4] / its early sale 30-290 s under 1.5x), or
#          key=value pairs: tp=none|X, hold=S, stall=S|0, press=N:W:FROM|none, trail=ARM:DROP|none, early=A:B:PX|none, its=1|0, stop=X|0
import collections, datetime as dt, glob, gzip, json, math, os, sys, tomllib
import numpy as np
import warnings; warnings.simplefilter("ignore")

TAPE, ETC = sys.argv[1], sys.argv[2]; PAIRS = list(zip(sys.argv[3::2], sys.argv[4::2]))
OURW = "Eao8T2Pk2aDzPWUFCA8si7oWd5ndFKfnX3HjYMpERst6"; FEES = 0.013; PMAX = 1.5
QQQX = dict(tp=4.0, hold=600, stall=180, press=(5, 60, 30), trail=(1.5, 0.4), early=(30, 290, 1.5), its=False, stop=0.0)
utc = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc)
num = lambda s: float(s) if s not in ("", "None", None) else 0.0


def parse(spec):
    if spec == "qqq": return dict(QQQX)
    x = dict(tp=None, hold=1790, stall=0, press=None, trail=None, early=None, its=False, stop=0.0)
    for kv in spec.split(","):
        k, _, v = kv.partition("=")
        if k == "tp": x["tp"] = None if v == "none" else float(v)
        elif k == "hold": x["hold"] = int(v)
        elif k == "stall": x["stall"] = int(v)
        elif k == "press": x["press"] = None if v in ("none", "") else tuple(float(z) for z in v.split(":"))
        elif k == "trail": x["trail"] = None if v in ("none", "") else tuple(float(z) for z in v.split(":"))
        elif k == "early": x["early"] = None if v in ("none", "") else tuple(float(z) for z in v.split(":"))
        elif k == "its": x["its"] = v == "1"
        elif k == "stop": x["stop"] = float(v)
    return x


def from_cfg(cf):
    tp = float(cf.get("take_profit", 99)); sp = list(cf.get("sell_pressure") or []); tr = list(cf.get("trail") or []); fe = list(cf.get("follow_early_s") or [])
    return dict(tp=None if tp >= 50 else tp, hold=int(cf.get("max_hold_s", 1790)), stall=int(cf.get("stall_s", 0)),
                press=(tuple(float(z) for z in sp) + (5, 60, 30)[len(sp):]) if sp else None, trail=tuple(tr) if tr else None,
                early=(fe[0], fe[1], float(cf.get("follow_early_below", 1.5))) if len(fe) == 2 else None,
                its=bool(cf.get("follow_its_sell")), stop=float(cf.get("stop", 0.0)))


def xname(x):
    return " / ".join(s for s in ((f"tp {x['tp']:g}x" if x["tp"] else "no tp"), f"{x['hold']} s", (f"stall {x['stall']}" if x["stall"] else ""),
                                   ("pressure " + ":".join(f"{z:g}" for z in x["press"]) if x["press"] else ""), ("trail " + ":".join(f"{z:g}" for z in x["trail"]) if x["trail"] else ""),
                                   (f"its early sale {x['early'][0]:g}-{x['early'][1]:g} s" if x["early"] else ""), ("its sale always" if x["its"] else ""),
                                   (f"stop {x['stop']:g}x" if x["stop"] else "")) if s)


UNITS = []
for unit, spec in PAIRS:
    cf = tomllib.load(open(os.path.join(ETC, unit + ".toml"), "rb")); sd = cf.get("state_dir") or f"/var/lib/rugsnipe-{unit}"
    W = cf["copy_wallet"]; book = []
    for f in sorted(glob.glob(os.path.join(sd, "closed*.jsonl"))):
        for l in open(f):
            try: p = json.loads(l)
            except Exception: continue
            if not p.get("paper") and p.get("buy_sig") and p.get("closed_ms") and p.get("copy_wallet", W) in (W, None): book.append(p)
    seen = set(); book = [p for p in sorted(book, key=lambda p: p.get("seen_ms") or 0) if not ((p.get("id"), p.get("buy_sig")) in seen or seen.add((p.get("id"), p.get("buy_sig"))))]
    UNITS.append(dict(unit=unit, W=W, old=from_cfg(cf), new=parse(spec), book=book))
WIN = collections.defaultdict(list)
for u in UNITS:
    for p in u["book"]: t = p["seen_ms"] / 1000; WIN[p["mint"]].append((t - 20, t + 2000, u["W"]))
print(f"progress: {sum(len(u['book']) for u in UNITS)} real trades of {len(UNITS)} units, {len(WIN)} coins; reading the tape", file=sys.stderr, flush=True)
RAW = collections.defaultdict(list); files = sorted((f for f in glob.glob(f"{TAPE}/tape_*.jsonl*") if "broken" not in f), key=lambda f: (os.path.basename(f).split("_")[1], f))
t_lo = min(a for v in WIN.values() for a, _, _ in v) - 3600; t_hi = max(b for v in WIN.values() for _, b, _ in v) + 3600
for f in files:
    op = gzip.open if f.endswith(".gz") else open
    try:
        with op(f, "rt") as fh:
            for l in fh:
                i = l.find('"mint": "'); k = 9
                if i < 0: i = l.find('"mint":"'); k = 8
                if i < 0: continue
                m = l[i + k:l.find('"', i + k)]
                if m not in WIN: continue
                try: r = json.loads(l)
                except Exception: continue
                if r.get("k") != "t": continue
                t = num(r.get("ts"))
                if not any(a <= t <= b for a, b, _ in WIN[m]): continue
                RAW[m].append(r)
    except (EOFError, OSError): continue
print(f"progress: tape read, {sum(len(v) for v in RAW.values()):,} trades", file=sys.stderr, flush=True)


def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None


class Coin:   # (qqqtrades.py's Coin: the others' rows o_*, vt0 = the curve without our own tokens)
    def __init__(s, R, W):
        R = sorted(R, key=lambda r: (int(num(r.get("slot"))), int(num(r.get("n"))))); s.n = len(R)
        s.slot = np.array([int(num(r.get("slot"))) for r in R], np.int64); s.ts = np.array([num(r.get("ts")) for r in R]); s.buy = np.array([bool(r.get("is_buy")) for r in R])
        s.isW = np.array([r.get("user") == W for r in R]); s.isB = np.array([r.get("user") == OURW for r in R]); s.sig = [r.get("sig") or "" for r in R]
        s.qa = np.array([num(r.get("quote_amount") if r.get("quote_amount") is not None else r.get("sol")) for r in R]); s.tok = np.array([num(r.get("tok")) for r in R])
        s.vt = np.array([num(r.get("vtok")) for r in R]); s.vq = np.array([num(r.get("vquote") if r.get("vquote") is not None else r.get("vsol")) for r in R])
        fee = np.array([num(r.get("fee")) + num(r.get("creator_fee")) for r in R]); fr = np.where(s.qa > 0, fee / np.where(s.qa > 0, s.qa, 1), 0.0)
        fr = fr[(fr > 0) & (fr < 0.1)]; s.f = float(np.median(fr)) if len(fr) else 0.0125
        s.ours = np.maximum(np.cumsum(np.where(s.isB, np.where(s.buy, s.tok, -s.tok), 0.0)), 0.0); s.vt0 = s.vt + s.ours; s.K = s.vt * s.vq
        o = np.flatnonzero(~s.isB); s.o = o; s.m = len(o); s.pos = np.full(s.n, -1, np.int64); s.pos[o] = np.arange(s.m)
        s.o_slot = s.slot[o]; s.o_ts = s.ts[o]; s.o_buy = s.buy[o]; s.o_W = s.isW[o]; s.o_vt0 = s.vt0[o]; s.o_K = s.K[o]

    def px(s, vref): return (vref / np.where(s.o_vt0 > 0, s.o_vt0, np.nan)) ** 2

    def sellq(s, k, H):
        v0 = s.o_vt0[k]; return s.o_K[k] / (v0 - H) - s.o_K[k] / v0 if v0 > H > 0 else 0.0

    def buyt(s, k, q):
        v0 = s.o_vt0[k]; return v0 - s.o_K[k] / (s.o_K[k] / v0 + q) if v0 > 0 and q > 0 else 0.0

    def before(s, i):
        j = int(np.searchsorted(s.o, i, "left")) - 1; return j if j >= 0 else None


def engine(c, iw, jf, t_fill, px, X):
    """the bot's rules (engine.rs on_tx / on_tick) from our fill after the others' row jf: (reason, the row the decision saw, its time, decision slot)"""
    tW = c.o_ts[iw]; hi = 0.0; hi_t = t_fill; entry = px[jf]; flow = collections.deque(); net = 0; last = None; P = X["press"]
    for k in range(jf + 1, c.m):
        t = c.o_ts[k]; Tt = tW + X["hold"]; Ts = hi_t + X["stall"] if (X["stall"] and hi >= entry) else math.inf; T = min(Tt, Ts)
        if T < t: return ("time" if Tt <= Ts else "stall"), k - 1, T, int(c.o_slot[k - 1])
        p = px[k]
        if p > hi: hi = p; hi_t = t
        if not c.o_W[k] and P:
            sl = not c.o_buy[k]; flow.append((t, sl)); net += 1 if sl else -1; last = t
            while flow and last - flow[0][0] > P[1]: net -= 1 if flow.popleft()[1] else -1
        hit = None
        if c.o_W[k] and not c.o_buy[k] and (X["its"] or (X["early"] and X["early"][0] <= t - tW < X["early"][1] and p < X["early"][2])): hit = "its_sell"
        elif X["tp"] and p >= X["tp"]: hit = "tp"
        elif X["stop"] and 0 < p <= X["stop"]: hit = "stop"
        elif t - tW >= X["hold"]: hit = "time"
        elif P and last is not None and last - tW >= P[2] and net >= P[0]: hit = "press"
        elif X["stall"] and hi >= entry and t - hi_t >= X["stall"]: hit = "stall"
        elif X["trail"] and hi >= X["trail"][0] and p <= hi * (1 - X["trail"][1]): hit = "trail"
        if hit: return hit, k, t, int(c.o_slot[k])
    k = c.m - 1; return "end", k, c.o_ts[k], int(c.o_slot[k])


def sold(c, k, sdec, H, cost):
    kk = max(k, int(np.searchsorted(c.o_slot, sdec, "right")) - 1); return c.sellq(kk, H) * (1 - c.f) / cost - 1


NAME = {"take_profit": "tp", "sell_pressure": "press", "its_sell": "its", "complete": "compl"}
for u in UNITS:
    rows = []; miss = 0
    for p in u["book"]:
        R = RAW.get(p["mint"]); why = NAME.get(str(p.get("reason")), str(p.get("reason")))
        if not R: miss += 1; continue
        c = Coin(R, u["W"]); seen = p["seen_ms"] / 1000
        iw = next((k for k in range(c.n) if c.isW[k] and c.sig[k] == p.get("its_sig")), None)
        if iw is None:
            cand = [k for k in range(c.n) if c.isW[k] and c.buy[k] and abs(c.ts[k] - seen) <= 6]
            iw = min(cand, key=lambda k: abs(c.ts[k] - seen)) if cand else None
        ib = next((k for k in range(c.n) if c.isB[k] and c.sig[k] == p.get("buy_sig")), None)
        if iw is None or ib is None: miss += 1; continue
        ow = int(c.pos[iw]); jf = c.before(ib)
        if ow < 0 or jf is None: miss += 1; continue
        vref = float(p.get("vt_ref") or 0) or float(c.vt0[iw]); px = c.px(vref); H = float(c.tok[ib]); cost = c.qa[ib] * (1 + c.f)
        ss = set(p.get("sell_sigs") or []); isell = [k for k in range(c.n) if c.isB[k] and not c.buy[k] and k > ib and c.sig[k] in ss]
        got = sum(c.qa[k] * (1 - c.f) for k in isell); st = (p.get("stake_lamports") or 0) / 1e9
        r = dict(p=p, why=why, sec=((p.get("sell_sent_ms") or p["closed_ms"]) / 1000 - seen), net=(p.get("net_lamports") or 0) / 1e9, st=st,
                 live=(got / cost - 1) if isell and cost > 0 and why != "compl" else None, prem=float(px[jf]))
        for lab, X in (("old", u["old"]), ("new", u["new"])):
            w_, k, T, sdec = engine(c, ow, jf, float(c.ts[ib]), px, X); r[lab] = sold(c, k, sdec, H, cost); r[lab + "w"] = NAME.get(w_, w_); r[lab + "s"] = T - c.o_ts[ow]
        je = max(ow, int(np.searchsorted(c.o_slot, c.o_slot[ow] + 1, "right")) - 1); q = cost / (1 + c.f)
        if je + 1 < c.m and px[je] <= PMAX:
            H1 = c.buyt(je, q)
            if H1 > 0:
                w_, k, T, sdec = engine(c, ow, je, float(c.o_ts[je]), px, u["new"]); r["late"] = sold(c, k, sdec, H1, cost); r["latew"] = NAME.get(w_, w_)
        rows.append(r)
    pc = lambda v: "    n/a" if v is None else f"{v * 100:+7.1f}"
    print(f"\n{u['unit']} ({u['W'][:8]}): {len(u['book'])} real closed trades in its book, {len(rows)} on the tape ({miss} not: before the tape, Nov 21 13:59 UTC, or "
          f"its buy not found). % of what our buy cost on the curve; SOL at each trade's real stake.\n   OLD = its own exit, as its config has it: {xname(u['old'])}\n"
          f"   NEW = the exit it runs now: {xname(u['new'])}")
    print(f"   {'#':>4s} {'when (UTC)':11s} {'coin':8s} {'stake':>5s} {'prem':>5s} | {'LIVE':6s} {'s':>4s} {'%':>7s} {'net SOL':>8s} | {'OLD':6s} {'s':>4s} {'%':>7s} | "
          f"{'NEW':6s} {'s':>4s} {'%':>7s} | {'NEW-1':6s} {'%':>7s}")
    for r in rows:
        p = r["p"]
        print(f"   {p.get('id', 0):4d} {utc(p['seen_ms'] / 1000):%m-%d %H:%M} {p['mint'][:8]} {r['st']:5.2f} {r['prem']:5.2f} | {r['why'][:6]:6s} {r['sec']:4.0f} {pc(r['live'])} {r['net']:+8.4f} | "
              f"{r['oldw'][:6]:6s} {r['olds']:4.0f} {pc(r['old'])} | {r['neww'][:6]:6s} {r['news']:4.0f} {pc(r['new'])} | {r.get('latew', '-')[:6]:6s} {pc(r.get('late'))}")
    OK = [r for r in rows if r["live"] is not None and r["why"] not in ("hybrid", "manual")]
    S = lambda L, k: sum((r.get(k) or 0) * r["st"] for r in L)
    same = sum(r["oldw"] == r["why"] for r in OK); close = sum(abs(r["old"] - r["live"]) <= 0.02 for r in OK)
    print(f"\n   TOTALS on the {len(OK)} trades the tape can replay (graduations, hybrid and manual exits out: {len(rows) - len(OK)}):")
    print(f"      LIVE: book net {sum(r['net'] for r in OK):+.3f} SOL, on the curve {S(OK, 'live'):+.3f}")
    print(f"      OLD exit replayed from our real fill: {S(OK, 'old'):+.3f}   (the same rule as live on {same} of {len(OK)}, within 2 points on {close})")
    print(f"      NEW exit from the same real fills:    {S(OK, 'new'):+.3f}   (a full slot late, nothing of ours known: {S([r for r in OK if r.get('late') is not None], 'late'):+.3f} on "
          f"{sum(r.get('late') is not None for r in OK)})")
    print(f"      fees and tips (live curve - book net): {S(OK, 'live') - sum(r['net'] for r in OK):+.3f} SOL, about {(S(OK, 'live') - sum(r['net'] for r in OK)) / max(1, len(OK)):.4f} a trade")
print("\n   READ IT: OLD close to LIVE = the tape reproduces what this unit really did (the replay is right for it too); then NEW - LIVE is what the "
      "exit it runs now would have changed on its real trades, before the fees and tips, which are the same either way.")
