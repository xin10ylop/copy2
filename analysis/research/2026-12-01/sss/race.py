#!/usr/bin/env python3
# race.py (`sss race`; Dec 5, the owner chose "go where nobody races: token coins that need our routes"). Before any search, the
# premise itself: is a TOKEN coin (priced in a float, bought through our multi-hop route) raced less than a SOL coin in the slot
# after the copied wallet's buy? If it is, the price where our buy lands (one slot late) is close to the price at the end of its
# slot, the price every test used, and the copy edge measured there is one a late bot can still take (as qqq: 0.993x the test).
# If token coins jump as much as SOL coins, the idea is wrong and nothing needs building.
# Reads sss find clean's saved copies (every part's copies.pkl: every copyable wallet's buys of 0.5+ SOL, no setup, no ranking),
# no tape read, a few minutes. For each copy: the price at the end of its slot (prem, over the price its buy left) and where our
# buy lands: land1 = after the first trade of the next slot, landslot = after its last; the jump = land / end of its slot.
# RESULT (Dec 5, the box, findclean's copies): NOT raced less. land1 median 1.001 SOL coins (634,787 copies, 3,173 wallets), 1.002
# token coins (117,047, 3,005), 1.009 wallet 4 (496); p90 1.036 / 1.037 / 1.045. The premise is false: the route keeps no one out.
# What it shows instead: the AVERAGE copy barely moves a slot late, so the slot penalty that killed the top-10 slots sits on the
# good wallets' coins (15 of their 17 buys over the 1.15x cap live, Dec 4); and wallet 4 pays ~1% like the rest but its trades are
# worth far more than 1% each (qqq live), while the 1.2x scalp's edge was a few % a copy, the size of the jump.
#   sudo /opt/rugsnipe/rvenv/bin/python -I race.py /var/lib/rugsnipe-screen/findclean [/etc/rugsnipe]
import collections, glob, json, os, pickle, sys, tomllib
import numpy as np

FC = sys.argv[1]; ETC = sys.argv[2] if len(sys.argv) > 2 else "/etc/rugsnipe"
W4 = "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"
try: FLOATS = set(tomllib.load(open(os.path.join(ETC, "long.toml"), "rb")).get("floats") or [])
except Exception: FLOATS = set()
K = ("SOL", "token", "token w4")
J1 = collections.defaultdict(list); JS = collections.defaultdict(list); NREF = collections.Counter(); NALL = collections.Counter()
OVER1 = collections.Counter(); WAL = collections.defaultdict(set); DAYS = collections.defaultdict(set)
for d in sorted(glob.glob(os.path.join(FC, "part_*"))):
    try:
        with open(os.path.join(d, "copies.pkl"), "rb") as fh: C = pickle.load(fh)["copies"]
    except Exception: continue
    try: Q = json.load(open(os.path.join(d, "quotes.json")))
    except Exception: Q = {}
    for c in C:
        if c.get("solcoin") is None or c.get("sol", 0) < 0.5 - 1e-9: continue
        if c["solcoin"]: k = "SOL"
        else:
            if Q and FLOATS and Q.get(c["mint"]) not in FLOATS: continue   # (a token no float of ours reaches: not ours to buy)
            k = "token w4" if c["wallet"] == W4 else "token"
        NALL[k] += 1; WAL[k].add(c["wallet"]); DAYS[k].add(c["day"])
        if c.get("refused") or "pr" not in c: NREF[k] += 1; continue   # (over the cap already at the end of its slot)
        pm = float(c.get("prem") or 1.0); pr = c["pr"]; slr = c["slr"]
        if c["nr"] < 2 or not pm > 0: continue
        ks = int(np.searchsorted(slr, slr[0], "right")) - 1
        a, b = float(pr[0]) / pm, float(pr[ks]) / pm
        if a == a and a > 0: J1[k].append(a); OVER1[k] += float(pr[0]) > 1.15
        if b == b and b > 0: JS[k].append(b)
    print(f"   read {os.path.basename(d)}", file=sys.stderr, flush=True)

print("IS A TOKEN COIN RACED LESS? Every copyable wallet's buys of 0.5+ SOL (sss find clean's copies; token coins only those priced in a "
      "float we hold). The jump = the price where our buy lands / the price at the end of its slot (what every test paid); 1.000 = "
      "no one raced in between. land1 = after the next slot's first trade, landslot = after its last.\n")
print(f"   {'coins':9s} {'copies':>8s} {'a day':>6s} {'wallets':>7s} | {'land1: median':>13s} {'mean':>6s} {'p75':>6s} {'p90':>6s} {'= 1.000':>7s} | "
      f"{'landslot: median':>16s} {'mean':>6s} {'p90':>6s} | {'over 1.15x its at land1':>23s} {'over at its slot end':>20s}")
for k in K:
    a = np.array(J1[k]); b = np.array(JS[k])
    if not NALL[k]: print(f"   {k:9s} none"); continue
    nd = max(1, len(DAYS[k])); f = lambda x, q: float(np.quantile(x, q)) if len(x) else float("nan")
    print(f"   {k:9s} {NALL[k]:8,d} {NALL[k] / nd:6.1f} {len(WAL[k]):7,d} | {f(a, .5):13.3f} {a.mean() if len(a) else float('nan'):6.3f} "
          f"{f(a, .75):6.3f} {f(a, .9):6.3f} {(np.abs(a - 1) < 1e-3).mean() * 100 if len(a) else 0:6.0f}% | {f(b, .5):16.3f} "
          f"{b.mean() if len(b) else float('nan'):6.3f} {f(b, .9):6.3f} | {OVER1[k] / max(1, len(a)) * 100:22.0f}% {NREF[k] / NALL[k] * 100:19.0f}%")
print("\n   READ IT: if the token rows sit near 1.000 while SOL coins jump, the premise holds: a copy of a token coin is priced live about "
      "as the tests price it, and the work is to find the wallets with an edge in token coins (as wallet 4). If the token rows jump as "
      "much as SOL, nobody-races is false and this direction is closed. 'token w4' = wallet 4 alone, the one case seen live (0.993x).")
