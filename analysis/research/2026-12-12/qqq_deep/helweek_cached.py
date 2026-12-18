#!/usr/bin/env python3
# helweek.py (Dec 5; the owner: "here is a fresh helius key, get a week before the tape, for more validation on our wallets, just as
# extra"). The box's tape starts Nov 21 13:59 UTC. This builds the days before it from Helius, IN THE TAPE'S OWN FORMAT, for the coins
# the listed wallets bought, so the same replay (qqqexit.py, qqqreal.py ...) runs on it unchanged: days none of our picks ever saw.
#  1. each wallet's own transactions FROM..TO (getTransactionsForAddress, successful only), its pump.fun curve buys of MINSOL+ SOL;
#  2. each bought coin's curve trades from 15 slots before the buy to 3,400 slots after (about 22 minutes; the tape replay keeps
#     5 s before to 1,300 s after), every transaction in block order (slot, transaction index), decoded from the TradeEvent;
#  3. tape_YYYYMMDD.jsonl, one row a trade: k "t", mint, slot, ts, is_buy, user, quote_mint, quote_amount, tok, vtok, vquote, fee,
#     creator_fee (as rugsnipe-tape writes them), and prices.json (Jupiter, today's price of each quote token: as the box's sss).
# ts: the block's time is whole seconds; within a coin it is spread by slot (0.4 s a slot) inside that second.
# Cached in OUT (histories and coin paths): a second run fetches only what is missing. The key is read from HELIUS_URL, never printed.
#   HELIUS_URL=... python3 -I helweek.py OUT FROM TO WALLET[:MINSOL[:KIND]] ...   (FROM / TO = YYYY-MM-DD[THH:MM], UTC; KIND all | tok | sol)
import collections, concurrent.futures as cf, datetime as dt, gzip, hashlib, json, os, struct, sys, time, urllib.request

OUT, FROM, TO = sys.argv[1], sys.argv[2], sys.argv[3]; WAL = [(a.split(":")[0], float((a.split(":") + ["0.1"])[1]), (a.split(":") + ["0.1", "all"])[2]) for a in sys.argv[4:]]
URL = os.environ["HELIUS_URL"]; os.makedirs(f"{OUT}/hist", exist_ok=True); os.makedirs(f"{OUT}/paths", exist_ok=True)
pt = lambda s: int(dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp())
T_LO, T_HI = pt(FROM), pt(TO)
PUMP = "6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P"; TAG = bytes.fromhex("e445a52e51cb9a1d"); DISC = hashlib.sha256(b"event:TradeEvent").digest()[:8]
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
A = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"; AI = {c: i for i, c in enumerate(A)}
def b58e(b):
    n = int.from_bytes(b, "big"); s = ""
    while n: n, r = divmod(n, 58); s = A[r] + s
    return "1" * (len(b) - len(b.lstrip(b"\0"))) + s
def b58d(s):
    n = 0
    for c in s: n = n * 58 + AI[c]
    b = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    return b"\0" * (len(s) - len(s.lstrip("1"))) + b
T0 = time.time()
def prog(s): print(f"{(time.time() - T0) / 60:5.1f} min: {s}", flush=True)


def decode(d):   # the pump.fun TradeEvent (cmodel.py's decode_trade, the fields the tape keeps)
    o = [0]
    def take(n):
        if o[0] + n > len(d): raise IndexError
        v = d[o[0]:o[0] + n]; o[0] += n; return v
    left = lambda: len(d) - o[0]; u64 = lambda: struct.unpack("<Q", take(8))[0]; opt = lambda f: f() if left() else None
    e = dict(mint=b58e(take(32)), sol=u64(), tok=u64(), buy=take(1)[0] == 1, user=b58e(take(32)), ts=struct.unpack("<q", take(8))[0], vsol=u64(), vt=u64())
    opt(u64); opt(u64); opt(lambda: take(32)); e["fee_bps"] = opt(u64); e["fee"] = opt(u64)
    opt(lambda: take(32)); e["cfee_bps"] = opt(u64); e["cfee"] = opt(u64); opt(lambda: take(1)); opt(u64); opt(u64); opt(u64); opt(u64)
    if left(): n = struct.unpack("<I", take(4))[0]; take(n)
    opt(lambda: take(1)); opt(u64); opt(u64); opt(u64); opt(u64)
    if left(): n = struct.unpack("<I", take(4))[0]; take(34 * n)
    e["quote_mint"] = opt(lambda: b58e(take(32))); e["q"] = opt(u64); e["vq"] = opt(u64)
    return e
def events(tx):
    ks = tx["transaction"]["message"]["accountKeys"]; la = tx["meta"].get("loadedAddresses") or {}; ks = ks + la.get("writable", []) + la.get("readonly", [])
    out = []
    for g in tx["meta"].get("innerInstructions") or []:
        for ix in g["instructions"]:
            if ks[ix["programIdIndex"]] != PUMP: continue
            raw = b58d(ix.get("data", ""))
            if raw[:8] == TAG and raw[8:16] == DISC:
                try: out.append(decode(raw[16:]))
                except Exception: pass
    return out
def gtfa(addr, flt, order):
    """every successful transaction of addr under the filter, full, in pages of 100 (Helius getTransactionsForAddress)"""
    txs, tok = [], None
    for _ in range(int(os.environ.get("MAXPAGES", 400))):
        prm = {"transactionDetails": "full", "limit": 100, "sortOrder": order, "encoding": "json", "maxSupportedTransactionVersion": 1,
               "filters": {"status": "succeeded", **flt}}
        if tok: prm["paginationToken"] = tok
        j = None
        for a in range(12):
            try:
                with urllib.request.urlopen(urllib.request.Request(URL, json.dumps({"jsonrpc": "2.0", "id": 1, "method": "getTransactionsForAddress", "params": [addr, prm]}).encode(),
                                                                    {"Content-Type": "application/json"}), timeout=120) as r: j = json.load(r)
                if "result" in j: break
                if a == 11 or (j.get("error") or {}).get("code") not in (429, -32429, -32005, -32603): raise RuntimeError(f"helius: {str(j.get('error'))[:200]}")
            except urllib.error.HTTPError as ex:
                if ex.code not in (429, 500, 502, 503, 504): raise RuntimeError(f"helius HTTP {ex.code}")
            except (OSError, ValueError): pass
            time.sleep(min(2 ** a, 30))
        if not j or "result" not in j: raise RuntimeError("helius: no result")
        txs += j["result"]["data"]; tok = j["result"].get("paginationToken")
        if not tok: break
    else: prog(f"WARNING {addr[:8]}: MAXPAGES reached, the rest left out")
    return txs

# 1. the wallets' buys
BUYS = []; QS = set()
for w, mins, kind in WAL:
    p = f"{OUT}/hist/{w[:8]}_{T_LO}_{T_HI}.json"
    if not os.path.exists(p):
        rows = []
        for tx in gtfa(w, {"blockTime": {"gte": T_LO, "lt": T_HI}}, "asc"):
            for e in events(tx):
                if e["user"] == w: rows.append(dict(m=e["mint"], slot=tx["slot"], t=tx["blockTime"], buy=e["buy"], q=e["q"] or e["sol"],
                                                     quote=e["quote_mint"] if e.get("q") else None))
        json.dump(rows, open(p + ".tmp", "w")); os.replace(p + ".tmp", p)
    rows = json.load(open(p)); QS |= {r["quote"] for r in rows if r["quote"] and r["quote"] not in (SOLQ, WSOL)}
    BUYS += [(w, mins, kind, r) for r in rows if r["buy"]]
    prog(f"{w[:8]}: {sum(1 for r in rows if r['buy'])} curve buys, {sum(1 for r in rows if not r['buy'])} sales, {len({r['m'] for r in rows})} coins")
P = {}
QL = sorted(QS)
for i in range(0, len(QL), 40):
    for a in range(4):
        try: P.update({k: v for k, v in json.load(urllib.request.urlopen("https://lite-api.jup.ag/price/v3?ids=" + ",".join(QL[i:i + 40] + [WSOL]), timeout=20)).items() if v}); break
        except Exception: time.sleep(5 * (a + 1))
if WSOL not in P:
    P.update({k: v for k, v in json.load(urllib.request.urlopen("https://lite-api.jup.ag/price/v3?ids=" + WSOL, timeout=20)).items() if v})
json.dump(P, open(f"{OUT}/prices.json", "w"))
su = P[WSOL]["usdPrice"]
def sol_of(r):
    q = r["quote"]
    if not q or q in (SOLQ, WSOL): return r["q"] / 1e9
    x = P.get(q)
    return r["q"] * x["usdPrice"] / su / 10 ** x["decimals"] if x and x.get("usdPrice") and x.get("decimals") is not None else None
WANTED = collections.defaultdict(list); skip = collections.Counter()
for w, mins, kind, r in BUYS:
    tokc = bool(r["quote"]) and r["quote"] not in (SOLQ, WSOL)
    if kind != "all" and tokc != (kind == "tok"): skip["kind"] += 1; continue
    s = sol_of(r)
    if s is None: skip["unpriced"] += 1; continue
    if s < mins - 1e-9: skip["small"] += 1; continue
    WANTED[r["m"]].append(r["slot"])
if os.environ.get("WANT"):   # (Dec 18: the buys picked by hpsel.py, sized at the price of their hour, in place of the line at today's price)
    WANTED = collections.defaultdict(list, {m: list(v) for m, v in json.load(open(os.environ["WANT"])).items()}); skip = collections.Counter({"by WANT": 1})
prog(f"{sum(len(v) for v in WANTED.values())} buys of {len(WANTED)} coins to fetch (left out: {dict(skip)})")

# 2. each coin's curve trades around the buys
def windows(slots):
    W_ = []
    for s in sorted(slots):
        if W_ and s - 15 <= W_[-1][1]: W_[-1][1] = max(W_[-1][1], s + 3400)
        else: W_.append([s - 15, s + 3400])
    return W_
def coin(m):
    out = []
    for lo, hi in windows(WANTED[m]):
        p = f"{OUT}/paths/{m}_{lo}_{hi}.json.gz"
        if not os.path.exists(p) and os.environ.get("CACHE_ONLY"):
            return m, None  # Helius out of credits: coins not downloaded yet are left out
        if not os.path.exists(p):
            rows = []
            for tx in gtfa(m, {"slot": {"gte": lo, "lte": hi}}, "asc"):
                for k, e in enumerate(events(tx)):
                    if e["mint"] != m: continue
                    q = e["q"] or e["sol"]; vq = e["vq"] or e["vsol"]; qm = e["quote_mint"] if e.get("q") else None
                    rows.append(dict(slot=tx["slot"], ix=tx.get("transactionIndex", 10 ** 6), k=k, bt=tx["blockTime"], sig=tx["transaction"]["signatures"][0], is_buy=e["buy"],
                                     user=e["user"], quote_mint=qm, quote_amount=q, tok=e["tok"], vtok=e["vt"], vquote=vq,
                                     fee=e["fee"] if e.get("fee") is not None else q * (e["fee_bps"] or 0) / 1e4,
                                     creator_fee=e["cfee"] if e.get("cfee") is not None else q * (e["cfee_bps"] or 0) / 1e4))
            with gzip.open(p + ".tmp", "wt") as fh: json.dump(rows, fh)
            os.replace(p + ".tmp", p)
        out += json.load(gzip.open(p))
    return m, out
ALL = {}; done = 0; MISSING = []
with cf.ThreadPoolExecutor(int(os.environ.get("AT_ONCE", 4))) as ex:
    for m, rows in ex.map(coin, list(WANTED)):
        if rows is None: MISSING.append(m); continue
        ALL[m] = rows; done += 1
        if done % 50 == 0: prog(f"coins: {done} of {len(WANTED)}")
prog(f"coins: {done} of {len(WANTED)}, {sum(len(v) for v in ALL.values()):,} trades; not downloaded: {len(MISSING)}")
json.dump(MISSING, open(f"{OUT}/missing.json", "w"))

# 3. the tape files
DAY = collections.defaultdict(list)
for m, rows in ALL.items():
    seen = set(); rows = sorted(rows, key=lambda r: (r["slot"], r["ix"], r["k"]))
    rows = [r for r in rows if (r["sig"], r["k"]) not in seen and not seen.add((r["sig"], r["k"]))]
    if not rows: continue
    s0, t0 = rows[0]["slot"], rows[0]["bt"]
    for r in rows:
        ts = min(max(t0 + (r["slot"] - s0) * 0.4, r["bt"]), r["bt"] + 0.999)
        d = dict(k="t", mint=m, slot=r["slot"], ts=round(ts, 3), is_buy=r["is_buy"], user=r["user"], quote_mint=r["quote_mint"], quote_amount=r["quote_amount"],
                 tok=r["tok"], vtok=r["vtok"], vquote=r["vquote"], fee=r["fee"], creator_fee=r["creator_fee"])
        DAY[dt.datetime.fromtimestamp(r["bt"], dt.timezone.utc).strftime("%Y%m%d")].append(((r["slot"], r["ix"], r["k"]), d))
os.makedirs(f"{OUT}/tape", exist_ok=True)
for day, L in sorted(DAY.items()):
    L.sort(key=lambda x: x[0])
    with open(f"{OUT}/tape/tape_{day}.jsonl", "w") as fh:
        for _, d in L: fh.write(json.dumps(d) + "\n")
prog(f"tape: {', '.join(f'{d} {len(L):,}' for d, L in sorted(DAY.items()))} rows in {OUT}/tape; prices {OUT}/prices.json")
