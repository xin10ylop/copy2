# sss: the wallet screen, one pipeline (Dec 1)

The owner, Dec 1: "adjust sss, so we dont have many sss, review everything that was fixed into it and changed since the
start ... isnt it just simply check the best wallets over the whole tape, with the fixed landing blocks, then the hybrid
model and full exit engineering, without timer, and then evaluate wallets?" Also: "maybe now with the new model, the
standard exit engineering which is the most optimized is different than without the hybrid? for our current wallets too",
"is the model trained on the full days of tape? it needs to be re trained every now and then?", "should it be on all coins?"

`sss` on the Frankfurt box now runs `sss.py` only (`run_screen.sh`: `sss`, `sss show`); about 40-70 minutes in the
background (`rugsnipe-screen`, 12 GB at most). The 12 modes it had grown are gone from the command; their scripts stay in git.

## The steps (every rule fixed in `sss.py` before the run)

| Step | What | Kept from before | Dropped |
|---|---|---|---|
| 1. The wallets | every wallet's first buys of a coin of 0.5+ SOL over the whole tape; kept with 20+ such buys on 3+ days, a median hold of 20+ s, under half its buys in the create slot, a buy in the last 48 h; a busy wallet sampled to 300 copies; our running units always, at their own floor and coin kind | the speed-trader rule (MIN_HOLD 20), the launch-bundle rule, the quiet-wallet rule (Nov 30 review) | the late filter, the fast-flip and launch lists, the slice search, the many rankings |
| 2. Our copy | the path from its buy to 30 min (1,500 trades), built by `hyb_tape.py`, the live helper's own code; our buy at the end of ITS OWN SLOT (Nov 29: `sss match` on 338 live trades, the nearest to live); refused over 1.5x its price; 0.5 SOL; 0.0064 SOL a round trip (the bot's paid cost); every sale on the first trade one slot after its decision | the own-slot entry, the 1.5x refusal, the live cost | the next-slot entry, the five fixed exits |
| 3. The model | run or dump (up 1.5x before down 0.8x), ~90 measurements at events and a 2 s / 10 s grid (`hyb_feats.py`), taught WALK-FORWARD: each day scored by a model taught on the days before it only, on every candidate wallet's copies (not only the 60 good ones) | the live model's settings (`d5_train.py`) | training on `features_lib.py`'s paths (their copied wallet's own buy counted 0 tokens when its copy was the coin's first watch: the live helper counts its tokens) |
| 4. The exit | NO hold timer: the model may cut under A x our fill (A 1.5 / 2 / 3 / always; threshold 0.5 / 0.65 / 0.8; or no model) with a take profit (3x / 5x / none) and a trailing stop (none, 1.5x/30%, 1.5x/40%, 2x/30%, 2x/40%, 3x/40%); a copy nothing sells is sold at 30 min (the end of its path; the bots' max_hold_s 1790). 234 combinations, all searched WITH the model in them; picked on the first half of the scored days, judged on the second; against the standard (tp 3x, 420 s, stall 240) and today's live (the hybrid + the standard); its sale 2 and 4 slots late | | the stall rule and the timers as candidates (the owner: no timer) |
| 5. The wallets | judged with the picked exit on the second half (blind to the model and the exit): copies, a day, the mean, the mean without their best coin, days up; the method check: the top 5 / 10 / 20 of the first half on the second, against wallets at random | | |
| 6. Our units | each running unit's slice (its wallet, floor, coin kind): the picked exit, the standard, today's live; its own search on its first half, kept only if it beats the shared exit on the second | | |
| 7. Saved | `/var/lib/rugsnipe-screen/sss/hybrid_model.pkl`: the live model taught on every day with the picked cut (installed by hand: copy to `/var/lib/rugsnipe-hybrid/model.pkl`, restart `rugsnipe-hybrid`); `sss_top.json`: the exit and the top 60 wallets | | |

Retrain: run `sss` every 3-4 days; install its model only when its walk-forward (step 4, the second half) holds.

Caveats: token-priced coins are valued at today's price (as every screen before); a busy coin's path ends at 1,500 trades,
so its "30 min" sale can come earlier; the paths keep our own wallet's trades (as the live helper's).

## Section 9: wallets that trade like wallet 4 (Dec 1; the owner: "why arent we finding another qqq ... analyze how it trades to find others similar")

Every wallet's fingerprint from its own trades on the tape, nothing about our copies' results: its median buy, its share of
1.3+ SOL buys, of token-priced coins, its median hold, its share held 10+ min, of create-slot buys, buys a day, the coin's age
and market cap at its buy, its own win rate on the coins it sold. In standard units over every wallet with 20+ buys and a buy in
the last 48 h; the 40 nearest to wallet 4 are followed in full and judged with qqq's own exit (tp 4x, 600 s, sell pressure 5/60
from 30 s, stall 180, trail 1.5x / 40%, its sale followed 30-290 s under 1.5x) on both halves, against every wallet's copies.

## `sss enter`: wait, then enter? (`enter.py`, separate: the owner, "it is completely different")

Still copy trading: the trigger is a copied wallet's buy, as now. Instead of buying at once, wait D s (2 / 5 / 10 / 20), ask
the run-or-dump model at that moment, and buy a slot later at that price only if P(dump) - P(run) is under T (-0.5 to
+0.25); the exit `sss` picked from there. A skipped buy counts 0 (% a wallet buy); against buying every one at once (today)
and waiting and buying every one (what the wait alone costs); picked on the first half, judged on the second; BETTER only if
the mean and the mean without the best 2% both beat buying at once. It reads the copies the last `sss` saved
(`copies.pkl`: the same walk-forward scores), a few minutes. Picking at the buy itself failed on Nov 30 (541,759 copies, 115
measurements). The later price is approximated by scaling our tokens (our fill over the later price).

## Test

On a 10-hour synthetic tape (hours as days, `PERIOD=3600 TRAIN_DAYS=2 MIN_COPIES=5 MIN_DAYS=2`): every step ran, 16,352
copies, 9 scored hours, 3 minutes. Its coins rise by construction, so its numbers say nothing.

## Results

**The first box run, Dec 1 13:04 box time (11:10 UTC tape end), 46 min** (the tape Nov 21 13:58 to Dec 01 11:10 UTC, 40.9 M
trades; 238 wallets kept, 70,000 copies: the size cap cut 6,735 wallets, so these are the busiest, ~300 copies each;
`76a3b58` lowers it to 100 a wallet for the next run).

- **The exit:** picked "the model cuts at 0.65 under 3x, tp 3x, no trail, 30 min cap": second half -2.0% a copy (w/o 2%
  -5.6) against the standard's -12.4 (-17.0); today's live hybrid (0.65 under 2x + the standard) -2.2 (-6.0); the best
  without the model -12.2. Better than the standard on 5 of 5 second-half days and on every scored day; -3.0 / -3.8 with the
  sale 2 / 4 slots late. **The model is the gain; dropping the timer adds ~0.2 points: the live setup is kept.**
- **The method check passed for the first time:** the top 5 / 10 / 20 of the first half on the second: +6.2% (w/o 2% +3.2)
  / +4.5 (+1.1) / +1.6 (-1.9) a copy against -2.2 / -2.0 / -2.0 for wallets at random. Up in both halves: 2ksQ77e9 (+9.5 |
  +10.0, 5 of 5 days), CyaE1Vxv (+8.4 | +8.9, 5 of 5), 5Y5nsbGf (+15.2 | +7.3, 5 of 5), D1ft36iY (+7.0 | +4.7, 5 of 5).
  CqCAzte8 (stopped www) +2.5 | +10.9 with the model's exit.
- **Our units, first | second half, the picked / the standard / today's live:** qqq +7.5|+3.4 / -2.5|-0.0 / +6.4|+2.6;
  rrr +13.2|+15.2 / +15.2|+6.1 / +16.5|+17.5; ttt -13.1|-6.4 / +27.9|-5.3 / +14.5|-5.0 (10-14 copies); yyy +25.6|+7.2 /
  +10.6|-11.1 / +18.6|+2.4; uuu +8.6|+1.7 / +12.7|+2.9 / +10.2|+4.5; iii +12.3|-13.8 / +12.0|-11.3 / +7.6|-15.2 (10 in the
  second half); hhh +2.8|+4.2 / +16.7|-5.9 / -0.4|+6.6; kkk +8.4|+4.1 / +17.7|+8.1 / +10.0|+6.5. No unit's own search beat
  the shared exit on its second half.
- **`sss enter`: no.** Waiting alone costs 0.6-2.0 points a buy (2-20 s); the model at that moment almost never says run
  (1% bought under 0), so its "BETTER" (+0.2 a buy against -2.0) only skipped a losing universe: the rule is fixed in
  `76a3b58` (20%+ bought, the bought copies better on their own).

**The third box run, Dec 1 16:16 box time (tape to 14:22 UTC), 49 min, with section 8 (our real trades with the hybrid):**

| unit | real trades judged | live SOL | with the hybrid | sold sooner: better / worse |
|---|---|---|---|---|
| qqq | 99 of 144 | +11.5839 | +6.5745 | 20 / 18 |
| rrr | 36 of 39 | +1.5900 | +3.5889 | 16 / 4 |
| ttt | 7 of 8 | +0.3449 | -0.1269 | 2 / 3 |
| yyy | 23 of 34 | -0.2088 | -0.2197 | 12 / 8 |
| uuu | 78 of 80 | +1.4398 | +4.7268 | 23 / 11 |
| iii | 23 of 24 | +0.5272 | -0.0491 | 5 / 4 |
| hhh | 15 of 16 | -0.2637 | +0.4705 | 5 / 1 |
| kkk | 22 of 24 | +1.3833 | +1.2335 | 2 / 5 |
| all | 303 | +16.3965 | +16.1985 | |

Today (Dec 1 UTC) -0.8899 live against -0.6548 with it. **The hybrid is kept where it added (rrr, uuu, hhh, yyy even) and the
trials, and taken off qqq, iii, ttt and kkk** (`config/hybrid-units.live`). The exit pick and the units' tape slices as in run
2; the method check weaker (top 5 / 10 / 20: +1.8 / +0.1 / +0.6, without the best 2% -4.1 / -4.7 / -3.6, random about -2.0).

**Keeping part of each copy until the wallet sells (`deploy/bin/rugsnipe-moonbag-check`, Dec 1 evening, every unit's real trades
with the copied wallet's own result from the chain):** all units +3.8460 SOL real against +1.6023 / +0.7837 / -0.0323 / -1.6632 /
-5.7387 keeping 10 / 20 / 30 / 50 / 100% until it sold (20% with its still-held coins at the bot's exit: +3.5371). Worse for qqq
(+8.2032 -> +7.4738 at 20%), yyy (+3.4324 -> +2.1756), hhh (-0.3680 -> -0.5713, despite EBwiomLk 7.0x) and most others; better only
where the wallet sells fast at a profit (rrr +0.8979 -> +1.2883, iii +0.3824 -> +0.4724, the stopped eee, jam, hlz), and there the
check flatters it: it sells at the wallet's own price, while our sale lands after its sale has moved the price. Not built. sss
section 6 now shows each unit's copies sold a slot after the wallet's own sale, to judge that properly on the tape.

**The fourth Dec 1 run (16:59 UTC tape, `4e8d185`), section 9: wallet 4's lookalikes FAIL** (the 40 nearest by fingerprint
-8.2% a copy on the second half with qqq's exit, without the best 2% -17.6, against every wallet's -7.0; the nearest are
launch-slot buyers, 43-96% of their buys in the create slot). **And the tape's replay of wallet 4 itself with qqq's own exit:
+0.4 | +0.1% a copy (2 of 5 days up), while qqq's 100 real trades made +12.9 SOL** (section 8): the tape misjudges wallet 4's
coins, or qqq trades a better subset of them. Section 8 now prints, for the same real trades, live % a trade against the
tape's replay (qqq's exit, the standard, today's live setup) to tell which. The method check failed this run (top 5 / 10 / 20:
-5.2 / -1.4 / -0.8 against -2.8 / -2.5 / -2.7 at random). Section 10 (token-coin slices, the owner: "maybe some traders trade
both and their token part can make us the money") added for the next run.

**Why the tape says ~0% for wallet 4 while qqq made +12.9 SOL: `sss check` (`calib.py`, Dec 1 evening).** The replay's qqq exit
read against the bot's code (`pos.rs` `signal_due` / `trail_due` / `exit_due`, `engine.rs`): the take profit, the 600 s, the stall
(no new high for 180 s once back at our fill), the trail and its early sale match; one difference, fixed: the replay counted our
own bot wallet's trades in the sell pressure, the bot leaves them out. Not enough to explain the gap. `sss check` tells the two
causes apart from the copies the next `sss` saves: (A) on the coins qqq traded, live, the tape's copy sold when the bot sold, and
the tape's copy sold by the simulated rules (the first two close and the third far under = the replay's exit is wrong); (B) wallet
4's copies qqq did not trade, by why (qqq full at max_open, not running, refused, free but skipped), against those it traded (far
under = qqq trades a better subset).

**The answer (the fifth Dec 1 run, 19:11 UTC tape, and `sss check`):** the replay was right; the slice was wrong. On the 102 coins
qqq traded: live +17.1% a trade, the tape's copy sold when the bot sold +11.8, the replayed qqq exit +9.9, and the replayed exit
took the bot's own reason on most (pressure 43 of 51, its sale 17 of 23, stall 12 of 17, tp 5 of 5). But of wallet 4's 683 buys
of 1.3+ SOL, qqq traded 96 (+8.8% a copy replayed) and the other 580 replayed -1.3, with qqq free to buy. **sss read a unit with no
`copy_sol_coins` key as copying SOL-priced coins; the bot's default is off, and qqq never set it: qqq has only ever copied wallet 4's
token-priced coins** (24% of its buys by the fingerprint). Fixed: sss takes the bot's default; section 9 judges token coins (qqq's
kind); `sss check` splits wallet 4's buys by coin kind. Every earlier screen's qqq slice ("all coins") was the wrong one.
The same run, section 10 (token-coin slices): the method check passed, top 5 / 10 / 20 of the first half +7.5 / +11.2 / +4.4% a
copy on the second (without the best 2% +3.2 / +7.3 / +0.5) against -1.3 / -1.7 / -2.0 at random.

**`sss proof` (`proof.py`, Dec 1 night; the owner: "when will it no longer be 'part of it' and have something solid?").** The
method check above is one split (the first half picks, the second judges) and has passed, half-passed and failed across the
five Dec 1 runs. `proof.py` tests picking properly, rules fixed before the run: (1) every unit we ever ran, its slice on the tape
before its first live trade (the forecast) against its live trades after, with the rank correlation and the sign right; (2) the
pick re-made every day on the days before only and judged that day, top 5 / 10 / 20 against every ranked wallet, for all coins,
token coins and SOL coins, with the picked exit and qqq's; WORKS only if better on 2 of 3 days or more and the gain's 90% interval
(resampled by wallet-day) above 0.

**`sss proof`, the first full run (Dec 1 night, the copies of the fifth run, Nov 23 to Dec 1; `9155194`):**
- **Live against the forecast:** 9 units with 10+ live trades and 10+ tape copies before their start; the forecast's sign right
  on 7, rank correlation +0.50; the 6 forecast over +5% a copy made +5.67 SOL live, the other 3 -2.78. The tape before forecast live.
- **Picking, day by day (rules fixed before the run, top N picked on the days before only, judged that day):**

| slice, exit | top 5 | top 10 | top 20 | the rest |
|---|---|---|---|---|
| all coins, picked exit | -1.1 (-5.4) | -1.3 (-5.1) | +0.3 (-3.3), better 7 of 7 | -1.7 |
| all coins, qqq's exit | -3.2 (-7.9) | -3.4 (-8.3) | -2.7 (-8.0), better 7 of 7 | -6.4 |
| **token coins, picked exit** | +7.6 (+3.0) | **+6.0 (+1.8), MAKES MONEY** | **+5.7 (+1.6), MAKES MONEY** | -1.3 |
| token coins, qqq's exit | **+7.7 (+1.8), MAKES MONEY** | +3.4 (-2.4) | +3.5 (-2.3) | -5.5 |
| SOL coins, either exit | -4.6 / -6.6 | -3.6 / -6.8 | -0.8 / -6.0 | -2.1 / -7.1 |

  % a copy (without the best 2%). **Picking works on token coins only; on SOL coins and all coins it makes no money.** The
  17 stopped trials were picked on all coins. w2k and w78 (all coins) stopped the same night; wcy and w2x (token coins) kept.
  `proof.py` section 3 prints the rule's pick now (the top 20 token-coin wallets) for the next trials.

**`sss wide` (Dec 2; the owner: "how to screen all").** The main run keeps at most MAX_COPIES (70,000) copies and left out 10,558
wallets for it, the busiest. The wide screen splits every kept wallet by its address into parts that fit (85% of the cap each),
runs sss.py on each part in turn (`WIDE_PART=k`, the main run's picked exit fixed by `FIXED_EXIT` = its sss_top.json, no live
model, no lookalike / token-trader extras), each part saving its compact results (`compact.pkl`: per copy the picked exit, the
standard, qqq's exit, the coin kind, the floor flag); merge.py joins them into one copies.pkl that `sss proof wide` and `sss floats
wide` read (proof.py ranks on the coins our routes can buy, `TOKEN COINS WE CAN BUY`). Each part about 50 minutes; each wide run's
parts in their own dated folder. Tested on the synthetic tape with a 3,000-copy cap: 3 parts, every wallet, joined, proof run.

**The wide screen made faster (Dec 2; the owner: "it takes 5 hours?").** The first wide run took about 50 minutes a part, 7
parts: each part re-read the tape to count the wallets (~10 min) and taught the 9 day models again (~25 min). Now part 0 saves
its count (`plan.pkl`) and every later part takes it; the main run saves its walk-forward day models (`day_models.pkl`) and every
part scores with them (each day's model still taught on the days before it only). A part should take about 15-20 minutes. Tested
on the synthetic tape: the parts read the count and the models, every wallet screened, joined. A run already going when these
arrive keeps its old way (no plan from its part 0, no models from a main run before this change).

**`sss w4sol` (Dec 2; the owner: "maybe a part of his sol coins works").** Wallet 4's 2,002 SOL-coin buys of 0.5+ SOL on the main
run's scored days: qqq's exit -7.4 | -3.0 % a copy (-11.3 without the best 2%), the picked exit +1.4 | +8.1 (-3.1), the standard
-9.7 | -5.3. Three slices of 39 tried pass (30+ a half, positive in both, positive without the best 2%), all with the picked exit
only: its buys of 1.3-2 SOL (+8.5 | +2.9, +0.0), our buy 1.05-1.15x its price (+1.8 | +26.5, +3.9), our buy 1.15-1.30x its price
(+29.5 | +5.6, +7.2; 85 copies). Not acted on: thin, and that many tries make a lucky pass likely. **Fixed for the next run: if
the 1.15-1.30x slice (others already bought it 15-30% up before our buy) passes again on the new days, build a minimum-premium
filter and test it at 0.25 SOL; else drop it.**

**`sss exits wide` (Dec 2 night) and a screen flaw it showed.** Each running unit's slice with the three exits its copies carry,
both halves: the picked exit (the hybrid) leads on both for yyy, t7k, rbf, rbu, re2 and tgj; the standard for kkk (its live exit is
close to it); mixed for the rest (the live exit kept). **Wallet 4 had no copies in the wide screen:** sss's launch-bundle rule (half
or more of its buys in a coin's create slot) left it out, as it leaves out every wallet like it, since wallet 4 buys 59% of its coins
there and holds a median 145 s; it was in the main runs only as a unit. Fixed for the next runs: a create-slot buyer is a launch
bundle only if it also holds a median under 60 s.

**The exit search widened (Dec 2 night; the owner: "it tests other variations of that too?", "and follow its sell or not ... same as
qqq").** Step 4 now searches 3,744 combinations: the model's threshold x its cap x take profit x trailing stop (as before) x sell
pressure 5/60 from 30 s on / off x stall 180 on / off x its sale followed never / always / only early (30-290 s, under 1.5x: qqq's
rule) / only within 60 s; with and without the model, all computed at once per copy. Section 6 searches the same for each running
unit, kept only if it beats the shared exit on the half it did not see. Every choice maps to a live config key (sell_pressure,
stall_s, follow_its_sell, follow_early_s / follow_early_below).

**The low take profits (Dec 2 night; the owner: "1.5? 2? 2.5?").** Take profit 1.5x, 2x and 2.5x added to 3x, 5x and none:
7,488 combinations. The means over the halves are taken a chunk of rows at a time, so the table (about twice the size) stays
under the screen's 12 GB.

**`sss search`: the exit search without a new run (Dec 2 night; the owner: "why dont we get the data then run the tests on it? why
everytime redo and reget the data").** sss saves every copy's path (copies.pkl: price, time, value and slot at each trade to 30 min,
the model's score at each of its moments, the wallet's first sale, the 5/60 sell pressure). `search.py` scans those paths with any
exit: 131,040 of them (the model none or 0.5 / 0.65 / 0.8 under 1.5x / 2x / 3x / always x take profit 1.5x to 5x or none x trail x
timer none / 120 / 300 / 420 / 600 s x stall none / 60 / 180 / 240 s x sell pressure x its sale followed never / always / early /
within 60 s / after 60 s / under 1.5x), picked on the first half, judged on the second, for the screen's wallets (all, token, SOL
coins) and for each running unit against its live exit computed from its config: a few minutes, on the box, no new sss. A new exit
idea is a change to search.py, not a new run. Sell pressure is a COUNT (the bot's `sell_pressure = [n, w, from]`: the other traders'
sales outnumber their buys by n over the last w s, from `from` s after its buy; qqq runs [5, 60, 30]). Since Dec 2 night sss saves
each trade's side (`od`), and search.py then tests 5/60, 3/60, 8/60, 10/60, 5/120, 10/120 and 5/30 (524,160 exits; the 5/60 from the
sides matched the saved signal on all 5,151 synthetic copies); copies saved before that carry qqq's 5/60 only.

