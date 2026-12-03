#!/usr/bin/env python3
# fwdrank.py (the end of `sss find forward`): every part's fwd.json added up. Each candidate's setup picked on block 1, sss find's pass
# rule on block 2, and its SOL on block 3: days neither saw (the last HOLD days, or the last third). Then the PASS wallets with each
# extra filter (Dec 4, the owner: "add average tp 0.8 ... and add filters to be close to qqq, the time he buys into coins"), each judged
# on block 3 the same way. In SOL, at 0.25 SOL a copy, one copy at a time, each wallet on its own picked setup.
#   python3 -I fwdrank.py FIND_DIR
import datetime as dt, glob, json, os, sys

F = sys.argv[1]; FN = sys.argv[2] if len(sys.argv) > 2 else "fwd.json"; R = []; TH = None; TPMIN = 0
for f in sorted(glob.glob(os.path.join(F, "part_*", FN))):
    try: d = json.load(open(f)); R += d["rows"]; TH = TH or d["thirds"]; TPMIN = d.get("tpmin") or TPMIN
    except Exception: pass
if not R: sys.exit("no part has fwd.json yet: sss find forward")
day = lambda d: dt.datetime.fromtimestamp(d * 86400, dt.timezone.utc).strftime("%b %d")
W4 = "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"
if TPMIN: print(f"SECOND RUN: the search allowed only setups whose take profit sold {TPMIN:g}+ copies a day on block 1 (one copy at a time); "
               f"a wallet with no such setup is out")
print(f"SSS FIND FORWARD: does the way we pick wallets work on days it never saw? {len(R)} candidates. Block 1 {day(TH[0])}-{day(TH[1] - 1)}: "
      f"each wallet's setup picked | block 2 {day(TH[1])}-{day(TH[2] - 1)}: the pass rule and the filters | block 3 {day(TH[2])}-{day(TH[3])}: "
      f"UNSEEN. SOL at 0.25 a copy, one copy at a time, each wallet on its own picked setup.")
T = [r for r in R if r["why"] != "too few copies" and not r["why"].startswith("no setup")]
P = [r for r in T if r["ok"]]
g = lambda r, k, d=None: r.get(k) if r.get(k) is not None else d
FILTERS = [
    ("every searched wallet", T),
    ("FAIL (searched, not passed)", [r for r in T if not r["ok"]]),
    ("PASS (sss find as it is)", P),
    ("PASS + take profit hit 0.5+ a day", [r for r in P if g(r, "tpd", 0) >= 0.5]),
    ("PASS + take profit hit 0.8+ a day", [r for r in P if g(r, "tpd", 0) >= 0.8]),
    ("PASS + buys like qqq (coin age <= 10 s)", [r for r in P if g(r, "agemed", 1e9) <= 10]),
    ("PASS + both of those", [r for r in P if g(r, "tpd", 0) >= 0.8 and g(r, "agemed", 1e9) <= 10]),
    ("PASS + the wallet itself (see below)", [r for r in P if g(r, "ownpct", -1e9) >= 14 and g(r, "fast", 1) <= 0.18 and g(r, "perday", 1e9) <= 40]),
    ("PASS + take profit 0.8+ + the wallet itself", [r for r in P if g(r, "tpd", 0) >= 0.8 and g(r, "ownpct", -1e9) >= 14
                                                     and g(r, "fast", 1) <= 0.18 and g(r, "perday", 1e9) <= 40]),
]
print(f"\n   {'':46s} {'wallets':>7s} | {'block 2 SOL':>11s} {'a wallet':>9s} | {'BLOCK 3 SOL':>11s} {'a wallet':>9s} {'copies':>7s} {'wallets up':>11s}")
for lab, G in FILTERS:
    if not G: print(f"   {lab:46s} {0:7d} |"); continue
    s2 = sum(r["s"][1] for r in G); s3 = sum(r["s"][2] for r in G); n3 = sum(r["n"][2] for r in G); up = sum(r["s"][2] > 0 for r in G)
    print(f"   {lab:46s} {len(G):7d} | {s2:+11.2f} {s2 / len(G):+9.3f} | {s3:+11.2f} {s3 / len(G):+9.3f} {n3:7d} {up:5d} of {len(G):<4d}")
print(f"   ({sum(r['why'] == 'too few copies' for r in R)} candidates had under 20 buyable copies in block 1 or 2: not searched; "
      f"{sum(r['why'].startswith('no setup') for r in R)} had no setup whose take profit hits often enough.) \"The wallet itself\" = on blocks 1-2, "
      f"its own SOL on its coins at least +14% of what it put in, it sold within 10 s on at most 18% of its coins, and at most 40 coins a day.")
print("   THE ANSWER: a filter helps only if its wallets make more SOL a wallet on block 3 than PASS alone and stay positive there. Block 3 is "
      "short: a few coins can swing one wallet, so read the groups, not single wallets.")
q = next((r for r in R if r["wallet"] == W4), None)
if q: print(f"\n   wallet 4 (qqq) on the same test: {q['why']}; block 1 | 2 | 3 {q['s'][0]:+.2f} | {q['s'][1]:+.2f} | {q['s'][2]:+.2f} SOL; take profit "
            f"{g(q, 'tpd', 0):.1f} a day; coin age at its buy {g(q, 'agemed', float('nan')):.0f} s")
print(f"\n   THE PASS WALLETS: block 1 | block 2 | block 3 SOL, copies, take profit hits a day, coin age at its buy (median s), its own SOL "
      f"on its coins, fast sales, coins a day; the setup picked on block 1")
for r in sorted(P, key=lambda r: -r["s"][1]):
    print(f"   {r['wallet'][:8]} {r['s'][0]:+7.2f} | {r['s'][1]:+7.2f} | {r['s'][2]:+7.2f}  {r['n'][0]:3d}|{r['n'][1]:3d}|{r['n'][2]:<3d} "
          f"tp {g(r, 'tpd', 0):4.1f}/d  age {g(r, 'agemed', float('nan')):6.0f} s  own {g(r, 'ownsol', 0):+7.2f} ({g(r, 'ownpct', float('nan')):+5.1f}%)  "
          f"fast {g(r, 'fast', float('nan')):4.0%}  {g(r, 'perday', 0):5.1f}/d   {r['slice']}; {r['exit']}")
