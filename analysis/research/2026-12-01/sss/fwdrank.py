#!/usr/bin/env python3
# fwdrank.py (the end of `sss find forward`): every part's fwd.json added up. The wallets sss find's method would PASS (setup picked on
# third 1, the pass rule on third 2) against those it would not, on third 3: days neither the pick nor the pass saw. In SOL, at 0.25 SOL
# a copy, one copy at a time.
#   python3 -I fwdrank.py FIND_DIR
import datetime as dt, glob, json, os, sys

F = sys.argv[1]; R = []; TH = None
for f in sorted(glob.glob(os.path.join(F, "part_*", "fwd.json"))):
    try: d = json.load(open(f)); R += d["rows"]; TH = TH or d["thirds"]
    except Exception: pass
if not R: sys.exit("no part has fwd.json yet: sss find forward")
day = lambda d: dt.datetime.fromtimestamp(d * 86400, dt.timezone.utc).strftime("%b %d")
print(f"SSS FIND FORWARD: does the way sss find picks wallets work on days it never saw? {len(R)} candidates; the tape in thirds: "
      f"{day(TH[0])}-{day(TH[1] - 1)} (the setup picked) | {day(TH[1])}-{day(TH[2] - 1)} (the pass rule) | {day(TH[2])}-{day(TH[3])} "
      f"(UNSEEN). SOL at 0.25 a copy, one copy at a time, each wallet on its own picked setup.")
T = [r for r in R if r["why"] != "too few copies"]
P = [r for r in T if r["ok"]]; N = [r for r in T if not r["ok"]]


def grp(lab, G):
    if not G: print(f"   {lab:44s} none"); return
    s3 = sum(r["s"][2] for r in G); n3 = sum(r["n"][2] for r in G); up = sum(r["s"][2] > 0 for r in G)
    s2 = sum(r["s"][1] for r in G); n2 = sum(r["n"][1] for r in G)
    print(f"   {lab:44s} {len(G):5d} | third 2 {s2:+9.2f} SOL on {n2:6d} ({s2 / max(1, len(G)):+7.3f} a wallet) | third 3 {s3:+9.2f} SOL on "
          f"{n3:6d} ({s3 / max(1, len(G)):+7.3f} a wallet), {up} of {len(G)} wallets up ({up / len(G):.0%})")


print(f"\n   {'':44s} {'wallets':>5s}")
grp("PASS (what sss find would deploy)", P)
grp("FAIL (searched, not passed)", N)
grp("every searched wallet", T)
k = lambda r: -r["wo"][1] if r["wo"][1] == r["wo"][1] else 1e18
for top in (5, 10, 20):
    grp(f"the top {top} PASS by third 2 (how we picked the four)", sorted(P, key=k)[:top])
print(f"   ({len(R) - len(T)} candidates had under 20 buyable copies in third 1 or 2: not searched)")
print("\n   THE ANSWER: the method works only if PASS makes more SOL a wallet on third 3 than FAIL, and is positive there; how far third 3 "
      "falls under third 2 for PASS is how much a tape result shrinks on new days.")
print(f"\n   THE PASS WALLETS, third 1 | third 2 | third 3 (SOL), copies, and the setup picked on third 1:")
for r in sorted(P, key=k):
    print(f"   {r['wallet']:44s} {r['s'][0]:+7.2f} | {r['s'][1]:+7.2f} | {r['s'][2]:+7.2f}   {r['n'][0]:3d}|{r['n'][1]:3d}|{r['n'][2]:<3d}  "
          f"{r['slice']}; {r['exit']}")
