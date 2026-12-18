#!/usr/bin/env python3
# hpsel.py HIST_JSON PRICES_JSON HP_JSON SOL_CG_JSON MINSOL: wallet 4's token buys, sized at the price of their hour; prints how many
# cross the line either way; writes WANT_JSON (argv[6]: {mint: [slots]}, the buys 1.3+ either way) for `WANT=WANT_JSON helweek_cached.py`
import json, sys, collections, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import hpcore
rows = json.load(open(sys.argv[1])); P = json.load(open(sys.argv[2])); ratio = hpcore.load(sys.argv[3], sys.argv[4], sys.argv[2]); MIN = float(sys.argv[5])
su = P[hpcore.WSOL]["usdPrice"]; C = collections.Counter(); WANT = collections.defaultdict(list)
for r in rows:
    q = r["quote"]
    if not r["buy"] or not q or q in (hpcore.SOLQ, hpcore.WSOL): continue
    x = P.get(q) or {}
    if not x.get("usdPrice"): C["unpriced now"] += 1; continue
    now = r["q"] * x["usdPrice"] / su / 10 ** x["decimals"]; k = ratio(q, r["t"])
    hist = now * k if k else now
    if k is None and now >= MIN * 0.5: C["no history (today's price kept)"] += 1
    if now >= MIN and hist >= MIN: C["1.3+ both ways"] += 1
    elif now >= MIN: C["1.3+ today, under at its hour"] += 1
    elif hist >= MIN: C["under today, 1.3+ at its hour"] += 1
    if hist >= MIN or now >= MIN: WANT[r["m"]].append(r["slot"])
print(dict(C)); json.dump(WANT, open(sys.argv[6], "w")); print(len(WANT), "coins (either way)")
