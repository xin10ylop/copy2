#!/usr/bin/env python3
# units.py (`sss units`): ONLY the coins of the wallets our running units copy, as they are on the tape, no model (Dec 3; the owner:
# "why dont we directly only get the coins the wallets we copy?" ... "no forget about the model, just as it is"). One pass over the
# tape: every buy of 0.1+ SOL of each running unit's wallet (any coin kind: the tests filter size and kind), our copy at the end of
# its slot as sss builds it (STAKE SOL, COST a round trip, refused over PMAX x its price), and every trade of the coin for 30 min
# after its buy (1,500 trades), saved raw: who traded (another trader, the wallet, our bot), the trader's number, buy or sale, SOL,
# tokens, the price over its price after the trade, our copy's value at it. Saved as OUT/copies.pkl in sss's format, so `sss tests`
# runs on it (search, best, table, what, land; the model's options drop out: no scores).
#   sudo /opt/rugsnipe/rvenv/bin/python -I units.py /var/lib/rugsnipe-tape /var/lib/rugsnipe-screen/units [/etc/rugsnipe] [PRICES_JSON]
import collections, glob, gzip, heapq, json, os, pickle, subprocess, sys, time, tomllib
import numpy as np

TAPE, OUT = sys.argv[1], sys.argv[2]; ETC = sys.argv[3] if len(sys.argv) > 3 else "/etc/rugsnipe"
PJ = sys.argv[4] if len(sys.argv) > 4 else "/var/lib/rugsnipe-screen/sss/prices.json"
STAKE, COST, PMAX, MAXN, MAXAGE = 0.5, 0.0064, 1.5, 1500, 1800      # (sss's)
FLOOR = float(os.environ.get("FLOOR", 0.1)); WL = os.environ.get("WALLETS")   # (sss find: the candidates' list, a JSON list of addresses)
# (Dec 4, the owner: "coins first, then candidates, then the filters": sss find reads the tape ONCE for every candidate; PARTS = a JSON
# {wallet: part dir}, each finished copy streamed to its part's file as it is built, each part then saved as its own copies.pkl)
PARTS = json.load(open(os.environ["PARTS"])) if os.environ.get("PARTS") else None
if PARTS: WL = None
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
OURW = "Eao8T2Pk2aDzPWUFCA8si7oWd5ndFKfnX3HjYMpERst6"
os.makedirs(OUT, exist_ok=True); T0 = time.time()


def prog(s): print(f"progress {(time.time() - T0) / 60:5.1f} min: {s}", flush=True)


# the quote tokens' SOL rates (the last sss's prices)
RATE = {SOLQ: 1.0}
try:
    pr = json.load(open(PJ)); su = (pr.get(WSOL) or {}).get("usdPrice")
    for q, v in pr.items():
        if su and v and v.get("usdPrice") and v.get("decimals") is not None: RATE[q] = v["usdPrice"] / su * 1e9 / 10 ** v["decimals"]
    json.dump(pr, open(os.path.join(OUT, "prices.json"), "w"))
except Exception as ex: prog(f"no prices ({ex!r}): SOL coins only")
UW = set(PARTS) if PARTS else set(json.load(open(WL))) if WL else set()
for f in ([] if (WL or PARTS) else sorted(glob.glob(os.path.join(ETC, "long*.toml")))):
    try: cf = tomllib.load(open(f, "rb"))
    except Exception: continue
    n = os.path.basename(f)[:-5]
    if cf.get("copy_wallet") and (os.environ.get("ALL_UNITS") or subprocess.run(["systemctl", "is-active", "--quiet", "rugsnipe-" + n]).returncode == 0):
        UW.add(cf["copy_wallet"])
prog(f"{len(UW)} wallets ({'the list given' if WL else 'of running units'}), buys of {FLOOR:g}+ SOL; {len(RATE) - 1} quote tokens priced")


def rows():
    for f in sorted((f for f in glob.glob(f"{TAPE}/tape_*.jsonl*") if "broken" not in f), key=lambda f: (os.path.basename(f).split("_")[1], f)):
        if not os.path.exists(f):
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


def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None


C = []; DAYS_SEEN = set(); NBUILT = collections.Counter()


def flush():
    """PARTS: the copies built so far, appended to their parts' files"""
    global C
    by = collections.defaultdict(list)
    for c in C:
        by[PARTS[c["wallet"]]].append(c); NBUILT[c["wallet"][:8]] += 1
        if not c["refused"]: DAYS_SEEN.add(c["day"])
    for d, L in by.items():
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "chunks.pkl"), "ab") as fh: pickle.dump(L, fh, protocol=pickle.HIGHEST_PROTOCOL)
    C = []


def finish(w):
    R = w["rows"]; n = len(R)
    if n < 4: return
    sl = np.array([x[0] for x in R], np.int64); e = first(sl > sl[0])
    if e is None or e < 1 or n - e < 3: return
    a = np.array([x[1] for x in R], float); us = [x[2] for x in R]; b = np.array([x[3] for x in R], bool)
    q = np.array([x[4] for x in R], float); tk = np.array([x[5] for x in R], float); p = np.array([x[6] for x in R], float)
    vt = np.array([x[7] or 0 for x in R], float); vq = np.array([x[8] or 0 for x in R], float); bps = np.array([x[9] for x in R], float)
    rate = R[0][10]; j = e - 1; prem = float(p[j])
    rec = dict(wallet=w["wallet"], mint=w["mint"], t=w["t0"], day=int(w["t0"] // 86400), sol=float(q[0]), solcoin=rate == 1.0, prem=prem)
    if not (prem == prem) or prem > PMAX or vt[j] <= 0:
        rec.update(refused=True); C.append(rec); return
    Q = STAKE * 1e9 / rate; net_in = Q * 1e4 / (1e4 + bps[j]); tok = vt[j] - vt[j] * vq[j] / (vq[j] + net_in)
    with np.errstate(all="ignore"):
        vqr = vq + net_in; vtr = vt * vq / vqr
        val = (vqr - vtr * vqr / (vtr + tok)) * (1 - bps / 1e4) * rate / 1e9 - STAKE - COST
    val[:e] = np.nan; val[~np.isfinite(val)] = -STAKE
    who = np.array([1 if u == w["wallet"] else 2 if u == OURW else 0 for u in us], np.int8)[e:]
    br = b[e:]; ar = a[e:]
    names = {}; tid = np.array([names.setdefault(u, len(names)) for u in us[e:]], np.int32)
    fi = first((who == 1) & ~br)
    rec.update(refused=False, pr=p[e:].astype(np.float32), ar=ar.astype(np.float32), vr=val[e:].astype(np.float32),
               slr=(sl[e:] - sl[e]).astype(np.int32), si=np.zeros(0, np.int16), sc=np.zeros(0), nr=n - e, dec=dict(its=fi),
               od=np.where(who == 0, np.where(br, 1, -1), 0).astype(np.int8),
               raw=dict(who=who, tid=tid, buy=br.astype(np.int8), sol=q[e:].astype(np.float32), tok=tk[e:].astype(np.float32)))
    C.append(rec)


QUOTE = {}   # each copied coin's quote token (sss what reads it: no second pass over the tape)
W = {}; BYMINT = collections.defaultdict(list); due = []; seen = set(); n = 0; t_last = 0
for r in rows():
    n += 1; m, u, t = r["mint"], r["user"], r["ts"]; t_last = t; rate = RATE.get(r["quote_mint"])
    while due and due[0][0] <= t:
        _, k = heapq.heappop(due); w = W.pop(k); BYMINT[w["mint"]].remove(k)
        if not BYMINT[w["mint"]]: del BYMINT[w["mint"]]
        try: finish(w)
        except Exception as ex: print(f"(a copy not built: {ex!r})", flush=True)
    if r["is_buy"] and rate and u in UW and (u, m) not in seen:
        seen.add((u, m))
        if (r["quote_amount"] or 0) * rate / 1e9 >= FLOOR:
            W[(u, m)] = dict(wallet=u, mint=m, t0=t, vta=r["vtok"], rows=[]); BYMINT[m].append((u, m)); heapq.heappush(due, (t + MAXAGE + 1, (u, m)))
            QUOTE[m] = r["quote_mint"]
    if rate and m in BYMINT:
        q_ = (r["quote_amount"] or 0) * rate / 1e9; bp = (r["fee_bps"] or 0) + 1e4 * (r.get("creator_fee") or 0) / max(1, r["quote_amount"] or 1)
        for k in BYMINT[m]:
            w = W[k]
            if len(w["rows"]) >= MAXN or t - w["t0"] > MAXAGE: continue
            w["rows"].append((r["slot"], t - w["t0"], u, bool(r["is_buy"]), q_, float(r["tok"] or 0),
                              (w["vta"] / r["vtok"]) ** 2 if r["vtok"] else np.nan, r["vtok"], r["vquote"], bp, rate))
    if PARTS and len(C) >= 5000: flush()
    if n % 5_000_000 == 0: prog(f"{n:,} trades read, {sum(NBUILT.values()) + len(C):,} copies built, {len(W):,} open")
if PARTS:
    flush(); days = sorted(DAYS_SEEN)
    if len(days) < 2: sys.exit("too few days on the tape")
    half = days[len(days) // 2]
    for d in sorted(set(PARTS.values())):
        L = []; fn = os.path.join(d, "chunks.pkl")
        try:
            with open(fn, "rb") as fh:
                while True:
                    try: L += pickle.load(fh)
                    except EOFError: break
        except OSError: pass
        L = [c for c in L if c["t"] <= t_last - MAXAGE]
        os.makedirs(d, exist_ok=True); json.dump(QUOTE, open(os.path.join(d, "quotes.json"), "w"))
        with open(os.path.join(d, "copies.pkl"), "wb") as f:
            pickle.dump(dict(copies=L, stake=STAKE, fl=[False] * len(L), half=half, units_only=True), f, protocol=pickle.HIGHEST_PROTOCOL)
        try: os.remove(fn)
        except OSError: pass
        prog(f"{os.path.basename(d)}: {len(L):,} copies saved")
    prog(f"done: {n:,} trades read once, {sum(NBUILT.values()):,} copies of {len(NBUILT)} wallets in {len(set(PARTS.values()))} parts, "
         f"{len(days)} days, the second half from day {half}")
    sys.exit(0)
C = [c for c in C if c["t"] <= t_last - MAXAGE]
days = sorted({c["day"] for c in C if not c["refused"]})
if len(days) < 2: sys.exit("too few days on the tape")
half = days[len(days) // 2]
json.dump(QUOTE, open(os.path.join(OUT, "quotes.json"), "w"))
with open(os.path.join(OUT, "copies.pkl"), "wb") as f:
    pickle.dump(dict(copies=C, stake=STAKE, fl=[False] * len(C), half=half, units_only=True), f, protocol=pickle.HIGHEST_PROTOCOL)
by = collections.Counter(c["wallet"][:8] for c in C if not c["refused"])
prog(f"done: {n:,} trades read, {len(C):,} copies of {len(by)} wallets ({sum(c['refused'] for c in C):,} refused over {PMAX}x), "
     f"{len(days)} days, the second half from day {half}; per wallet: " + ", ".join(f"{k} {v}" for k, v in by.most_common()))
