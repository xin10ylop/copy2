#!/usr/bin/env python3
# qqqpress.py (`sss qqq press`; Dec 5, the owner: "lets discuss sell pressure ... should it be related to market cap, how many holders,
# how much the sells are in percentage ... and different timers too, it starts after 30 sec no? maybe its late"). The sell-pressure
# rule as it runs (other traders' sells outnumber their buys by 5 trades within 60 s, from 30 s after its buy) counts trades: blind to
# size, to the coin's activity and to who sells. Here every variant fixed BEFORE the run, each in place of the pressure rule with the
# rest of each wallet's exit unchanged, on the deployed wallets' buys from the raw tape, bought a full slot late (the replay that
# reproduced qqq, kkk and ppp live):
#   count     net sells (trades) >= N in the window                                  N 3 / 5 / 8
#   sellers   distinct other sellers minus distinct other buyers >= N in the window  N 3 / 5
#   sol       net SOL sold by the others in the window >= X% of the SOL in the curve X 3 / 6
#   share     (sells - buys) / trades >= S in the window, 6+ trades                   S 0.4 / 0.6
#   snipers   K of the coin's first 10 buyers have sold since our fill                K 2 / 4
#   creator   the coin's creator sells (once, at any size)
# each from 0 / 10 / 30 / 60 s after its buy (creator and snipers: no window; the others 60 s), and none.
# THE RULE, fixed now: a variant replaces the running one only if it makes more in BOTH halves on the five wallets on qqq's exit,
# AND a neighbour (the next threshold, or the next start) does too: one cell among 46 alone is luck. Wallet 4 and 3SiQo8MJ apart.
#   sudo /opt/rugsnipe/rvenv/bin/python -I qqqpress.py /var/lib/rugsnipe-tape OUT_DIR WALLET8:kind:MINSOL:EXIT [...]
#   EXIT = qqq (tp 4x / 600 s / stall 180 / trail [1.5, 0.4] / its early sale) or own (no tp / 300 s / its early sale)
import collections, datetime as dt, glob, gzip, json, math, os, pickle, re, sys, time
import numpy as np
import warnings; warnings.simplefilter("ignore")

TAPE, OUT = sys.argv[1], sys.argv[2]; PJ = os.environ.get("PRICES", "/var/lib/rugsnipe-screen/sss/prices.json")
W4 = "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"; OURW = "Eao8T2Pk2aDzPWUFCA8si7oWd5ndFKfnX3HjYMpERst6"
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
SPEC = collections.OrderedDict()
for a in sys.argv[3:]:
    f = a.split(":") + ["all", "0.1", "qqq"]; SPEC[f[0]] = (f[1], float(f[2]), f[3])
EXITS = {"qqq": dict(tp=4.0, hold=600, stall=180, trail=(1.5, 0.4), early=(30, 290, 1.5)), "own": dict(tp=None, hold=300, stall=0, trail=None, early=(30, 290, 1.5))}
PMAX, FEES, ST, WIN = 1.5, 0.013, float(os.environ.get("STAKE", 0.25)), 60
STARTS = (0, 10, 30, 60)
VARS = [("none", None, None)] + [(k, v, s) for k, vals in (("count", (3, 5, 8)), ("sellers", (3, 5)), ("sol", (0.03, 0.06)), ("share", (0.4, 0.6)), ("snipers", (2, 4)))
                                  for v in vals for s in STARTS] + [("creator", 1, s) for s in STARTS]
CUR = VARS.index(("count", 5, 30))
T0 = time.time()
def prog(s): print(f"progress {(time.time() - T0) / 60:5.1f} min: {s}", file=sys.stderr, flush=True)
def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None
def vname(v): k, x, s = v; return "none" if k == "none" else f"{k} {x:g}{'%' if k == 'sol' else ''} from {s} s".replace("0.03%", "3%").replace("0.06%", "6%")


SAVE = os.path.join(OUT, "qqqpress.pkl"); os.makedirs(OUT, exist_ok=True)
if os.environ.get("REPORT_ONLY") == "1" and os.path.exists(SAVE):
    with open(SAVE, "rb") as fh: B = pickle.load(fh)
else:
    RATE = {SOLQ: 1.0, WSOL: 1.0}
    try:
        pr = json.load(open(PJ)); su = (pr.get(WSOL) or {}).get("usdPrice")
        for q_, x in pr.items():
            if su and x and x.get("usdPrice") and x.get("decimals") is not None: RATE[q_] = x["usdPrice"] / su * 1e9 / 10 ** x["decimals"]
    except Exception: pass
    RATE[SOLQ] = RATE[WSOL] = 1.0
    files = sorted((f for f in glob.glob(f"{TAPE}/tape_*.jsonl*") if "broken" not in f), key=lambda f: (os.path.basename(f).split("_")[1], f))
    def lines():
        for f in files:
            op = gzip.open if f.endswith(".gz") else open
            try:
                with op(f, "rt") as fh:
                    for l in fh: yield l
            except (EOFError, OSError): continue
    PAT = re.compile(r'"user": ?"(' + "|".join(SPEC) + ")"); FULL = {}; WINS = collections.defaultdict(list); n = 0
    for l in lines():
        n += 1
        if n % 20_000_000 == 0: prog(f"pass 1: {n:,} lines, {len(WINS):,} coins")
        if not PAT.search(l): continue
        try: r = json.loads(l)
        except Exception: continue
        if r.get("k") != "t" or not r.get("is_buy"): continue
        u = r.get("user") or ""; t = float(r.get("ts") or 0)
        if u[:8] not in SPEC or not 1.7e9 < t < 1.9e9: continue
        FULL[u[:8]] = u; W_ = WINS[r["mint"]]
        if W_ and t - 5 <= W_[-1][1]: W_[-1][1] = max(W_[-1][1], t + 700)
        else: W_.append([t - 5, t + 700])
    LISTED = set(FULL.values()); prog(f"pass 1 done: {n:,} lines, {len(WINS):,} coins bought by {len(FULL)} wallets")
    RAW = collections.defaultdict(list); CRE = {}; FIRST = collections.defaultdict(list); n = 0; kept = 0
    for l in lines():
        n += 1
        if n % 20_000_000 == 0: prog(f"pass 2: {n:,} lines, {kept:,} trades kept")
        i = l.find('"mint": "'); k = 9
        if i < 0: i = l.find('"mint":"'); k = 8
        if i < 0: continue
        m = l[i + k:l.find('"', i + k)]; W_ = WINS.get(m)
        if W_ is None: continue
        try: r = json.loads(l)
        except Exception: continue
        if r.get("k") == "c": CRE[m] = r.get("creator") or r.get("user"); continue
        if r.get("k") != "t": continue
        t = float(r.get("ts") or 0)
        if r.get("is_buy") and len(FIRST[m]) < 10 and r.get("user") not in FIRST[m]: FIRST[m].append(r.get("user"))   # (the coin's first 10 buyers, whenever)
        if not any(a <= t <= b for a, b in W_): continue
        q = r.get("quote_mint") or SOLQ; rt = RATE.get(q)
        if rt is None: continue
        qa = r.get("quote_amount") if r.get("quote_amount") is not None else r.get("sol"); vq = r.get("vquote") if r.get("vquote") is not None else r.get("vsol")
        RAW[m].append((int(r.get("slot") or 0), t, bool(r.get("is_buy")), r.get("user") or "", float(qa or 0), float(r.get("tok") or 0), float(r.get("vtok") or 0),
                       float(vq or 0), float((r.get("fee") or 0) + (r.get("creator_fee") or 0)), rt, q not in (SOLQ, WSOL)))
        kept += 1
    prog(f"pass 2 done: {kept:,} trades of {len(RAW):,} coins")
    B = collections.defaultdict(list)
    for mi, (m, R) in enumerate(RAW.items()):
        if len(R) < 6: continue
        R.sort(key=lambda r: (r[0], r[1]))
        isB = np.array([r[3] == OURW for r in R]); buy = np.array([r[2] for r in R]); tok = np.array([r[5] for r in R]); qa = np.array([r[4] for r in R])
        vt = np.array([r[6] for r in R]); vq = np.array([r[7] for r in R]); fee = np.array([r[8] for r in R])
        fr = np.where(qa > 0, fee / np.where(qa > 0, qa, 1), 0.0); fr = fr[(fr > 0) & (fr < 0.1)]; f_ = float(np.median(fr)) if len(fr) else 0.0125
        ours = np.maximum(np.cumsum(np.where(isB, np.where(buy, tok, -tok), 0.0)), 0.0); o = np.flatnonzero(~isB)
        slot = np.array([r[0] for r in R], np.int64)[o]; ts = np.array([r[1] for r in R])[o]; buy = buy[o]; users = [R[i][3] for i in o]
        vt0 = (vt + ours)[o]; K = (vt * vq)[o]; vq = vq[o]; qa = qa[o]; rate = R[0][9]; tokc = R[0][10]; nn = len(o)
        cre = CRE.get(m); fb = set(FIRST.get(m, []))
        for w in {u for u in users if u in LISTED}:
            kind, ms, ex = SPEC[w[:8]]
            if kind != "all" and tokc != (kind == "tok"): continue
            isW = np.array([u == w for u in users])
            for iw in np.flatnonzero(isW & buy):
                iw = int(iw); sol = qa[iw] * rate / 1e9
                if sol < ms - 1e-9 or nn - iw < 3: continue
                je = max(iw, int(np.searchsorted(slot, slot[iw] + 1, "right")) - 1)
                if nn - je < 2: continue
                px = (vt0[iw] / np.where(vt0 > 0, vt0, np.nan)) ** 2
                if not px[je] <= PMAX: continue
                q = ST * 1e9 / rate / (1 + f_); v0 = vt0[je]; H = v0 - K[je] / (K[je] / v0 + q)
                if not H > 0: continue
                X = EXITS[ex]; tW = ts[iw]
                # the exit without any pressure rule: (the row the decision saw, its time, its slot)
                hi = 0.0; hi_t = ts[je]; entry = px[je]; base = None
                for k in range(je + 1, nn):
                    t = ts[k]; T = min(tW + X["hold"], hi_t + X["stall"] if (X["stall"] and hi >= entry) else math.inf)
                    if T < t: base = (k - 1, T, None); break
                    p = px[k]
                    if p > hi: hi = p; hi_t = t
                    if (isW[k] and not buy[k] and X["early"][0] <= t - tW < X["early"][1] and p < X["early"][2]) or (X["tp"] and p >= X["tp"]) or t - tW >= X["hold"] \
                            or (X["stall"] and hi >= entry and t - hi_t >= X["stall"]) or (X["trail"] and hi >= X["trail"][0] and p <= hi * (1 - X["trail"][1])):
                        base = (k, t, int(slot[k])); break
                if base is None: base = (nn - 1, ts[nn - 1], None)
                kb, Tb, sb = base; end = kb if sb is not None else min(nn - 1, kb + 1)
                # the pressure measures at each others' row after our fill, up to the base exit's row
                A = np.arange(je + 1, end + 1); oth = A[~isW[A]]
                def trig(cond):   # the first others' row where cond holds, as (row, time)
                    for k in oth:
                        if cond(k): return k
                    return None
                sig = {}; t_oth = ts[oth]; sells = ~buy[oth]; solv = qa[oth] * rate / 1e9; curve = vq[oth] * rate / 1e9
                for s0 in STARTS:
                    okt = (t_oth - tW >= s0)
                    lo = np.searchsorted(t_oth, t_oth - WIN, "left")
                    cs = np.concatenate([[0], np.cumsum(sells)]); cb = np.concatenate([[0], np.cumsum(~sells)]); idx = np.arange(len(oth)) + 1
                    net = (cs[idx] - cs[lo]) - (cb[idx] - cb[lo]); ntr = idx - lo
                    css = np.concatenate([[0], np.cumsum(np.where(sells, solv, -solv))]); nsol = css[idx] - css[lo]
                    for N in (3, 5, 8):
                        j = first(okt & (net >= N)); sig[("count", N, s0)] = oth[j] if j is not None else None
                    for X_ in (0.03, 0.06):
                        j = first(okt & (nsol >= X_ * curve)); sig[("sol", X_, s0)] = oth[j] if j is not None else None
                    for S in (0.4, 0.6):
                        j = first(okt & (ntr >= 6) & (net >= S * ntr)); sig[("share", S, s0)] = oth[j] if j is not None else None
                    dq = collections.deque(); su_ = collections.Counter(); bu_ = collections.Counter(); hitd = {3: None, 5: None}
                    for jj, k in enumerate(oth):
                        t = ts[k]; dq.append((t, users[k], not buy[k])); (su_ if not buy[k] else bu_)[users[k]] += 1
                        while dq and t - dq[0][0] > WIN:
                            _, uu, ss = dq.popleft(); c_ = su_ if ss else bu_; c_[uu] -= 1
                            if c_[uu] <= 0: del c_[uu]
                        if t - tW >= s0:
                            d = len(su_) - len(bu_)
                            for N in (3, 5):
                                if hitd[N] is None and d >= N: hitd[N] = k
                        if hitd[3] is not None and hitd[5] is not None: break
                    for N in (3, 5): sig[("sellers", N, s0)] = hitd[N]
                    sold_fb = set(); hits = {2: None, 4: None}
                    for k in oth:
                        if not buy[k] and users[k] in fb: sold_fb.add(users[k])
                        if ts[k] - tW >= s0:
                            for K_ in (2, 4):
                                if hits[K_] is None and len(sold_fb) >= K_: hits[K_] = k
                    for K_ in (2, 4): sig[("snipers", K_, s0)] = hits[K_]
                    sig[("creator", 1, s0)] = trig(lambda k: cre is not None and users[k] == cre and not buy[k] and ts[k] - tW >= s0)
                def value(k, sdec):   # (sdec None: a clock decision, sold on the state it saw, as qqqexit.py)
                    kk = k if sdec is None else max(k, int(np.searchsorted(slot, sdec, "right")) - 1); v0 = vt0[kk]
                    out = K[kk] / (v0 - H) - K[kk] / v0 if v0 > H > 0 else 0.0
                    return out * (1 - f_) / (q * (1 + f_)) - 1 - FEES
                vb = value(kb, sb); res = np.empty(len(VARS), np.float32)
                for vi, v in enumerate(VARS):
                    k = None if v[0] == "none" else sig.get(v)
                    res[vi] = vb if k is None or ts[k] > Tb else value(k, int(slot[k]))
                B[w].append((float(tW), float(sol), res))
        if mi % 2000 == 0: prog(f"replay: {mi:,} of {len(RAW):,} coins")
    B = dict(B)
    with open(SAVE, "wb") as fh: pickle.dump(B, fh)

ts_ = sorted(x[0] for v in B.values() for x in v); days = sorted({int(t // 86400) for t in ts_}); TM = days[len(days) // 2] * 86400.0
utc = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc)
print(f"SELL PRESSURE, EVERY VARIANT IN PLACE OF THE RUNNING RULE, the rest of each wallet's exit unchanged ({utc(ts_[0]):%b %d} to {utc(ts_[-1]):%b %d}; half 1 before "
      f"{utc(TM):%b %d}), bought a full slot late, refused over 1.5x its price, 1.3% fees, {ST:g} SOL a copy, every copy. SOL half 1 | half 2, and the max drawdown. "
      f"The running rule: count 5 from 30 s (*). B = more than the running rule in BOTH halves.")
GROUPS = [("THE FIVE ON QQQ'S EXIT (the test)", [w for w in B if w != W4 and SPEC.get(w[:8], ("", 0, "qqq"))[2] == "qqq"]),
          ("3SiQo8MJ on its own exit (no pressure now)", [w for w in B if SPEC.get(w[:8], ("", 0, ""))[2] == "own"]), ("wallet 4, the ruler", [w for w in B if w == W4])]
for lab, ws in GROUPS:
    L = [x for w in ws for x in B[w]]
    if not L: continue
    t = np.array([x[0] for x in L]); M = np.stack([x[2] for x in L]).astype(float) * ST; o = np.argsort(t); a = t < TM
    h1 = M[a].sum(axis=0); h2 = M[~a].sum(axis=0); cum = np.cumsum(M[o], axis=0); dd = np.max(np.maximum.accumulate(np.maximum(cum, 0), axis=0) - cum, axis=0)
    better = (h1 > h1[CUR] + 1e-9) & (h2 > h2[CUR] + 1e-9)
    print(f"\n   {lab}: {len(L)} copies")
    print(f"   {'variant':26s} {'h1':>7s} {'h2':>7s} {'drawdown':>8s}")
    for vi, v in enumerate(VARS): print(f"   {vname(v):26s} {h1[vi]:+7.2f} {h2[vi]:+7.2f} {-dd[vi]:+8.2f} {'*' if vi == CUR else ''}{' B' if better[vi] else ''}")
    if lab.startswith("THE FIVE"):
        keep = []
        for vi, v in enumerate(VARS):
            if not better[vi] or v[0] in ("none",): continue
            nb = [VARS.index(n_) for n_ in VARS if n_[0] == v[0] and n_ != v and (n_[2] == v[2] or (n_[1] == v[1] and abs(STARTS.index(n_[2]) - STARTS.index(v[2])) == 1))]
            if any(better[j] for j in nb): keep.append(vi)
        print("   PASSES THE RULE (better in both halves, and a neighbour too): " + (", ".join(f"{vname(VARS[i])} ({h1[i]:+.2f} | {h2[i]:+.2f})" for i in keep) or "none: the running rule stays"))
print("\n   READ IT: 'from N s' is when the rule starts after its buy. A variant changes the bots only if it passes on the five; 3SiQo8MJ and wallet 4 "
      "are shown to see whether they agree.")
