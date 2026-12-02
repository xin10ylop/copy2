#!/usr/bin/env python3
# w4sol.py (`sss w4sol`): does a PART of wallet 4's SOL-priced coins pay to copy? (Dec 2; the owner: "would we have won on these?
# maybe a part of his sol coins works". qqq copies only its token coins; `sss recent 6`: 80 of its 98 coins were SOL coins; all of
# them together replayed -1.3% a copy with qqq's exit, `sss check`, Dec 1.) From the copies the main sss saved (wallet 4's every buy
# of 0.5+ SOL, our buy at the end of its slot, the coin kind from the quote tokens `sss proof` read): its SOL coins split by the
# size of its buy, by what our buy paid over its price, and by the hour (UTC), each with three exits (qqq's, sss's picked exit,
# the standard), on the first and the second half of the scored days. The rule, fixed here: a slice PAYS only with 30+ copies in
# each half, positive in BOTH halves, and positive without its best 2% over both. Many slices are tried, so one passing by luck
# is likely: a pass is a candidate for a 0.25 SOL test, not a proof.
#   sudo /opt/rugsnipe/rvenv/bin/python -I w4sol.py /var/lib/rugsnipe-screen/sss
import json, os, pickle, sys
import numpy as np

OUT = sys.argv[1]; W4 = "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg"; SOLQ = "11111111111111111111111111111111"; BIG = 10 ** 9
with open(os.path.join(OUT, "copies.pkl"), "rb") as f: S = pickle.load(f)
try: QUOTE = json.load(open(os.path.join(OUT, "quotes.json")))
except Exception: QUOTE = {}
STAKE = S["stake"]; half = S.get("half")


def first(m):
    i = np.flatnonzero(m); return int(i[0]) if len(i) else None


def exec_(c, i):
    if i is None: return BIG
    k = first(c["slr"][i + 1:] >= c["slr"][i] + 1); return c["nr"] - 1 if k is None else i + 1 + k


def val(c, i): return float(c["vr"][min(i, c["nr"] - 1)]) / STAKE * 100


R = []
for c, ob in zip(S["copies"], S["O_best"]):
    if c.get("wallet") != W4: continue
    sc = c.get("solcoin")
    if sc is None and c["mint"] in QUOTE: sc = QUOTE[c["mint"]] == SOLQ
    if sc is not True: continue
    if c["refused"] or "dec" not in c: R.append((c, 0.0, 0.0, ob)); continue
    d = c["dec"]
    std = val(c, min(exec_(c, d["tp"].get(3.0)), exec_(c, d["stall"]), exec_(c, d["t420"])))
    R.append((c, val(c, exec_(c, d.get("w4"))), std, ob))
if not R: print("no SOL-coin copies of wallet 4 found (run sss proof first: it reads the coins' quote tokens)"); sys.exit(1)
if half is None: half = sorted({c["day"] for c, *_ in R})[len({c["day"] for c, *_ in R}) // 2]
print(f"wallet 4's SOL-coin buys of 0.5+ SOL on the scored days: {len(R)} copies; % a copy after every cost, first half | second "
      f"half (copies), and without the best 2% over both; PAYS = 30+ in each half, positive in both, positive without the best 2%")


def show(lab, rows):
    if not rows: return
    out = f"   {lab:26s} {len(rows):4d} |"
    passes = []
    for k, name in ((1, "qqq's exit"), (3, "picked exit"), (2, "standard")):
        a = [r[k] for r in rows if r[0]["day"] < half]; b = [r[k] for r in rows if r[0]["day"] >= half]
        v = np.sort([r[k] for r in rows]); kk = max(1, round(0.02 * len(v))); wo = float(v[:-kk].mean()) if len(v) > kk else float("nan")
        ok = len(a) >= 30 and len(b) >= 30 and np.mean(a) > 0 and np.mean(b) > 0 and wo > 0
        if ok: passes.append(name)
        out += (f" {name}: {np.mean(a) if a else float('nan'):+6.1f} | {np.mean(b) if b else float('nan'):+6.1f} ({len(a)}|{len(b)}) "
                f"w/o 2% {wo:+6.1f} |")
    print(out + (" PAYS: " + ", ".join(passes) if passes else ""))


show("all its SOL coins", R)
print("   by the size of its buy (SOL):")
for lo, hi in ((0.5, 1.3), (1.3, 2.0), (2.0, 3.0), (3.0, 5.0), (5.0, 1e9)):
    show(f"  {lo:g}-{hi:g}" if hi < 1e9 else f"  {lo:g}+", [r for r in R if lo <= r[0]["sol"] < hi])
print("   by what our buy paid over its price:")
for lo, hi in ((0.0, 1.05), (1.05, 1.15), (1.15, 1.3), (1.3, 9.0)):
    show(f"  {lo:.2f}-{hi:.2f}x", [r for r in R if lo <= (r[0].get("prem") or 1.0) < hi])
print("   by the hour of its buy (UTC):")
for lo, hi in ((0, 6), (6, 12), (12, 18), (18, 24)):
    show(f"  {lo:02d}-{hi:02d}h", [r for r in R if lo <= int(r[0]["t"] % 86400 // 3600) < hi])
