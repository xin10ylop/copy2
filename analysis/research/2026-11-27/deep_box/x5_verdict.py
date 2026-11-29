# One candidate's verdict from its deep-test files (Nov 27; the owner: "pick wallets carefully, but that doesnt mean dont pick,
# that means knowing what to pick"). The rules, written before any of these candidates was tested, after www and fff:
#   R1 the standard exit (tp 3x / 420 s / stall 240, all its coins of 0.5+ SOL) over its 14 days: over +3% a copy, positive
#      without its best 2% of copies, positive in at least 3 of its 4 time blocks
#   R3 at least 40 copies in the 14 days (blocks of 10)
# PASS = R1 and R3. The worst block is reported, not used: checked on the wallets we know (Nov 27), a -10% floor would have
# cut www (-11.0%) and fff (-10.9%), which lost live, and iii (Bing35WC, -10.7% in its Nov 25 test), our best live unit: it
# does not tell them apart. What guards against a wallet like www is the stake and a stop fixed before it starts: a PASS
# starts at 0.25 SOL, daily stop 0.5, and is stopped at -1.0 SOL in all or if negative after 20 trades. Reported beside it:
# the blind rolling pick (w3_robust), the wallet's own result, and the exit and rule search (x2 / x4), which set its exit.
#   python3 -I x5_verdict.py OUTDIR WALLET8
import sys, re
D, W8 = sys.argv[1], sys.argv[2]
rd = lambda f: open(f"{D}/{f}").read() if __import__("os").path.exists(f"{D}/{f}") else ""
setup, robust, x2, x4 = rd(f"{W8}_setup.txt"), rd(f"{W8}_all.txt"), rd(f"{W8}_x2.txt"), rd(f"{W8}_x4.txt")
num = lambda s: float(s.replace("%", "")) if s not in ("-", "") else None
m = re.search(r"^all\s+0\.5\+ SOL tp 3x / 420 s / stall 240\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)% \(\s*(\d+)\)\s+(\S+)\s+(\d)/4", setup, re.M)
own = re.search(r"own result ([+-][\d.]+) SOL over (\d+) days, up on (\d+)", setup or robust)
res = re.search(r"^RESULT: (.*)$", robust, re.M)
v2 = re.search(r"VERDICT: (.*)", x2); v4 = re.search(r"VERDICT: (.*)", x4)
if not m:
    print(f"{W8}: NO DATA (the setup table is missing: {'history fetch failed?' if not setup else 'no 0.5+ SOL copies'})"); sys.exit()
blocks = [num(x) for x in m.groups()[:4]]; allp, n, wo2, nplus = num(m.group(5)), int(m.group(6)), float(m.group(7)), int(m.group(8))
worst = min(b for b in blocks if b is not None)
r1 = allp > 3 and wo2 > 0 and nplus >= 3; r3 = n >= 40
# Nov 29 (the owner: "qqq is so profitable, but it isnt appearing on the screens, maybe we should be more logical and smart"):
# "without the best 2% of copies" removes more coins the busier a wallet is (wallet 4's unit: 5 of 232; 2GJUPUrk: 1 of 38), and
# every live winner earns on a few big coins (without its 2x+ copies each goes negative but kkk and 2GJUPUrk). The rule R1 now:
# over +3% a copy, positive WITHOUT ITS SINGLE BEST COIN, positive in 3+ of 4 blocks, and a 2x+ copy on at least half its days
# (the big coins must recur). Ranked by what it would make a day: stakes a day = the mean a copy x copies a day. Read from the
# exit grid's copies (SP/exits_all/cand_<wallet8>.npz, the standard exit) when it is there; the old R1 is printed beside it.
import os, numpy as np, datetime as _d
npz = sys.argv[3] if len(sys.argv) > 3 else os.path.join(D, "..", "sp", "exits_all", f"cand_{W8}.npz")
new = None
if os.path.exists(npz):
    z = np.load(npz); v = z["G"][:, int(z["live"])].astype(float) * 100; t = z["t"]
    o = np.sort(v); wo1 = o[:-1].mean() if len(o) > 1 else float("nan")
    q = np.quantile(t, [.25, .5, .75]); bk = np.clip(np.searchsorted(q, t, side="right"), 0, 3); bp = sum(1 for i in range(4) if (bk == i).any() and v[bk == i].mean() > 0)
    days = {_d.datetime.fromtimestamp(x, _d.timezone.utc).strftime("%m-%d") for x in t}; bigd = {_d.datetime.fromtimestamp(x, _d.timezone.utc).strftime("%m-%d") for x in t[v >= 100]}
    span = max(1.0, (t.max() - t.min()) / 86400); perday = len(v) / span
    new = dict(mean=v.mean(), wo1=wo1, bp=bp, big=len(bigd), days=len(days), perday=perday, sday=v.mean() / 100 * perday)
    r1 = new["mean"] > 3 and new["wo1"] > 0 and new["bp"] >= 3 and new["big"] >= new["days"] / 2
ok = r1 and r3
print(f"{W8}: {'PASS' if ok else 'FAIL'}  standard exit {allp:+.1f}% a copy on {n}, blocks " + " / ".join("-" if b is None else f"{b:+.1f}" for b in blocks)
      + f", w/o best 2% {wo2:+.2f} SOL at 1 SOL, {nplus}/4 positive")
if new:
    print(f"    R1 (>+3%, w/o its best coin > 0, 3+ blocks, a 2x+ copy on half its days) {'yes' if r1 else 'NO'}: {new['mean']:+.1f}% a copy, "
          f"w/o its best coin {new['wo1']:+.1f}%, {new['bp']}/4 blocks, 2x+ on {new['big']} of {new['days']} days | R3 (40+ copies) "
          f"{'yes' if r3 else 'NO'} | {new['perday']:.1f} copies a day = {new['sday']:+.2f} stakes a day | the old R1 (w/o best 2% > 0): "
          f"{'yes' if allp > 3 and wo2 > 0 and nplus >= 3 else 'NO'} | worst block {worst:+.1f}%")
else:
    print(f"    R1 (old: >+3%, w/o 2% > 0, 3+ blocks; no exit grid here) {'yes' if r1 else 'NO'} | R3 (40+ copies) {'yes' if r3 else 'NO'} | worst block {worst:+.1f}%")
# Nov 29: wik1TBPz passed on Nov 27 and got a unit on Nov 28, but its last transaction was Nov 26 19:04 UTC: it never bought
# again. The last day with a buy, from the history's day list; a wallet quiet for 2+ days is flagged (QUIET), not passed.
import datetime as _dt
days = re.findall(r"(\d\d-\d\d) [+-][\d.]+", (re.search(r"by day:(.*)", setup or robust) or [None, ""])[1] if (setup or robust) else "")
if days:
    y = _dt.datetime.now(_dt.timezone.utc).year; last = _dt.datetime.strptime(f"{y}-{days[-1]}", "%Y-%m-%d").replace(tzinfo=_dt.timezone.utc)
    gap = (_dt.datetime.now(_dt.timezone.utc).date() - last.date()).days   # calendar days (UTC) since its last buy
    print(f"    last day with a buy: {days[-1]}" + ("  QUIET: no buy in 2+ days, do not start a unit" if gap >= 2 else
                                                     "  (none today yet: check it is still buying before a unit starts)" if gap == 1 else ""))
print(f"    own {own.group(1)} SOL over {own.group(2)} days, up on {own.group(3)} | blind rolling pick: {res.group(1) if res else '?'}")
print(f"    exit search: {v2.group(1).strip() if v2 else '?'}")
print(f"    rule search: {v4.group(1).strip() if v4 else '?'}")
