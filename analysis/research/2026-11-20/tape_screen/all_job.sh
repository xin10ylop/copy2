#!/bin/bash
# `sss all` (Nov 30; the owner: "isnt there a way to run all of them at once?"), run by run_screen.sh as the background service
# rugsnipe-screen. Step 1, one tape load: the forward test of the watch list (SLICES), every running unit live against the
# model (MATCH), the whole screen, and the tape verdict on its candidates (ALL=1; s1_screen.py). Step 2, a second load: the
# exit and rule search (GRID) on the candidates that passed (at most 4, written by step 1). Args: OUT_DIR SCRIPT.
# Writes OUT_DIR/screen.txt (step 1), OUT_DIR/grid.txt (step 2), OUT_DIR/step, OUT_DIR/rc.
D=$1; S=$2; PY=/opt/rugsnipe/venv/bin/python
date +%s > "$D/start"; rm -f "$D/rc" "$D/grid.txt" "$D/grid_next"; echo 1 > "$D/step"
GRID_NEXT="$D/grid_next" $PY -I "$S" /var/lib/rugsnipe-tape 0.5 20 > "$D/screen.txt" 2>&1
rc=$?
if [ $rc = 0 ] && [ -s "$D/grid_next" ]; then
  echo 2 > "$D/step"
  env -u ALL -u MATCH -u SLICES GRID="$(cat "$D/grid_next")" GRID_OUT="$D/grid" $PY -I "$S" /var/lib/rugsnipe-tape 0.5 20 > "$D/grid.txt" 2>&1
fi
echo $rc > "$D/rc"; echo done > "$D/step"
