#!/usr/bin/env python3
# findrank.py (the end of `sss find`): the candidates of every part, ranked. A PASS (the fixed setup, CLAUDE.md top): its setup,
# picked on the first half, positive on BOTH halves without its best 2%, 20+ copies in each half, one copy at a time at 0.25 SOL.
# Then the calibration: qqq as it runs, on the same tape: the test's own result for it, and live against the tape (land.py).
#   python3 -I findrank.py FIND_DIR [RICH_TOP_JSON]
import datetime as dt, glob, json, os, re, sys

F = sys.argv[1]; RT = sys.argv[2] if len(sys.argv) > 2 else "/var/lib/rugsnipe-screen/rich/rich_top.json"
own = {}
try: own = {x["wallet"]: x for x in json.load(open(RT))}
except Exception: pass
R = []
for f in sorted(glob.glob(os.path.join(F, "part_*", "find.json"))):
    try: R += json.load(open(f))
    except Exception: pass
P = sorted((r for r in R if r["ok"]), key=lambda r: -r["wo2"])
tm = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%m-%d %H:%M")
print(f"SSS FIND: {len(R)} candidates tested (sss rich's copyable list), {len(P)} PASS: its own setup picked on the first half, positive on "
      f"BOTH halves without its best 2% (at most 5 coins), 20+ copies a half, +5% of the stake a copy on half 2; one copy at a time, 0.25 SOL, only coins our routes buy. SOL: half 1 | half 2 "
      f"(unseen), and without the best 2%. The third part is live: the checklist, then 0.25 SOL, then sss live.")
print(f"   {'#':>3s} {'wallet':44s} {'own SOL':>8s} {'half 1':>7s} {'half 2':>7s} | {'w/o 2%':>7s} {'w/o 2%':>7s} | {'copies':>9s} {'days up':>7s} "
      f"{'last buy':>11s}  setup")
for k, r in enumerate(P):
    o = own.get(r["wallet"], {})
    print(f"   {k + 1:3d} {r['wallet']:44s} {o.get('own', float('nan')):+8.1f} {r['h1']:+7.2f} {r['h2']:+7.2f} | {r['wo1']:+7.2f} {r['wo2']:+7.2f} | "
          f"{r['n1']:4d}|{r['n2']:<4d} {r['up']:3d}/{r['days']:<3d} {tm(r['last'])}  {r['slice']}; {r['exit']}"
          + (f"   OURS ({o['ours']})" if o.get("ours") else ""))
why = {"too few copies": 0, "loses on half 2": 0, "loses on half 1": 0}
for r in R:
    if r["ok"]: continue
    if min(r["n1"], r["n2"]) < 20: why["too few copies"] += 1
    elif not r["wo2"] > 0: why["loses on half 2"] += 1
    elif r["h2"] / max(1, r["n2"]) / 0.25 < 0.05: why["under +5% a copy"] = why.get("under +5% a copy", 0) + 1
    else: why["loses on half 1"] += 1
print(f"   FAIL {len(R) - len(P)}: " + ", ".join(f"{k} {v}" for k, v in why.items()) + " (without the best 2%)")
# the calibration: qqq as it runs (part 0 carries its wallet)
print("\nCALIBRATION, qqq (wallet 4) as it runs, on the same tape (the test must agree with its live trades):")
# (the part that carries wallet 4: part 0 unless wallet 4 is itself a candidate, then its own part)
P0 = "part_0"
for d in sorted(glob.glob(os.path.join(F, "part_*"))):
    if os.path.exists(os.path.join(d, "land.txt")): P0 = os.path.basename(d)
try:
    w = open(os.path.join(F, P0, "what.txt")).read()
    m = re.search(r"\n(   long \(.*?\n(?:.*\n)*?      a\) live:.*)\n", w)
    if m: print("\n".join(l for l in m.group(1).split("\n") if l.startswith("   long") or "a) live" in l))
except OSError: pass
for fn, lab in (("land.txt", "its trades since its rules last changed (Dec 1 15:41 UTC): THE CHECK"), ("land_all.txt", "every trade the tape has (older ones under older rules)")):
    print(f"   live against the tape, {lab}:")
    try:
        L = open(os.path.join(F, P0, fn)).read().split("\n"); on = False
        for l in L:
            if l.startswith("   long ("): on = True
            elif l.startswith("   ") and not l.startswith("    ") and on and not l.startswith("   long"): on = False
            if on and l.strip() and not l.startswith("   ALL"): print("   " + l)
    except OSError: print("      (none)")
