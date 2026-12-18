#!/usr/bin/env python3
# histprice.py HIST_JSON PRICES_JSON OUT_JSON (Dec 18; the owner: "so since we stopped how much in total"): the hourly price, in USD, of
# every token wallet 4 paid with that qqq can buy (a float of the new box, WBTC / PUMP / hSOL, or a PumpSwap pool against wSOL or a
# float), plus SPCX and SOL, from GeckoTerminal (each token's first pool, hourly candles), so a buy is valued at its price AT THE BUY
# (as the bot values it live) instead of the day's Jupiter price. Writes OUT_JSON: {mint: [[hour_ts, usd], ...]}.
import hashlib, json, os, sys, time, urllib.request
exec((lambda s: s[s.index("_A58 ="):s.index("PJS = ")])(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "qqqfast.py")).read()))
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
HELDF = ["3NZ9JMVBmGAqocybic2c7LQCJScmgsAZ6vQqTDzcqmJh", "pumpCmXqMfrsAkQ5r49WcJnRayYRqmXz6ae8H7H9Dfn", "he1iusmfkpAdwvxLNGV8Y1iSbj4rUy6yMhEA3fotn9A"]
SPCX = "SPCXxcqXj6e5dJDVNovHN8744zkbhM2bYudU45BimGb"
rows = json.load(open(sys.argv[1])); P = json.load(open(sys.argv[2]))
QS = sorted({r["quote"] for r in rows if r["buy"] and r["quote"] and r["quote"] not in (SOLQ, WSOL)} - set(HELDF) - {SPCX})
ANCH = [WSOL] + HELDF; PR_ = {(q, a): _pool(q, a) for q in QS for a in ANCH}; keys = sorted(set(PR_.values())); EX = {}
for i in range(0, len(keys), 100):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "getMultipleAccounts", "params": [keys[i:i + 100], {"encoding": "base64", "dataSlice": {"offset": 0, "length": 0}}]}).encode()
    for att in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request("https://api.mainnet-beta.solana.com", body, {"Content-Type": "application/json"}), timeout=60) as r_:
                EX.update(zip(keys[i:i + 100], (v is not None for v in json.load(r_)["result"]["value"]))); break
        except Exception as e: print("rpc retry", e, file=sys.stderr); time.sleep(3 + 3 * att)
POOLQ = [q for q in QS if any(EX.get(PR_[(q, a)]) for a in ANCH)]
print(f"{len(QS)} other tokens paid with, {len(POOLQ)} with a pool: {[q[:8] for q in POOLQ]}", file=sys.stderr)
def get(u):
    for att in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"Accept": "application/json"}), timeout=30) as r_: return json.load(r_)
        except Exception as e: print("gt retry", u[-60:], e, file=sys.stderr); time.sleep(10 + 10 * att)
OUT = {}
for q in [WSOL] + HELDF + [SPCX] + POOLQ:
    pools = get(f"https://api.geckoterminal.com/api/v2/networks/solana/tokens/{q}/pools?page=1") or {}
    pid = [p["attributes"]["address"] for p in pools.get("data", [])][:1]; time.sleep(2.5)
    if not pid: print("no pool on GeckoTerminal:", q, file=sys.stderr); continue
    o = get(f"https://api.geckoterminal.com/api/v2/networks/solana/pools/{pid[0]}/ohlcv/hour?aggregate=1&limit=1000&currency=usd&token={q}") or {}
    L = sorted((int(c[0]), (float(c[1]) + float(c[4])) / 2) for c in o.get("data", {}).get("attributes", {}).get("ohlcv_list", []))
    OUT[q] = L; time.sleep(2.5)
    print(f"{q[:8]}: pool {pid[0][:8]}, {len(L)} hours" + (f", {time.strftime('%m-%d %H', time.gmtime(L[0][0]))} to {time.strftime('%m-%d %H', time.gmtime(L[-1][0]))} UTC, now ${L[-1][1]:.6g} (Jupiter ${P.get(q, {}).get('usdPrice', float('nan')):.6g})" if L else ""), file=sys.stderr)
json.dump(OUT, open(sys.argv[3], "w"))
