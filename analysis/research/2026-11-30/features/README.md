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

Not on the tape, so not here: social signals (X, Telegram calls), holder lists (need an RPC per coin), coins after they
leave the curve (PumpSwap). Tested by a synthetic tape only before the first run.

## Results

(to fill from the box)
