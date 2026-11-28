# One candidate's verdict on ITS SLICE (Nov 29; the slice search in ../../2026-11-20/tape_screen/s1_screen.py picked, on the
# box's tape, a coin kind x buy size x exit for each wallet; the owner: "qqq is our best gainer ... is it appearing on sss?").
# The deep test's verdict (x5_verdict.py) judges all a wallet's coins of 0.5+ with the standard exit, which would fail a
# wallet like wallet 4, whose edge is in a slice. Here the same rules on the slice's row of the 14-day setup table
# (w3_setup.py with EXTRA_FLOORS=1.0,2.0): over +3% a copy, positive without the best 2%, 3+ of 4 blocks positive, 40+
# copies. Not blind: the tape (Nov 21-29) the slice was picked on is the newer half of these 14 days; blocks 1-2 are older.
#   python3 -I x7_slice.py OUTDIR WALLET8 KIND FLOOR EXIT       (KIND all|SOL|token, FLOOR 0.5|1.0|1.3|2.0, EXIT w4|its|held|tp2|scalp|std)
import sys, re, os
D, W8, KIND, FLOOR, EX = sys.argv[1:6]
NAMES = {"w4": "live (tp 4, 600 s, sp 5/60, stall 180, its early sale)", "its": "its sale (to 600 s)", "held": "held 300 s",
         "tp2": "tp 2x / 120 s", "scalp": "tp 1.5x / 60 s", "std": "tp 3x / 420 s / stall 240"}
band = "0.5+ SOL" if float(FLOOR) == 0.5 else ("1.3+" if float(FLOOR) == 1.3 else f"{float(FLOOR)}+")
f = f"{D}/{W8}_slice.txt"; s = open(f).read() if os.path.exists(f) else ""
own = re.search(r"own result ([+-][\d.]+) SOL over (\d+) days, up on (\d+)", s)
pat = r"^" + re.escape(f"{KIND:6s} {band:8s} {NAMES[EX]:52s}") + r"\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)% \(\s*(\d+)\)\s+(\S+)\s+(\d)/4"
m = re.search(pat, s, re.M)
lab = f"{W8} {KIND} {band} {EX}"
if not m:
    print(f"{lab}: NO DATA ({'no history' if not s else 'under 12 copies in the slice'})"); sys.exit()
num = lambda x: float(x.replace("%", "")) if x not in ("-", "") else None
blocks = [num(x) for x in m.groups()[:4]]; allp, n, wo2, nplus = num(m.group(5)), int(m.group(6)), float(m.group(7)), int(m.group(8))
ok = allp > 3 and wo2 > 0 and nplus >= 3 and n >= 40
print(f"{lab}: {'PASS' if ok else 'FAIL'}  {allp:+.1f}% a copy on {n}, blocks " + " / ".join("-" if b is None else f"{b:+.1f}" for b in blocks)
      + f", w/o best 2% {wo2:+.2f} SOL at 1 SOL, {nplus}/4" + ("" if n >= 40 else "  (under 40 copies)")
      + (f" | own {own.group(1)} SOL over {own.group(2)} days, up on {own.group(3)}" if own else ""))
