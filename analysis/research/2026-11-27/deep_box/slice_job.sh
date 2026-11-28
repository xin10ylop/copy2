#!/bin/bash
# The slice verdicts (Nov 29): for each WALLET:KIND:FLOOR:EXIT, the 14-day setup table with the extra bands, then x7_slice.py.
# Args: OUT_DIR SPEC,SPEC,...   (HELIUS_URL / RPC_URL in the environment)
D=$1; R=/home/user/copy2/analysis/research; PY=/opt/rugsnipe/venv/bin/python; [ -x $PY ] || PY=python3
SP=$D/sp; O=$D/out; mkdir -p $SP $O; : > $D/progress; p() { echo "$(date '+%H:%M') $*" >> $D/progress; }
[ -n "$HELIUS_URL" ] || { p "FAILED: no HELIUS_URL"; exit 3; }
H=h$(date -u +%m%d)_; echo "slice verdicts of $(date -u '+%b %d %H:%M') UTC (14 days; the rules: x7_slice.py)" > $D/summary.txt; cd $SP
for S in ${2//,/ }; do
  IFS=: read W K F E <<< "$S"; W8=${W:0:8}; p "$W8: $K $F+ $E"
  [ -s $O/${W8}_slice.txt ] || HIST_PREFIX=$H NOSTOP=1 PATHS_AT_ONCE=2 LK=$SP/lk COST=0.0064 MAXPAGES=15 EXTRA_FLOORS=1.0,2.0 timeout 1800 $PY -I $R/2026-11-20/tape_screen/w3_setup.py $SP $W > $O/${W8}_slice.txt 2>&1
  $PY -I $R/2026-11-27/deep_box/x7_slice.py $O $W8 $K $F $E >> $D/summary.txt 2>&1
done
p "all done"
