# Every running unit's exit and copy rule, picked without fitting the past (Nov 27)

The owner: "review the exits ... after QQQ you're not engineering well every other wallet. Like neither sell pressure, buy
pressure, following it sell, timer, you take profit, you're not optimizing really well without overfitting", then "even for
the by size, if it's sol or floats or these things, like everything". Until today every unit but wallet 4's got one deep
check of 8 fixed exits, then the standard exit (tp 3x / 420 s / stall 240). Here each of the 11 running units gets the
full search, on 14 fresh days of its wallet (Helius, `histx_<wallet>`, Nov 13-27).

Run order (scratchpad SP, `env_helius.sh`, HIST_PREFIX=histx_ MAXPAGES=20 PATHS_AT_ONCE=3 LK=SP/lk):
1. `x1_grid.py SP UNIT`: the copies the unit takes (its floor and coin kind, the most recent 300), each replayed over
   12,960 exit settings: tp none/1.3/1.5/1.75/2/2.5/3/4/5 x timer 60/90/120/180/240/300/420/600 s x sell pressure
   off/3-30/5-30/5-60/8-60/10-120 x stall off/60/120/180/240 x its sale never/always/30-290 s under 1.5x/30-290 s/0-60 s/
   0-120 s. As w2_grid.py replays (slot after its buy, the unit's stake, 0.0064 SOL a round trip, refused over 1.5x).
   `OUTSIDE=1`: the buys it does not take (0.1+ SOL, outside its floor or kind; wallet 4's 6,970 sampled to 300).
2. `x2_analyze.py SP UNIT` -> `out/<unit>.txt`: the exit alone. `x3_pooled.py` -> `out/pooled.txt`: one exit picked on the
   other units. `x4_rules.py SP UNIT` -> `out/<unit>_rules.txt`: floor x coin kind x price limit x token exit x SOL exit.

**The rules, written before any result:** 4 time blocks; walk-forward (pick on the blocks before, score blind on the next);
a new exit or rule only if the walk-forward beats the live one on the 3 blind blocks in total, without the best 2% of copies
and in 2 of 3 (A); else one change from live that wins 3 of 4 blocks, in total and without the best 2% (B); else keep (C).
Not modelled: max_open (two copies at once a unit), so a rule taking more coins is a little flattered.

## The exit alone (`out/<unit>.txt`), % a copy of the stake

| Unit | Copies | Live | Follow its sale (to 600 s) | Wallet 4's exit | tp 2 / 120 s / sp 5/60 | Verdict |
|---|---|---|---|---|---|---|
| qqq (wallet 4) | 280 | **+8.6** (4/4 blocks) | +4.6 | (live) | +2.6 | B: sp 5/30, +0.7 points (frozen, skip) |
| eee | 246 | **+10.7** (4/4) | +3.5 | +4.8 | +4.2 | C |
| rrr | 53 | **+12.8** (4/4) | +9.6 | +11.2 | +10.3 | B: 300 s, +0.9 points (noise, skip) |
| ttt | 141 | +7.5 (4/4) | -3.5 | +5.7 | +1.0 | **A: tp 5x / 600 s / sp 10/120 / stall 180** |
| yyy | 131 | **+18.4** | +5.8 | +5.9 | +7.0 | C |
| uuu | 112 | **+15.6** | +4.4 | +6.5 | +5.9 | C |
| iii | 96 | **+12.8** | +1.9 | +8.5 | +4.7 | C |
| ooo | 208 | +7.1 (4/4) | +1.3 | +4.0 | -0.7 | A (narrow): tp 5x / 600 s / stall 240 |
| ppp | 300 | +3.2 | +3.8 | +5.0 | (live) | C |
| ddd | 130 | +5.4 | -0.9 | +6.0 | +2.9 | C |
| hhh | 36 | **+16.3** | +11.0 | +12.9 | +6.6 | C (the pooled exit +2.5 points on 36: noise) |

- **ttt:** the walk-forward picked tp 5x each time, blind **+16.6% a copy against +8.1%, without the best 2% +9.0% against
  +1.9%, better in 3 of 3**; tp 5x alone beats live in 4 of 4 blocks. Its coins run past 3x.
- **ooo:** tp 5x, blind +10.1% against +6.6%, 2 of 3, but without the best 2% +3.0% against +2.9%: a few runners carry it.
- **Following its sale** is worse than the live exit for 10 of 11 units (ppp +3.8 against +3.2); wallet 4's exit is worse
  for 9 of 10; **sell pressure** never helped alone except as part of ttt's pick (10/120). The walk-forward lost to the live
  exit for 8 of 11 units: the past blocks' best exit did not carry over.
- **One exit for all** (`out/pooled.txt`, picked on the other units, scored blind): worse than each live exit for 10 of 11.

## The whole rule: size, coin kind, price limit, per-kind exits (`out/<unit>_rules.txt`), stakes won in 14 days vs live

| Unit | Smaller buys (next floor down) | SOL coins added / dropped | Limit 1.25x | Own SOL-coin exit | Verdict |
|---|---|---|---|---|---|
| qqq | -44.8 (2/4) | added +115.4 (2/4; 300 sampled for 6,970) | 0 | - | C |
| eee | +0.9 (1/4) | dropped -16.0 (0/4) | 0 | no | C |
| rrr | -0.9 (0/4) | **added +9.9 (3/4), w/o best 2% +3.8** | 0 | no | **B: copy its SOL coins, the same exit** |
| ttt | -3.2 (0/4) | added +4.2 (3/4), w/o 2% -0.0 | 0 | no | A (the exit above; its SOL coins fail without the best 2%) |
| yyy | -0.1 (1/4) | added -5.3 (1/4) | 0 | (passes, but it copies no SOL coins) | C |
| uuu | -3.0 (0/4) | dropped -11.1 (1/4) | 0 | no | C |
| iii | +1.1 (2/4) | dropped -12.5 (1/4) | 0 | no | C |
| ooo | -0.8 (3/4) | dropped -10.0 (0/4) | 0 | no | C |
| ppp | 0.25 floor -2.4 (1/4) | added -0.6 (0/4) | 0 | no | C |
| ddd | -16.5 (1/4) | dropped -9.7 (2/4) | 0 | no | C |
| hhh | -9.0 (1/4) | dropped -3.3 (0/4) | 0 | no | C |

- **rrr's SOL coins** agree with Nov 26 (`../../2026-11-26/uncopied2/`: 3XeFcZKS's SOL coins +5.6% a copy on 152, "the only
  candidate"): two tests on different windows.
- **ttt's whole-rule pick** (floor 1.3, limit 1.25x, SOL coins) differs from what its walk-forward picked blind (floor 0.25):
  only the exit is taken from it, the part that was the same in every blind block.
- Smaller buys lose for every unit; SOL coins help no all-coins unit by dropping them; the 1.25x limit changes nothing (no
  copy fell between 1.25x and 1.5x).

**Changes it supports:** ttt's exit (strong); rrr copies its SOL coins (two tests agree); ooo tp 5x / 600 s (narrow,
optional). The rest stay as they are: their live exit beats every other exit blind.

## The entry ideas: buy pressure, dip, trailing stop, revival (`out/bp/<unit>.txt`)

`../../2026-11-24/ideas/e1_ideas.py` per unit on the same 14 days (HIST_PREFIX=histx_, each unit's live exit, 1 SOL, ttt with
its new exit, rrr with its SOL coins), the variant against the live entry copy by copy, by block.

- **Buy pressure** (wait 3/5/10/20 s after its buy, enter only if others bought 3/6/10 more than they sold): **all 132
  variants (12 x 11 units) below the live entry**, the best of each unit -0.9 (hhh) to -17.0 SOL (ppp) in 14 days at 1 SOL.
  Waiting costs the price its buy leaves behind; the coins that fail the test are not the losers.
- **Dip entry** (buy at 10/20/30% under its price within 60 s): one cell passes 3 of 4 blocks, ppp at 10% with the live exit
  (+13.1 SOL, +7.2 without the best 2%), its 20% and 30% cells below the live entry, and with the bot's dip-leg exit (tp over
  our fill) -7.8: a lone cell, and not what the bot's dip leg runs. Not taken.
- **Trailing stop** (not in the bot): qqq +2.5 SOL (frozen exit), ddd +2.6, eee +1.4 to +2.0 in 14 days at 1 SOL, 3 of 4
  blocks: about 1-2 points a copy, against new code. Not taken.
- **Revival** (buy again when the price passes its high after our exit): fires rarely, no unit better.

## Nov 28 evening: the own-rule rerun (fresh Helius key; `out/nov28/`)

The units whose live rule is not the standard one, each on its live rule and the last ~14 days (qqq's history reaches Nov 19):
- **qqq**: its live exit +5.7% a copy on 232, 2 of 4 blocks (-2.7 / +11.0 / +16.6 / -2.2), -0.2% without the best 2% (Nov 27:
  +8.6%, 4 of 4, +2.7%). The exit and the rule stay (every other rule picked blind lost: -126.49 stakes against +14.68), but its
  edge is thin now: as a new wallet it would fail R1.
- **ttt** +20.9% a copy on 136, 4 of 4, +12.0% without the best 2%: the exit stays. The rule search's A (1.3+ coins of both kinds,
  limit 1.25x, SOL coins tp 3x / 240 s) wins blind +25.37 against +18.21 stakes but +10.29 against +10.20 without the best 2%: its
  gain is the best 2%; not taken (Nov 27 neither).
- **yyy** +17.4% on 143, 3 of 4 (the newest -0.5%), keep; **jjj** +21.5% on 51, 4 of 4 on its Nov 28 rule (the standard exit:
  +7.0%), keep; **kkk** +10.9% on 226, 4 of 4 on its 180 s / 1.0+ rule, keep.
