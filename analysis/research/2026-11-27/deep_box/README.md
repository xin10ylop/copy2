# The deep test on the box (Nov 27)

The owner: "please on this sss, pick wallets carefully, but that doesnt mean dont pick, that means knowing what to pick,
also do the same treatment for qqq, for each wallet". Each candidate gets the full work wallet 4's exit had, before any SOL:
the blind rolling pick (`w3_robust.py`), the coin kind x size x exit table (`w3_setup.py`), the exit grid of 12,960 settings
on the copies it would take and on those it would not (`../exits_all/x1_grid.py`), the exit and rule search (`x2_analyze.py`,
`x4_rules.py`: floor, coin kind, price limit, a token exit and a SOL exit, walk-forward), then a verdict by fixed rules
(`x5_verdict.py`). It runs on the Frankfurt box (`deep`, `run_deep.sh` -> `deep_job.sh`, a background service like `sss`),
with a Helius key kept in a root-only file there: this session's container lost its key on a reset (Helius takes the key only
in the URL, so the environment's header secrets cannot carry it).

**The rules (x5_verdict.py), fixed before any of the candidates below was tested:** R1 the standard exit over 14 days over +3% a
copy, positive without its best 2%, positive in 3 of 4 blocks; R3 40+ copies. **A worst-block floor was tried and dropped:** on
the wallets we know, a -10% floor would have cut www (-11.0%) and fff (-10.9%), which lost live, and also iii (Bing35WC, -10.7%),
our best live unit. So the guard against a www is the stake and a stop set in advance: a PASS starts at 0.25 SOL, daily stop 0.5,
stopped at -1.0 SOL in all or if negative after 20 trades.

**The candidates from the Nov 27 20:25 screen** (rules written first: the top 15 of the method test's winner, consistency std,
and the top 15 by consistency; 20+ copies, own result positive, over +2% a copy without its best 2%, not tested before; CNQQuavw,
a near miss on Nov 26, retested): CNQQuavw, ArB1vFG6, AmyhpdFR, wik1TBPz, 4uhwfQ9J, HSCtp6n1, Daune5i3, 2z2q5gk8, 54CjYyES,
9tYFSP8X. Left out: JAmx4Wsh, HzmDQnd5, 58PzAPMz, 5CcHnagY (they lose themselves), 6CtBXhwk (+1.3% a copy without its best 2%).

## Results (Nov 27 19:11-23:26 UTC; `out/candidates.txt`, `out/ours.txt`, the files per wallet in `out/`)

The candidates: **PASS CNQQuavw** (+6.8% a copy on 221, 4 of 4, +6.85 SOL at 1 SOL without the best 2%, the blind pick PASS; the
rule search: its buys of 1.0+ SOL, +1.98 stakes in 14 days, 4 of 4; it loses itself, -61.69 SOL over 15 days) and **wik1TBPz**
(+9.4% on 107, 3 of 4, +4.00; the blind pick FAIL; own +18.12 SOL). FAIL: ArB1vFG6, AmyhpdFR, 4uhwfQ9J, HSCtp6n1 (negative on the
standard exit; three of them lose heavily themselves), Daune5i3, 2z2q5gk8, 54CjYyES, 9tYFSP8X (under 40 copies; they looked strong
on the 6-day tape, 20-27 copies).

Our running units (all their coins of 0.5+ SOL, the standard exit): PASS iii, eee, jjj (thin: +1.10 without the best 2%, the blind
pick FAIL), ttt, rrr, ooo, uuu; **FAIL ddd** (2 of 4 blocks, -0.41 without the best 2%: stopped Nov 27 night) and hhh (37 copies,
R3 only; +16.1%, 3 of 4); yyy fails on all its coins (2 of 4 blocks) but copies its token coins only, and its rule search keeps
exactly that (SOL coins dropped), as the Nov 27 exit study did (+18.4%, 3 of 4).

## The Nov 28 screen (11:05 box time; run Nov 28 09:29-10:35 UTC; `out/screen1128_part1.txt`)

The candidates by the same rules as Nov 27 (the method test's winner and the consistency list, not tested before): 8x1q3VeN,
7ESujFzt, HTYho9io, CCDvgAh1, HLZ3wicH, 45JhwE8F, 6xJwQ5m9. **The Helius key ran out of credits during the run** ("max usage
reached"): the first two read cached histories, HTYho9io's coin paths failed half-way, the last four got no history.
`deep_job.sh` now runs with RPC_URL alone (the public node or Triton, slower); the four rerun that way.

- **PASS 7ESujFzt**: the standard exit +13.0% a copy on 45 (blocks -16.4 / +13.9 / +24.5 / +32.7, 3 of 4), +3.50 SOL at 1 SOL
  without the best 2%; the blind rolling pick PASS (+7.5% a copy on 21, 3 of 3); own +3.58 SOL over 13 days, up on 8. Its SOL
  coins carry it (+26.2% on 28; its token coins -8.8% on 17), and the rule search keeps all its coins (dropping the SOL coins
  -7.35 stakes; no rule beats live blind, 0 of 3). The exit search: B, one change, 180 s (+14.9% against +12.8%, 3 of 4, +3.5
  points without the best 2%). Unit 18, `rugsnipe-long-7es` (`zzz`): 0.25 SOL, tp 3x / 180 s / stall 240, daily stop 0.5,
  stopped at -1.0 SOL in all or if negative after 20 trades. Thin: 45 copies is about 3 a day, so 20 trades take about a week. (Its history came from Helius before the credits ran out.)
  **Stopped the same afternoon, before any trade** (the owner, after the confidence review: the thinnest of the three passes; retest
  it in about a week, with more of its history).
- **FAIL 8x1q3VeN**: +5.2% a copy on 100 but 2 of 4 blocks (-11.0 / +3.9 / -0.6 / +28.5), the blind pick FAIL, though it made
  +34.16 SOL itself over 8 days, up on all 8. The rule search's one change, its buys of 1.3+ SOL only, passes B: a name to retest
  with more days, not to run now.
- **FAIL HTYho9io**: it loses -236.71 SOL itself over 10 days, up on 1 (83 buys of 0.5+ SOL); no copy test needed.
- **The four rerun on the public node (10:36-12:28 UTC): no verdict.** The public node refused the coins' trade paths, and its
  histories are wrong: the same fetch for wallet 4 (Nov 28 17:21 UTC) read -177.69 SOL over 10 days, up on 0, 232 first buys of
  0.5+ SOL, where Helius read +267.36, up on 10 of 10, 2,630 buys on Nov 26 (`../../2026-11-26/small_buys/out/qqq_0.5-1.3.txt`).
  So the buy counts and own results the public node gave CCDvgAh1 (21 buys, -20.64 SOL), HLZ3wicH (15, +2.17), 45JhwE8F (40,
  -27.23) and 6xJwQ5m9 (23, -75.55) say nothing: **all four undecided**, to retest on Helius. (A FAIL on under 40 buys, written
  at 12:30 UTC, is withdrawn.) `deep_job.sh` again requires HELIUS_URL.

## The queue after the Nov 28 19:14 screen (box time; waits for Helius)

The jjj and kkk changes went live on the box at about 19:40 box time (the owner's paste: every key as written, both active).
The screen of the same hour, on 7.2 days of tape: the method test's top 30 lost on the half they did not see for every method
(the best, segment and mean std, -2.5% and -3.4% a copy one way; every copy -13.2%), so this week's tape alone picks poorly and the
14-day test decides. The screen also confirms the public node was wrong: 6xJwQ5m9 own +20.30 SOL on the tape (the public node:
-75.55), HLZ3wicH 41 copies in 7 days (the public node: 15 in 14). By the Nov 27 rules (the top 15 of the method winner, now
consistency, and the top 15 by consistency; 20+ copies, own positive, over +2% without the best 2%, not tested before), to test:
CvRhs2dG, 5JUCND3w, ABvB7nat, 8Mdf76LG (a launch-slot buyer), with the four undecided (CCDvgAh1, HLZ3wicH, 45JhwE8F, 6xJwQ5m9);
and FU768Y9K, #1 by the mean (573 copies, +16.1%, own +75.88 SOL), outside the rule's lists, as a tenth. Our units on this tape:
iii +9.4% a copy (consistency #7), uuu +6.8% (#33), rrr +4.9%, yyy +1.7% (its token coins +5.1%), ttt +1.0%, ooo +0.6%, eee -1.5%,
qqq's token 1.3+ coins +0.1% (-4.4% without the best 2%, up 4 of 8 days).

**The tape, day by day, for five names off the mean list** (`sss wallets`, Nov 28 ~20:15 box time; std = tp 3x / 420 s / stall 240):
CNQQuavw +15.5% a copy on 95, +11.3% without the best 2%, up 8 of 8 days (kkk: a raise to consider at 20 trades); 5AmLiWon +17.1%
on 120, +12.7%, 4 of 6 (no buys after Nov 26); E3EaNHA7 +12.6% on 147, +8.4%, 5 of 8 (all from Nov 25-28, after four losing days);
6xJwQ5m9 +7.1% on 120, +2.8%, 3 of 4 (it holds its losers: -22 to -41 SOL a day held); FU768Y9K +27.2% on 622 in 3 days but
-11.2% without the best 2% (a new wallet, ~200 buys a day: not now). Added to the queue: 5AmLiWon, E3EaNHA7.

**The tape, day by day, for our running units' wallets** (`sss wallets`, Nov 28 20:09-20:28 box time; the owner: "is qqq making
money in another way? was he positive today on stuff we dont copy?"; std = the standard exit on ALL the wallet's coins of 0.5+,
not only those its unit copies): wallet 4 makes money itself every day (own sold-out +9.72 to +47.99 SOL a day, +14.73 on Nov 28)
while a copy of all its coins loses every day under every exit (std -7.1% a copy on 1,876, up 0 of 8 days; its own exit -4.3%):
its edge is its first-block entry. The others, std: Bing35WC +17.1% (+14.4% without the best 2%, 7 of 8), 3XeFcZKS +13.1%
(+10.4%, 5 of 8), 6LwMLkCe +11.9% (+6.0%, 6 of 8), GqWfqfG6 +9.7% (+6.4%, 6 of 8), HtHkKxYN +2.7% (-0.9%, 5 of 7; -13.3% on
Nov 28), 6nNzEg86 -0.1% on all its coins (-3.6%, 4 of 7; its unit copies the token coins only), CgyPomTG -3.3% (-6.2%, 3 of 8;
-15.0% and -29.0% on Nov 27-28: its third weak screen in a row).

## The queue on a fresh Helius key (Nov 28 18:36-19:17 UTC; `out/screen1128_helius.txt`)

Our two weak units first, then the eleven queued names, by the same rules:
- **CgyPomTG (`eee`) PASS**: +10.9% a copy on 241, 4 of 4 blocks (+22.9 / +8.9 / +10.4 / +1.1: the newest the weakest, as the tape
  says), +14.18 SOL without the best 2%; own +66.37 SOL over 15 days, up on 13. Exit and rule search: keep.
- **HtHkKxYN (`ooo`) PASS**: +6.9% on 219, 3 of 4 (the newest -1.0%); the exit search A again, tp 5x / 600 s / stall 240 (blind
  +9.8% against +6.3% a copy, +3.6% against +2.7% without the best 2%, 2 of 3), as on Nov 27.
- **PASS HLZ3wicH**: +21.4% on 100, 4 of 4 (worst +3.0%), +16.64 without the best 2%, the blind pick PASS; own -6.48 SOL (it loses
  itself, as Bing35WC does). The rule search B: its buys of 0.1+ SOL (+2.55 stakes in 14 days, 3 of 4).
- **PASS 45JhwE8F**: +5.0% on 411, 3 of 4, +3.73, the blind pick PASS; own -81.02 SOL. The rule search B: 0.1+ SOL (+1.94, 3 of 4).
- **Taken Nov 29** (the owner): HLZ3wicH at 0.5 SOL ("since its a strong pass"), 45JhwE8F at 0.25, both their buys of 0.1+ SOL;
  ooo's exit tp 5x / 600 s. Not taken: cutting qqq to 0.5 (proposed; qqq made +2.79 SOL on its next 7 trades).
- PASS, not taken: 5AmLiWon (+5.5% on 239, 4 of 4, but +1.14 without the best 2%, and no buy after Nov 26) and 8Mdf76LG (+6.8% on
  87, +2.02, a -12.8% block, a launch-slot buyer).
- FAIL: E3EaNHA7 (1 of 4, -21.71 without the best 2%; own -69.10), 5JUCND3w (+2.0%), 6xJwQ5m9 (2 of 4, a -26.2% block), CCDvgAh1
  (2 of 4), CvRhs2dG (38 copies, 2 of 4), ABvB7nat (-0.91 without the best 2%), FU768Y9K (+17.4% on 700 but -112.46 without the best
  2%: a few coins).

**Our ten other running units, fresh 14 days** (Nov 28 19:18-19:44 UTC; `out/ours1128_helius.txt`; every wallet on ALL its coins of
0.5+ with the standard exit, so for qqq, ttt, yyy, jjj and kkk not their live rule: their own-rule search runs in `../exits_all/`):
PASS GqWfqfG6 +17.3% a copy, 4 of 4, worst +5.7%; Bing35WC +14.3%, 4 of 4 (the exit search A, tp 2.5x / 600 s: blind +10.8% against
+9.7%, 2 of 3, where Nov 27 kept the live exit); 3XeFcZKS +9.8%, 4 of 4, own +87.93 SOL up 15 of 15; 6LwMLkCe +7.4%, 4 of 4;
6nNzEg86 +11.6%, 3 of 4 (its newest block -10.4%; the rule search keeps its token coins only); CNQQuavw +7.2%, 4 of 4 (B: 180 s and
1.0+, both live); 6K5GCZem +7.0%, 3 of 4, thin (+0.63 without the best 2%; B: behind its sale within 60 s and 1.0+, both live);
wik1TBPz +10.6%, 3 of 4. 2GJUPUrk fails on 37 copies only (+11.2%, 3 of 4). Wallet 4 on all its coins -2.3% a copy, 1 of 4, while
it made +180.87 SOL itself, up 10 of 10 days.

## Following a wallet's quick sale, and two verdicts missed on Nov 27 (Nov 28)

The owner, on iii's paste (Bing35WC sells in 1-2 s on its winners): "check for the other too". From the exit studies
(`../exits_all/out/<unit>.txt` for the running units, `out/<wallet8>_x2.txt` for the newer ones), the standard or live exit against
selling right behind its sale, % a copy over 14 days: following it is worse for qqq (+8.6 / +4.6), eee (+10.7 / +3.5), rrr (+12.8 /
+9.6), ttt (+7.5 / -3.5), yyy (+18.4 / +5.8), uuu (+15.6 / +4.4), iii (+12.8 / +1.9; Bing35WC sells in 1-2 s on its losers too: 3 of
its 11 quick sales in the paste lost), ooo (+7.1 / +1.3), hhh (+16.3 / +11.0) and wik1TBPz (+9.2 / +1.8); better for **6K5GCZem**
(+8.0 / +12.9, 4 of 4) and CNQQuavw (+6.4 / +8.6).

That showed two verdicts of the Nov 27 deep test that were never applied (my miss):
- **6K5GCZem (`jjj`)**: the exit search A, tp 3x / 300 s / sell pressure 10/120 / stall 60 / behind its sale within 60 s of its buy
  (walk-forward blind +18.7% a copy against +10.1% live, +10.1% against +1.5% without the best 2%, 3 of 3), and the rule search B,
  its buys of 1.0+ SOL. Together (`x6_combo.py`, in sample): +25.2% a copy on 48, 4 of 4 blocks, +8.66 stakes without the best 2%,
  against the live +8.0% on 54, 3 of 4, +0.89. Applied in `config/long-6k5.live.example.toml`.
- **CNQQuavw (`kkk`)**: the exit search B, 180 s (+8.4% against +6.4% on its 0.5+ buys, 3 of 4); at its 1.0+ floor +9.3% against
  +7.7% a copy on 211, 4 of 4, +11.90 stakes against +7.83 without the best 2%. Applied in `config/long-cnq.live.example.toml`.

## Days and hours (Nov 28; the owner: "not trade on Fridays, Saturdays, Sundays, or any day of the week?")

The deep test's copies of 11 of our wallets (1,756 over Nov 13-27, the standard exit, from the cand_*.npz grids), by UTC weekday
and 6-hour block, each split into the first and the second week: **every weekday and every block is positive in both weeks.**
Weekdays: Mon +8.9%, Tue +3.7%, Wed +10.6%, Thu +8.6%, Fri +3.6%, Sat +4.3%, Sun +17.3% a copy (the weeks: Fri +4.1 / +3.1, Sat
+1.6 / +7.0). Hours UTC: 00-06 +12.5%, 06-12 +2.8% (+3.1 / +2.5: the weakest, steady), 12-18 +11.3%, 18-24 +6.8%. No day or hours
lose; leaving any out would only give up copies that make money. Two weeks are two samples a weekday: recheck when the tape is longer.

## Nov 29: the live check of the newer units, and a gap in the test

wik1TBPz (`lll`, started Nov 28) never bought: its last transaction on chain was Nov 26 19:04 UTC, before it was tested (its
14 days ended Nov 27) and before its unit started. The verdict now prints the last day with a buy and flags a wallet with none in
2+ calendar days (QUIET: no unit) or none yet today. Stopped the same morning (the owner): `lll` (quiet), `bbb` (D9UiteKB, 7 real,
-0.4501 SOL, 6 lost: it sold in 6-43 s, median 16; the bot followed its rules, mostly sell pressure; added before any 14-day
test) and `jjj` (6K5GCZem, 10 real, -0.5369 SOL, 8 lost; the 4 since its new exit all lost, its wallet selling in 2-13 s).

## Nov 29: rules fair to busy wallets, one rule for every unit (the owner: "qqq is so profitable, but it isnt appearing on the
screens, maybe we should be more logical and smart", then "all of it go")

Wallet 4's unit earns the most because it is busy (about 23 copies a day in its test) at 1 SOL with a modest edge (+6% a copy
live, +5.7% in its test); its copies per copy are no better than uuu's (+7% live) or rrr's (+11%). Two rules worked against such
a wallet: "positive without the best 2% of copies" removes more coins the busier it is (5 of its 232, 1 of 2GJUPUrk's 38), and
every live winner earns on a few big coins (without its 2x+ copies each goes negative but kkk and 2GJUPUrk). So:
- **R1 (x5_verdict.py) now:** over +3% a copy, positive without its single best coin, positive in 3+ of 4 blocks, and a 2x+ copy
  on at least half its days (the big coins recur); printed with copies a day and stakes a day (the mean a copy x copies a day),
  and the old R1 beside it. Re-scored: CgyPomTG, HtHkKxYN, HLZ3wicH, 45JhwE8F, 5AmLiWon, 8Mdf76LG pass as before; E2XwSeqe (ddd,
  lost live) still fails (2 of 4 blocks). It would not have stopped 6K5GCZem (jjj): +15% without its best coin, lost live.
- **The screen** gains "by stakes a day": the slice search's picks that won blind both ways, over +3% a copy, positive without the
  best coin, 2x+ on half their days, ranked by what they would make a day (`TOPDAY30`).
- **A busy wallet's trial** (15+ copies a day in its test) is judged at 40 trades, not 20: a lumpy edge needs more trades.
- **One rule for every unit, the old ones too:** the 14-day test re-run weekly; a unit negative live after 40+ trades whose newest
  test block is negative goes to 0.25 SOL (daily stop 0.5). Applied Nov 29 to ooo (HtHkKxYN: 59 real, -0.1950 SOL; newest block
  -1.0%). Wallet 4's unit stays at 1.0 SOL on its live record (+7.11 SOL on 118) though its own-rule test is thin (2 of 4 blocks).

**Nov 29: the deep test lands our buy at the end of the copied wallet's own slot** (`w2_grid.py` `LANDING=slot`, the default;
`LANDING=slot+1` the old way; `hunt_lib.prep` takes "slot"). `sss match` on 338 live trades of the 12 running units: we landed
in its own slot on 202, the next on 132; live +7.4% a copy, own slot +6.1%, slot after +3.3%. Verdicts before Nov 29 were on
the slot after: about 3 points a copy harsher than now, so a wallet near a line (+3% a copy) may pass on a retest. The rules
stay as they are.
