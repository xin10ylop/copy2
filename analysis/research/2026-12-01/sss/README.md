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

(the first box run goes here)
