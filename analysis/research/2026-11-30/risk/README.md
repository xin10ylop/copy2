# Cutting the bad days without cutting the winnings (Nov 30)

The owner, after qqq lost -2.42 SOL and uuu -2.47 SOL on Nov 30 (UTC), both their worst day: "find a solution ... to no
longer lose this much and not affect the winnings, a stop loss would do that if a wallet recovers".

## The idea: a shadow pause

A stop loss stops a unit and keeps it out while the wallet recovers: it cuts the losses and the recovery with them. The
shadow pause stops buying with money when a unit (or the whole book) is losing, but **keeps following every buy on paper**;
the moment the paper trades since the pause are back in profit, it buys with money again. It misses the start of a
recovery only by the paper trades it needs to see it.

It can only work if losses come in runs. If a losing run says nothing about the next trade, a pause skips winners as often
as losers and the winnings shrink with the losses. `risk_rules.py` prints that first: a unit's next trade after 1-4 losses
in a row against the rest, and the book's hour after a -1 SOL hour against the rest.

## The rules and the pass mark (fixed before any run)

15 rules (`RULES` in `risk_rules.py`): the plain copy; a daily stop at -2 / -3 stakes a unit; a cap of 3 / 4 buys an hour a
unit; the shadow pause on a unit (-1.5 / -2 / -3 stakes in 6 h, -2 in 24 h, 3 / 4 losses in a row) and on the book (-2 /
-3 / -4 SOL in 6 h); half the stake instead of the pause (-2 stakes in 6 h).

**PASS** only if on **both halves** of the record: the total is at least the plain copy's minus 5% of its size (the
winnings kept) and the deepest drawdown is at most 75% of the plain copy's (the bad stretches cut by a quarter or more).

## Run

`sss risk` on the Frankfurt box: at once on every unit's live trades (stopped units too: real money; exact net, buy and
close times), then in the background on the tape (the running units' slices with their exits at today's stakes,
`s1_screen.py RISK=`, about 20 minutes). `sss risk show` prints both again. A rule goes live only if it passes on both.

## Results

**The live trades (Nov 30 evening, 686 real trades of 22 units, Nov 21-30): no rule passes.**

Losses barely come in runs: a unit's next trade after 1 / 2 / 3 / 4 losses in a row made +1.8% / +0.0% / +0.9% / -0.5% a
copy against +1.6% / +2.8% / +2.0% / +2.1% for the rest, won 35% / 32% / 33% / 32% against 33-36%. The book: the hour after
a -1 SOL hour -0.566 SOL an hour, against +0.040 after the others, but only 6 such hours.

The plain copy: +9.92 SOL, **-14.22 without its best 2% (14 trades)**, deepest drawdown -5.68, worst day -4.01 (Nov 30);
half 1 +9.57, half 2 +0.36 (from Nov 27 06:48 UTC). Every rule fails the pass mark. The nearest:

| rule | total | w/o 2% | dd | worst day | half 1 / half 2 |
|---|---|---|---|---|---|
| plain copy | +9.92 | -14.22 | -5.68 | -4.01 | +9.57 / +0.36 |
| shadow pause a unit, -1.5 stakes in 6 h | +11.50 | -11.64 | -5.32 | -2.31 | +9.60 / +1.90 |
| shadow pause a unit, 4 losses in a row | +10.22 | -8.16 | -4.95 | -2.04 | +7.65 / +2.69 |
| at most 3 buys an hour a unit | +11.35 | -10.75 | -6.31 | -3.78 | +10.00 / +1.35 |

The -1.5 stakes pause kept the total and nearly halved the worst day, but cut the deepest drawdown by 6%, not 25%, on 36
skipped trades: it fails the mark set before the run. (Rerun at 692 trades: plain +8.61, worst day -5.33; the -1.5 pause
+10.18, worst day -3.63, dd -5.32 against -6.39: still no.)

**The tape (222 h, the running units' slices as if they had run it all, 1,272 model copies at today's stakes): no rule
passes, and losses do NOT come in runs there:** the next copy after 1 / 2 / 3 / 4 losses in a row made +13.1% / +14.2% /
+15.3% / +18.5% against +11.7% / +11.5% / +11.7% / +11.5% for the rest; the hour after a -1 SOL hour +0.246 SOL against
+0.500. A pause after losses skips the better copies. The plain copy +108.66 (w/o 2% +54.25), dd -8.38, worst day -3.64.
The unit pause at -1.5 stakes: +102.94 (-5.72 against plain; on the live trades +1.57): the two disagree. The book pause at
-3 SOL in 6 h: +113.25, dd -6.33, worst day +1.05, but it never fired on half 1 (dd -3.65 both) and on the live trades it
lost -1.49 against plain. A cap of 3 buys an hour: dd -6.49, worst day -1.86, but -8.34 SOL on the tape.

**Verdict: no rule. Nothing that pauses or caps a unit cuts the bad days on both records without costing winnings; the
size of a bad day is set by the stake.** (The tape's +108.66 is not comparable with live's +8.61: jam and nnn count 9
days of copies there, a few hours or days live; the stopped units' losses are live only.)
