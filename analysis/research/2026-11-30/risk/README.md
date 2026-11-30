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

(to fill from the box)
