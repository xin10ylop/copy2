# Our bot wallets now: SOL, every token held (both token programs), the last transaction. Key from HELIUS_URL, never printed.
#   python3 -I ours.py WALLET...
import json, os, sys, time, urllib.request, datetime as dt
U = os.environ["HELIUS_URL"]
def call(m, p):
    for a in range(10):
        try:
            b = json.dumps({"jsonrpc": "2.0", "id": 1, "method": m, "params": p}).encode()
            r = json.loads(urllib.request.urlopen(urllib.request.Request(U, b, {"Content-Type": "application/json"}), timeout=30).read())
            if "result" in r: return r["result"]
        except Exception: pass
        time.sleep(min(2 ** a, 20))
    sys.exit(f"{m}: no answer")
for w in sys.argv[1:]:
    bal = call("getBalance", [w])["value"] / 1e9; toks = []
    for prog in ("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA", "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"):
        for a in call("getTokenAccountsByOwner", [w, {"programId": prog}, {"encoding": "jsonParsed"}])["value"]:
            i = a["account"]["data"]["parsed"]["info"]; amt = float(i["tokenAmount"]["uiAmount"] or 0)
            if amt > 0: toks.append((i["mint"], amt))
    s = call("getSignaturesForAddress", [w, {"limit": 1}])
    last = dt.datetime.fromtimestamp(s[0]["blockTime"], dt.UTC).strftime("%Y-%m-%d %H:%M") if s else "-"
    print(f"{w}  {bal:.4f} SOL, last transaction {last} UTC, {len(toks)} tokens held", flush=True)
    for m, a in toks: print(f"    {m} {a:,.4f}")
