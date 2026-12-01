#!/bin/bash
# The weekly wallet screen on the Frankfurt box (Nov 23; the alias `sss`). Pulls the repo, runs s1_screen.py on the tape
# (free: no credits), keeps the whole output in /var/lib/rugsnipe-screen/screen.txt and prints the part to paste back.
#   sss          run the screen (MIN_COPIES 20, buys of 0.5+ SOL); `sss 30` with MIN_COPIES 30; `sss 20 0.25` the buys of 0.25+ SOL
#                (Nov 26: the 0.5 SOL floor hid wallets whose edge is in smaller buys, as 3SiQo8MJ's 0.1-0.25 SOL ones)
#   Nov 29: our copy is priced with our buy at the end of its own slot (ENTRY=own, from `sss match` on 338 live trades) and
#                launch buyers stay in the lists; `ENTRY=next sss` prices it a slot later, as every screen did before
#   sss show     print the last result again, without rerunning
# Nov 25: the screen runs as a background service (`rugsnipe-screen`), not tied to the SSH session: before, it printed
# nothing for ~25 minutes, the SSH session froze or dropped, and the result only showed in another window. Now it prints
# a line every minute, and a dropped session loses nothing: run `sss` again and it follows the running screen, or
# `sss show` once it is done. Memory capped at 8 GB (at 4 GB a run on ~92 h of tape crawled; at 2 GB one was killed).
D=/var/lib/rugsnipe-screen; U=rugsnipe-screen; OUT=$D/screen.txt

show() {
  if [ ! -s $OUT ]; then echo "no result yet ($OUT is missing)"; return 1; fi
  echo "result of $(date -d @"$(cat $D/start 2>/dev/null || echo 0)" '+%b %d %H:%M') (box time), exit $(cat $D/rc 2>/dev/null || echo '?')"
  if ! grep -q "^tape" $OUT || ! grep -q "^TOPMEAN" $OUT; then
    echo "FAILED: the screen did not finish. Its last lines:"; tail -n 8 $OUT
    echo "and the system's word on it:"; sudo journalctl -u $U -n 40 --no-pager | grep -iE "oom|memory|killed" | tail -n 4
    return 1
  fi
  grep -E "^tape|bundles|launch buyers|jumpy|left out as late|median price" $OUT; sed -n '/by the mean over/,+15p' $OUT
  sed -n '/^by consistency/,+15p' $OUT; sed -n '/^launch-slot buyers/,+10p' $OUT; sed -n '/^fast traders/,+15p' $OUT
  sed -n '/^agreement:/,+3p' $OUT; sed -n '/^benchmark/,+10p' $OUT
  sed -n '/^method test/,+9p' $OUT; sed -n '/^the method whose picks/,+15p' $OUT
  sed -n '/^the slice search/,/^  the check, wallet 4/p' $OUT; sed -n '/^  the check, wallet 4/,/^TOPSLICE/{/^  the check/d;/^TOPSLICE/d;p}' $OUT   # Nov 29
  sed -n '/^by stakes a day/,/^TOPDAY/{/^TOPDAY/d;p}' $OUT; sed -n '/^the fast-flip check/,$p' $OUT   # Nov 29
  grep -E "^TOPMEAN|^TOPCONS|^TOPLAUNCH|^TOPFAST|^TOPBEST|^TOPSLICE|^TOPDAY" $OUT
}

if [ "$1" = show ]; then show; exit $?; fi
# Nov 28: sss wallets W1,W2,...  the tape day by day for these wallets (copies, own result, our copy under each exit; one tape
# load, about 20-25 minutes) as a background service (rugsnipe-screen-w) like the screen: a line a minute, and a closed window
# loses nothing. A check already running is followed, not restarted. `sss wallets show` prints the last result again.
# Nov 29: sss slices W:KIND:FLOOR:EXIT,...  each wallet's slice on the tape by day, and since the first slice search (the
# forward test); the same service and show as wallets (`sss slices show`)
MODEVAR=WALLET; MODEPAT='copies on the tape'
# Nov 29: `sss slices watch` = the watch list in watch_slices.txt (WALLET:KIND:FLOOR:EXIT a line), the candidates of the Nov 29
# screens waiting for their forward test
if [ "$1" = slices ] && [ "$2" = watch ]; then set -- slices "$(grep -v '^#' ~/rugsnipe/analysis/research/2026-11-20/tape_screen/watch_slices.txt | paste -sd, -)"; fi
if [ "$1" = slices ]; then set -- wallets "${@:2}"; MODEVAR=SLICES; MODEPAT='^slices on the tape'; fi
# Nov 29: sss grid W:EXIT,...  the exit and rule search (12,960 exits, the walk-forward pick, floors, coin kinds, a SOL-coin
# exit; ../../2026-11-27/exits_all/x2_analyze.py and x4_rules.py) on the tape's coin paths, EXIT = the exit the unit would start
# with (w4 or std); the same service and show as wallets (`sss grid show`)
if [ "$1" = grid ]; then set -- wallets "${@:2}"; MODEVAR=GRID; MODEPAT='^the exit and rule search on the tape'; fi
# Nov 29: sss floats  the float check (the owner: "check what are we missing because of balances, and if any floats should be
# added, for all wallets"): first each running unit's journal over the last 7 days (buys, and skips by reason: a float under
# the stake, SOL under the stake, no route to the coin's token, ...), then the tape: each unit's copies by the token the coin
# is priced in, with our copy's result (s1_screen.py FLOATCHECK=1, the wallets service, about 20 minutes)
NAMES='s/3NZ9JMVB/WBTC/g; s/pumpCmXq/PUMP/g; s/SPCXxcqX/SPCX/g; s/TTWofwAg/TTWO/g; s/he1iusmf/hSOL/g; s/98kfF7rm/PAID/g; s/Xsc9qvGR/NVDAx/g; s/EPjFWdd5/USDC/g'
jsum() {
  echo "the journal, each running unit since 7 days ago (as far as the journal reaches): buys sent, and skips by reason"
  # Nov 30: the units running now (the stopped ones dropped), and the buys paid in a token with no price (`unpriced`, by token)
  for u in long long-3xe long-6lw long-6nn long-gqw long-bng long-2gj long-cnq long-hlz; do
    L=$(sudo journalctl -u rugsnipe-$u --since "7 days ago" -o cat --no-pager 2>/dev/null | grep -E "^long (buy #|skip )")
    f0=$(sudo journalctl -u rugsnipe-$u --since "7 days ago" -o short-iso --no-pager 2>/dev/null | grep -m1 -E "^20" | cut -c1-10)
    fs=$(echo "$L" | grep -o "float [A-Za-z0-9]\{8\} under the stake" | awk '{print $2}' | sort | uniq -c | sort -rn | awk '{printf "%s %s, ", $2, $1}')
    na=$(echo "$L" | grep -o "no anchor reaches [A-Za-z0-9]\{8\}" | awk '{print $4}' | sort | uniq -c | sort -rn | head -6 | awk '{printf "%s %s, ", $2, $1}')
    up=$(echo "$L" | grep -o "paid in [A-Za-z0-9]\{8\}, unpriced" | awk '{print $3}' | tr -d , | sort | uniq -c | sort -rn | head -6 | awk '{printf "%s %s, ", $2, $1}')
    printf "  %-9s from %s: %4s buys | float short: %s | SOL short: %s | no route: %s (%s) | unpriced: %s (%s) | too long: %s | max_open: %s | daily stop: %s\n" \
      "$u" "${f0:-?}" "$(echo "$L" | grep -c '^long buy #')" "${fs%, }" "$(echo "$L" | grep -c 'SOL balance')" \
      "$(echo "$L" | grep -c 'no anchor reaches')" "${na%, }" "$(echo "$L" | grep -c ', unpriced')" "${up%, }" "$(echo "$L" | grep -c 'route of [0-9] hops')" \
      "$(echo "$L" | grep -c '(max_open)')" "$(echo "$L" | grep -c 'daily stop')" | sed "$NAMES"
  done
}
if [ "$1" = floats ]; then
  sudo -v || exit 1; jsum | sudo tee $D/floats_journal.txt
  set -- wallets 1; MODEVAR=FLOATCHECK; MODEPAT='^the float check'
fi
# Nov 29: sss match [qqq,rrr,...]  each unit's live REAL trades against the model on the same buys (the owner: "but it still
# makes us money...": qqq live +9.1% a copy against the model's +3.5% over the same days): is the model fair to a wallet,
# or too hard on it (our buy a slot late)? Every running unit by default; the wallets service, about 25 minutes.
matchspec() {   # $1 = the units (check commands); prints the MATCH spec, copying each unit's closed.jsonl to $D
  local spec="" c u s
  for c in $(echo "$1" | tr , ' '); do
    case $c in
      qqq) u=long;     s=H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg:token:1.3:w4;;
      eee) u=long-cgy; s=CgyPomTGt9BFqnjBdRS38BCBUZvtMJDf3aKQy8sMTVKX:all:0.5:std;;
      rrr) u=long-3xe; s=3XeFcZKSn8WzqoDAm5vvgbdfkU82rMmhJfp1q4LXtnX6:all:0.5:std;;
      ttt) u=long-6lw; s=6LwMLkCeEAqYp9Pv33ujrgd9uF987zPXdGKr9Z9sebh5:token:0.5:std;;
      yyy) u=long-6nn; s=6nNzEg86rbY4J1Z6euDn9iQoih8uaSj6ZVZHZVvFxjJf:token:0.5:std;;
      uuu) u=long-gqw; s=GqWfqfG6Mt6RL8BKUWiBkirqzycUc15bgZVtFERQzxJ8:all:0.5:std;;
      iii) u=long-bng; s=Bing35WCqmhUwFBJ9xVNfMoNpECj8vdWEr5hD5wYyobc:all:0.5:std;;
      ooo) u=long-htk; s=HtHkKxYN43BdJ8QJU1srMa3bqjpncLFcZgVCX8yU3AJS:all:0.5:std;;
      hhh) u=long-2gj; s=2GJUPUrkxs6RZfJCgRncf1Xq9Xe6MbuDynVaoiiPKoJ4:all:0.5:std;;
      kkk) u=long-cnq; s=CNQQuavwL3WgXfvV51gGcT36dCVYAW7CuAhPgDgqKmKk:all:1.0:std;;
      xxx) u=long-hlz; s=HLZ3wicHLAAj9adoAZtwKpRZvjmCdwVRZddsdN2hDUs7:all:0.5:std;;
      vvv) u=long-45j; s=45JhwE8FLmmDG2y437sjVsWVVJ3jmJuqF78XCCK4AVQH:all:0.5:std;;
      nnn) u=long-6hp; s=6HpWkb1DEyTFsn8rQvPWWgV2bDP3mkJjAtozmwRbP72Q:all:0.5:w4;;
      jam) u=long-jam; s=JAmx4Wsh7cWXRzQuVt3TCKAyDfRm9HA7ztJa4f7RM8h9:all:0.5:std;;
      mmm) u=long-2aa; s=2AAyebZFZDG4FowehKQwcofQaZ8dWD7KhEuS1QsyoymZ:all:0.5:std;;
      *) echo "unknown unit $c" >&2; continue;;
    esac
    sudo cat /var/lib/rugsnipe-$u/closed.jsonl 2>/dev/null | sudo tee $D/match_$c.jsonl > /dev/null
    spec="$spec,$s=$D/match_$c.jsonl"
  done
  echo "${spec#,}"
}
RUNNING_UNITS=qqq,rrr,ttt,yyy,uuu,iii,hhh,kkk,xxx   # Dec 1: jam, nnn stopped (vvv disabled)
# Nov 30: sss risk  can a rule cut the bad days and keep the winnings? (../../2026-11-30/risk/): at once, the rules on every
# unit's live trades (stopped units too: real money); then in the background the same rules on the tape (the running units'
# slices with their exits), about 20 minutes; `sss risk show` prints both again
# Nov 30: sss features  which measurements of a coin at the copied buy (its flow, price path, curve, creator, earlier buyers,
# first-half winners among them, the market's pace) pick better copies on data they never saw (../../2026-11-30/features/),
# about 30 minutes; `sss features show` prints it again
if [ "$1" = features ]; then
  if [ "$2" = show ]; then set -- wallets show; else sudo -v || exit 1; sudo install -d -m 755 $D; set -- wallets "$(matchspec "$RUNNING_UNITS")"; fi
  MODEVAR=FEAT; MODEPAT='^the feature test'
fi
# Nov 30: sss discover  a model searches the matrix `sss features` saved (../../2026-11-30/features/d2_learn.py): taught on half
# 1, judged on half 2, against a shuffled-results run (the noise), what it uses, and skipping its bottom fifth on our units.
# A few minutes. The first run makes its own Python environment with scikit-learn (/opt/rugsnipe/rvenv; the bots' own is
# not touched). `sss discover show` prints it again.
if [ "$1" = discover ]; then
  if [ "$2" = show ]; then cat $D/discover.txt 2>/dev/null || echo "no result yet"; exit 0; fi
  cd ~/rugsnipe || exit 1; git pull --ff-only -q && git log --oneline -1; sudo -v || exit 1
  [ -s $D/features.npz ] || { echo "no saved matrix yet: run sss features first"; exit 1; }
  if [ ! -x /opt/rugsnipe/rvenv/bin/python ]; then
    echo "making the model's Python environment (once, about a minute)"
    sudo python3 -m venv /opt/rugsnipe/rvenv && sudo /opt/rugsnipe/rvenv/bin/python -m pip install -q --upgrade pip numpy scikit-learn || exit 1
  fi
  echo "the model's search on $(date -r $D/features.npz '+%b %d %H:%M') (box time), a few minutes:"
  { sudo nice -n 19 /opt/rugsnipe/rvenv/bin/python -I ~ops/rugsnipe/analysis/research/2026-11-30/features/d3_exit.py $D/exits.npz 2>&1; echo
    sudo nice -n 19 /opt/rugsnipe/rvenv/bin/python -I ~ops/rugsnipe/analysis/research/2026-11-30/features/d2_learn.py $D/features.npz 2>&1; } | sudo tee $D/discover.txt
  exit 0
fi
# Dec 1: sss paths  run or dump, from the trade paths `sss features` saved (../../2026-11-30/features/d4_paths.py): snapshots at
# every event, the candles, the flow and the holders, the model's exit against today's, how late today's exit sells and what
# each slot of delay costs, a tree a person can read. In the background (about 30 min), 10 GB at most; `sss paths show`.
if [ "$1" = paths ]; then
  UP=rugsnipe-paths; PO=$D/paths.txt
  if [ "$2" = show ]; then cat $PO 2>/dev/null || echo "no result yet"; exit 0; fi
  PARG=""; case "$2" in hybrid|ath) PARG=$2;; esac   # Dec 1: `sss paths hybrid` = 1, 9, 10 (the hybrid's checks); `sss paths ath` = 11 alone, minutes
  cd ~/rugsnipe || exit 1; git pull --ff-only -q && git log --oneline -1; sudo -v || exit 1
  [ -s $D/paths.npz ] || { echo "no saved trade paths yet: run sss features first"; exit 1; }
  if [ ! -x /opt/rugsnipe/rvenv/bin/python ]; then
    sudo python3 -m venv /opt/rugsnipe/rvenv && sudo /opt/rugsnipe/rvenv/bin/python -m pip install -q --upgrade pip numpy scikit-learn || exit 1
  fi
  if ! systemctl is-active --quiet $UP; then
    date +%s | sudo tee $D/paths.start > /dev/null
    sudo systemd-run --unit=$UP --collect -q -p MemoryMax=10G -p Nice=19 \
      /bin/bash -c "/opt/rugsnipe/rvenv/bin/python -I ~ops/rugsnipe/analysis/research/2026-11-30/features/d4_paths.py $D/paths.npz $PARG > $PO 2>&1" || exit 1
    echo "sss paths started in the background (about 30 minutes). If this window closes, nothing is lost: sss paths show when done."
  else echo "sss paths is already running: following it"; fi
  trap 'echo; echo "stopped watching; it goes on. sss paths show when done."; exit 0' INT
  sleep 2
  while systemctl is-active --quiet $UP; do
    m=$(systemctl show -p MemoryCurrent --value $UP 2>/dev/null); case $m in ''|*[!0-9]*) mem="?";; *) mem=$(awk -v b="$m" 'BEGIN{printf "%.1f", b/1e9}');; esac
    echo "$(date '+%H:%M') running, $(( ($(date +%s) - $(cat $D/paths.start 2>/dev/null || date +%s)) / 60 )) min, memory $mem GB of 10"; sleep 60; done
  sudo journalctl -u $UP --no-pager --since "@$(cat $D/paths.start 2>/dev/null || echo 0)" 2>/dev/null | grep -q oom-kill && echo "STOPPED: out of memory (the 10 GB limit)"
  cat $PO; exit 0
fi
# Dec 1: sss pick  how should the wallets be picked: every morning, every 2-3 days or once, looking back 1-5 days, the top 5 / 10 /
# 20, scored on the next day only (../../2026-12-01/pick/p1_pick.py); about 25 minutes; `sss pick show`. Every copy of the tape
# is saved to copies.npz, so later portfolio questions run in seconds: sudo /opt/rugsnipe/rvenv/bin/python -I ... copies.npz
if [ "$1" = pick ]; then
  if [ "$2" = show ]; then set -- wallets show; else sudo -v || exit 1; sudo install -d -m 755 $D; set -- wallets "$(matchspec "$RUNNING_UNITS")"; fi
  MODEVAR=PICK; MODEPAT='^THE PORTFOLIO TEST'
fi
if [ "$1" = risk ]; then
  if [ "$2" = show ]; then
    cat $D/risk_live.txt 2>/dev/null; echo; set -- wallets show
  else
    cd ~/rugsnipe || exit 1; git pull --ff-only -q && git log --oneline -1; sudo -v || exit 1; sudo install -d -m 755 $D
    sudo bash -c "/opt/rugsnipe/venv/bin/python -I ~ops/rugsnipe/analysis/research/2026-11-30/risk/risk_rules.py /var/lib/rugsnipe-long*/closed.jsonl" | sudo tee $D/risk_live.txt
    echo; echo "now the same on the tape:"
    set -- wallets "$(matchspec "$RUNNING_UNITS")"
  fi
  MODEVAR=RISK; MODEPAT='^the risk rules on the tape'
fi
if [ "$1" = match ]; then
  sudo -v || exit 1; spec=$(matchspec "${2:-$RUNNING_UNITS}")
  ENTRY=next   # match compares the entries itself; its second column is the slot after
  set -- wallets "$spec"; MODEVAR=MATCH; MODEPAT='^live against the model'
fi
# Nov 30: sss all  everything in one go (the owner: "isnt there a way to run all of them at once?"), about 70 minutes, in the
# background: the forward test of the watch list, every running unit live against the model, the whole screen, the tape
# verdict on its candidates (one tape load), then the exit and rule search on those that passed (a second load).
# `sss all show` prints it again. The pieces still run alone (sss, sss wallets, sss grid, sss slices, sss match).
allshow() {
  local O=$D/screen.txt
  [ -s $O ] || { echo "no result yet"; return 1; }
  echo "sss all of $(date -d @"$(cat $D/start 2>/dev/null || echo 0)" '+%b %d %H:%M') (box time), step $(cat $D/step 2>/dev/null)"
  echo; echo "=== 1. the forward test of the watch list"; awk '/^slices on the tape/{f=1} /^live against the model/{f=0} f' $O
  echo; echo "=== 2. our running units, live against the model"; awk '/^live against the model/{f=1} /left out as speed traders/{f=0} f' $O | grep -vE "^  (% a copy|fill over|its slice)"
  echo; echo "=== 3. the screen"; show
  echo; echo "=== 4. the candidates' tape verdicts"; sed -n '/^THE VERDICTS TOGETHER/,$p' $O
  if [ -s $D/grid.txt ]; then echo; echo "=== 5. the exit and rule search on those that passed"; grep -E "copies;|^--- |VERDICT|live exit:|live rule:" $D/grid.txt; fi
}
if [ "$1" = all ]; then
  if [ "$2" = show ]; then allshow; exit $?; fi
  cd ~/rugsnipe || exit 1; git pull --ff-only -q && git log --oneline -1; sudo -v || exit 1
  if systemctl is-active --quiet $U; then
    echo "a screen is already running: following it (it was not restarted)"
  else
    sudo install -d -m 755 $D
    mspec=$(matchspec "$RUNNING_UNITS"); sspec=$(grep -v '^#' ~/rugsnipe/analysis/research/2026-11-20/tape_screen/watch_slices.txt | paste -sd, -)
    sudo systemd-run --unit=$U --collect -q -p MemoryMax=12G -p Nice=19 \
      --setenv=COST=0.0064 --setenv=MIN_HOLD=20 --setenv=ENTRY="${ENTRY:-own}" --setenv=TOPN=60 --setenv=TOP_JSON=$D/screen_top.json \
      --setenv=ALL=1 --setenv=MATCH="$mspec" --setenv=SLICES="$sspec" \
      /bin/bash ~/rugsnipe/analysis/research/2026-11-20/tape_screen/all_job.sh $D ~/rugsnipe/analysis/research/2026-11-20/tape_screen/s1_screen.py || exit 1
    echo "sss all started in the background (about 70 minutes: the screen, then the exit search on the candidates that pass)."
  fi
  echo "a line every minute below. If this window closes, nothing is lost: sss all show when done."
  trap 'echo; echo "stopped watching; it goes on. sss all show when done."; exit 0' INT
  sleep 2
  while systemctl is-active --quiet $U; do echo "$(date '+%H:%M') running, step $(cat $D/step 2>/dev/null) of 2, $(( ($(date +%s) - $(cat $D/start 2>/dev/null || date +%s)) / 60 )) min"; sleep 60; done
  allshow; exit 0
fi
if [ "$1" = wallets ]; then
  UW=rugsnipe-screen-w; WO=$D/wallets.txt
  wshow() { if grep -q '^THE PORTFOLIO TEST' $WO 2>/dev/null; then sed -n '/^THE PORTFOLIO TEST/,$p' $WO | grep -v '^progress:';
    elif grep -q '^the feature test' $WO 2>/dev/null; then sed -n '/^THE EXITS WITHOUT THE CLOCK/,$p' $WO | grep -v '^progress:';
    elif grep -q '^the risk rules on the tape' $WO 2>/dev/null; then sed -n '/^the risk rules on the tape/,$p' $WO;
    elif grep -q '^the float check' $WO 2>/dev/null; then cat $D/floats_journal.txt 2>/dev/null; sed -n '/^the float check/,$p' $WO | sed "$NAMES";
    elif grep -q '^slices on the tape' $WO 2>/dev/null; then sed -n '/^slices on the tape/,$p' $WO;
    elif grep -q '^live against the model' $WO 2>/dev/null; then sed -n '/^live against the model/,$p' $WO;
    elif grep -q '^the exit and rule search on the tape' $WO 2>/dev/null; then sed -n '/^the exit and rule search on the tape/,$p' $WO;
    elif grep -q 'copies on the tape' $WO 2>/dev/null; then echo "wallets: $(cat $D/wallets.list 2>/dev/null)"; sed -n '/^[1-9A-HJ-NP-Za-km-z]\{32,44\}: [0-9]* copies on the tape/,$p' $WO; echo; echo "the verdicts together:"; grep "^TAPE VERDICT" $WO;
    else echo "FAILED or not done:"; tail -n 12 $WO 2>/dev/null; fi; }
  if [ "$2" = show ]; then wshow; exit 0; fi
  [ -n "$2" ] || { echo "usage: sss wallets W1,W2,... | sss wallets show"; exit 64; }
  cd ~/rugsnipe || exit 1; git pull --ff-only -q && git log --oneline -1; sudo -v || exit 1
  if systemctl is-active --quiet $UW; then
    echo "a wallets check is already running (for: $(cat $D/wallets.list 2>/dev/null)): following it, not restarted; run yours after it"
  else
    echo "$2" | sudo tee $D/wallets.list > /dev/null; date +%s | sudo tee $D/wallets.start > /dev/null
    sudo systemd-run --unit=$UW --collect -q -p MemoryMax=12G -p Nice=19 --setenv=COST=0.0064 --setenv=MIN_HOLD=20 --setenv=ENTRY="${ENTRY:-own}" --setenv=GRID_OUT=$D/grid --setenv=FEAT_OUT=$D/features.npz --setenv=$MODEVAR="$2" \
      /bin/bash -c "/opt/rugsnipe/venv/bin/python -I ~ops/rugsnipe/analysis/research/2026-11-20/tape_screen/s1_screen.py /var/lib/rugsnipe-tape 0.5 20 > $WO 2>&1" || exit 1
    echo "wallets check started in the background (about 20-25 minutes)."
  fi
  echo "a line every minute below. If this window closes, nothing is lost: sss wallets show when done."
  trap 'echo; echo "stopped watching; the check goes on. sss wallets show when done."; exit 0' INT
  sleep 2
  while systemctl is-active --quiet $UW; do
    m=$(systemctl show -p MemoryCurrent --value $UW 2>/dev/null); case $m in ''|*[!0-9]*) mem="?";; *) mem=$(awk -v b="$m" 'BEGIN{printf "%.1f", b/1e9}');; esac
    echo "$(date '+%H:%M') running, $(( ($(date +%s) - $(cat $D/wallets.start 2>/dev/null || date +%s)) / 60 )) min, memory $mem GB of 12"; sleep 60; done
  sudo journalctl -u $UW --no-pager --since "@$(cat $D/wallets.start 2>/dev/null || echo 0)" 2>/dev/null | grep -q oom-kill && echo "STOPPED: out of memory (the 12 GB limit)"   # (this run's lines only)
  wshow; exit 0
fi

cd ~/rugsnipe || exit 1
git pull --ff-only -q && git log --oneline -1
echo "sudo password (if asked):"; sudo -v || exit 1
if systemctl is-active --quiet $U; then
  echo "a screen is already running: following it (it was not restarted)"
else
  sudo install -d -m 755 $D
  sudo systemd-run --unit=$U --collect -q -p MemoryMax=12G -p Nice=19 \
    --setenv=COST=0.0064 --setenv=MIN_HOLD=20 --setenv=ENTRY="${ENTRY:-own}" --setenv=TOPN=60 --setenv=TOP_JSON=$D/screen_top.json \
    /bin/bash ~/rugsnipe/analysis/research/2026-11-20/tape_screen/screen_job.sh $D "${1:-20}" ~/rugsnipe/analysis/research/2026-11-20/tape_screen/s1_screen.py "${2:-0.5}" || exit 1
  echo "screen started in the background (about 10-30 minutes)."
fi
echo "a line every minute below. If this window closes, nothing is lost: run sss again to follow it, or sss show when done."
trap 'echo; echo "stopped watching; the screen goes on. sss to follow it again, sss show when done."; exit 0' INT
sleep 2
while systemctl is-active --quiet $U; do
  s=$(cat $D/start 2>/dev/null || date +%s)
  m=$(systemctl show -p MemoryCurrent --value $U 2>/dev/null)
  case $m in ''|*[!0-9]*) mem="?";; *) mem=$(awk -v b="$m" 'BEGIN{printf "%.1f", b/1e9}');; esac
  echo "$(date '+%H:%M') running, $(( ($(date +%s) - s) / 60 )) min, memory $mem GB of 12"
  sleep 60
done
echo "done in $(( ($(date +%s) - $(cat $D/start 2>/dev/null || date +%s)) / 60 )) min"
show
