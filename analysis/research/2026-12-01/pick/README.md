# Picking the wallets every morning? (Dec 1)

The owner, after a -5 SOL day: "you are not knowing how to pick our portfolio of wallets, should we pick everyday? every
morning? test that", and "we shouldnt pick on their bad day". `sss pick` (s1_screen.py `PICK=`) saves every copy of the
tape once (`/var/lib/rugsnipe-screen/copies.npz`) and runs `p1_pick.py` on it: every morning (00:00 UTC), every 2 / 3
days, or once, the top 5 / 10 / 20 wallets by the last 1 / 2 / 3 / 5 days (mean, without the best copy, stakes a day; no
launch bundles or speed traders; 2+ copies a day, positive without the best copy, up on half its days), with or without a
wallet's day stop (-1 / -2 stakes), scored on the next day only; 432 variants fixed before the run; the meta-test picks the
variant on the first half of the scored days and scores it on the second half, against our units' wallets and a random
pick on the same schedule (20 draws).

## Result (Dec 1, the box's tape: 2,320,092 copies of 298,290 wallets, Nov 21 - Dec 1)

**The morning pick FAILS.** The best variant on Nov 23-26 (look back 2 days, re-pick daily, top 20 by stakes a day, day
stop -1) scored -45.45 stakes on Nov 27 - Dec 1, against our units' wallets -2.70 and a random 20 -6.67 (best draw
+0.94). The variants that look best over all 9 days ride on two days (Nov 27 +58 and Nov 29 +94 for the top one) and lose
on most others (up 2-4 of 9 days). Every qualifying wallet copied blindly: -10.6% a copy, down on all 9 days.

The wallet day stop: better on the second half in 88 of 144 variants at -1 (mean -12.4 stakes), 67 of 144 at -2 (-14.2):
no rule. On our units' wallets it turns -35.72 stakes into +45.57 (-1) / +57.91 (-2) over the 9 days, but that line counts
ALL their copies of 0.5+ SOL, not the slices the units trade (wallet 4: its 1.3+ token coins; most of its copies are
outside them); on the slices the risk study (`../../2026-11-30/risk/`) found a unit's day stop worse on the tape (+89.46
against +108.66) and live (+6.61 against +8.61). Not built.

**Read:** re-picking whole wallets from the last days does not beat the units we have; what the units add is the slice
and the exit per wallet, which this test does not model. The losses that are ours to stop are the trials (-9.58 SOL on
the 14 stopped units).
