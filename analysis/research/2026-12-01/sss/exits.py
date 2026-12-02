#!/usr/bin/env python3
# exits.py (`sss exits [wide]`): each running unit's slice with the three exits every copy was judged with (Dec 2; the owner: "you
# made the detailed exit engineering for each of the big earners?"). The quick look: from the copies a run saved (the wide screen's
# joined copies carry three results each), every running unit's wallet at its floor and coin kind, with the picked exit (the hybrid,
# as the units run it), the standard (tp 3x, 420 s, stall 240, no hybrid) and qqq's exit (tp 4x, 600 s, sell pressure 5/60, stall
# 180, trail, no hybrid), on each half of the scored days and without the best 2%. The full search (the model's threshold x its
# cap x take profit x trailing stop, picked on the first half, kept only if it beats the shared exit on the second) is the main
# sss's section 6, for every running unit.
#   sudo /opt/rugsnipe/rvenv/bin/python -I exits.py /var/lib/rugsnipe-screen/sss_wide [/etc/rugsnipe]
import glob, json, os, pickle, subprocess, sys, tomllib
import numpy as np

OUT = sys.argv[1]; ETC = sys.argv[2] if len(sys.argv) > 2 else "/etc/rugsnipe"; SOLQ = "11111111111111111111111111111111"
with open(os.path.join(OUT, "copies.pkl"), "rb") as f: S = pickle.load(f)
try: QUOTE = json.load(open(os.path.join(OUT, "quotes.json")))
except Exception: QUOTE = {}
C = S["copies"]; OB = S["O_best"]
days = sorted({c["day"] for c in C}); half = days[len(days) // 2]
U = []
for f in sorted(glob.glob(os.path.join(ETC, "long*.toml"))):
    try: cf = tomllib.load(open(f, "rb"))
    except Exception: continue
    n = os.path.basename(f)[:-5]
    if cf.get("copy_wallet") and (os.environ.get("ALL_UNITS") or subprocess.run(["systemctl", "is-active", "--quiet", "rugsnipe-" + n]).returncode == 0):
        U.append((n, cf["copy_wallet"], float(cf.get("min_sol", 0.5)), bool(cf.get("copy_sol_coins", False)), bool(cf.get("copy_token_coins", True))))


def wo(v):
    v = np.sort(np.asarray(v)); k = max(1, round(0.02 * len(v))); return float(v[:-k].mean()) if len(v) > k else float("nan")


print(f"each running unit's slice on the tape ({OUT}), % a copy after every cost: first half | second half (copies), without the best 2%; "
      f"the best exit marked when it leads on BOTH halves")
print(f"   {'unit':10s} {'wallet':8s} | {'the picked (hybrid, as live)':>34s} | {'the standard (no hybrid)':>34s} | {'qqq exit (no hybrid)':>34s} | best")
for n, w, fl, cs, ct in U:
    rows = []
    for c, ob in zip(C, OB):
        if c.get("wallet") != w or c["sol"] < fl - 1e-9: continue
        sc = c.get("solcoin")
        if sc is None and c["mint"] in QUOTE: sc = QUOTE[c["mint"]] == SOLQ
        if sc is None or not (cs if sc else ct): continue
        if "std" in c: rows.append((c["day"], ob, c["std"], c["w4x"]))
    if not rows: print(f"   {n:10s} {w[:8]} | no copies of its slice in this run"); continue
    out = f"   {n:10s} {w[:8]} |"; a1 = {}; b1 = {}
    for k, lab in ((1, "picked"), (2, "standard"), (3, "qqq exit")):
        a = [r[k] for r in rows if r[0] < half]; b = [r[k] for r in rows if r[0] >= half]
        a1[lab] = np.mean(a) if a else float("nan"); b1[lab] = np.mean(b) if b else float("nan")
        out += f" {a1[lab]:+6.1f} | {b1[lab]:+6.1f} ({len(a):3d}|{len(b):3d}) {wo([r[k] for r in rows]):+6.1f} |"
    best = [lab for lab in a1 if all(a1[lab] >= a1[x] and b1[lab] >= b1[x] for x in a1)]
    print(out + " " + (best[0] if best else "mixed: keep the live one"))
