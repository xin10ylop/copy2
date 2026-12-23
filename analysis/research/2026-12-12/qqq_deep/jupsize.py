#!/usr/bin/env python3
# jupsize.py HIST_JSON OUT_JSON (Dec 23): every token buy of wallet 4 sized in SOL at the price OF ITS MINUTE, from Jupiter's charts (the
# bot's own price source): hourly candles for every token it paid with, then the minute candle for each buy whose hourly size is 0.6-3 SOL.
# OUT_JSON: {"size": {"mint|slot": sol}, "how": {...: "minute" | "hour"}, "route": {quote: "held" | "pool" | "none"}}
import bisect, collections, concurrent.futures as cf, hashlib, json, os, sys, threading, time, urllib.request
exec((lambda s: s[s.index("_A58 ="):s.index("PJS = ")])(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "qqqfast.py")).read()))
SOLQ, WSOL = "1" * 32, "So11111111111111111111111111111111111111112"
HELDF = ["3NZ9JMVBmGAqocybic2c7LQCJScmgsAZ6vQqTDzcqmJh", "pumpCmXqMfrsAkQ5r49WcJnRayYRqmXz6ae8H7H9Dfn", "he1iusmfkpAdwvxLNGV8Y1iSbj4rUy6yMhEA3fotn9A"]
UA = {"Accept": "application/json", "User-Agent": "Mozilla/5.0"}; T0 = time.time(); N429 = [0]
def rpc(method, params):
    b = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    for k in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request("https://api.mainnet-beta.solana.com", b, {"Content-Type": "application/json"}), timeout=40) as r:
                j = json.load(r)
                if "result" in j: return j["result"]["value"]
        except Exception: pass
        time.sleep(2 + 2 * k)
    raise SystemExit(f"rpc {method} failed")
def chart(q, iv, to, n):
    for k in range(9):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"https://datapi.jup.ag/v2/charts/{q}?interval={iv}&baseAsset=usd&to={int(to) * 1000}&candles={n}&type=price", headers=UA), timeout=30) as r:
                return [(int(c["time"]), c["open"], c["close"]) for c in json.load(r)["candles"]]
        except urllib.error.HTTPError as e: N429[0] += e.code == 429
        except Exception: pass
        time.sleep(1.5 * (k + 1))
    return None
def price(C, t, step):
    """the price at t: the open of the candle t is in, or the close of the last one before it"""
    i = bisect.bisect_right([c[0] for c in C], t) - 1
    if i < 0: return None
    return C[i][1] if t < C[i][0] + step else C[i][2]
rows = [r for r in json.load(open(sys.argv[1])) if r["buy"] and r["quote"] and r["quote"] not in (SOLQ, WSOL)]
QS = sorted({r["quote"] for r in rows}); O = [q for q in QS if q not in HELDF]; hi = max(r["t"] for r in rows)
PR = {(q, a): _pool(q, a) for q in O for a in [WSOL] + HELDF}; keys = sorted(set(PR.values())); EX = {}
for i in range(0, len(keys), 100): EX.update(zip(keys[i:i + 100], (v is not None for v in rpc("getMultipleAccounts", [keys[i:i + 100], {"encoding": "base64", "dataSlice": {"offset": 0, "length": 0}}]))))
ROUTE = {q: "held" if q in HELDF else "pool" if any(EX[PR[(q, a)]] for a in [WSOL] + HELDF) else "none" for q in QS}
DEC = {}
for i in range(0, len(QS), 100):
    for q, v in zip(QS[i:i + 100], rpc("getMultipleAccounts", [QS[i:i + 100], {"encoding": "jsonParsed"}])): DEC[q] = v["data"]["parsed"]["info"]["decimals"] if v else None
print(f"{len(rows)} token buys, {len(QS)} tokens: {dict(collections.Counter(ROUTE.values()))}; {time.time() - T0:.0f} s", flush=True)
with cf.ThreadPoolExecutor(5) as ex:
    SH = chart(WSOL, "1_HOUR", hi + 60, 480); SM = {}
    HR = dict(zip(QS, ex.map(lambda q: chart(q, "1_HOUR", hi + 60, 480), QS)))
    print(f"hourly: {sum(1 for v in HR.values() if v)} of {len(QS)} tokens, first SOL candle {time.strftime('%m-%d %H', time.gmtime(SH[0][0]))}; {N429[0]} refusals; {time.time() - T0:.0f} s", flush=True)
    SIZE, HOW, EDGE = {}, {}, []
    for r in rows:
        k = f"{r['m']}|{r['slot']}"; C = HR[r["quote"]]; u = price(C, r["t"], 3600) if C else None; s = price(SH, r["t"], 3600)
        if u is None or not s or DEC[r["quote"]] is None: HOW[k] = "none"; EDGE.append((k, r)) if ROUTE[r["quote"]] != "none" else None; continue
        SIZE[k] = r["q"] / 10 ** DEC[r["quote"]] * u / s; HOW[k] = "hour"
        if ROUTE[r["quote"]] != "none" and 0.6 <= SIZE[k] <= 3: EDGE.append((k, r))
    print(f"{len(EDGE)} buyable buys to size at their minute", flush=True)
    for (k, r), a, b in zip(EDGE, ex.map(lambda e: chart(e[1]["quote"], "1_MINUTE", e[1]["t"] + 60, 30), EDGE), ex.map(lambda e: chart(WSOL, "1_MINUTE", e[1]["t"] + 60, 30), EDGE)):
        u = price(a, r["t"], 60) if a else None; s = price(b, r["t"], 60) if b else None
        if u and s: SIZE[k] = r["q"] / 10 ** DEC[r["quote"]] * u / s; HOW[k] = "minute"
json.dump({"size": SIZE, "how": HOW, "route": ROUTE}, open(sys.argv[2], "w"))
print(dict(collections.Counter(HOW.values())), f"{N429[0]} refusals; {time.time() - T0:.0f} s", flush=True)
