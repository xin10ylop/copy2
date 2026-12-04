#!/usr/bin/env python3
# pick.py (`sss pick`; Dec 4, the owner: "lets remove everyone and only keep qqq ... and add live the top 20"): today's list. From
# every part's rolling.json (`sss find rolling`), every wallet on THE exit the rolling test chose (take profit 1.5x, out at 120 s, wallet
# 4's sell pressure: "t1.5/120+p"), ranked as the test ranked it: days up (3+ days traded) first, then its copy SOL without its best 5
# coins; 20+ copies; ALL the saved days count (the test ranked on the days before each test day). Wallets with no copy on the last
# 2 saved days are left out (quiet). Prints the top N and the next 10, writes FIND_DIR/pick.json, and the checklist line.
#   python3 -I pick.py FIND_DIR [N] [EXIT]
import datetime as dt, glob, json, os, sys

F = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 20; EXK = sys.argv[3] if len(sys.argv) > 3 else "t1.5/120+p"
W = {}
for f in sorted(glob.glob(os.path.join(F, "part_*", os.environ.get("RJ", "rolling.json")))):
    try: W.update(json.load(open(f))["wallets"])
    except Exception: pass
if not W: sys.exit("no rolling.json: run sss find rolling first")
days = sorted({int(d) for r in W.values() for D in r["ex"].values() for d in D})
day = lambda d: dt.datetime.fromtimestamp(d * 86400, dt.timezone.utc).strftime("%b %d")
R = []
for w, r in W.items():
    ex = r["ex"].get(EXK)
    if not ex: continue
    vals = [v for L in ex.values() for v in L]
    if len(vals) < 20: continue
    per = {int(d): sum(L) for d, L in ex.items() if L}
    if len(per) < 3: continue
    s = sorted(vals); last = max(per)
    # (rolling.py saves the coin kinds apart for t1.5/120+p only: for another exit the columns show "-", not 0)
    kd = {k: ((len([v for L in r["ex"][f"{EXK}|{k}"].values() for v in L]), sum(v for L in r["ex"][f"{EXK}|{k}"].values() for v in L))
              if f"{EXK}|{k}" in r["ex"] else None) for k in ("sol", "tok")}
    # (rolling.py keeps which rule sold each copy for t1.5/120+p only: for another exit no "sold by", rather than 1.5x's)
    wy = (r.get("why") or {}) if EXK == "t1.5/120+p" else {}; nw = sum(wy.values()) or 1
    R.append(dict(why={k: wy.get(k, 0) / nw for k in ("take profit", "timer", "sell pressure", "end")} if wy else None, kd=kd, wallet=w, dup=sum(x > 0 for x in per.values()) / len(per), ndays=len(per), up=sum(x > 0 for x in per.values()),
                  sol=sum(vals), wo5=sum(s[:-5]), n=len(vals), last=last, recent=sum(per.get(d, 0) for d in days[-3:]),
                  quiet=last < days[-2]))
# (Dec 5, RANK=wo5: ranked by copy SOL without the best 5 alone; on sss find clean its 11-20 band made +7.08 / +4.37 SOL, 8 of 10 days
# up, where the days-up ranking's made about 0)
RANK = os.environ.get("RANK", "dup")
R.sort(key=(lambda x: x["wo5"]) if RANK == "wo5" else (lambda x: (x["dup"], x["wo5"])), reverse=True)
for x in R: x["per"] = {int(d): sum(L) for d, L in W[x["wallet"]]["ex"][EXK].items() if L}; x["cn"] = W[x["wallet"]].get("coins") or {}
act = [x for x in R if not x["quiet"]]
# (Dec 5, the owner: "we were supposed to have a lot of wallets": the top 10 was ~5 traders, twins and trios counted apart. LIKELY ONE
# TRADER: two wallets whose coins a day match within 20% on every day either bought, on the same days, and whose copy SOL a day
# correlates 0.9+ over 4+ days; the later one in the list is marked with the first one's number and not counted as a trader)
import math
def same(a, b):
    da = {int(d): n for d, n in a["cn"].items() if n}; db = {int(d): n for d, n in b["cn"].items() if n}
    if set(da) != set(db) or len(da) < 4 or any(abs(da[d] - db[d]) > 0.2 * max(da[d], db[d]) for d in da): return False
    ks = sorted(set(a["per"]) & set(b["per"]))
    if len(ks) < 4: return False
    xa = [a["per"][d] for d in ks]; xb = [b["per"][d] for d in ks]; ma = sum(xa) / len(xa); mb = sum(xb) / len(xb)
    va = math.sqrt(sum((v - ma) ** 2 for v in xa)); vb = math.sqrt(sum((v - mb) ** 2 for v in xb))
    return va > 0 and vb > 0 and sum((p - ma) * (q - mb) for p, q in zip(xa, xb)) / (va * vb) >= 0.9
print(f"SSS PICK: the exit {EXK} (tX/T = take profit X, out at T s; +p = sell pressure 5 in 60 s from 30 s); ranked by "
      f"{'copy SOL without the best 5 coins (RANK=wo5)' if RANK == 'wo5' else 'days up, then copy SOL without the best 5 coins'}; {len(R)} wallets with 20+ copies on 3+ days, {len(R) - len(act)} quiet (no copy on {day(days[-2])} or "
      f"{day(days[-1])}) left out. The saved days: {day(days[0])} to {day(days[-1])}. SOL at 0.25 a copy, one copy at a time.")
print(f"\n   {'#':>3s} {'wallet':44s} {'days up':>8s} {'copies':>6s} {'SOL':>7s} {'w/o best 5':>10s} {'last 3 days':>11s} {'last copy':>9s} | "
      f"{'SOL coins: copies, SOL':>22s} | {'token coins: copies, SOL':>24s} | {'sold by: tp  120s  press  end':>30s}")
tw = {}
for i, x in enumerate(act[:N + 10]):
    for j in range(i):
        if j not in tw and same(act[j], x): tw[i] = j; break
for i, x in enumerate(act[:N + 10]):
    if i == N: print("   --- reserves (if one of the top fails the checklist) ---")
    if i in tw: print(f"         (#{i + 1} below: likely ONE TRADER with #{tw[i] + 1}: the same coins a day, copy SOL a day correlated 0.9+)")
    print(f"   {i + 1:3d} {x['wallet']:44s} {x['up']:3d} of {x['ndays']:<2d} {x['n']:6d} {x['sol']:+7.2f} {x['wo5']:+10.2f} {x['recent']:+11.2f} {day(x['last']):>9s} | "
          + "".join((f"{x['kd'][k][0]:{w}d} {x['kd'][k][1]:+9.2f} | " if x['kd'][k] else f"{'-':>{w + 10}s} | ") for k, w in (("sol", 12), ("tok", 14)))
          + ("         " + "  ".join(f"{x['why'][k]:4.0%}" for k in ("take profit", "timer", "sell pressure", "end")) if x["why"] else ""))
print(f"\n   DISTINCT TRADERS: {N - sum(1 for i in tw if i < N)} in the top {N}, {N + 10 - len(tw)} in the {N + 10} shown (likely twins counted once)")
S_ = [x for x in act[:N]]
if all(x["kd"]["sol"] for x in S_): print(f"\n   THE TOP {N} TOGETHER, each kind copied alone (one copy at a time): SOL coins {sum(x['kd']['sol'][0] for x in S_)} copies "
      f"{sum(x['kd']['sol'][1] for x in S_):+.2f} SOL; token coins {sum(x['kd']['tok'][0] for x in S_)} copies {sum(x['kd']['tok'][1] for x in S_):+.2f} SOL "
      f"(over all the saved days, which also picked them: the day by day test of each kind is in sss find rolling show)")
WQ = [x for x in act[:N] if x["why"]]
if WQ:
    n_ = sum(x["n"] for x in WQ)
    print("   THE TOP %d: of their copies (one at a time, all saved days), sold by the take profit %.0f%%, the 120 s timer %.0f%%, sell pressure "
          "%.0f%%, the coin's end %.0f%%" % (N, *(100 * sum(x["why"][k] * x["n"] for x in WQ) / n_ for k in ("take profit", "timer", "sell pressure", "end"))))
json.dump([x["wallet"] for x in act[:N + 10]], open(os.path.join(F, "pick.json"), "w"))
print(f"\n   the checklist (bought in the last 24 h, not a fast seller), on the box:\n   sss recent 24 " + " ".join(f"{x['wallet']}:all" for x in act[:N]))
