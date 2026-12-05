#!/bin/bash
# sss: THE wallet screen on the Frankfurt box (the alias `sss`). Since Dec 1 one pipeline, ../../2026-12-01/sss/sss.py (the owner:
# "so we dont have many sss ... isnt it just simply check the best wallets over the whole tape, with the fixed landing blocks,
# then the hybrid model and full exit engineering, without timer, and then evaluate wallets?"):
#   sss what     WHAT each running unit should copy (buy size, token / SOL coins, premium) and its exit, by SOL, one coin at a time (../../2026-12-01/sss/slices.py)
#   sss units    THE REVIEW of the running units (the fixed setup, every 3-4 days): our wallets' coins raw, no model, then every
#                test and one print: what to copy and how to sell, the exit, by day, max_open, the floats, live against the tape
#   sss tests    every test on the saved copies in one go: search, best, table, what, land
#   sss live     the last 48 h of real trades on the tape: normal for the tape, or something wrong (dead coins, exits, the wallet)
#   sss land     live against the tape: the buy price, the SOL at the bot's sale moments, its rules replayed against its real exits
#   sss table    each running unit's settings one at a time, in SOL, real and tape, and live landing against the tape
#   sss best     each running unit's exit by the SOL it makes: its real trades and its tape slice, every exit (../../2026-12-01/sss/realsearch.py)
#   sss search   THE EXIT SEARCH on the copies the last sss saved: 131,040 exits, every unit judged, minutes (../../2026-12-01/sss/search.py)
#   sss exits [wide]  each running unit's slice with the picked exit, the standard and qqq's, both halves (a quick look)
#   sss w4sol    does a part of wallet 4's SOL coins pay to copy? by buy size, our premium, hour; three exits, both halves
#   sss rich     every wallet ranked by what it makes ITSELF, and how our copies of it did (../../2026-12-01/sss/rich.py)
#   sss wide     every kept wallet, in parts that fit the memory (the main run's exit); then sss proof wide, sss floats wide
#   sss [0.25]   run it in the background (a number: the wallets' buy floor, default 0.5; its own folder) (rugsnipe-screen, 12 GB at most); a line a minute; a closed window loses nothing
#   sss show     print the last result again
#   sss enter    wait, then enter? (../../2026-12-01/sss/enter.py): from the copies the last sss saved, a few minutes
#   sss check [config]  live against the tape's replay, trade by trade (../../2026-12-01/sss/calib.py; default qqq's long.toml)
#   sss floats   the tokens to hold as floats: those no unit reaches, by the copies they block and how they did
#   sss recent [H] [WALLET ...]  each running unit's (and each given candidate's) wallet's buys in the last H hours (12) and whether we reach their quote tokens
#   sss own      what the running units' wallets make themselves on the tape (../../2026-12-01/sss/own.py, a few minutes)
#   sss proof    does picking wallets work? every unit's live result against the tape's forecast before its start, and the
#                pick re-made day by day on unseen days (../../2026-12-01/sss/proof.py; 5-10 minutes the first time)
# The 12 modes before (all, wallets, slices, grid, match, features, discover, paths, pick, risk, floats, the old screen) are
# gone from the command; their scripts stay in git (this file's history up to Dec 1).
D=/var/lib/rugsnipe-screen; O=$D/sss; U=rugsnipe-screen
# a number among the arguments = the wallets' buy floor (Dec 1 night; the owner: "why havent you ranked at 0.25+?"): sss 0.25,
# sss proof 0.25, sss own 0.25 ... run and read their own folder (sss_0.25), so the 0.5 run stays as it was
SSS_FLOOR=0.5; ARGS=(); ORIG=("$@")
for a in "$@"; do case $a in ''|*[!0-9.]*) ARGS+=("$a");; *.*) SSS_FLOOR=$a;; *) ARGS+=("$a");; esac; done   # (only a number with a point: sss recent 12 = hours)
[ "$SSS_FLOOR" != 0.5 ] && O=$D/sss_$SSS_FLOOR
# `sss wide` (Dec 2; the owner: "how to screen all"): every kept wallet, in parts that fit the memory, with the main run's exit;
# `sss proof wide`, `sss floats wide` ... read its joined result
MAIN=$O; WIDE_RUN=; A2=()
for a in "${ARGS[@]}"; do if [ "$a" = wide ]; then [ ${#A2[@]} = 0 ] && WIDE_RUN=1; O=${O/\/sss/\/sss_wide}; else A2+=("$a"); fi; done
ARGS=("${A2[@]}")
set -- "${ARGS[@]}"
# the running units, check command:config file (Dec 2: the proven five (iii stopped) and the token pick's top 5 on buyable coins that run)
RUNNING_UNITS=qqq:long,p01:long-p01,p02:long-p02,p03:long-p03,p04:long-p04,p05:long-p05,p06:long-p06,p07:long-p07,p08:long-p08,p09:long-p09,p10:long-p10,p11:long-p11,p12:long-p12,p13:long-p13,p14:long-p14,p15:long-p15,p16:long-p16,p17:long-p17,p18:long-p18,p19:long-p19,p20:long-p20

# (Dec 1: `git pull` replaced this file while bash was still reading the old one, so `sss` ran the old screen and `sss enter`
# ran the copy from before `enter` existed: pull first, then start this script again from the pulled copy)
if [ -z "$SSS_PULLED" ] && [ "$1" != show ]; then
  cd ~/rugsnipe || exit 1
  git pull --ff-only -q && git log --oneline -1
  SSS_PULLED=1 exec bash ~/rugsnipe/analysis/research/2026-11-20/tape_screen/run_screen.sh "${ORIG[@]}"
fi
if [ "$1" = show ]; then
  [ -s $O/sss.txt ] && cat $O/sss.txt || echo "no result yet"
  exit 0
fi
cd ~/rugsnipe || exit 1
sudo -v || exit 1
if [ "$1" = exits ]; then
  sudo nice -n 19 /opt/rugsnipe/rvenv/bin/python -I analysis/research/2026-12-01/sss/exits.py $O /etc/rugsnipe | sudo tee $O/exits.txt
  exit 0
fi
if [ "$1" = w4sol ]; then
  sudo nice -n 19 /opt/rugsnipe/rvenv/bin/python -I analysis/research/2026-12-01/sss/w4sol.py $O | sudo tee $O/w4sol.txt
  exit 0
fi
if [ "$1" = pick ]; then   # (Dec 4, the owner: "only keep qqq ... and add live the top 20": today's list on the rolling test's exit, from
  # the last `sss find rolling`; `sss pick 20`)
  # (Dec 5: `sss pick 10 EXIT clean` = from `sss find clean`'s list, every copyable wallet with the buys, losers too)
  PD=$D/find; [ "$4" = clean ] && PD=$D/findclean
  sudo RANK="${RANK:-dup}" RJ="${RJ:-rolling.json}" /opt/rugsnipe/rvenv/bin/python -I analysis/research/2026-12-01/sss/pick.py $PD "${2:-20}" "${3:-t1.5/120+p}"; exit 0   # (Dec 3: `sss pick 20 t1.3/120+p` = ranked on the exit the slots now trade)
fi
if [ "$1" = find ]; then
  # (Dec 3, the fixed setup's step 2; the owner: "build it, and lets make sure it is accurate, test it on qqq live trades"): the top N
  # (default 100) of sss rich's copyable list, made anew when older than 24 h; their coins read raw from the tape in parts of 25
  # wallets (units.py, buys of 0.5+ SOL), each through every buy size x coin kind x price cap x exit, one copy at a time at 0.25 SOL
  # (slices.py CANDS); a PASS = its setup positive on both halves without its best 2%, 20+ copies a half (findrank.py). Part 0 also
  # carries wallet 4: qqq as it runs, the calibration against its live trades (land.py). `sss find show` prints it again.
  FD=$D/find; RD=$D/rich; S=~ops/rugsnipe/analysis/research/2026-12-01/sss
  if [ "$2" = show ]; then
    if systemctl is-active --quiet rugsnipe-find; then   # (Dec 4: while it runs, the parts done so far, ranked)
      st=$(sudo head -n 1 $FD/find.txt 2>/dev/null)
      case "$st" in
        *"sss rich first"*) echo "STILL RUNNING, step 1 of 3 (sss rich): $(sudo tail -n 1 $FD/rich.log 2>/dev/null)" ;;
        *"reading the tape"*) echo "STILL RUNNING, step 2 of 3 (one read of the tape for every candidate): $(sudo tail -n 1 $FD/units.txt 2>/dev/null)" ;;
        *) echo "STILL RUNNING, step 3 of 3 ($st). The parts done so far:"; sudo /opt/rugsnipe/rvenv/bin/python -I $S/findrank.py $FD $RD/rich_top.json ;;
      esac
    elif sudo grep -q '^progress' $FD/find.txt 2>/dev/null; then   # (stopped before its end: the parts it finished, ranked)
      echo "STOPPED BEFORE ITS END at: $(sudo head -n 1 $FD/find.txt). The parts it finished:"
      sudo /opt/rugsnipe/rvenv/bin/python -I $S/findrank.py $FD $RD/rich_top.json
    else sudo cat $FD/find.txt 2>/dev/null || echo "not run yet: sss find"; fi
    exit 0
  fi
  if [ "$2" = detail ]; then   # (Dec 4, the owner: "max drawdown? average hold time? min hold time?": the top N PASS again, with their risk)
    for u in $U rugsnipe-units rugsnipe-rich rugsnipe-find; do if systemctl is-active --quiet $u; then echo "$u is running: wait, then sss find detail"; exit 1; fi; done
    P="/opt/rugsnipe/rvenv/bin/python -I"
    for d in $(sudo $P $S/finddetail.py $FD prep ${3:-20}); do
      echo "$(date '+%H:%M') $(basename $d)"
      sudo ONLYW=$d/only.json FIND_JSON=detail.json CANDS=$d/cands.json $P $S/slices.py $d /etc/rugsnipe /var/lib/rugsnipe-tape > /dev/null 2>&1
    done
    sudo $P $S/finddetail.py $FD show | sudo tee $FD/detail.txt; exit 0
  fi
  if [ "$2" = slots ]; then   # (Dec 3, the owner: "give me the total pnl of the live setting after the 1.3x, at 0.25 sol stakes and 0.5
    # and 1 sol over the whole tape": the pick slots as their configs run them, on the saved raw coins; a few minutes, no tape read)
    # (Dec 5: `sss find slots clean` = on sss find clean's raw coins, where the slots' wallets now come from; a few minutes, 128 parts)
    [ "$3" = clean ] && FD=$D/findclean
    sudo nice -n 19 /opt/rugsnipe/rvenv/bin/python -I $S/slotpnl.py $FD /etc/rugsnipe | sudo tee $FD/slots.txt; exit 0
  fi
  if [ "$2" = clean ]; then   # (Dec 5, the owner: "you sure you are searching correctly?": the rolling list came from sss rich's "made
    # money itself", counted over the WHOLE tape, the test days included. Here the same rolling test on a list that did not look: every
    # copyable wallet with the buys, winners and losers; then ranked with "made money itself" on the days before each test day only.
    # Its own folders (findclean, richclean): the slots' sss find is untouched. Hours: sss rich, one tape read, rolling.py per part)
    FC=$D/findclean; RC=$D/richclean; EX="${4:-t1.2/120+p|cap1.15fill}"
    if [ "$3" = show ]; then
      if systemctl is-active --quiet rugsnipe-find; then echo "STILL RUNNING: $(sudo head -n 1 $FC/find.txt 2>/dev/null | cut -c1-90)"; fi
      sudo cat $RC/rich.txt 2>/dev/null | grep "FOR SSS FIND"; sudo cat $FC/scale.txt $FC/scale_own.txt 2>/dev/null || echo "not finished: sss find clean"; exit 0
    fi
    if [ "$3" = landcap ]; then   # (Dec 5, the owner: "have you tried to raise the cap ... 1.25?" / "increase tp to 1.25, and
      # increase cap a bit": take profit 1.2 / 1.25 / 1.3 / 1.5x over our fill x cap 1.15 / 1.2 / 1.25 / 1.3x, all coins, at the landing price; its own file per part (rolling_landcap.json), 4 parts at a time; minutes)
      if [ "$4" = show ]; then
        if systemctl is-active --quiet rugsnipe-find; then echo "STILL RUNNING: $(ls $FC/part_*/rolling_landcap.json 2>/dev/null | wc -l) of $(ls -d $FC/part_* | wc -l) parts done"; fi
        sudo cat $FC/landcap.txt 2>/dev/null || echo "not finished: sss find clean landcap"; exit 0
      fi
      for u in $U rugsnipe-units rugsnipe-rich rugsnipe-find; do if systemctl is-active --quiet $u; then echo "$u is running: wait, then sss find clean landcap"; exit 1; fi; done
      sudo sh -c "rm -f $FC/part_*/rolling_landcap.json $FC/landcap.txt"
      sudo systemd-run --unit=rugsnipe-find --collect -q -p MemoryMax=12G -p Nice=19 /bin/bash -c '
        FC=$1; S=$2; P="/opt/rugsnipe/rvenv/bin/python -I"
        ls -d $FC/part_* | xargs -P 4 -I{} sh -c "[ -s {}/copies.pkl ] && LANDALL=1 LANDCAPS=1.15,1.2,1.25,1.3 LANDKINDS=all LANDEXITS=t1.2/120+p,t1.25/120+p,t1.3/120+p,t1.5/120+p,adj1m1.3,adj1m1.5,adj2m1.3,adj2m1.5 LANDOUT=rolling_landcap.json $P $S/rolling.py {} /etc/rugsnipe > {}/rolling_landcap.txt 2>&1; true"
        RJ=rolling_landcap.json $P $S/landrank.py $FC > $FC/landcap.txt 2> $FC/landcap.err' _ $FC $S || exit 1
      echo "sss find clean landcap: in the background, minutes; Ctrl+C stops watching only: sss find clean landcap show"
      sleep 5; while systemctl is-active --quiet rugsnipe-find; do echo "$(date '+%H:%M') $(ls $FC/part_*/rolling_landcap.json 2>/dev/null | wc -l) of $(ls -d $FC/part_* | wc -l) parts done"; sleep 30; done
      sudo cat $FC/landcap.txt; exit 0
    fi
    if [ "$3" = landall ]; then   # (Dec 5: at the landing price the 1.2x scalp keeps little of its edge: the exit families there,
      # rolling.py LANDALL=1 -> rolling_land.json in each part, 4 parts at a time, then landrank.py; in the background, 1-2 hours)
      if [ "$4" = show ]; then
        if systemctl is-active --quiet rugsnipe-find; then echo "STILL RUNNING: $(ls $FC/part_*/rolling_land.json 2>/dev/null | wc -l) of $(ls -d $FC/part_* | wc -l) parts done"; fi
        sudo cat $FC/landall.txt 2>/dev/null || echo "not finished: sss find clean landall"; exit 0
      fi
      for u in $U rugsnipe-units rugsnipe-rich rugsnipe-find; do if systemctl is-active --quiet $u; then echo "$u is running: wait, then sss find clean landall"; exit 1; fi; done
      sudo sh -c "rm -f $FC/part_*/rolling_land.json $FC/landall.txt"
      sudo systemd-run --unit=rugsnipe-find --collect -q -p MemoryMax=12G -p Nice=19 /bin/bash -c '
        FC=$1; S=$2; P="/opt/rugsnipe/rvenv/bin/python -I"
        ls -d $FC/part_* | xargs -P 4 -I{} sh -c "[ -s {}/copies.pkl ] && LANDALL=1 $P $S/rolling.py {} /etc/rugsnipe > {}/rolling_landall.txt 2>&1; true"
        $P $S/landrank.py $FC > $FC/landall.txt 2> $FC/landall.err' _ $FC $S || exit 1
      echo "sss find clean landall: in the background, 1-2 hours; a closed window loses nothing. Ctrl+C stops watching only: sss find clean landall show"
      sleep 5; while systemctl is-active --quiet rugsnipe-find; do echo "$(date '+%H:%M') $(ls $FC/part_*/rolling_land.json 2>/dev/null | wc -l) of $(ls -d $FC/part_* | wc -l) parts done"; sleep 60; done
      sudo cat $FC/landall.txt; exit 0
    fi
    if [ "$3" = land ]; then   # (Dec 5: 15 of the slots' 17 buys refused live: the test again with our buy priced where it LANDS,
      # the next slot that trades (rolling.py landed(): land1 = after its first trade, landslot = after its last), each trader once;
      # only those two exits recomputed and merged into each part's rolling.json, in the background, about an hour)
      if [ "$4" = show ]; then
        if systemctl is-active --quiet rugsnipe-find; then echo "STILL RUNNING: $(sudo head -n 1 $FC/find.txt | cut -c1-90)"; fi
        sudo cat $FC/scale_land1.txt $FC/scale_landslot.txt 2>/dev/null || echo "not finished: sss find clean land"; exit 0
      fi
      for u in $U rugsnipe-units rugsnipe-rich rugsnipe-find; do if systemctl is-active --quiet $u; then echo "$u is running: wait, then sss find clean land"; exit 1; fi; done
      sudo systemd-run --unit=rugsnipe-find --collect -q -p MemoryMax=12G -p Nice=19 /bin/bash -c '
        FC=$1; S=$2; P="/opt/rugsnipe/rvenv/bin/python -I"; N=$(ls -d $FC/part_* | wc -l); k=0; E="t1.2/120+p|cap1.15fill"
        for d in $FC/part_*; do
          k=$((k + 1)); [ -s $d/copies.pkl ] || continue
          echo "progress: land, $(basename $d) ($k of $N)" > $FC/find.txt
          ONLY_EXITS="$E|land1,$E|landslot" $P $S/rolling.py $d /etc/rugsnipe > $d/rolling_land.txt 2>&1
        done
        DEDUP=1 $P $S/scale.py $FC "$E|land1" > $FC/scale_land1.txt 2>&1; DEDUP=1 $P $S/scale.py $FC "$E|landslot" > $FC/scale_landslot.txt 2>&1
        echo "done $(date +%H:%M)" > $FC/find.txt' _ $FC $S || exit 1
      echo "sss find clean land: in the background, about an hour; a closed window loses nothing. Ctrl+C stops watching only: sss find clean land show"
      sleep 5; while systemctl is-active --quiet rugsnipe-find; do echo "$(date '+%H:%M') $(sudo head -n 1 $FC/find.txt | cut -c1-90)"; sleep 60; done
      sudo cat $FC/scale_land1.txt $FC/scale_landslot.txt; exit 0
    fi
    if [ "$3" = dedup ]; then   # (Dec 5, the owner: "we don't even have 10 wallets": the bands with each trader counted once)
      sudo DEDUP=1 /opt/rugsnipe/rvenv/bin/python -I $S/scale.py $FC "$EX" | sudo tee $FC/scale_dedup.txt; exit 0
    fi
    if [ "$3" = scale ]; then
      sudo OWNMINS=0,1,5,20,50 /opt/rugsnipe/rvenv/bin/python -I $S/scale.py $FC "$EX" | sudo tee $FC/scale.txt
      sudo OWNPOS=1 /opt/rugsnipe/rvenv/bin/python -I $S/scale.py $FC "$EX" | sudo tee $FC/scale_own.txt; exit 0
    fi
    for u in $U rugsnipe-units rugsnipe-rich rugsnipe-find; do if systemctl is-active --quiet $u; then echo "$u is running: wait, then sss find clean"; exit 1; fi; done
    sudo rm -rf $FC; sudo install -d -m 755 $FC $RC
    sudo systemd-run --unit=rugsnipe-find --collect -q -p MemoryMax=12G -p Nice=19 /bin/bash -c '
      FC=$1; RC=$2; S=$3; EX=$4; P="/opt/rugsnipe/rvenv/bin/python -I"
      echo "progress: sss rich, every copyable wallet kept (CLEAN), 20-30 min" > $FC/find.txt
      CLEAN=1 $P $S/rich.py $RC /var/lib/rugsnipe-tape /etc/rugsnipe > $FC/rich.log 2>&1 || { echo "FAILED: sss rich, see $FC/rich.log" > $FC/find.txt; exit 1; }
      $P -c "import json,sys,os; L=[x[\"wallet\"] for x in json.load(open(sys.argv[1]))]; M={}
for k in range(0, len(L), 25):
    d=os.path.join(sys.argv[2], \"part_%d\" % (k // 25)); os.makedirs(d, exist_ok=True)
    json.dump(L[k:k+25], open(os.path.join(d, \"cands.json\"), \"w\")); M.update({w: d for w in L[k:k+25]})
json.dump(M, open(os.path.join(sys.argv[2], \"parts.json\"), \"w\"))" $RC/rich_top.json $FC
      echo "progress: reading the tape once for every wallet ($(ls -d $FC/part_* | wc -l) parts)" > $FC/find.txt
      PARTS=$FC/parts.json FLOOR=0.5 $P $S/units.py /var/lib/rugsnipe-tape $FC /etc/rugsnipe > $FC/units.txt 2>&1 || { echo "FAILED: the tape read, see $FC/units.txt" > $FC/find.txt; exit 1; }
      N=$(ls -d $FC/part_* | wc -l); k=0
      for d in $FC/part_*; do
        k=$((k + 1)); [ -s $d/copies.pkl ] || continue
        echo "progress: rolling, $(basename $d) ($k of $N)" > $FC/find.txt
        $P $S/rolling.py $d /etc/rugsnipe > $d/rolling.txt 2>&1
      done
      OWNMINS=0,1,5,20,50 $P $S/scale.py $FC "$EX" > $FC/scale.txt 2>&1; OWNPOS=1 $P $S/scale.py $FC "$EX" > $FC/scale_own.txt 2>&1
      echo "done $(date +%H:%M)" > $FC/find.txt' _ $FC $RC $S "$EX" || exit 1
    echo "sss find clean: in the background, a few hours; a closed window loses nothing. Ctrl+C stops watching only: sss find clean show"
    sleep 5; while systemctl is-active --quiet rugsnipe-find; do echo "$(date '+%H:%M') $(sudo head -n 1 $FC/find.txt | cut -c1-90)"; sleep 60; done
    sudo cat $FC/find.txt; sudo grep "FOR SSS FIND" $RC/rich.txt; sudo cat $FC/scale.txt $FC/scale_own.txt; exit 0
  fi
  if [ "$2" = rolling ]; then   # (Dec 4, the owner: "maybe our search is wrong ... build it": no setup fitted to any wallet; a few fixed
    # exits for all; each day the wallets ranked on the days before it only, the top N scored that day; on the saved raw coins)
    if [ "$3" = show ]; then
      if systemctl is-active --quiet rugsnipe-find; then echo "STILL RUNNING: $(sudo head -n 1 $FD/find.txt | cut -c1-90)"; fi
      sudo cat $FD/rolling.txt 2>/dev/null || echo "not run yet: sss find rolling"; exit 0
    fi
    if [ "$3" = scale ]; then   # (Dec 4, the owner: "what if we copy hundreds ... think deeply": how far down the ranking the edge reaches)
      sudo /opt/rugsnipe/rvenv/bin/python -I $S/scale.py $FD "${4:-t1.2/120+p}" | sudo tee $FD/scale.txt; exit 0
    fi
    if [ "$3" = tp ]; then   # (Dec 4, the owner: "please do an audit on which tp to choose, got super messy": the take profit alone, four
      # ways, on the rolling.json already made: every wallet, the same wallets on each, as we run it with its noise, and chosen blind)
      sudo /opt/rugsnipe/rvenv/bin/python -I $S/tpaudit.py $FD "${4:-120+p}" | sudo tee $FD/tpaudit.txt; exit 0
    fi
    if [ "$3" = rank ]; then   # (the day by day picks again on the rolling.json already made: a minute, no rolling.py)
      sudo /opt/rugsnipe/rvenv/bin/python -I $S/rollrank.py $FD | sudo tee $FD/rolling.txt; exit 0
    fi
    for u in $U rugsnipe-units rugsnipe-rich rugsnipe-find; do if systemctl is-active --quiet $u; then echo "$u is running: wait, then sss find rolling"; exit 1; fi; done
    sudo systemd-run --unit=rugsnipe-find --collect -q -p MemoryMax=12G -p Nice=19 /bin/bash -c '
      FD=$1; S=$2; RD=$3; P="/opt/rugsnipe/rvenv/bin/python -I"; N=$(ls -d $FD/part_* | wc -l); k=0
      for d in $FD/part_*; do
        k=$((k + 1)); [ -s $d/copies.pkl ] || continue
        echo "progress: rolling, $(basename $d) ($k of $N; the saved raw coins, no tape read)" > $FD/find.txt
        $P $S/rolling.py $d /etc/rugsnipe > $d/rolling.txt 2>&1
      done
      echo "progress: rolling, the day by day picks" > $FD/find.txt
      $P $S/rollrank.py $FD > $FD/rolling.txt 2>&1
      $P $S/findrank.py $FD $RD/rich_top.json > $FD/find.txt 2>&1' _ $FD $S $RD || exit 1
    echo "sss find rolling: every part's saved raw coins, fixed exits, the picks made day by day, in the background; Ctrl+C stops watching only: sss find rolling show"
    sleep 5; while systemctl is-active --quiet rugsnipe-find; do echo "$(date '+%H:%M') $(sudo head -n 1 $FD/find.txt | cut -c1-90)"; sleep 60; done
    sudo cat $FD/rolling.txt; exit 0
  fi
  if [ "$2" = forward ]; then   # (Dec 4, the owner: "build 4": does the way sss find picks wallets work on days it never saw? On every part's
    # saved raw coins (no tape read): the last 2 days held out, setup picked on the first half of the days before, the pass rule on the
    # second, SOL on the held-out days. `sss find forward tp` = the second run (the owner: "yes add it as a second run"): the search
    # allows only setups whose take profit sold 0.8+ copies a day on block 1 (TPMIN=)
    TPA=0; ON=forward; FJ=fwd.json; W=""
    if [ "$3" = tp ]; then TPA=${TPMIN:-0.8}; ON=forward_tp; FJ=fwd_tp.json; W=" tp"; set -- "$1" "$2" "${@:4}"; fi
    if [ "$3" = show ]; then
      if systemctl is-active --quiet rugsnipe-find; then echo "STILL RUNNING: $(sudo head -n 1 $FD/find.txt | cut -c1-90)"; fi
      sudo cat $FD/$ON.txt 2>/dev/null || echo "not run yet: sss find forward$W"; exit 0
    fi
    for u in $U rugsnipe-units rugsnipe-rich rugsnipe-find; do if systemctl is-active --quiet $u; then echo "$u is running: wait, then sss find forward$W"; exit 1; fi; done
    sudo systemd-run --unit=rugsnipe-find --collect -q -p MemoryMax=12G -p Nice=19 /bin/bash -c '
      FD=$1; S=$2; RD=$3; TPA=$4; ON=$5; FJ=$6; P="/opt/rugsnipe/rvenv/bin/python -I"; N=$(ls -d $FD/part_* | wc -l); k=0
      # (Dec 4, the owner: "keep 2 days and third block of unseen data ... the time he buys into coins": the last 2 days unseen, and each
      # coin s create time from the tape s create events, read once)
      if [ ! -s $FD/born.json ]; then echo "progress: forward, the coins create times (the tape s create events only)" > $FD/find.txt
        $P $S/born.py /var/lib/rugsnipe-tape $FD > $FD/born.txt 2>&1; fi
      rm -f $FD/part_*/$FJ
      for d in $FD/part_*; do
        k=$((k + 1)); [ -s $d/copies.pkl ] || continue
        echo "progress: $ON, $(basename $d) ($k of $N; the saved raw coins, no tape read)" > $FD/find.txt
        HOLD=${HOLD:-2} TPMIN=$TPA FWD_JSON=$FJ BORN=$FD/born.json $P $S/forward.py $d /etc/rugsnipe > $d/$ON.txt 2>&1
        $P $S/fwdrank.py $FD $FJ > $FD/$ON.txt 2>&1
      done
      $P $S/findrank.py $FD $RD/rich_top.json > $FD/find.txt 2>&1' _ $FD $S $RD $TPA $ON $FJ || exit 1
    echo "sss find forward$W: every part's saved raw coins, the last 2 days held out, in the background; Ctrl+C stops watching only: sss find forward$W show"
    sleep 5; while systemctl is-active --quiet rugsnipe-find; do echo "$(date '+%H:%M') $(sudo head -n 1 $FD/find.txt | cut -c1-90)"; sleep 60; done
    sudo cat $FD/$ON.txt; exit 0
  fi

  if [ "$2" = retest ]; then   # (Dec 4, the owner: "it doesnt matter since we get the raw coins first": the tests again on the raw coins
    # every finished part saved, no tape read: a new filter or exit (the stop loss) on what was already read)
    for u in $U rugsnipe-units rugsnipe-rich rugsnipe-find; do if systemctl is-active --quiet $u; then echo "$u is running: wait, then sss find retest"; exit 1; fi; done
    sudo systemd-run --unit=rugsnipe-find --collect -q -p MemoryMax=12G -p Nice=19 /bin/bash -c '
      FD=$1; RD=$2; S=$3; P="/opt/rugsnipe/rvenv/bin/python -I"
      for d in $FD/part_*; do
        [ -s $d/copies.pkl ] || continue
        echo "progress: retest $(basename $d) (the saved raw coins, no tape read)" > $FD/find.txt
        CANDS=$d/cands.json $P $S/slices.py $d /etc/rugsnipe /var/lib/rugsnipe-tape > $d/what.txt 2>&1
        if grep -q "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg\": \"$d\"" $FD/parts.json 2>/dev/null || { [ ! -s $FD/parts.json ] && [ $(basename $d) = part_0 ]; }; then
          SINCE=1796139660 $P $S/land.py $d /etc/rugsnipe long > $d/land.txt 2>&1; $P $S/land.py $d /etc/rugsnipe long > $d/land_all.txt 2>&1; fi
      done
      $P $S/findrank.py $FD $RD/rich_top.json > $FD/find.txt 2>&1' _ $FD $RD $S || exit 1
    echo "sss find retest: every finished part's saved raw coins through the tests again (stop loss included), no tape read; sss find show when done"
    sleep 5; while systemctl is-active --quiet rugsnipe-find; do echo "$(date '+%H:%M') $(sudo head -n 1 $FD/find.txt | cut -c1-90)"; sleep 60; done
    sudo cat $FD/find.txt; exit 0
  fi
  if [ "$2" = new ]; then sudo rm -f $RD/rich_top.json; shift; fi   # (sss find new: sss rich made again first, whatever its age)
  N=${2:-100000}   # (every wallet of sss rich's list for sss find: copyable, made money itself, 40+ coins; a number tests only that many)
  for u in $U rugsnipe-units rugsnipe-rich; do if systemctl is-active --quiet $u; then echo "$u is running and both would not fit the memory: wait, then sss find"; exit 1; fi; done
  if ! systemctl is-active --quiet rugsnipe-find; then
    # (the last run's parts, raw coins included, kept in prev/ instead of deleted: sss find retest can be pointed back at them)
    sudo install -d -m 755 $FD; sudo rm -rf $FD/prev; sudo mkdir -p $FD/prev; sudo sh -c "mv $FD/part_* $FD/find.txt $FD/prev/ 2>/dev/null; true"
    sudo systemd-run --unit=rugsnipe-find --collect -q -p MemoryMax=12G -p Nice=19 /bin/bash -c '
      FD=$1; RD=$2; N=$3; S=$4; P="/opt/rugsnipe/rvenv/bin/python -I"
      if [ ! -s $RD/rich_top.json ] || [ $(stat -c %Y $RD/rich_top.json) -lt $(( $(date +%s) - 86400 )) ]; then
        echo "progress 0 min: sss rich first (its list is missing or 24+ h old)" > $FD/find.txt; mkdir -p $RD
        $P $S/rich.py $RD /var/lib/rugsnipe-tape /etc/rugsnipe > $FD/rich.log 2>&1 || exit 1
      fi
      $P -c "import json,sys,os; L=[x[\"wallet\"] for x in json.load(open(sys.argv[1]))][:int(sys.argv[2])]; M={}
for k in range(0, len(L), 25):
    d=os.path.join(sys.argv[3], \"part_%d\" % (k // 25)); os.makedirs(d, exist_ok=True)
    json.dump(L[k:k+25], open(os.path.join(d, \"cands.json\"), \"w\")); M.update({w: d for w in L[k:k+25]})
M.setdefault(\"H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg\", os.path.join(sys.argv[3], \"part_0\"))
json.dump(M, open(os.path.join(sys.argv[3], \"parts.json\"), \"w\"))" $RD/rich_top.json $N $FD
      # (Dec 4, the owner: "coins first, then candidates, then the filters": ONE read of the tape for every candidate, each part saved)
      echo "progress: reading the tape once for every candidate ($(ls -d $FD/part_* | wc -l) parts)" > $FD/find.txt
      PARTS=$FD/parts.json FLOOR=0.5 $P $S/units.py /var/lib/rugsnipe-tape $FD /etc/rugsnipe > $FD/units.txt 2>&1 || exit 1
      for d in $FD/part_*; do
        echo "progress: the filters, $(basename $d) of $(ls -d $FD/part_* | wc -l)" > $FD/find.txt
        CANDS=$d/cands.json $P $S/slices.py $d /etc/rugsnipe /var/lib/rugsnipe-tape > $d/what.txt 2>&1
        # (the calibration runs in the part that carries wallet 4: part 0 when it is no candidate, else its own part)
        if grep -q "H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg\": \"$d\"" $FD/parts.json; then   # (qqq: its rules unchanged since Dec 1 15:41 UTC; and every trade the tape has)
          SINCE=1796139660 $P $S/land.py $d /etc/rugsnipe long > $d/land.txt 2>&1; $P $S/land.py $d /etc/rugsnipe long > $d/land_all.txt 2>&1; fi
      done
      $P $S/findrank.py $FD $RD/rich_top.json > $FD/find.txt 2>&1' _ $FD $RD $N $S || exit 1
  fi
  echo "sss find: sss rich's candidates (all of them unless a number is given): the tape read ONCE for all, then every filter per part of 25, in the background; Ctrl+C stops watching only: sss find show"
  sleep 5
  while systemctl is-active --quiet rugsnipe-find; do   # (the step it is on; inside a step, that step's own last progress line)
    st=$(sudo head -n 1 $FD/find.txt 2>/dev/null | cut -c1-60); in=""
    case "$st" in *"sss rich first"*) in=$(sudo tail -n 1 $FD/rich.log 2>/dev/null) ;; *"reading the tape"*) in=$(sudo tail -n 1 $FD/units.txt 2>/dev/null) ;; esac
    echo "$(date '+%H:%M') $st | $(echo "$in" | cut -c1-90)"; sleep 60; done
  sudo cat $FD/find.txt
  exit 0
fi
if [ "$1" = replay ]; then   # (Dec 5, the owner on ppp and kkk: "our live trades of them match the tape? ... at our exit now, how would it
  # have changed": a unit's real trades on the raw tape, its own exit replayed and another one; unittrades.py, one tape read, minutes)
  # sss replay UNIT 'EXIT' [UNIT 'EXIT' ...]   e.g. sss replay long-3si 'tp=none,hold=300,early=30:290:1.5' long-cnq qqq
  shift; [ $# -ge 2 ] || { echo "sss replay UNIT 'EXIT' ... (EXIT = qqq, or tp=none,hold=300,early=30:290:1.5 ...)"; exit 1; }
  sudo nice -n 19 /opt/rugsnipe/rvenv/bin/python -I ~ops/rugsnipe/analysis/research/2026-12-01/sss/unittrades.py /var/lib/rugsnipe-tape /etc/rugsnipe "$@" | sudo tee $D/replay.txt; exit 0
fi
if [ "$1" = rug ]; then   # (Dec 5, the owner on a rug sniper's method: "be really smart ... know exactly where to test ... we have the tape"):
  # every SOL-priced create on the tape, its dev buy, bundle, first 15 s of buyers and a 0.25 SOL snipe at block 0 (E0) and a slot late
  # (E1) under fixed exits (rugs.py, one pass in the background, about 20-40 minutes), then the operators and the rolling test (rugrank.py,
  # seconds, again with `sss rug rank [EXIT]`). sss rug show = the last result.
  S=~ops/rugsnipe/analysis/research/2026-12-01/sss; RG=$D/rugs
  if [ "$2" = show ]; then
    if systemctl is-active --quiet rugsnipe-rug; then echo "STILL RUNNING: $(sudo tail -n 1 $RG/rugs.err 2>/dev/null | cut -c1-100)"; exit 0; fi
    sudo cat $RG/rugs.txt $RG/rank.txt 2>/dev/null || echo "not run yet: sss rug"; exit 0
  fi
  if [ "$2" = fam ]; then   # (rugfam.py: one fingerprint family, every exit day by day, and the walk-forward exit pick; DEVLO / DEVHI / B0MIN)
    sudo test -s $RG/coins.pkl || { echo "no coins yet: sss rug (once)"; exit 1; }
    sudo DEVLO="${DEVLO:-3.3}" DEVHI="${DEVHI:-3.6}" B0MIN="${B0MIN:-5}" nice -n 19 /opt/rugsnipe/rvenv/bin/python -I $S/rugfam.py $RG; exit 0
  fi
  if [ "$2" = sample ]; then   # (rugsample.py: coins of the best regular groups, to check on chain before trusting the numbers)
    sudo test -s $RG/coins.pkl || { echo "no coins yet: sss rug (once)"; exit 1; }
    sudo nice -n 19 /opt/rugsnipe/rvenv/bin/python -I $S/rugsample.py $RG ${3:-tp2/na150}; exit 0
  fi
  if [ "$2" = diag ]; then   # (rugdiag.py: does the floor at block 0 hold? the losers' losses by dev buy and bundle, and coins to read on chain)
    sudo test -s $RG/coins.pkl || { echo "no coins yet: sss rug (once)"; exit 1; }
    sudo nice -n 19 /opt/rugsnipe/rvenv/bin/python -I $S/rugdiag.py $RG ${3:-tp2/na150}; exit 0
  fi
  if [ "$2" = fund ]; then   # (rugfund.py: his FUNDING TRACKING; each dev wallet's funder from Helius, then the rolling test on the funders.
    # The key: sss rug fund asks for it when the box has none that works (sss rug fund key = replace it)
    # sss rug fund = fetch in the background (resumes), then rank; sss rug fund show = progress or the result; sss rug fund rank [EXIT] = rank on what is cached)
    sudo test -s $RG/coins.pkl || { echo "no coins yet: sss rug (once)"; exit 1; }
    if [ "$3" = show ]; then
      if systemctl is-active --quiet rugsnipe-rugfund; then echo "STILL RUNNING: $(sudo tail -n 1 $RG/fund.err 2>/dev/null | cut -c1-160)"; exit 0; fi
      if systemctl is-active --quiet rugsnipe-rug; then   # (sss rug all: the tape read first, then the fetch)
        if sudo test $RG/fund.err -nt $RG/rank.txt; then echo "STILL RUNNING, the funding fetch: $(sudo tail -n 1 $RG/fund.err | cut -c1-160)"
        else echo "STILL RUNNING, step 1 (the tape read, 20-40 min): $(sudo tail -n 1 $RG/rugs.err 2>/dev/null | cut -c1-120)"; fi; exit 0
      fi
      sudo tail -n 2 $RG/fund.err 2>/dev/null; sudo cat $RG/fund.txt 2>/dev/null || echo "not run yet: sss rug fund"; exit 0
    fi
    if [ "$3" = stop ]; then sudo systemctl stop rugsnipe-rugfund; echo "stopped; what is fetched is kept: sss rug fund resumes"; exit 0; fi
    if [ "$3" = why ]; then   # (why some dev wallets have no funder: the reasons, and a few to read on chain)
      sudo python3 -I -c 'import collections,json,sys
F=[json.loads(l) for l in open(sys.argv[1])]; c=collections.Counter("funder found" if r.get("src") else "busy (1,000+ transactions)" if r.get("busy") else r.get("why") or ("no account lost SOL (gain %s)" % ("+" if (r.get("gain") or 0) > 0 else "0 or -")) for r in F)
print(len(F), "wallets:"); [print("  ", n, k) for k, n in c.most_common()]
for r in [r for r in F if not r.get("src") and not r.get("busy")][:8]: print("  ", r)' $RG/fund.jsonl; exit 0
    fi
    if [ "$3" = rank ]; then
      sudo DEVMAX="${DEVMAX:-10}" MINC="${MINC:-5}" MINP="${MINP:-10}" MINH="${MINH:-8}" HOPMAX="${HOPMAX:-3}" HUB="${HUB:-1000000}" nice -n 19 /opt/rugsnipe/rvenv/bin/python -I $S/rugfund.py rank $RG ${4:-tp2/na150} | sudo tee $RG/fund.txt; exit 0
    fi
    # the key: asked here when the box has none that works (or `sss rug fund key` to replace it), checked with one call, never printed
    keyok() { sudo test -s $RG/.helius_url && sudo cat $RG/.helius_url | grep -q '^https://' && curl -s -m 20 -X POST -H 'Content-Type: application/json' \
              -d '{"jsonrpc":"2.0","id":1,"method":"getSlot"}' "$(sudo cat $RG/.helius_url)" | grep -q '"result"'; }
    if [ "$3" = key ] || ! keyok; then
      echo "The Helius key: paste it and press Enter (the key alone, or the whole https://mainnet.helius-rpc.com/?api-key=... link)."
      echo "Nothing shows while you paste: paste once, press Enter once."
      read -rs K < /dev/tty; echo; K="$(printf '%s' "$K" | tr -d '[:space:]')"
      case "$K" in https://*) ;; "") echo "Nothing was pasted. Nothing saved. Run sss rug fund again."; exit 1;;
                   *) K="https://mainnet.helius-rpc.com/?api-key=$K";; esac
      printf '%s\n' "$K" | sudo tee $RG/.helius_url >/dev/null; sudo chmod 600 $RG/.helius_url; unset K
      keyok || { echo "Helius did not answer with that key (wrong, or out of credits). Run sss rug fund again to paste another."; exit 1; }
      echo "key saved and working"; [ "$3" = key ] && exit 0
    fi
    if systemctl is-active --quiet rugsnipe-rugfund; then echo "already running: sss rug fund show"; exit 1; fi
    sudo systemd-run --unit=rugsnipe-rugfund --collect -q -p MemoryMax=8G -p Nice=19 --setenv=AT_ONCE=${AT_ONCE:-16} --setenv=MAXPG=${MAXPG:-1} --setenv=RPS=${RPS:-9} /bin/bash -c 'RG=$1; S=$2; /opt/rugsnipe/rvenv/bin/python -I $S/rugfund.py fetch $RG 2> $RG/fund.err && /opt/rugsnipe/rvenv/bin/python -I $S/rugfund.py rank $RG > $RG/fund.txt 2>> $RG/fund.err' _ $RG $S || exit 1
    echo "sss rug fund: in the background (resumes where it stopped); Ctrl+C stops watching only, then: sss rug fund show"
    sleep 5; while systemctl is-active --quiet rugsnipe-rugfund; do echo "$(date '+%H:%M') $(sudo tail -n 1 $RG/fund.err 2>/dev/null | cut -c1-160)"; sleep 60; done
    sudo tail -n 3 $RG/fund.err; sudo cat $RG/fund.txt; exit 0
  fi
  if [ "$2" = exit ]; then   # (rugexit.py: the exit that follows the insiders' sale, every regular coin, in the background ~30-40 min; runs beside the fund fetch)
    sudo test -s $RG/coins.pkl || { echo "no coins yet: sss rug (once)"; exit 1; }
    if [ "$3" = show ]; then
      if systemctl is-active --quiet rugsnipe-rugexit; then echo "STILL RUNNING: $(sudo tail -n 1 $RG/exit.err 2>/dev/null | cut -c1-120)"; exit 0; fi
      sudo cat $RG/exit.txt 2>/dev/null || echo "not run yet: sss rug exit"; sudo tail -n 2 $RG/exit.err 2>/dev/null; exit 0
    fi
    if systemctl is-active --quiet rugsnipe-rugexit; then echo "already running: sss rug exit show"; exit 1; fi
    sudo systemd-run --unit=rugsnipe-rugexit --collect -q -p MemoryMax=10G -p Nice=19 /bin/bash -c 'RG=$1; S=$2; /opt/rugsnipe/rvenv/bin/python -I $S/rugexit.py /var/lib/rugsnipe-tape $RG > $RG/exit.txt 2> $RG/exit.err' _ $RG $S || exit 1
    echo "sss rug exit: in the background, about 30-40 minutes; Ctrl+C stops watching only, then: sss rug exit show"
    sleep 5; while systemctl is-active --quiet rugsnipe-rugexit; do echo "$(date '+%H:%M') $(sudo tail -n 1 $RG/exit.err 2>/dev/null | cut -c1-120)"; sleep 60; done
    sudo cat $RG/exit.txt; sudo tail -n 3 $RG/exit.err; exit 0
  fi
  if [ "$2" = rank ]; then
    sudo test -s $RG/coins.pkl || { echo "no coins yet: sss rug (once)"; exit 1; }
    sudo MINREF="${MINREF:-4}" MINC="${MINC:-5}" MAXREF="${MAXREF:-60}" MAXDAY="${MAXDAY:-10}" NBX="${NBX:-1.5}" FP="${FP:-0.01}" MINPAIR="${MINPAIR:-3}" MAXSET="${MAXSET:-200}" DEVMAX="${DEVMAX:-10}" nice -n 19 /opt/rugsnipe/rvenv/bin/python -I $S/rugrank.py $RG ${3:-tp2/na150} | sudo tee $RG/rank.txt; exit 0
  fi
  if systemctl is-active --quiet rugsnipe-rug; then echo "already running: sss rug show"; exit 1; fi
  if systemctl is-active --quiet rugsnipe-rugfund; then echo "the funding fetch is running: sss rug fund stop first"; exit 1; fi
  sudo mkdir -p $RG
  # (sss rug all: the tape read, the ranking, then the funding fetch and its ranking, in one background job: Dec 5, after the dev fix)
  FUND=""; [ "$2" = all ] && FUND='&& /opt/rugsnipe/rvenv/bin/python -I $S/rugfund.py fetch $RG 2> $RG/fund.err && /opt/rugsnipe/rvenv/bin/python -I $S/rugfund.py rank $RG > $RG/fund.txt 2>> $RG/fund.err'
  sudo systemd-run --unit=rugsnipe-rug --collect -q -p MemoryMax=12G -p Nice=19 --setenv=AT_ONCE=${AT_ONCE:-16} --setenv=MAXPG=${MAXPG:-1} --setenv=RPS=${RPS:-9} /bin/bash -c 'RG=$1; S=$2; /opt/rugsnipe/rvenv/bin/python -I $S/rugs.py /var/lib/rugsnipe-tape $RG > $RG/rugs.txt 2> $RG/rugs.err && /opt/rugsnipe/rvenv/bin/python -I $S/rugrank.py $RG > $RG/rank.txt 2>> $RG/rugs.err '"$FUND" _ $RG $S || exit 1
  echo "sss rug: in the background, about 20-40 minutes$([ "$2" = all ] && echo ', then the funding fetch (hours)'); Ctrl+C stops watching only, then: sss rug show / sss rug fund show"
  sleep 5; while systemctl is-active --quiet rugsnipe-rug; do echo "$(date '+%H:%M') $(sudo tail -n 1 $RG/rugs.err 2>/dev/null | cut -c1-100)"; sleep 60; done
  sudo cat $RG/rugs.txt $RG/rank.txt; sudo tail -n 3 $RG/rugs.err; exit 0
fi
if [ "$1" = qqq ]; then   # (Dec 5, the owner: "are you sure the live trades of qqq are the same on the tape? ... see how he trades to
  # be able to find similar wallets": wallet 4 as the ruler, its style, the wallets that trade or score like it (qqqlike.py on sss find
  # clean's saved copies), then qqq's every real trade against the tape (land.py on the part holding wallet 4); in the background)
  FC=$D/findclean; S=~ops/rugsnipe/analysis/research/2026-12-01/sss
  if [ "$2" = export ]; then   # (Dec 5, the owner: "analyze every single QQQ trade. If you need them from the box, I can give them to
    # you": qqq's book, its journal, and the raw tape of every coin it traded and every token coin wallet 4 bought, in ONE file,
    # ~/qqq_export.tar, nothing secret in it (qqqexport.py); two passes over the tape in the background, 20-30 minutes)
    QE=$D/qqqexport
    if [ "$3" = show ]; then
      if systemctl is-active --quiet rugsnipe-qqqexport; then echo "STILL RUNNING: $(sudo tail -n 1 $QE/export.log 2>/dev/null | cut -c1-110)"; exit 0; fi
      sudo tail -n 4 $QE/export.log 2>/dev/null; ls -l ~ops/qqq_export.tar 2>/dev/null && sha256sum ~ops/qqq_export.tar || echo "no file yet: sss qqq export"; exit 0
    fi
    if systemctl is-active --quiet rugsnipe-qqqexport; then echo "already running: sss qqq export show"; exit 1; fi
    sudo rm -rf $QE; sudo mkdir -p $QE
    sudo systemd-run --unit=rugsnipe-qqqexport --collect -q -p MemoryMax=12G -p Nice=19 /bin/bash -c '
      QE=$1; S=$2; /opt/rugsnipe/rvenv/bin/python -I $S/qqqexport.py /var/lib/rugsnipe-tape $QE/out /etc/rugsnipe /var/lib/rugsnipe-long > $QE/export.log 2>&1
      tar -cf /home/ops/qqq_export.tar -C $QE/out . && chown ops:ops /home/ops/qqq_export.tar && echo "FILE READY: /home/ops/qqq_export.tar" >> $QE/export.log' _ $QE $S || exit 1
    echo "sss qqq export: in the background, 20-30 minutes; Ctrl+C stops watching only, then: sss qqq export show"
    sleep 5; while systemctl is-active --quiet rugsnipe-qqqexport; do echo "$(date '+%H:%M') $(sudo tail -n 1 $QE/export.log 2>/dev/null | cut -c1-110)"; sleep 30; done
    sudo tail -n 4 $QE/export.log; ls -l ~ops/qqq_export.tar && sha256sum ~ops/qqq_export.tar; exit 0
  fi
  if [ "$2" = floats ]; then   # (Dec 5, the owner: "they all trade tokens? to remove any unnecessary tokens we have": the token each
    # deployed wallet's coins are priced in, from sss find clean's copies; qqqfloats.py, a few minutes)
    shift 2; W="$*"; [ -n "$W" ] || W="CNQQuavw:all HYEMVaWY:all FkCXpYrp:all 3SiQo8MJ:tok Ca1AgiyP:all EBkuFqMy:sol"
    sudo nice -n 19 /opt/rugsnipe/rvenv/bin/python -I $S/qqqfloats.py $FC $W 2>/dev/null | sudo tee $FC/qqqfloats.txt; exit 0
  fi
  if [ "$2" = press ]; then   # (Dec 5, the owner on sell pressure: "should it be related to market cap, how many holders ... and different
    # timers too, it starts after 30 sec"): every variant fixed before the run in place of the running rule, the deployed wallets' buys from
    # the raw tape (qqqpress.py, two passes in the background, about 10 minutes); sss qqq press show, sss qqq press report (no tape read)
    QP=$D/qqqpress; W="CNQQuavw:all:0.1:qqq HYEMVaWY:all:0.1:qqq FkCXpYrp:all:0.1:qqq Ca1AgiyP:all:0.1:qqq EBkuFqMy:sol:0.1:qqq 3SiQo8MJ:tok:0.1:own H9kuqGKN:tok:1.3:qqq"
    if [ "$3" = show ]; then
      if systemctl is-active --quiet rugsnipe-qqq; then echo "STILL RUNNING: $(sudo tail -n 1 $QP/press.err 2>/dev/null | cut -c1-90)"; exit 0; fi
      sudo cat $QP/press.txt 2>/dev/null || echo "not run yet: sss qqq press"; sudo test -s $QP/press.txt || sudo tail -n 3 $QP/press.err 2>/dev/null; exit 0
    fi
    if [ "$3" = report ]; then sudo REPORT_ONLY=1 nice -n 19 /opt/rugsnipe/rvenv/bin/python -I $S/qqqpress.py /var/lib/rugsnipe-tape $QP $W 2>/dev/null | sudo tee $QP/press.txt; exit 0; fi
    for u in $U rugsnipe-units rugsnipe-rich rugsnipe-find rugsnipe-signals rugsnipe-qqq; do if systemctl is-active --quiet $u; then echo "$u is running: wait, then sss qqq press"; exit 1; fi; done
    sudo mkdir -p $QP
    sudo systemd-run --unit=rugsnipe-qqq --collect -q -p MemoryMax=12G -p Nice=19 /bin/bash -c 'QP=$1; S=$2; shift 2; /opt/rugsnipe/rvenv/bin/python -I $S/qqqpress.py /var/lib/rugsnipe-tape $QP "$@" > $QP/press.txt 2> $QP/press.err' _ $QP $S $W || exit 1
    echo "sss qqq press: in the background, about 10 minutes; Ctrl+C stops watching only, then: sss qqq press show"
    sleep 5; while systemctl is-active --quiet rugsnipe-qqq; do echo "$(date '+%H:%M') $(sudo tail -n 1 $QP/press.err 2>/dev/null | cut -c1-90)"; sleep 30; done
    sudo cat $QP/press.txt; sudo test -s $QP/press.txt || sudo tail -n 3 $QP/press.err; exit 0
  fi
  if [ "$2" = exit ]; then   # (Dec 5, the owner: "what about the exit? ... one best for each no and pass on unseen": 192 exits for each
    # candidate from the raw tape, the best of each half scored on the other against qqq's exit, then the exit each wallet gets with
    # its days and its drawdown (the unit's stop); qqqexit.py, two passes in the background, about 10 minutes.
    # sss qqq exit [WALLET8:kind ...] (default: the six candidates of Dec 5), sss qqq exit show, sss qqq exit report (no tape read)
    QX=$D/qqqexit; [ -n "${TPS:-}" ] && QX=$D/qqqexit-tp; shift 2   # (TPS=...: a finer take-profit list, its own folder: the saved copies stay)
    if [ "$1" = show ]; then
      if systemctl is-active --quiet rugsnipe-qqq; then echo "STILL RUNNING: $(sudo tail -n 1 $QX/exit.err 2>/dev/null | cut -c1-90)"; exit 0; fi
      sudo cat $QX/exit.txt 2>/dev/null || echo "not run yet: sss qqq exit"; sudo test -s $QX/exit.txt || sudo tail -n 3 $QX/exit.err 2>/dev/null; exit 0
    fi
    W="$*"; [ "$1" = report ] && W="${*:2}"; [ -n "$W" ] || W="CNQQuavw:all HYEMVaWY:all FkCXpYrp:all 3SiQo8MJ:tok Ca1AgiyP:all EBkuFqMy:sol"
    if [ "$1" = report ]; then
      sudo test -s $QX/qqqexit.pkl || { echo "no saved copies yet: sss qqq exit (once)"; exit 1; }
      sudo REPORT_ONLY=1 STAKE="${STAKE:-0.25}" TPS="${TPS:-}" FROM="${FROM:-}" TO="${TO:-}" COINS="${COINS:-}" REACH="${REACH:-}" HELD="${HELD:-}" nice -n 19 /opt/rugsnipe/rvenv/bin/python -I $S/qqqexit.py /var/lib/rugsnipe-tape $QX $W 2>/dev/null | sudo tee $QX/exit.txt; exit 0
    fi
    for u in $U rugsnipe-units rugsnipe-rich rugsnipe-find rugsnipe-signals rugsnipe-qqq; do if systemctl is-active --quiet $u; then echo "$u is running: wait, then sss qqq exit"; exit 1; fi; done
    sudo mkdir -p $QX
    sudo systemd-run --unit=rugsnipe-qqq --collect -q -p MemoryMax=12G -p Nice=19 -E STAKE="${STAKE:-0.25}" -E TPS="${TPS:-}" -E COINS="${COINS:-}" /bin/bash -c 'QX=$1; S=$2; shift 2; [ -n "$TPS" ] || unset TPS; /opt/rugsnipe/rvenv/bin/python -I $S/qqqexit.py /var/lib/rugsnipe-tape $QX "$@" > $QX/exit.txt 2> $QX/exit.err' _ $QX $S $W || exit 1
    echo "sss qqq exit: in the background, about 10 minutes; Ctrl+C stops watching only, then: sss qqq exit show"
    sleep 5; while systemctl is-active --quiet rugsnipe-qqq; do echo "$(date '+%H:%M') $(sudo tail -n 1 $QX/exit.err 2>/dev/null | cut -c1-90)"; sleep 30; done
    sudo cat $QX/exit.txt; sudo test -s $QX/exit.txt || sudo tail -n 3 $QX/exit.err; exit 0
  fi
  if [ "$2" = real ]; then   # (Dec 5, the owner: "ok know which are real": the wallets that hold a slot late, on their buys of 0.1-0.5
    # SOL, which no pick ever looked at, from the raw tape; qqqreal.py, two passes in the background, about 10 minutes)
    if [ "$3" = show ]; then
      if systemctl is-active --quiet rugsnipe-qqq; then echo "STILL RUNNING: $(sudo tail -n 1 $FC/qqqreal.err 2>/dev/null | cut -c1-90)"; exit 0; fi
      sudo cat $FC/qqqreal.txt 2>/dev/null || echo "not run yet: sss qqq real"; sudo test -s $FC/qqqreal.txt || sudo tail -n 3 $FC/qqqreal.err 2>/dev/null; exit 0
    fi
    sudo test -s $FC/qqqshort.txt || { echo "no short list yet: sss qqq short"; exit 1; }
    if [ "$3" = report ]; then   # (the report again on the copies the last run saved: a new column, no tape read, seconds)
      sudo test -s $FC/qqqreal_copies.json || { echo "no saved copies yet: sss qqq real (once), then sss qqq real report"; exit 1; }
      sudo REPORT_ONLY=1 nice -n 19 /opt/rugsnipe/rvenv/bin/python -I $S/qqqreal.py /var/lib/rugsnipe-tape $FC 2>/dev/null | sudo tee $FC/qqqreal.txt; exit 0
    fi
    for u in $U rugsnipe-units rugsnipe-rich rugsnipe-find rugsnipe-signals rugsnipe-qqq; do if systemctl is-active --quiet $u; then echo "$u is running: wait, then sss qqq real"; exit 1; fi; done
    sudo systemd-run --unit=rugsnipe-qqq --collect -q -p MemoryMax=12G -p Nice=19 /bin/bash -c '/opt/rugsnipe/rvenv/bin/python -I $2/qqqreal.py /var/lib/rugsnipe-tape $1 > $1/qqqreal.txt 2> $1/qqqreal.err' _ $FC $S || exit 1
    echo "sss qqq real: in the background, about 10 minutes; Ctrl+C stops watching only, then: sss qqq real show"
    sleep 5; while systemctl is-active --quiet rugsnipe-qqq; do echo "$(date '+%H:%M') $(sudo tail -n 1 $FC/qqqreal.err 2>/dev/null | cut -c1-90)"; sleep 30; done
    sudo cat $FC/qqqreal.txt; sudo test -s $FC/qqqreal.txt || sudo tail -n 3 $FC/qqqreal.err; exit 0
  fi
  if [ "$2" = short ]; then   # (Dec 5: the wallets of sss qqq find's list, bought at the end of its slot, after the next slot's first
    # trade and a full slot late: can we get the price the list assumed? qqqshort.py, those wallets' copies only, a few minutes)
    sudo test -s $FC/qqqfind.txt || { echo "no list yet: sss qqq find"; exit 1; }
    sudo nice -n 19 /opt/rugsnipe/rvenv/bin/python -I $S/qqqshort.py $FC 2>/dev/null | sudo tee $FC/qqqshort.txt; exit 0
  fi
  if [ "$2" = find ]; then   # (Dec 5, the owner: "when the tape produces exactly what the live trades on QQQ produce, then we are ready
    # to search": the replay that matched qqq's 176 real trades, on sss find clean's saved copies, wallet 4 as the ruler and the runner
    # rate as the measure; qqqfind.py, no tape read, 4 parts at a time in the background, 15-30 minutes)
    if [ "$3" = show ]; then
      if systemctl is-active --quiet rugsnipe-qqq; then echo "STILL RUNNING: $(sudo tail -n 1 $FC/qqqfind.err 2>/dev/null | cut -c1-80)"; exit 0; fi
      sudo cat $FC/qqqfind.txt 2>/dev/null || echo "not run yet: sss qqq find"; exit 0
    fi
    for u in $U rugsnipe-units rugsnipe-rich rugsnipe-find rugsnipe-signals rugsnipe-qqq; do if systemctl is-active --quiet $u; then echo "$u is running: wait, then sss qqq find"; exit 1; fi; done
    sudo systemd-run --unit=rugsnipe-qqq --collect -q -p MemoryMax=12G -p Nice=19 /bin/bash -c '/opt/rugsnipe/rvenv/bin/python -I $2/qqqfind.py $1 > $1/qqqfind.txt 2> $1/qqqfind.err' _ $FC $S || exit 1
    echo "sss qqq find: in the background, 15-30 minutes; Ctrl+C stops watching only, then: sss qqq find show"
    sleep 5; while systemctl is-active --quiet rugsnipe-qqq; do echo "$(date '+%H:%M') $(sudo tail -n 1 $FC/qqqfind.err 2>/dev/null | cut -c1-60)"; sleep 30; done
    sudo cat $FC/qqqfind.txt; exit 0
  fi
  if [ "$2" = trades ]; then   # (Dec 5: every real qqq trade against the raw tape, one line each, the bot's own rules replayed and the
    # tests' copy beside it, the totals, the buys not taken, how wallet 4 trades; qqqtrades.py on sss qqq export's folder, a minute)
    sudo test -s $D/qqqexport/out/tape_trades.csv.gz || { echo "no export yet: sss qqq export"; exit 1; }
    sudo nice -n 19 /opt/rugsnipe/rvenv/bin/python -I $S/qqqtrades.py $D/qqqexport/out 2>/dev/null | sudo tee $D/qqqexport/trades.txt; exit 0
  fi
  if [ "$2" = show ]; then
    if systemctl is-active --quiet rugsnipe-qqq; then echo "STILL RUNNING: $(sudo tail -n 1 $FC/qqq.err 2>/dev/null | cut -c1-80)"; exit 0; fi
    sudo cat $FC/qqq.txt $FC/qqq_land.txt 2>/dev/null || echo "not run yet: sss qqq"; exit 0
  fi
  for u in $U rugsnipe-units rugsnipe-rich rugsnipe-find rugsnipe-signals rugsnipe-qqq; do if systemctl is-active --quiet $u; then echo "$u is running: wait, then sss qqq"; exit 1; fi; done
  sudo systemd-run --unit=rugsnipe-qqq --collect -q -p MemoryMax=12G -p Nice=19 /bin/bash -c '
    FC=$1; S=$2; P="/opt/rugsnipe/rvenv/bin/python -I"
    $P $S/qqqlike.py $FC /etc/rugsnipe > $FC/qqq.txt 2> $FC/qqq.err
    d=$(cat $FC/w4part.txt 2>/dev/null)
    if [ -n "$d" ]; then { echo; echo "QQQ LIVE AGAINST THE TAPE, its real trades since its rules last changed (Dec 1 15:41 UTC):"
      SINCE=1796139660 $P $S/land.py $d /etc/rugsnipe long; echo; echo "AND ALL ITS REAL TRADES THE TAPE HOLDS:"; $P $S/land.py $d /etc/rugsnipe long; } > $FC/qqq_land.txt 2>&1; fi' _ $FC $S || exit 1
  echo "sss qqq: in the background, about 15-30 minutes; Ctrl+C stops watching only, then: sss qqq show"
  sleep 5; while systemctl is-active --quiet rugsnipe-qqq; do echo "$(date '+%H:%M') $(sudo tail -n 1 $FC/qqq.err 2>/dev/null | cut -c1-60)"; sleep 30; done
  sudo cat $FC/qqq.txt $FC/qqq_land.txt; exit 0
fi
if [ "$1" = race ]; then   # (Dec 5, the owner chose "go where nobody races: token coins that need our routes": the premise first,
  # is a token coin raced less in the slot after the wallet's buy? ../../2026-12-01/sss/race.py on sss find clean's saved copies,
  # no tape read, a few minutes)
  S=~ops/rugsnipe/analysis/research/2026-12-01/sss
  sudo /opt/rugsnipe/rvenv/bin/python -I $S/race.py $D/findclean /etc/rugsnipe 2>/dev/null | sudo tee $D/findclean/race.txt; exit 0
fi
if [ "$1" = signals ]; then   # (Dec 4 night, the owner: "lets move on to another strategy, that makes at least 5 sol a day ... we have
  # the tape": copy nobody; rules on what each coin itself does, our buy landing a slot after the moment; ../../2026-12-01/sss/signals.py,
  # one pass over the tape in the background, an hour or two)
  SO=$D/signals
  if [ "$2" = show ]; then
    if systemctl is-active --quiet rugsnipe-signals; then echo "STILL RUNNING: $(sudo tail -n 1 $SO/signals.log 2>/dev/null | cut -c1-100)"; exit 0; fi
    sudo cat $SO/signals.txt 2>/dev/null || echo "not run yet: sss signals"; exit 0
  fi
  if [ "$2" = report ]; then   # (the report again on the saved signals.pkl, no tape read: minutes)
    sudo systemctl stop rugsnipe-signals 2>/dev/null
    sudo test -s $SO/signals.pkl || { echo "no saved signals.pkl: sss signals first"; exit 1; }
    sudo REPORT_ONLY=1 nice -n 19 /opt/rugsnipe/rvenv/bin/python -I ~ops/rugsnipe/analysis/research/2026-12-01/sss/signals.py /var/lib/rugsnipe-tape $SO /etc/rugsnipe /var/lib/rugsnipe-screen/sss/prices.json 2>&1 | grep -v '^progress' | sudo tee $SO/signals.txt; exit 0
  fi
  if systemctl is-active --quiet rugsnipe-signals; then echo "already running: sss signals show"; exit 0; fi
  for u in $U rugsnipe-units rugsnipe-rich rugsnipe-find; do if systemctl is-active --quiet $u; then echo "$u is running: wait, then sss signals"; exit 1; fi; done
  sudo install -d -m 755 $SO
  sudo systemd-run --unit=rugsnipe-signals --collect -q -p MemoryMax=12G -p Nice=19 /bin/bash -c '
    /opt/rugsnipe/rvenv/bin/python -I $1/signals.py /var/lib/rugsnipe-tape $2 /etc/rugsnipe /var/lib/rugsnipe-screen/sss/prices.json > $2/signals.log 2>&1; grep -v "^progress" $2/signals.log > $2/signals.txt' _ ~ops/rugsnipe/analysis/research/2026-12-01/sss $SO || exit 1
  echo "sss signals: in the background, an hour or two; a closed window loses nothing. Ctrl+C stops watching only: sss signals show"
  sleep 5; while systemctl is-active --quiet rugsnipe-signals; do echo "$(date '+%H:%M') $(sudo tail -n 1 $SO/signals.log 2>/dev/null | cut -c1-100)"; sleep 60; done
  sudo cat $SO/signals.txt; exit 0
fi
if [ "$1" = rich ]; then
  # every wallet ranked by its OWN realized SOL (../../2026-12-01/sss/rich.py, about 20-30 minutes); in the background, after any
  # running sss (the two would not fit the memory together); `sss rich` again prints it once done
  R=$D/rich
  if systemctl is-active --quiet rugsnipe-rich; then echo "the rich list is running (it waits for a running sss first); sss rich again later"; exit 0; fi
  if [ "$2" != new ] && sudo test -s $R/rich.txt && [ "$(sudo stat -c %Y $R/rich.txt)" -gt "$(( $(date +%s) - 6 * 3600 ))" ]; then
    sudo cat $R/rich.txt; echo "(made $(( ($(date +%s) - $(sudo stat -c %Y $R/rich.txt)) / 60 )) min ago; sss rich new to make it again)"; exit 0; fi
  sudo install -d -m 755 $R
  sudo systemd-run --unit=rugsnipe-rich --collect -q -p MemoryMax=10G -p Nice=19 /bin/bash -c 'while systemctl is-active --quiet rugsnipe-screen; do sleep 60; done
    exec /opt/rugsnipe/rvenv/bin/python -I ~ops/rugsnipe/analysis/research/2026-12-01/sss/rich.py $1 /var/lib/rugsnipe-tape /etc/rugsnipe' _ $R || exit 1
  echo "the rich list started in the background$(systemctl is-active --quiet $U && echo ', after the running sss'); about 20-30 minutes. A closed window loses nothing: sss rich when back."
  exit 0
fi
if [ "$1" = floats ]; then
  sudo nice -n 19 /opt/rugsnipe/rvenv/bin/python -I analysis/research/2026-12-01/sss/floats.py $O /etc/rugsnipe | sudo tee $O/floats.txt
  exit 0
fi
if [ "$1" = recent ]; then
  sudo test -s $O/prices.json || { echo "no saved prices yet: run sss first"; exit 1; }
  sudo nice -n 19 /opt/rugsnipe/rvenv/bin/python -I analysis/research/2026-12-01/sss/recent.py $O "${2:-12}" /var/lib/rugsnipe-tape /etc/rugsnipe "${@:3}"
  exit 0
fi
if [ "$1" = own ]; then
  sudo test -s $O/prices.json || { echo "no saved prices yet: run sss first"; exit 1; }
  # (Dec 5: `sss own day [unit ...]` = by day too, e.g. `sss own day qqq`)
  BD=""; [ "$2" = day ] && { BD=1; shift; }; shift; OL=$(echo "$@" | tr ' ' ',')
  sudo BYDAY=$BD ONLY="$OL" nice -n 19 /opt/rugsnipe/rvenv/bin/python -I analysis/research/2026-12-01/sss/own.py $O /var/lib/rugsnipe-tape /etc/rugsnipe
  exit 0
fi
if [ "$1" = proof ]; then
  sudo test -s $O/copies.pkl || { echo "no saved copies yet: run sss first"; exit 1; }
  sudo nice -n 19 /opt/rugsnipe/rvenv/bin/python -I analysis/research/2026-12-01/sss/proof.py $O /var/lib/rugsnipe-tape /etc/rugsnipe | sudo tee $O/proof.txt
  exit 0
fi
if [ "$1" = check ]; then
  sudo test -s $O/copies.pkl || { echo "no saved copies yet: run sss first"; exit 1; }
  sudo nice -n 19 /opt/rugsnipe/rvenv/bin/python -I analysis/research/2026-12-01/sss/calib.py $O "${2:-/etc/rugsnipe/long.toml}" 25
  exit 0
fi
if [ "$1" = enter ]; then
  sudo test -s $O/copies.pkl || { echo "no saved copies yet: run sss first"; exit 1; }
  echo "wait, then enter? on the copies of the sss of $(date -d @"$(cat $O/start 2>/dev/null || echo 0)" '+%b %d %H:%M') (box time), a few minutes:"
  sudo nice -n 19 /opt/rugsnipe/rvenv/bin/python -I analysis/research/2026-12-01/sss/enter.py $O | sudo tee $O/enter.txt
  exit 0
fi
if [ "$1" = what ]; then
  # (Dec 3; the owner: "what to copy, buy size, tokens only or both ... exactly like we did on qqq"): each unit's slice and exit by
  # SOL, one coin at a time as the bot, only coins our routes can buy (../../2026-12-01/sss/slices.py)
  sudo test -s $O/copies.pkl || { echo "no saved copies yet: run sss first"; exit 1; }
  if [ "$2" = show ]; then sudo cat $O/what.txt 2>/dev/null || echo "not run yet"; exit 0; fi
  if systemctl is-active --quiet $U; then echo "sss is running and both would not fit the memory: sudo systemctl stop $U, then sss what"; exit 1; fi
  if ! systemctl is-active --quiet rugsnipe-what; then
    sudo systemd-run --unit=rugsnipe-what --collect -q -p MemoryMax=12G -p Nice=19 /bin/bash -c \
      'exec /opt/rugsnipe/rvenv/bin/python -I ~ops/rugsnipe/analysis/research/2026-12-01/sss/slices.py $1 /etc/rugsnipe /var/lib/rugsnipe-tape > $1/what.txt 2>&1' _ $O || exit 1
  fi
  echo "what each unit should copy, in the background (a few minutes); Ctrl+C stops watching only: sss what show when done"
  sleep 5
  while systemctl is-active --quiet rugsnipe-what; do echo "$(date '+%H:%M') $(sudo tail -n 1 $O/what.txt | cut -c1-100)"; sleep 30; done
  sudo grep -v '^progress' $O/what.txt
  exit 0
fi
if [ "$1" = units ]; then
  # (Dec 3; the owner: "why dont we directly only get the coins the wallets we copy? ... forget about the model, just as it is"):
  # one pass over the tape for ONLY the running units' wallets' coins, every trade raw, no model (../../2026-12-01/sss/units.py,
  # into $D/units), then every test on it in a row: search, best, table, what, land. `sss units show` = the decisions again;
  # the full outputs: sudo cat /var/lib/rugsnipe-screen/units/{search,best,table,what,land}.txt
  UO=$D/units
  review() {   # (Dec 3, the fixed setup: every running unit's review in one print, the same sections every time)
    sudo test -s $UO/what.txt || { echo "not run yet: sss units"; return; }
    echo "=== 1. WHAT TO COPY AND HOW TO SELL (one copy at a time; half 1 | half 2 = UNSEEN, SOL; a = as it runs now) ==="
    sudo grep -hE '^   long|a\) live|a\) find rule|b\) best|c\) best|d\) its slice|-> ' $UO/what.txt
    echo; echo "=== 2. ITS EXIT ALONE, picked on half 1 (real trades if 30+, else the tape) ==="
    sudo grep -hE '^   long|picked on half 1|-> ' $UO/best.txt
    echo; echo "=== 3. BY DAY, as it runs now ==="
    sudo grep -hE '^   long|days up' $UO/days.txt
    echo; echo "=== 4. HOW MANY COINS AT ONCE (max_open) ==="
    sudo grep -vE '^progress|^WHAT EACH|^$|Done in' $UO/maxopen.txt
    echo; echo "=== 5. THE FLOATS: copies paid with each token we can buy | the tokens we cannot buy ==="
    sudo grep -vE '^progress|^WHAT EACH|^THE TOKEN|^$|Done in' $UO/tokens.txt
    sudo grep -E '^   all ' $UO/unreach.txt
    echo; echo "=== 6. LIVE AGAINST THE TAPE ==="
    sudo grep -hE '^   long|SAME SALE|EXIT:' $UO/land.txt
  }
  if [ "$2" = show ]; then review; exit 0; fi
  # (Dec 4, the owner: "if a lower take profit gives very similar results, safer to lower?": each bot's setting changed ONE at a time,
  # the rest as it runs, one copy at a time; `sss units onedim [UNIT ...]`, a unit by its config name: long-e3e, long-39c, long)
  # (Dec 4, the owner: "do you have an idea of their busy hours?": each bot as it runs, by the hour of its buy, Beirut time; on the
  # coins sss units saved, no new read of the tape)
  # (Dec 4, the owner: "for every wallet that has a tp, on the tape how many [times] per day it was hit, along with qqq": each bot as it
  # runs, one copy at a time, by day: its copies and how many sold on each rule, and each rule's SOL; on the coins sss units saved)
  if [ "$2" = exits ]; then
    sudo test -s $UO/copies.pkl || { echo "not run yet: sss units"; exit 1; }
    sudo EXITS=1 nice -n 19 /opt/rugsnipe/rvenv/bin/python -I analysis/research/2026-12-01/sss/slices.py $UO /etc/rugsnipe /var/lib/rugsnipe-tape \
      | grep -vE '^progress|^WHAT EACH|^Done'; exit 0
  fi
  if [ "$2" = hours ]; then
    sudo test -s $UO/copies.pkl || { echo "not run yet: sss units"; exit 1; }
    sudo HOURS=1 nice -n 19 /opt/rugsnipe/rvenv/bin/python -I analysis/research/2026-12-01/sss/slices.py $UO /etc/rugsnipe /var/lib/rugsnipe-tape \
      | grep -vE '^progress|^WHAT EACH|^Done'; exit 0
  fi
  if [ "$2" = onedim ]; then
    sudo test -s $UO/onedim.txt || { echo "not run yet: sss units (the table is its last step)"; exit 1; }
    if [ -z "$3" ]; then sudo grep -vE '^progress|^WHAT EACH' $UO/onedim.txt; exit 0; fi
    for u in "${@:3}"; do sudo awk -v u="$u" '/^   long/ {on = ($1 == u)} on' $UO/onedim.txt; done; exit 0
  fi
  if systemctl is-active --quiet $U; then echo "sss is running and both would not fit the memory: wait for it (sss show), then sss units"; exit 1; fi
  if ! systemctl is-active --quiet rugsnipe-units; then
    sudo mkdir -p $UO
    sudo systemd-run --unit=rugsnipe-units --collect -q -p MemoryMax=12G -p Nice=19 /bin/bash -c '
      P="/opt/rugsnipe/rvenv/bin/python -I"; S=~ops/rugsnipe/analysis/research/2026-12-01/sss
      $P $S/units.py /var/lib/rugsnipe-tape $1 /etc/rugsnipe > $1/units.txt 2>&1 || exit 1
      $P $S/search.py $1 /etc/rugsnipe > $1/search.txt 2>&1
      $P $S/realsearch.py $1 /etc/rugsnipe > $1/best.txt 2>&1
      TABLE=1 $P $S/realsearch.py $1 /etc/rugsnipe > $1/table.txt 2>&1
      $P $S/slices.py $1 /etc/rugsnipe /var/lib/rugsnipe-tape > $1/what.txt 2>&1
      $P $S/land.py $1 /etc/rugsnipe > $1/land.txt 2>&1
      DAYS=1 $P $S/slices.py $1 /etc/rugsnipe /var/lib/rugsnipe-tape > $1/days.txt 2>&1
      MAXOPEN=1,2,3,5 $P $S/slices.py $1 /etc/rugsnipe /var/lib/rugsnipe-tape > $1/maxopen.txt 2>&1
      UNREACH=reach $P $S/slices.py $1 /etc/rugsnipe /var/lib/rugsnipe-tape > $1/tokens.txt 2>&1
      UNREACH=1 $P $S/slices.py $1 /etc/rugsnipe /var/lib/rugsnipe-tape > $1/unreach.txt 2>&1
      ONEDIM=all $P $S/slices.py $1 /etc/rugsnipe /var/lib/rugsnipe-tape > $1/onedim.txt 2>&1' _ $UO || exit 1
  fi
  echo "our wallets' coins only, raw, no model, then every test, in the background; Ctrl+C stops watching only: sss units show when done"
  sleep 5
  while systemctl is-active --quiet rugsnipe-units; do
    echo "$(date '+%H:%M') $(cd $UO && sudo ls -t units.txt search.txt best.txt table.txt what.txt land.txt 2>/dev/null | head -1): $(cd $UO && sudo tail -n 1 $(sudo ls -t units.txt search.txt best.txt table.txt what.txt land.txt 2>/dev/null | head -1) | cut -c1-90)"
    sleep 60
  done
  sudo tail -n 1 $UO/units.txt
  review
  echo "(again: sss units show; each setting one at a time: sss units onedim long-e3e; every table in full: sudo cat $UO/{what,best,days,maxopen,tokens,unreach,land,table,onedim}.txt)"
  exit 0
fi
if [ "$1" = tests ]; then
  # (Dec 3; the owner: "then we filter by buy size, tp, sell pressure, model, no model, combinations to find the best ... on seen
  # and unseen data"): every test on the saved copies in one go, one after the other: the exit search (search.txt), each unit's
  # exit by SOL (best.txt), each setting one at a time (table.txt), what to copy and how to sell (what.txt), live against the
  # tape (land.txt). Then `sss X show` for each, or the decision lines printed at the end.
  sudo test -s $O/copies.pkl || { echo "no saved copies yet: run sss first"; exit 1; }
  if systemctl is-active --quiet $U; then echo "sss is still building: wait for it (sss show), then sss tests"; exit 1; fi
  if ! systemctl is-active --quiet rugsnipe-tests; then
    sudo systemd-run --unit=rugsnipe-tests --collect -q -p MemoryMax=12G -p Nice=19 /bin/bash -c '
      P="/opt/rugsnipe/rvenv/bin/python -I"; S=~ops/rugsnipe/analysis/research/2026-12-01/sss
      $P $S/search.py $1 /etc/rugsnipe > $1/search.txt 2>&1
      $P $S/realsearch.py $1 /etc/rugsnipe > $1/best.txt 2>&1
      TABLE=1 $P $S/realsearch.py $1 /etc/rugsnipe > $1/table.txt 2>&1
      $P $S/slices.py $1 /etc/rugsnipe /var/lib/rugsnipe-tape > $1/what.txt 2>&1
      $P $S/land.py $1 /etc/rugsnipe > $1/land.txt 2>&1' _ $O || exit 1
  fi
  echo "every test on the saved copies, one after the other, in the background; Ctrl+C stops watching only"
  sleep 5
  while systemctl is-active --quiet rugsnipe-tests; do
    echo "$(date '+%H:%M') $(cd $O && sudo ls -t search.txt best.txt table.txt what.txt land.txt 2>/dev/null | head -1): $(cd $O && sudo tail -n 1 $(sudo ls -t search.txt best.txt table.txt what.txt land.txt 2>/dev/null | head -1) | cut -c1-90)"
    sleep 60
  done
  echo "=== THE DECISIONS (full outputs: sss search show, sss best show, sss table show qqq, sss what show, sss land show) ==="
  sudo grep -hE '^   long|-> |SWITCH|KEEP|EXIT:|SAME SALE|^these copies' $O/best.txt $O/what.txt $O/land.txt 2>/dev/null
  exit 0
fi
if [ "$1" = exec ]; then
  # (Dec 4; the owner: "and an audit for the bot execution too"): each running unit's journal and closed trades of the last HOURS (24)
  # against the raw tape: up, the funnel (its buys -> bought / refused / skipped / NOT SEEN), where our buys and sales landed against
  # the tests' rule, the costs (../../2026-12-01/sss/execaudit.py). `sss exec 12 p13 p02` = those units only.
  h=24; shift; if [[ "$1" =~ ^[0-9]+$ ]]; then h=$1; shift; fi
  sudo nice -n 19 /opt/rugsnipe/rvenv/bin/python -I ~ops/rugsnipe/analysis/research/2026-12-01/sss/execaudit.py $O $h /etc/rugsnipe /var/lib/rugsnipe-tape "$@" | sudo tee $O/exec.txt
  exit 0
fi
if [ "$1" = live ]; then
  # (Dec 3; the owner: "for the new wallets added, what is the problem or what is happening is normal? only losses"): each running
  # unit's real trades of the last HOURS (default 48) on the tape as it is now: what each coin did after our buy and after our sale,
  # what the wallet did, the raw tape's sell pressure against the bot's, and whether the unit's result is normal for its tape
  # (../../2026-12-01/sss/live.py). `sss live 48 rst rgk` = those units only; `WHATIF_TP=1.2 sss live 12 p13` = each real trade
  # replayed with that take profit on the raw tape (Dec 4).
  h=48; shift; if [[ "$1" =~ ^[0-9]+$ ]]; then h=$1; shift; fi
  sudo WHATIF_TP="${WHATIF_TP:-}" nice -n 19 /opt/rugsnipe/rvenv/bin/python -I ~ops/rugsnipe/analysis/research/2026-12-01/sss/live.py $O $h /etc/rugsnipe /var/lib/rugsnipe-tape "$@" | sudo tee $O/live.txt
  exit 0
fi
if [ "$1" = land ]; then
  # (Dec 3; the owner: "make sure we are landing live is like in the tape"): each running unit's real trades against the tape: our buy
  # price over its price live and on the tape, the SOL at the moments the bot sold, and its rules replayed on the tape against the
  # bot's real exits, rule by rule (../../2026-12-01/sss/land.py). `sss land qqq` = one unit, every detail.
  sudo test -s $O/copies.pkl || { echo "no saved copies yet: run sss first"; exit 1; }
  if [ "$2" = show ]; then sudo cat $O/land.txt 2>/dev/null || echo "not run yet"; exit 0; fi
  if systemctl is-active --quiet $U; then echo "sss is running and both would not fit the memory: sudo systemctl stop $U, then sss land"; exit 1; fi
  n=""; if [ -n "$2" ]; then n="$2"; for x in ${RUNNING_UNITS//,/ }; do [ "${x%%:*}" = "$2" ] && n="${x#*:}"; done; fi
  sudo nice -n 19 /opt/rugsnipe/rvenv/bin/python -I ~ops/rugsnipe/analysis/research/2026-12-01/sss/land.py $O /etc/rugsnipe $n | sudo tee $O/land.txt
  exit 0
fi
if [ "$1" = table ]; then
  # (Dec 3; the owner: "where are the values of different tp's and sell pressure ... hybrid vs no hybrid ... and make sure we are
  # landing live is like in the tape"): each running unit, its live exit, then every setting changed ONE at a time to every value
  # (the hybrid on / off and its levels, take profit 1.5x-none, trail, timer, stall, the sell pressure settings, its sale followed),
  # the SOL on half 1 | half 2 | all, on its REAL trades and on its tape slice; first the landing check: its real trades against the
  # tape (our buy price over its price, live and tape; the SOL; how fast we saw and sent). `sss table show qqq` = one unit.
  sudo test -s $O/copies.pkl || { echo "no saved copies yet: run sss first"; exit 1; }
  if [ "$2" = show ]; then
    n="$3"; for x in ${RUNNING_UNITS//,/ }; do [ "${x%%:*}" = "$3" ] && n="${x#*:}"; done
    if [ -n "$3" ]; then sudo awk -v u="$n" '/^   long/ {p = ($1 == u)} p' $O/table.txt 2>/dev/null; else sudo cat $O/table.txt 2>/dev/null || echo "not run yet"; fi
    exit 0
  fi
  if systemctl is-active --quiet $U; then echo "sss is running and both would not fit the memory: sudo systemctl stop $U, then sss table"; exit 1; fi
  if ! systemctl is-active --quiet rugsnipe-table; then
    sudo systemd-run --unit=rugsnipe-table --collect -q -p MemoryMax=12G -p Nice=19 -E TABLE=1 /bin/bash -c \
      'exec /opt/rugsnipe/rvenv/bin/python -I ~ops/rugsnipe/analysis/research/2026-12-01/sss/realsearch.py $1 /etc/rugsnipe > $1/table.txt 2>&1' _ $O || exit 1
  fi
  echo "each unit's settings one at a time, in SOL, in the background (a few minutes): sss table show [unit] when done"
  sleep 5
  while systemctl is-active --quiet rugsnipe-table; do echo "$(date '+%H:%M') $(sudo tail -n 1 $O/table.txt | cut -c1-100)"; sleep 30; done
  sudo grep -v '^progress' $O/table.txt | grep -E '^   long|LANDING|our buy price|we saw|live exit|best with'
  echo "the full tables: sss table show qqq (or long-3xe, ...)"
  exit 0
fi
if [ "$1" = best ]; then
  # (Dec 3; the owner: "choose the one that won the most sol"): each running unit's exit by SOL, on its REAL trades and on its slice of
  # the tape, every exit of the search, the hindsight best and the fair pick (../../2026-12-01/sss/realsearch.py)
  sudo test -s $O/copies.pkl || { echo "no saved copies yet: run sss first"; exit 1; }
  if [ "$2" = show ]; then sudo cat $O/best.txt 2>/dev/null || echo "not run yet"; exit 0; fi
  if systemctl is-active --quiet $U; then echo "sss is running and both would not fit the memory: sudo systemctl stop $U, then sss best"; exit 1; fi
  if ! systemctl is-active --quiet rugsnipe-best; then
    sudo systemd-run --unit=rugsnipe-best --collect -q -p MemoryMax=12G -p Nice=19 /bin/bash -c \
      'exec /opt/rugsnipe/rvenv/bin/python -I ~ops/rugsnipe/analysis/research/2026-12-01/sss/realsearch.py $1 /etc/rugsnipe > $1/best.txt 2>&1' _ $O || exit 1
  fi
  echo "each unit's exit by SOL, in the background (a few minutes); Ctrl+C stops watching only: sss best show when done"
  sleep 5
  while systemctl is-active --quiet rugsnipe-best; do echo "$(date '+%H:%M') $(sudo tail -n 1 $O/best.txt | cut -c1-100)"; sleep 30; done
  sudo grep -v '^progress' $O/best.txt
  exit 0
fi
if [ "$1" = search ]; then
  # (Dec 2 night; the owner: "why dont we get the data then run the tests on it?"): the exit search on the copies the last sss
  # saved, 131,040 exits, a few minutes; no new sss for a new exit idea (../../2026-12-01/sss/search.py)
  sudo test -s $O/copies.pkl || { echo "no saved copies yet: run sss first"; exit 1; }
  if [ "$2" = show ]; then sudo cat $O/search.txt 2>/dev/null || echo "no search yet"; exit 0; fi
  if systemctl is-active --quiet $U; then echo "sss is running and both would not fit the memory: sudo systemctl stop $U, then sss search"; exit 1; fi
  if ! systemctl is-active --quiet rugsnipe-search; then
    sudo systemd-run --unit=rugsnipe-search --collect -q -p MemoryMax=12G -p Nice=19 /bin/bash -c \
      'exec /opt/rugsnipe/rvenv/bin/python -I ~ops/rugsnipe/analysis/research/2026-12-01/sss/search.py $1 /etc/rugsnipe > $1/search.txt 2>&1' _ $O || exit 1
  fi
  echo "the exit search runs in the background (a few minutes); Ctrl+C stops watching only: sss search show when done"
  sleep 5
  while systemctl is-active --quiet rugsnipe-search; do echo "$(date '+%H:%M') $(sudo grep '^progress' $O/search.txt | tail -n 1)"; sleep 30; done
  sudo grep -v '^progress' $O/search.txt
  exit 0
fi
if [ "$1" != model ]; then
  # (Dec 3; the owner: "forget about the model, lets exclude it, we will have to retrain everytime"): the model's pipeline (the
  # screen, its walk-forward model, sss wide) is out of the fixed setup; `sss model` still runs it by hand. THE FIXED SETUP:
  cat <<'TXT'
THE FIXED SETUP (CLAUDE.md, top; no model anywhere):
  sss units          the running bots, every 3-4 days: our wallets' coins raw, every test, the six-part review (sss units show)
  sss live [H]       between reviews: each bot's last H hours (48) of real trades against its tape, NORMAL or not
  sss rich           new wallets, step 1: the candidates (the wallets that make the most themselves, a copy can follow)
  sss find           new wallets, step 2: every candidate of sss rich (copyable, made money itself, 20+ testable buys a half), raw,
                     every filter, PASS / FAIL (sss find show: the result, or the parts done so far; sss find new: sss rich again first;
                     sss find retest: the tests again on the raw coins already read, no tape read, minutes;
                     sss find detail [N]: the top N PASS with max drawdown and hold times)
  sss find forward   does the way sss find picks wallets work on days it never saw (the last 2 days held out; show = again;
                     tp = the second run: only setups whose take profit hits 0.8+ a day)
  sss find slots     the pick slots as they run now (their configs), SOL at 0.25 / 0.5 / 1 a copy over the saved days (in-sample)
  sss exec [H]       THE EXECUTION AUDIT: each unit against the raw tape, the last H hours (24): up, the funnel, where buys and sales landed, the costs
  sss find rolling tp  THE TAKE PROFIT AUDIT on the saved result (a minute): which take profit, four ways, with the noise shown
  sss find rolling   no setup per wallet: fixed exits, the wallets picked each day on the days before it only (show = again)
  sss pick [N]       today's top N (20) on the rolling test's exit (tp 1.5x, 120 s, sell pressure), from the last sss find rolling
  sss recent 24 W..  before any deploy: bought buyable coins in the last 24 h, not quiet, no fast seller
TXT
  exit 0
fi
if [ ! -x /opt/rugsnipe/rvenv/bin/python ]; then
  echo "making the model's Python environment (once, about a minute)"
  sudo python3 -m venv /opt/rugsnipe/rvenv && sudo /opt/rugsnipe/rvenv/bin/python -m pip install -q --upgrade pip numpy scikit-learn || exit 1
fi
if systemctl is-active --quiet $U; then
  echo "sss is already running: following it (not restarted)"
else
  sudo install -d -m 755 $D $O; date +%s | sudo tee $O/start > /dev/null
  if [ -n "$WIDE_RUN" ]; then
    sudo test -s $MAIN/sss_top.json || { echo "no main run's exit yet ($MAIN/sss_top.json): run sss first"; exit 1; }
    P=$O/run_$(date +%Y%m%d_%H%M); sudo install -d -m 755 $P
    sudo systemd-run --unit=$U --collect -q -p MemoryMax=12G -p Nice=19 /bin/bash -c 'W=$1; P=$2; F=$3; FL=$4; S=~ops/rugsnipe/analysis/research/2026-12-01/sss; k=0
      while :; do echo "progress 0 min, memory 0 GB: part $((k+1)) starting"; mkdir -p $P/part_$k
        WIDE_PART=$k FIXED_EXIT=$F DAY_MODELS=$(dirname $F)/day_models.pkl FLOOR=$FL N_LIKE=0 N_TOK=0 /opt/rugsnipe/rvenv/bin/python -I $S/sss.py /var/lib/rugsnipe-tape $P/part_$k; rc=$?
        [ $rc = 3 ] && break; [ $rc != 0 ] && exit 1; k=$((k+1)); done
      /opt/rugsnipe/rvenv/bin/python -I $S/merge.py $W $P' _ $O $P $MAIN/sss_top.json $SSS_FLOOR || exit 1
    echo "the wide screen started in the background: every kept wallet, in parts of about 50 minutes each; a closed window loses nothing: sss show wide when done."
  else
  sudo systemd-run --unit=$U --collect -q -p MemoryMax=12G -p Nice=19 --setenv=RUNNING="$RUNNING_UNITS" --setenv=FLOOR="$SSS_FLOOR" \
    /opt/rugsnipe/rvenv/bin/python -I ~ops/rugsnipe/analysis/research/2026-12-01/sss/sss.py /var/lib/rugsnipe-tape $O || exit 1
  echo "sss started in the background (about 40-70 minutes). If this window closes, nothing is lost: sss show when done."
  fi
fi
trap 'echo; echo "stopped watching; it goes on. sss to follow it again, sss show when done."; exit 0' INT
sleep 3
while systemctl is-active --quiet $U; do
  m=$(systemctl show -p MemoryCurrent --value $U 2>/dev/null); case $m in ''|*[!0-9]*) mem="?";; *) mem=$(awk -v b="$m" 'BEGIN{printf "%.1f", b/1e9}');; esac
  st=$(sudo journalctl -u $U --since "@$(cat $O/start 2>/dev/null || echo 0)" -o cat --no-pager 2>/dev/null | grep '^progress' | tail -n 1 | sed 's/^progress *[0-9.]* min, memory [0-9.]* GB: //')
  echo "$(date '+%H:%M') running, $(( ($(date +%s) - $(cat $O/start 2>/dev/null || date +%s)) / 60 )) min, memory $mem GB of 12: ${st:-starting}"
  sleep 60
done
if sudo journalctl -u $U --no-pager --since "@$(cat $O/start 2>/dev/null || echo 0)" 2>/dev/null | grep -q oom-kill; then echo "STOPPED: out of memory (the 12 GB limit)"; fi
if ! grep -q "Done in" $O/sss.txt 2>/dev/null; then
  echo "FAILED: it did not finish. Its last lines:"; sudo journalctl -u $U --since "@$(cat $O/start 2>/dev/null || echo 0)" -o cat --no-pager | tail -n 12
fi
cat $O/sss.txt 2>/dev/null
