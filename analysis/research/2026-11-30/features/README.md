# Which facts about a coin pick the good copies, and exits without the clock (Nov 30)

The owner: "i dont know why the time filter is super bad, like these are memecoins, and time is irrelevant ... maybe there
are other metrics we never tested that might be super important, how can we discover? idk candles, orderbooks, kol wallets".

`sss features` on the Frankfurt box (`s1_screen.py FEAT=`, `features_lib.py`, one pass over the box's tape, ~30-40 min):

1. **The exits without the clock.** The exit search (`../../2026-11-27/exits_all/`) tried timers of 60-600 s only, never
   none. Here, on every copy on the tape and on our running units' slices, by half: today's standard and wallet 4's exit
   against tp 3x with 900 s / 1800 s / no timer, a trailing stop with no timer (from 1.5x, sell 30% under the peak), and
   selling when the coin's last 60 s are 1+ SOL of net selling (with and without the stall rule).
2. **The measurements.** At each copied buy, ~20 facts from the tape BEFORE that buy: the coin's age, its curve's SOL
   (how far along: the curve is a pump coin's order book), its trades and buyers so far, buys / trades, the net SOL
   flow and buys in the last 30 / 120 s, its price path (now against 30 / 120 s ago, against its high: the candles),
   its creator's first buy and the share of it sold, the biggest buy so far, the copied buy's size and its size against
   the curve, our screened wallets and all 0.5+ SOL buyers before it, the market's pace (new coins in 10 min, trades in
   60 s), the hour, the wallet's own pace; and the "KOL" wallets found on the tape itself: wallets that made +1 SOL or
   more on 5+ sold-out coins in half 1, counted among a coin's earlier buyers in half 2 only.
   **A measurement counts** only if its best (or worst) fifth on half 1, within the wallet (the copy minus its wallet's
   mean in that half: better coins of the same wallet, not just better wallets), is again 3+ points over (under) the
   average on half 2. Then the counted groups on our running units' slices.

3. **v2 (the owner: "it will test everything yeah? ... holders, topholders, wallets ... buying and selling to itself on the
   same coin, kol wallets, the features we already have"):** at the buy, the holders as the tape's trades leave them
   (wallets holding, the top 10's share, the creator's share, the share of traders who sold), round trips (a wallet
   selling within 60 s of its own buy: wash or flipper bots; their count and share of the SOL traded), the launch bundle
   (different buyers in the coin's first slot, their share held), repeat buyers (3+ buys); holder measurements only for
   coins seen from their start. **And 58 exits on the coin's behaviour, no timer:** the creator sells, one of the 5
   biggest holders at our buy sells, one of our screened wallets sells, a sale of 1 / 2 / 5+ SOL, no buy for 30 / 60 /
   120 s, net selling of 0.5 / 1 / 2 SOL over 30 / 60 / 120 s, a trailing stop (from 1.3 / 1.5 / 2x, 20 / 30 / 40% under
   the peak), 5 / 10 sales in 60 s; each with tp 3x, alone and with the stall rule; against today's standard and wallet 4's
   exits (which carry the sell-pressure and stall rules), picked on half 1 and scored on half 2, on our running units'
   slices and on a fixed 3% sample of every other wallet's coins (the memory limit).

4. **v3 (the owner: "even stuff that arent here, maybe it can discover stuff we never ever thought of"):** ~85 automatic
   measurements over 6 windows (5 / 15 / 30 / 60 / 120 / 300 s: buys, sales, their SOL, different buyers and sellers, the
   price change, the biggest trade, how alike the buy sizes are, identical sizes (bots), trades sharing a slot (bundles),
   fresh buyers (not seen on the tape for 2 h)), the creator's earlier coins (how many, their best market cap, how long
   ago), the trade rhythm; for our units' and screened wallets' copies and a fixed 25% of the other coins. `sss features`
   saves them with every other measurement and the results to `/var/lib/rugsnipe-screen/features.npz`; **`sss discover`**
   (`d2_learn.py`, scikit-learn in its own environment `/opt/rugsnipe/rvenv`, a few minutes) teaches a model of
   gradient-boosted trees on half 1 to score each copy within its wallet, free to combine anything, and judges it on half
   2: the half-2 copies in five groups by its score, the same model on shuffled results (the noise), what it uses
   (permutation importance) with each measurement's half-2 groups, and skipping its bottom fifth on our units. On a
   synthetic tape with a planted pattern it found it (+89.6 points top against bottom, shuffled +7.9).

5. **The exit model (the owner: "NO WE DONT WANT LUCK, we need the features that let us know when to exit"):** for our
   units' and screened wallets' copies and a fixed 1% of the other coins, a checkpoint every 10 s of the hold (to 900 s)
   with ~30 measurements of the coin at that moment (flow, buys, sales and the price change over 10-120 s, the price
   against our fill and its peak, time since the peak, sales by the creator / the top holders / our screened wallets / the
   copied wallet, sales of 2+ SOL, bot-like identical sizes, the trade rate) and what waiting 60 s more did against
   selling at once (`exits.npz`). `d3_exit.py` (in `sss discover`): a model taught on half 1 predicts it; its exit sells at
   the first checkpoint predicted to lose more than a threshold (picked inside half 1), tp 3x kept, no timer, no stall.
   On half 2 only: against today's standard and wallet 4's exits on the same copies (and without the best 2%, and by
   day), **the luck check** (the same procedure on shuffled outcomes), **walk-forward by day** (each day scored by a model
   taught on the days before it only), what it leans on with what waiting did at each level, and our units one by one.
   On the synthetic tape (prices that only rose) it held to tp 3x and the luck check showed +0.0 over shuffled: no
   finding, correctly.
   **Then (the owner: "if buy pressure is strong, keep raising tp, when it drops sell ... timer is the worst thing"):** buy
   pressure (SOL bought / sold over 10-120 s, its change against 30 s before, the change of the flow, new buyers since our
   buy) in the measurements; checkpoints every 15 s to 1800 s; two outcomes (waiting 60 s, waiting 180 s); and the model
   chooses, inside half 1, the horizon, the take profit (3x, 5x or **none**: it holds until it predicts a loss) and the
   threshold. Its exit has no timer. The rule exits gain `pressure_fades_{30,60}s_{1,1.5,2}` (sell when SOL bought / sold
   falls under r) and a `+no_tp` variant of every signal (no take profit, no timer).

Not on the tape, so not here: social signals (X, Telegram calls), holder lists (need an RPC per coin), coins after they
leave the curve (PumpSwap). Tested by a synthetic tape only before the first run.

## Results (Dec 1, the box's tape, 222 h; the run of `071231c`)

**The measurements at the buy: almost nothing.** 541,759 copies (our units' and screened wallets' and 25% of the coins).
Within the wallet nearly every measurement moves the half-2 result 1-3 points. Two pass the 3-point mark: `its_buys_10m`
3+ (the wallet's third first buy or more in 10 min: a burst) -3.4, on our units +4.8% a copy on 126 against +12.8%;
`big_before` under 4 (few 0.5+ SOL buys before it) -3.1, on our units +8.4% on 189 against +12.6%. Both still profitable
on our units: no skip rule. Near the mark: `top10_share` near 1 (-2.7), `mcap_sol` top fifth (+2.5). The wallet's pick
already holds what these show.

**The exits without the clock, our units' slices (1,284 copies), half 1 | half 2 (w/o 2%):** standard +12.5 (+8.1) |
+9.3 (+5.2); tp 3x with 900 s +11.2 | +9.0, with 1800 s +10.9 | +9.4; tp 3x with no timer and no stall +5.6 | +2.0;
trailing without a timer +7.0 | +7.8 (-0.5); net selling +6.7 | +2.4. **The clock's length hardly matters once the stall
rule is there (420, 900, 1800 s within a point); removing both loses ~7 points: the stall (no new high for 240 s) is what
sells the dying coins.**

**The coin-behaviour rule exits, our units:** the half-1 pick `no_buy_30s+stall` (sell when no buy for 30 s, or the
stall) +9.8 (+5.7) on half 2 against the standard +9.3 (+5.2): half a point, worse on qqq, ttt, yyy, better on kkk, nnn,
iii. Not worth a change. On every other wallet (3% sample) `top_holder_sells` cuts the loss from -13.6 to -3.5 a copy: on
bad wallets' coins, a top holder selling is the exit; our wallets' coins do not need it.

**The exit model (d3), taught on every wallet:** half 2 -2.4% a copy (w/o 2% -6.2) against standard -4.1 (-11.3) and
wallet 4's -2.0 (-9.5); +3.1 points over the shuffled run (+9.9 w/o 2%); walk-forward better than both on 5 of 8 days.
A real signal, a loss-cutter: on our units' half-2 copies about +2.5% a copy against +8.8% with their own exits (nnn -0.7
against +24.2). It leans on: trading slowing (the rate halving: waiting 180 s -5.2), the price -20% in 2 min (-4.4), at
40-60% of its peak (-5.1), a 2+ SOL sale in the last minute (-3.7). **Not built.**

**The exit model on our units' copies only (`d3_exit.py exits.npz units`, 1,272 copies, 59,725 checkpoints): FAIL.**
Half 2: +5.2% a copy (w/o 2% -0.8) against the standard +9.4 (+5.3) and wallet 4's +7.2 (+1.6); better than both on 0 of
5 days, walk-forward 0 of 8; +5.3 over the shuffled run (it learns something, less than our exits already do). Better
only on nnn (+29.5 against +24.2) and ttt (10 copies).

**The entry model (`d2_learn.py`, 541,759 copies x 115 measurements): FAIL.** Its half-2 groups do not rise (top
against bottom -0.8 points within the wallet, the shuffled run -2.0; rank correlation +0.043); skipping its bottom fifth
on our units: +53.29 stakes plain against +42.94.

**Verdict (Dec 1):** on these 9 days, nothing at the buy and no learned exit beats what the units do. What holds: the
stall rule is what sells dying coins (the clock's length does not matter with it; without both our units lose ~7
points); a wallet's buying burst (3+ first buys in 10 min) and very early buys (under 4 big buys before) are 3-4 points
worse but still profitable; on bad wallets' coins a top holder selling is the exit. The edge is the wallet's pick, which
the wallet search already scores. Run it again when the tape is longer (it keeps 60 days): `sss features`, then
`sss discover`, then `d3_exit.py ... units`.

## v4: run or dump, from the trade paths (Dec 1)

The owner: "something is wrong, you are not targeting the right thing ... these are random people buying and selling, and
they reveal the behaviour"; "when i look at the candles and the order book i feel it"; "it is late when it decides it should
sell". What was wrong: the d3 models predicted the AVERAGE effect of waiting, and our profit is the few runners (the live
book without its best 2% is -14 SOL), so they learned to cut; snapshots every 15 s; too few good-wallet copies; no holder
flow. v4: `sss features` saves every trade from the copied wallet's buy to ~30 min (1,500 trades at most) for the copies of
the screen's top-60 wallets (`screen_top.json`), our units, the watched slices and 1% of the other coins, with the 50 biggest
holders at the buy, the bundle, the creator, each trade's slot, a hashed trader, fresh / known flags and our copy's value at
each trade (`paths.npz`). **`sss paths`** (`d4_paths.py`, in the background, 10 GB at most) builds from it, offline:
snapshots at every event (sales of 0.5+ SOL, sales by the creator / a top-10 holder / a known wallet / the copied wallet,
3%+ one-trade drops, a 2 s grid for 2 min, 10 s after), ~80 measurements (two 10 s candles, the flow over 5-120 s, buy
pressure and its change, fresh and new buyers, full exits against trims, the share of a seller's position sold, the top
10's / creator's / bundle's / copied wallet's tokens sold since our buy, holders against our buy), and the target a
trader asks: from here, up 2x (1.5x) before down to 0.7x (0.8x), or down first. Its exit sells when P(dump) - P(run) passes
a threshold, the sale one slot after the decision; picked inside half 1, judged on half 2 with the luck check, walk-forward
and our units one by one. And: how late today's standard exit sells (seconds after the copy's peak, what it gives back),
what each slot of delay costs (0 / 1 / 2 / 4), what the model leans on, a 3-level tree to read. The offline replay of the
standard exit matched the screen's own on 100% of the synthetic tape's copies.

**v4 on the box (Dec 1, 36,793 copies, 15.8 M trades; the replayed standard exit = the screen's on 100% of 22,406):**
half 2, good wallets' copies: the run-or-dump exit +3.5% a copy (w/o 2% -4.1) against the standard +2.7 (-8.9) and wallet
4's +3.6 (-6.9); +2.2 over shuffled (+9.6 w/o 2%); walk-forward better than the standard on 7 of 8 days. Our units: wallet
4's coins (all its copies of 0.5+, not only qqq's slice, 1,452) +5.7 against -2.0, yyy +4.3 against -13.0, but the others
about +1.9% against +9.3% (xxx +4.0 / +25.9, nnn +2.2 / +24.8, kkk +6.4 / +12.0, rrr +6.8 / +14.4): it sells the runners.
**How late:** the standard exit sells a median 241 s after the copy's peak, giving back a mean 61.8% of the stake from it
(median 51.7%). **Delay:** the standard +1.9 / +2.7 / +2.7 / +3.0 at 0 / 1 / 2 / 4 slots, the model +5.0 / +3.5 / +2.7 /
+2.2 (speed matters only to the fast exit). **Before a dump** (share dumped first, low to high): full exits in 120 s
44-68%, the last 10 s candle's upper wick 52-66% and range 41-66%, buys in 120 s 40-67%; the calmest leaf (few buys, the
top 10 not sold, little volume) 26% on half 2. **Sell pressure by size: no** (count as good or better on most units; no
sell pressure best for nnn, xxx, kkk, rrr). Next: section 9, the hybrid (the model cuts only before a copy reaches A x).

**THE HYBRID PASSES (Dec 1, `sss paths hybrid`):** the run-or-dump model may only cut a copy that has not yet reached 2.0x
our fill (threshold P(dump) - P(run) > 0.65, both picked on half 1); after 2x the standard exit. Half 2, good wallets'
copies: +5.4% a copy (w/o 2% -3.4) against the standard +2.7 (-8.9); the half-1 pick also the best of 20 settings on half
2. **Speed:** the sale 0 / 1 / 2 / 4 slots after the decision, our units +7.3 / +4.1 / +3.1 / +2.3 against the standard
+0.5 / +0.1 / +0.0 / +0.7. **Walk-forward** (a model per day taught on the days before only): better than the standard on
**8 of 8 days**, +6.1 against +0.3 (w/o 2% -2.9 against -9.6); Nov 30 +1.9 against -6.1. **Luck:** the same hybrid on a
model taught on shuffled outcomes +2.7 (-8.9), the standard's own (it never cuts), against the real +5.4 (-3.4). Per unit
(half 2): better on rrr (+25.5 / +14.4), uuu (+5.8 / +2.3), yyy (+0.9 / -13.0), iii (+1.7 / 0.0), wallet 4's coins (all its
0.5+ copies, not qqq's slice: +2.1 / -2.0), kkk even (+12.2 / +12.0); worse on xxx (+11.3 / +25.9, 34 copies), ttt (+0.5 /
+4.7), hhh (+1.2 / +2.3). Next: build it, log-only first.

## Next, if the exit model passes (the owner, Nov 30)

"If that works, we not only search for wallets like now, we also add a search for how good a wallet picks its coins."
The screen today scores a wallet by our copy under a fixed exit (the standard, or its own sale), so a wallet with good
picks and a bad exit for us (it sells in seconds at the peak: eee, mmm, bbb) scores low. With an exit that reads the coin,
a wallet is worth its PICKS: score every wallet on the tape by its copies under the model's exit (walk-forward, so the
exit never saw the days it scores), with exit-free pick measures beside it (the share of its picks that reach 2x our fill
before falling to 0.5x; the median peak in 10 min), and the same consistency rules (blocks, without its best coin, days).
Wallets dropped for selling fast or for losing on their own exits come back into the search. Built only after the exit
passes its luck checks.
