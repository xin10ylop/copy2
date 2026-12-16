#!/usr/bin/env python3
# poolchk.py OUT_DIR...: which quote tokens of the saved copies have a PumpSwap canonical pool against wSOL or a float held now (WBTC, PUMP, hSOL);
# writes OUT_DIR/pools.json the way qqqfast.py does (quote -> list of anchors' first letters, [] = no route)
import hashlib, json, os, pickle, sys, time, urllib.request
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "qqqfast.py")).read()   # the PDA helpers, as qqqfast.py has them
exec(_src[_src.index("_A58 ="):_src.index("PJS = ")])
SOLQ, WSOL = "11111111111111111111111111111111", "So11111111111111111111111111111111111111112"
HELDF = ["3NZ9JMVBmGAqocybic2c7LQCJScmgsAZ6vQqTDzcqmJh", "pumpCmXqMfrsAkQ5r49WcJnRayYRqmXz6ae8H7H9Dfn", "he1iusmfkpAdwvxLNGV8Y1iSbj4rUy6yMhEA3fotn9A"]
HELD = {m[:8] for m in HELDF}
need = sorted({x[4] for d in sys.argv[1:] for v in pickle.load(open(os.path.join(d, "qqqexit.pkl"), "rb")).values() for x in v} - {SOLQ, WSOL} - set(HELDF))
ANCH = [WSOL] + HELDF; PR_ = {(q, a): _pool(q, a) for q in need for a in ANCH if a != q}; keys = sorted(set(PR_.values())); EX = {}
for i in range(0, len(keys), 100):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "getMultipleAccounts", "params": [keys[i:i + 100], {"encoding": "base64", "dataSlice": {"offset": 0, "length": 0}}]}).encode()
    for att in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(os.environ.get("POOL_RPC", "https://api.mainnet-beta.solana.com"), body, {"Content-Type": "application/json"}), timeout=60) as r_:
                EX.update(zip(keys[i:i + 100], (v is not None for v in json.load(r_)["result"]["value"]))); break
        except Exception as e: print("retry", e, file=sys.stderr); time.sleep(3 + 3 * att)
POOLS = {q: [a[:8] for a in ANCH if a != q and EX[PR_[(q, a)]]] for q in need if all(PR_[(q, a)] in EX for a in ANCH if a != q)}
for d in sys.argv[1:]: json.dump(POOLS, open(os.path.join(d, "pools.json"), "w"))
for q in need: print(q, POOLS.get(q, "?"))
