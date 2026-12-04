#!/usr/bin/env python3
# qqqfloats.py (`sss qqq floats`; Dec 5, the owner: "they all trade tokens? to remove any unnecessary tokens we have"): which token each
# deployed wallet's coins are priced in, so that only the floats they use are held. From sss find clean's saved copies (their buys
# of 0.5+ SOL) and each part's quotes.json (a coin's quote token), no tape read, a few minutes.
#   sudo /opt/rugsnipe/rvenv/bin/python -I qqqfloats.py /var/lib/rugsnipe-screen/findclean WALLET8:kind [...]
import collections, glob, json, os, pickle, sys, tomllib
FC = sys.argv[1]; WANT = dict((a.split(":") + ["all"])[:2] for a in sys.argv[2:])
SYM = {"3NZ9JMVB": "WBTC", "pumpCmXq": "PUMP", "SPCXxcqX": "SPCX", "TTWofwAg": "TTWO", "he1iusmf": "hSOL", "Xsc9qvGR": "NVDAx", "EPjFWdd5": "USDC", "98kfF7rm": "PAID"}
try: FLOATS = set(tomllib.load(open("/etc/rugsnipe/long.toml", "rb")).get("floats") or [])
except Exception: FLOATS = set()
N = collections.defaultdict(collections.Counter); N3 = collections.defaultdict(collections.Counter); T = []
for d in sorted(glob.glob(os.path.join(FC, "part_*"))):
    try:
        with open(os.path.join(d, "copies.pkl"), "rb") as fh: C = pickle.load(fh)["copies"]
    except Exception: continue
    try: Q = json.load(open(os.path.join(d, "quotes.json")))
    except Exception: Q = {}
    for c in C:
        w = c["wallet"][:8]
        if w not in WANT or c.get("solcoin") is None: continue
        q = "SOL" if c["solcoin"] else (Q.get(c["mint"]) or "?"); T.append((w, float(c["t"]), q))
t1 = max(x[1] for x in T) if T else 0
for w, t, q in T:
    N[w][q] += 1
    if t >= t1 - 3 * 86400: N3[w][q] += 1
lab = lambda q: "SOL" if q == "SOL" else SYM.get(q[:8], q[:6]) + ("" if q in FLOATS else " (not a float)")
print("WHICH TOKEN EACH WALLET'S COINS ARE PRICED IN (its buys of 0.5+ SOL on the tape; in brackets the last 3 days). A float is needed only for a token "
      "a deployed wallet pays with, and only for the wallets set to copy token coins.")
ALLQ = collections.Counter(); ALL3 = collections.Counter()
for w, kind in WANT.items():
    c = N.get(w, {}); tot = sum(c.values())
    print(f"   {w} (copies: {kind}): " + (", ".join(f"{lab(q)} {n} ({N3[w].get(q, 0)})" for q, n in sorted(c.items(), key=lambda x: -x[1])) if tot else "no buys found"))
    if kind != "sol":
        for q, n in c.items():
            if q != "SOL": ALLQ[q] += n; ALL3[q] += N3[w].get(q, 0)
print("\n   THE TOKENS THE DEPLOYED WALLETS PAY WITH (the wallets copied on token coins), all together: "
      + (", ".join(f"{lab(q)} {n} ({ALL3[q]})" for q, n in ALLQ.most_common()) or "none"))
print("   OUR FLOATS NO DEPLOYED WALLET USED: " + (", ".join(SYM.get(f[:8], f[:6]) for f in sorted(FLOATS) if ALLQ.get(f, 0) == 0) or "none"))
