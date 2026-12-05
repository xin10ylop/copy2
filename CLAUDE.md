# CLAUDE.md: guide for agents working in copy2 (wallet 4, Rafinhaaaaaa)

## THE FIXED SETUP (Dec 3; the owner: "so in the future we dont get lost like today and things get messy")

Every decision about a wallet or a bot goes through this, in this order, with these commands (the Frankfurt box). Nothing else
decides: not a wallet's own profit, not a test on every copy at once, not a number on the days a setting was picked on.

**A. The running bots, every 3-4 days: `sss units`** (about 10 minutes; `sss units show` prints it again; `sss units onedim long-e3e` = that bot's settings changed ONE at a
time, the rest as it runs, one copy at a time, each half with and without its best 2%: Dec 4). It reads the tape once
for our wallets' coins only, every trade raw, no model, and prints THE REVIEW, the same six sections every time:
1. what to copy and how to sell (buy size x coin kind x price cap x every exit: take profit, trail, timer, stall, sell pressure, its
   sale followed, and since Dec 4 the stop loss, the bot's `stop`: 201,600 exits), one copy at a time as the bot, picked on the
   first half of the days, judged on the UNSEEN second half, in SOL; `a)` = the bot as it runs now;
2. its exit alone, on its real trades when it has 30+;
3. the bot as it runs now, day by day;
4. how many coins at once (`max_open` 1 / 2 / 3 / 5);
5. the floats: the copies paid with each token we can buy, and the total of those we cannot;
6. live against the tape (our buys, our sales, the rules replayed).
"Without its best 2%" = without its best 2% of copies in that half, AT MOST 5 (Dec 4: 2% of rgk's and rst's ~830 / ~380 copies a
half was 8-17 coins, which no meme-coin copy survives; Nov 29 had found the same). The rules: a bot CHANGES only when a pick beats `a)`
on the unseen half and is positive on both halves without its best 2%, with 20+ copies in each half and +5% of the stake a copy on the
unseen half (Dec 4, the owner on rgk's ~830 copies a half: "they trade too much, its bad": an edge of +3% a copy is eaten by live
costs over the tape; the same holds for a candidate's PASS); it STOPS
when nothing is positive on the unseen half; a float is dropped when its copies lose on both halves, added only when positive on
both with 20+ copies. Between reviews: `sss live` (a bot NOT NORMAL for its tape, or negative after 20 trades, stops).

**B. New wallets** (the owner, Dec 3: "the third part is our live trades"):
1. Candidates: `sss rich` (the wallets that make the most themselves, a copy can follow). A candidate only, never a decision.
2. The test: the top ~100 on their raw data, A's test (every buy size x coin kind x price cap x exit, one copy at a time, 0.25 SOL),
   each wallet's setup picked on the first half. A PASS = positive on BOTH halves WITHOUT its best 2%, 20+ copies in each half
   **`sss find`** (Dec 3): runs `sss rich` if its list is 24+ h old (`sss find new`: always), then EVERY candidate on it (copyable,
   made money itself, 20+ buys of 0.5+ SOL in coins our routes buy in EACH half: the pass's own floor; no cut by rank; the first rule,
   40+ coins, let through 2,575 wallets, 103 parts); the tape read ONCE for every candidate (Dec 4, the owner: "coins first, then
   candidates, then the filters"; it was read once per part), then every filter per part of 25, PASS / FAIL ranked; `sss find retest`
   = the filters again on the coins already read (a new filter needs no new read)
   (`sss find show`); `sss find forward` (Dec 4) = the method itself on days it never saw: the last 2 days held out (`HOLD`), the days
   before split in half, the setup picked on the first, the pass rule on the second, each wallet's SOL on the held-out days, PASS against
   FAIL and PASS with each extra filter (its take profit hit 0.5+ / 0.8+ a day, it buys coins at qqq's age (median 10 s or less), the
   wallet itself: +14% of its SOL back on its coins, 18% or fewer sold within 10 s, 40 coins a day at most) (`forward.py`, `born.py`, `fwdrank.py`); `sss find forward tp` = the second run, the search itself allows only setups whose take profit sold 0.8+ copies a day on block 1 (`TPMIN`); `sss find rolling` (Dec 4, the owner: "maybe our search is wrong") = no setup fitted to any wallet: four fixed exits for all (wallet 4's, tp 3x / 420 s / stall 240, a 2x / 40% trail, tp 1.5x / 120 s), each day the wallets ranked on the days before it only (copy SOL, without the best 5, days up, the wallet itself, all together), the top 5 / 10 / 20 scored that day against as many at random (`rolling.py`, `rollrank.py`); `sss find clean` (Dec 5, the owner: "you sure you are searching correctly?") = the same test on a list that did not look at the test days (sss rich's "made money itself" was counted over the WHOLE tape, the test days included: every rolling number before it is flattered by that), every copyable wallet with the buys, losers too, ranked with "made money itself" on the days before each test day only (`CLEAN=1` rich.py, `OWNPOS=1` scale.py; its own folders, the slots' `sss find` untouched); every run ends with THE CALIBRATION: qqq as it runs on the same tape, and its live trades since its rules
   last changed (Dec 1 15:41 UTC) against the tape's replay of them (`land.py`, `SINCE=`): the test is trusted only while they agree.
3. The third part is LIVE: the checklist (`sss recent 24 WALLET ...`: bought buyable coins in the last 24 h, not quiet, no fast
   seller), deploy at 0.25 SOL with exactly the passed setup, `sss live` daily: NOT NORMAL for its tape, or negative after 20
   trades = stop. The same holds for every change to a running bot: its live trades after the change are its third part.

**No model, anywhere** (Dec 3, the owner: "forget about the model, lets exclude it, we will have to retrain everytime"): the
hybrid helper is disabled and no unit is on it; the searches test no model options (`USE_MODEL=1` only by hand); `sss` with no
word prints this setup's commands instead of building the model's screen (`sss model` still runs it by hand, never part of a
decision); `sss rich` no longer joins the model-based wide screen's copies.

**Never again (what went wrong on Dec 1-3):** tests on results baked in at build time (sell pressure never fired, `ca7c551`);
one shared exit for every wallet; every copy counted when the bot holds one or two; a model judged on the days it was taught on
or replayed without it; a rebuild for each new idea (the raw trades are saved: a new filter is a new script on them).

**Dec 4 night (box time; the owner: "lets stop the bots"): EVERY BOT IS STOPPED AND DISABLED, qqq included** (KILL files, `pnl` lists
no unit); only `rugsnipe-tape` records. The floats are still held. Nothing restarts without the owner's word.

**THE QQQ STUDY (Dec 4 night; the owner: "analyze every single QQQ trade ... fix the tape ... then find other wallets like QQQ"):**
`sss qqq export` (qqq's book, journal and the raw tape of its coins, `qqqexport.py`), `sss qqq trades` (`qqqtrades.py`: every real
trade against the raw tape), read by this session and three independent agents, all agreeing:
- **How qqq makes money:** 176 real trades Nov 21 - Dec 4, net +9.12 SOL, 39% won, the median trade -10%. 7 take profits (4x) +14.22
  and 4 graduations +2.51; the other 165 trades -7.61. Without its best 5 trades -2.30, without its best 10 -8.71: **the edge IS its few
  runners; "positive without its best 2% / 5", the bar of every search and of THE FIXED SETUP, fails qqq itself.** qqq adds nothing by
  what it takes: wallet 4's 69 qualifying buys it did not take replay like the 175 it took.
- **How wallet 4 trades:** a launch sniper of token-priced pump coins: ~107 coins a day, one buy a coin, in the create's slot or the
  next (98%), 1-3 buys before its own on 53%; sells on timers (peaks at ~45 s, ~180 s, ~300 s; 7% within 10 s); its own result +78 SOL
  in 14 days, 36% won; 6.8% of its coins reach 4x within 30 min; 1,373 creators for 1,499 coins (it follows no creator). Its SOL-priced
  coins are a worse book (sold faster, negative without its best 5).
- **The tape, fixed (v2):** the bot's own rules (engine.rs / pos.rs) replayed from our real fill, our own rows out of the tape, the
  sale at the END OF THE DECISION'S SLOT (a clock decision: the state it saw): +6.61 SOL against live's +6.75 on the 172 trades that did
  not graduate, the live exit rule on 171 of 176, 85% of trades within 2 points. With nothing of ours known (bought at the end of its
  slot, where qqq really fills on average: 1.044 live against 1.048): +6.06. Bought one slot LATER: +0.80 on the same 172 (the landing
  decides, for qqq too). The old tests on the same trades: +4.76 (stall and timer checked only at trades, the sale a slot late). Graduations cannot be
  valued (the tape ends at completion; live got 15-35% more than the last curve state). A v1 bug had shown a far bigger gap (the trail
  started a day early: #108, a live +255% take profit, replayed as a trail).
- **`sss qqq find`** (`qqqfind.py`): the search with that replay on sss find clean's copies, wallet 4 as the ruler, the RUNNER RATE
  (copies of +100% or more) and what the rest cost, in both halves. Its result decides nothing alone: a candidate, then the checklist.
  **Its first run (Dec 4 night, 3,180 wallets, 848,953 copies):** wallet 4 on the search's own lines reads as qqq (its token coins of
  1.3+ SOL: 252 copies, +6.3% a copy, runners 6.0%). A wallet's first half says little about its second: token coins, the top 10 by
  half-1 mean made +2.1% a copy in half 2 (6 of 10 up) against -7.1% for all 645 wallets, the top 20 +0.3%, wallet 4 itself +1.1%;
  the highest runner rates alone lose (the rest about -50%). 41 wallets (about 25 traders) pass the list, picked on BOTH halves: no
  unseen data left for them. **`sss qqq short`** (`qqqshort.py`: the listed wallets bought at the end of its slot, after the next
  slot's first trade, and a full slot late): wallet 4 itself does NOT hold a full slot late (+5.8% | -3.1%), as live (+0.80 SOL);
  5Y5nsbGf / EgYa22bN die there (as p14 live: filled 1.28-1.59x its price); 6DQAGJT7's +31% | +38% falls to +15% | +5% on a third of
  the copies (93% of its buys are over 1.15x at the end of its slot). Positive a full slot late in both halves, hardly raced (the next
  slot's price 1.000-1.005x) and buying in the last 3 days: Ca1AgiyP (+14.6% | +8.9%), EBkuFqMy SOL coins (+6.8 | +15.8), AVrJaE5U /
  HYEMVaWY (one trader), 3SiQo8MJ token coins (+7.8 | +5.7; it lost live as ppp on another exit), FkCXpYrp, HPeAopEF / EXVPVALU,
  J6fbQs8r / B4WqMjat / 2gcszEin / 8V4HuWkt (one trader), 2trzRtVD; CNQQuavw (kkk; +8.9 | +11.1) made 3 buys in 3 days. CANDIDATES
  ONLY: about 1.5% of the wallets pass, near what luck alone gives; nothing is deployed, the owner decides (paper first, or 0.25 SOL).
  **`sss qqq real`** (`qqqreal.py`; the owner: "ok know which are real"): those wallets' buys of 0.1-0.5 SOL, which no pick ever
  looked at, from the raw tape, the same replay, a full slot late, 1.3% fees. The 21 traders' unseen buys together: about +1.6% a
  copy (everyone's copies: about -8%): better pickers than the crowd, a small edge. Positive on unseen buys AND a whole book unlikely
  to be luck: **3SiQo8MJ token coins** (seen +7.1% on 149, unseen +4.6% on 166, both halves; 315 in all +5.8%, 2% chance of luck; it
  lost live as ppp on tp 2x / 120 s), **GgbCFRHH** (unseen +10.1% on 276, but -1.7% | +16.3% by half; its coins are raced),
  **EBkuFqMy SOL coins** (+8.9% on 104, unseen +5.7% on 42), **uuYE8SSe SOL coins** (+7.4% on 84, unseen +10.2% on 57, all of it in
  half 2); FzVQSzj8 token coins (unseen +5.5% on 201, both halves; 12%). Too few small buys to tell: CNQQuavw (128 copies +9.5%, 2%),
  AVrJaE5U / HYEMVaWY (+12-13%, runners 13%), FkCXpYrp. Good on big buys, losing on small (wallet 4's own shape: its 1.3+ SOL buys
  +2.8% a slot late, its 901 smaller ones -0.7%): ABEGScSA / 8J6SVaVm / 5oyDAVJF / 8KB7a5rx (one trader: about +20% on ~100 buys of
  0.5+, -12% on ~50 smaller). Dead: 6DQAGJT7 (-8.6% on 424), VJSDW6S7, 2trzRtVD. The test cannot confirm wallet 4 itself: a pass
  means something, a fail little. This replay counts every buy (a wallet that buys a coin several times has more copies here than
  in sss qqq short, which counts a coin once). Still nothing deployed.
  **By day (the owner: "why not also check by max drawdown and positive days?"; the same copies, a full slot late, 0.25 SOL a copy;
  `sss qqq real report` prints it again from the saved copies, no tape read):** the ruler, wallet 4 as qqq copies it: +1.79 SOL, 8 of
  14 days up, drawdown -1.50, SOL / drawdown 1.19. Steady (both halves up, no single day over half the total): **CNQQuavw** (+3.04, 9 of
  13 days, best day 26%, drawdown -0.54, 5.62), **HYEMVaWY** (+3.63, 9 of 14, 21%, -0.98, 3.71; AVrJaE5U is the same trader),
  **FkCXpYrp** (+2.61, 9 of 11, 41%, -0.82, 3.20), **3SiQo8MJ token coins** (+4.55, 9 of 14, 41%, -1.64, 2.77), Ca1AgiyP (+2.80, 6 of
  10, 44%, 2.39); EBkuFqMy SOL coins +2.81, 8 of 13, but 56% in one day. ONE DAY'S MONEY, dropped: GgbCFRHH (+8.26, 70% in one day, 4
  of 14 days up), uuYE8SSe (74%), the ABEGScSA group (64-77%, 5 of 12). The one wallet that passes all three looks (a slot late, its
  unseen buys, its days): 3SiQo8MJ's token coins.

**Dec 5 ~01:30 box time (Dec 4 23:30 UTC; the owner: "no paper, all at 0.25, stop loss at drawdown ... one best [exit] for each and
pass on unseen"): SIX UNITS LIVE in the pick slots, qqq still off.** `sss qqq exit` (`qqqexit.py`: 192 exits a wallet, bought a full
slot late; its qqq column equals the loop replay copy for copy): the best exit of each half scored on the other against qqq's exit:
-0.7 points a copy over 12 picks, 4 of 12 better: a wallet's best exit is its luckiest; on all 988 buys together every setting of
qqq's exit is at least as good as its alternatives in both halves (tp 4x over 2x / 3x; stall, sell pressure, trail, its early sale
on). Only 3SiQo8MJ's picks held on both unseen halves (+1.4 / +0.8 points): its own exit by the rule fixed before the run. **New
code: `total_stop_sol`** (docs/20 section 3; no new buys once the unit's closed.jsonl total is that far under zero, exits continue)
and `deploy/bin/rugsnipe-slot` (a wallet into a stopped slot: settings rewritten, the old file kept, closed.jsonl moved aside so the
stop counts from zero). Each 0.25 SOL, one open, its buys of 0.1+ SOL, max_premium 0.5, daily stop 0.5, the total stop = its drawdown
on the tape (every copy counted, a full slot late): **p02 CNQQuavw** all coins, qqq's exit, stop 0.54 (tape +3.05 SOL, 9 of 13 days);
**p03 HYEMVaWY** all, qqq's, 0.98 (+3.63, 9 of 14); **p05 FkCXpYrp** all, qqq's, 0.82 (+2.61, 9 of 11); **p06 3SiQo8MJ** token coins,
no take profit / 300 s / its early sale, 1.23 (+7.00, 10 of 14); **p07 Ca1AgiyP** all, qqq's, 1.17 (+2.79, 6 of 10); **p08 EBkuFqMy**
SOL coins, qqq's, 1.29 (+2.91, 8 of 13). All six stops hit = about -6.0 SOL. Candidates picked on the tape's own days, proven only by
what they now do live. (`pnl`'s "today" on a re-used slot still counts the old wallet's closes of that UTC day; "since" and the total
stop start from zero.)
**Dec 5 ~01:50 box time: what to copy, and the floats** (`sss qqq exit report`'s WHAT TO COPY: each wallet's buys by coin kind and by
the size of its buy, half 1 | half 2; `sss qqq floats`). Nothing copied is negative in both halves on 10+ copies a half; EBkuFqMy's
token coins are (-4.8% | -11.9% on 62: not copied, as deployed); wallet 4's SOL coins too (-5.2% | -7.1% on 5,741). Two cuts on few
copies (the owner: "just give me the best ... safest decision"): **p03 HYEMVaWY its buys of 1+ SOL only** (its 0.5-1 SOL buys -11.0% |
-22.8% on 10 SOL coins, -0.2% | -18.2% on 5 token), **p07 Ca1AgiyP its buys of 0.5+ SOL only** (its SOL coins of 0.25-0.5: -13.2% |
+4.0% on 21). **Floats now WBTC 0.5, PUMP 0.5, SPCX 0.5; hSOL and TTWO removed and sold** (0.972 + 0.746 SOL back; none of the six paid
with either in the last 3 days; out of the six slots' `floats` and the timer's file, `config/float-levels.live`). qqq's own config still
lists hSOL and TTWO: put them back (the file and the float) before qqq ever runs again. The owner on qqq: off ("these are the top,
better than qqq").
**Dec 5 ~02:00 box time: p03 and p07 back to min_sol 0.1** (the two size cuts above broke the DROP rule, 10+ copies in each half
negative in both: neither band met it; at 0.5 SOL on the tape they cut HYEMVaWY +7.26 -> +5.05 and Ca1AgiyP +5.58 -> +5.11). All six
now copy their wallet's buys of 0.1+ SOL at 0.25 SOL a copy. **The first live trade checked** (`sss exec 12`): p03 #5 6XguLykD, seen
in its slot, sent in 12 ms, landed one slot later at 1.000x the test's entry (the end of its slot), sold on the stall rule at 181 s,
-0.0634 SOL: landing as measured. **The six at 0.5 SOL on the tape as they run** (`STAKE=0.5 sss qqq exit report ...`, before the
size revert): 3SiQo8MJ +14.00 (drawdown -2.46), CNQQuavw +6.10 (-1.08), EBkuFqMy +5.83 (-2.57), FkCXpYrp +5.22 (-1.63), Ca1AgiyP
+5.11 (-2.03), HYEMVaWY +5.05 (-1.74); all six +41.31 SOL in 14 days; wallet 4 the same way +3.55 (-3.01).
**The take profit, one value at a time** (the owner: "if a safer take profit is ... very close to 4, isnt it better?"; `TPS=2,2.5,2.75,3,
3.25,3.5,4,5,none STAKE=0.5 sss qqq exit ...`, each wallet on its own exit with only the take profit changed, the six as one running
total, half 1 | half 2 | drawdown): 2x +11.28 | +10.24 | -3.14, 2.5x +17.09 | +15.50 | -3.34, 3x +21.03 | +17.41 | -2.80, 3.25x +20.15 |
+19.20 | -2.63, 3.5x +19.97 | +19.81 | -2.72, **4x +21.49 | +20.82 | -2.72**, 5x +20.79 | +23.92 | -3.45, none +20.25 | +25.14 | -3.45.
Nothing under 4x makes more in either half, and the drawdown hardly moves (-2.63 at best): a lower take profit is less money and no
safer. 5x / none win half 2 and lose half 1, with a deeper drawdown. Kept: 4x (3SiQo8MJ none). `rugsnipe-slot` now also empties a
swapped slot's book (`2ad54ea`): the old wallet's closes of the UTC day had shown in the new one's `pnl` today and daily stop. **Sell pressure, its variants** (`sss qqq press`, `qqqpress.py`; the owner: "should it be related to market cap, how many
holders ... it starts after 30 sec, maybe its late"): the five on qqq's exit, 673 copies a full slot late, 0.25 SOL, half 1 | half 2 |
drawdown: the running rule (5 net sells in 60 s from 30 s) +6.45 | +8.41 | -1.24, none +6.27 | +7.54 | -1.44, from 0 s +6.58 | +6.66 |
-0.93, from 60 s +6.97 | +8.65 | -1.18 (better in both halves but its neighbours are not: luck by the rule), SOL-weighted (3% of the
curve) +2.83 | +2.08, distinct sellers, share of trades, snipers, creator: none better in both. Kept as it runs; 3SiQo8MJ stays without.
**ppp's 45 real trades (Nov 25-27) replayed** (`sss replay long-3si`, `unittrades.py`): live (tp 2x / 120 s / pressure) -0.60 SOL,
p06's exit now -0.82, qqq's -1.10. All of 3SiQo8MJ's token buys of those days on the tape (`FROM=2026-11-25 TO=2026-11-27 sss qqq
exit report`, p06's exit): 60 copies +0.04 SOL at 0.25 (Nov 25 -0.39, Nov 26-27 +0.43; qqq's exit -7.5% | -3.8% a copy): the wallet
was flat those days and live's set was worse; three days decide nothing, p06 unchanged. **The week before the tape** (`helweek.py`, a Helius key from the owner, Dec 5: "get a week before the tape, for more validation on
our wallets, just as extra"): Nov 14 - Nov 21 14:00 UTC, each wallet's buys and its coins' trades from Helius written as tape files,
then `qqqexit.py` unchanged (974 coins, 417,601 trades; 0.25 SOL a copy, every copy, a full slot late, each on the exit it runs):
p06 3SiQo8MJ token coins +6.28 SOL on 388 (3 of 7 days up, lowest total -0.11), p03 HYEMVaWY +1.21 on 51 (it began buying Nov 18),
p02 CNQQuavw -0.28 on 144 (4 of 8; its token buys of 1+ SOL -2.0% | -6.6% a copy on 94), p08 EBkuFqMy SOL coins -0.91 on 79 (1 of 8),
wallet 4 as qqq copies it +5.81 on 324 (5 of 8). No total stop would have been hit. p05 FkCXpYrp and p07 Ca1AgiyP made no buys that
week: their SOL came through two pass-through wallets from what look like exchange wallets, and those paid no other wallet in the
pause (FkCXpYrp quiet Nov 14-22, Ca1AgiyP Nov 11-24): no second wallet found. This tape is not checked against live trades yet (qqq ran
live those days).
**Dec 5 morning: p08 (EBkuFqMy) stopped with a KILL file** (the owner: "remove p08 i feel its bad no?": the weakest on the week before
the tape, -0.91 SOL, 1 of 8 days up; 1 live trade -0.0658). Running: p02, p03, p05, p06, p07. **`sss exec 4`**: the bots skip nothing;
the wallets made 8 buys in the first 3 hours (UTC night), 6 bought, 2 of p06's paid with tokens we hold no float of (USDC zvd7c3zM,
AMZNx BvAXUsxA; replayed -11.4% / -23.7%). **The floats by the token paid with** (`qqqexit.py` now keeps each copy's token and coin;
`COINS=` prints named coins; THE FLOATS: the five live wallets together, 14 days, half 1 + half 2 copies, % a copy): **PUMP 50 + 23, -5.0
| -2.7, -0.78 SOL: DROP, removed and sold**; SPCX 23 + 31, -6.2 | +28.8, kept; WBTC 8 + 30, +4.2 | +11.4, kept; NVDAx 56 + 5, +16.4 |
+43.5 (ADD by the total count, but 5 copies in half 2, HYEMVaWY's runners, and Jupiter refused its sale on Dec 3: not added); hSOL 31 +
9, +16.5 | -1.5 and TTWO 23 + 1, +8.1 | -9.3: no (TTWO was +2.58 SOL on 183 of 3SiQo8MJ's copies the week before the tape, faded since).
An empty `TPS` had stopped every `sss qqq exit report` with its error hidden (`1106bc3`). **Not filtered by token (the owner: "when you searched for the wallets,
you havent filtered by tokens yes?"): no; every test counted copies paid with any priced token.** With SOL, WBTC and SPCX buyable (the
14-day by-token lines): p06 72 of 320 copies about +2.3 SOL (+6.93 in all), p03 86 of 118 about +1.9 (+3.56), p02 76 of 128 about +0.9
(+3.05), p05 94 of 117 about +2.4 (+2.61), p07 136 of 160 about +2.1 (+2.79): about half the SOL; `REACH=1 sss qqq exit report ...`
(`HELD=` the floats' first letters) prints the exact table. **WRONG, corrected the same morning:** route.rs also buys a coin paid with a token we hold
no float of through that token's canonical PumpSwap pool against wrapped SOL or a float (graduated pump tokens: 9cRCn9rG, Ai66LHZG,
PAID ...); USDC, the xStocks, PUMP, TTWO, GTA6, DoGE and SQQQ have no such pool. `sss qqq exit report`'s BY ROUTE (pools checked on
chain, `pools.json`), 14 days, with the five floats WBTC, SPCX, NVDAx, hSOL, ANT: buyable (SOL + held + pool) p06 165 copies +6.06 SOL,
p03 98 +3.83, p07 145 +3.33, p05 113 +2.53, p02 95 +1.88: +17.63 of the +18.94 on every copy; no route 227 copies +1.30 (p02 33 +1.16,
mostly tokens it paid with once or twice). The pool hop's fee and impact are not charged in the replay. **NVDAx, hSOL and ANT (`ANTBTZQ1...`, Anthropic, Backpack) added at 0.5 SOL
each** in p02-p07's floats and the timer's file (the owner: "add these"; the rule passes NVDAx only, on 5 copies in half 2).
**Dec 5: THE RUG SNIPER'S METHOD on the tape** (the owner, on a French rug sniper's videos: operators mass-launch pump.fun coins and
pump them with their own wallets; snipe their creates in block 0, sell into their pump; found by the dev wallet's funding, their
"reference wallets", their fingerprint). `sss rug` (`rugs.py`: every SOL-priced create, 437,894 coins, Nov 21 - Dec 5, a 0.25 SOL snipe
at the end of the create's slot E0 and a slot late E1, six fixed exits) and `sss rug rank [EXIT]` (`rugrank.py`, seconds). Blind: -4.8% to
-11% a copy at E0, about the same at E1 (the create slot rarely has other buyers: block 0 hardly matters here). Bigger dev buys lose more
(5-10 SOL -19%, 10+ -22%). Grouping took three tries (wallets chained 375,240 then 257,953 coins); his operators as he defines them (dev
wallets of 10 coins at most, linked only by wallet sets that bought 3+ coins together): 14,968 coins, 1,388 operators, the biggest 172.
Ranked on the days before each of 12 days: E0 top 5 / 10 / 20 +0.83 / -0.64 / -1.23 SOL on 48 / 94 / 170 copies (fixed tp2/na150), each
operator's own exit +0.63 on 171 (top 20); E1 every line negative (-0.04 to -4.80); 10 at random -2 to -5: the ranking picks better
than chance but does not pay a slot late, and the volume is 4-16 copies a day. The fingerprint at the create (exact dev buy + bundle):
negative every way; creators whose earlier coins won: -3% a copy. No take profit (out after 150 s quiet): positive on 2 big days, random
the same: runners, not picking. Not deployed. Untested here: his funding tracking (Helius), his hand-picking, his operator-specific sells
(selling when the operator's dump wallet buys, front-running their token transfers: not on the tape). **CORRECTED the same day: those numbers mixed in
Mayhem-mode coins** (CreateV2 with its flag set, pump.fun's agent `BwWK17cb...` trading them, reserves moving with no trade: no
floor, -101% losses on a tiny dev buy; 258,655 of 446,340 creates). A first filter (reserves under 30 SOL) looked at the price's
future and kept the agent's UP coins (+35% to +100% a copy, false; `sss rug sample`'s winners were all Mayhem on chain); now a coin
is Mayhem when the agent trades it at any time or its reserves move with no trade (`e6e97a7`). On the 187,685 REGULAR coins: blind -7%
to -13% a copy at E0, -9% to -13% at E1; THE FLOOR HOLDS (`sss rug diag`: an empty create slot's losers -4% to -8%, the price's low
after the entry 0.91-1.00x, none under -30%) but those coins hardly move (1-8% reach 2x); the coins that pump (13-26% reach 2x) are the
ones with 3+ buys in the create slot, and those buyers dump under our entry (losers -35% to -63%). The best fingerprint family, dev buy
3.36-3.49 SOL with 5+ bundle buys (5,597 coins, 24-29% reach 2x): -1.1% to +2.1% a copy at E1. Operators ranked on the days before
(section 3): negative at E0 and E1; his operators (3c): +1.44 / +0.32 SOL at E0 (top 5 / 20, 46 / 161 copies), E1 negative, random -3.6
to -6.9; creators whose earlier coins won: -3% to -6%. **The last tests (`73d6e10`, timers 5-60 s and take profits 1.2-1.5x added):** "if it does not pump we only lose fees" holds only on coins nobody else bought in the create slot, and those hardly pump: dev buy under 0.5 SOL, empty create slot, E0, -0.7% to -3.4% a copy on 43,000+ coins at tp 2x, tp 3x and no take profit alike (1% reach 2x); blind, every exit negative (best t5s -3.3% E0, -4.6% E1); the 3.4 SOL / 5+ bundle family (5,909 coins): best +0.2% E0, -0.5% E1, no exit positive in both halves at E1, selling within 5-30 s worse than tp 2x, the walk-forward exit -14.96 SOL E0 / -23.83 E1; operators ranked on the days before (section 3) negative on every line now; his operators (3c) at E1 on their own exit +1.30 / +0.61 SOL (top 5 / 20, 31 / 219 copies, 4-5 of 12 days up). Verdict: no edge his method can be automated into on this tape; not deployed. **His funding tracking (`sss rug fund`, `rugfund.py`, Helius, Dec 5):** the dev is the wallet that SIGNED the create, not the create's `creator` (the creator-fee address the launcher sets; 1,482 of the first 6,565 traced had never made a transaction): fixed in rugs.py (`849b2b2`; before, such a coin's dev buy read 0 and its dev's buy counted in the bundle, so the dev-buy / bundle tables above mix the two). On half the dev wallets (42,315 coins, 19,621 funders): the biggest funders are services funding 1,000-2,200 devs each (-7% to -16% a copy); devs funded under 60 s before the create pump more often (25% reach 2x against 8-12%) but copy at -7.3% | -7.7% (E0 | E1); funders ranked on the days before, top 5-50, by mean, own exit or pump rate: no line positive in most days at E1 (best +2.34 SOL on 39 copies, one day); DOES AN OPERATOR STAY GOOD (half 1 against half 2, 66-69 funders with 8+ coins in each): his PUMP RATE repeats (rank correlation +0.47 / +0.49) but his copy's PROFIT does not (+0.10 / +0.04; the top 10 of half 1 -9.4% / -7.1% a copy in half 2, the top 10 by pump rate -11.3%, 0 of 10 up). The pattern is real and repeats; his wallets dump under a block-0 or block-1 entry before any timer or take profit. **`sss rug exit` (`rugexit.py`, Dec 5): the exit that follows the insiders' sale** (the dev and the create slot's buyers; our sale a slot after theirs, lag 1, or in their own slot, lag 0, a bound no bot reaches), 182,804 regular coins: it cuts the loss (bundled coins at E0 -15.0% a copy on tp2/na150 -> -3.6% on ins1/lag1) but NOTHING is positive, lag 0 included: every coin -3.2% to -7.8%, bundled 3+ -3.1% to -10.8%, devs funded under 60 s -2.8% to -9.1%, 0-3 of 15 days up; the 3.4 SOL family -1.9% to -6.3% (its old exits -1.3% to +0.3%). Even selling in the insiders' own slot, a block-0 buyer cannot sell the pump for more than the fees: the insiders' first sale comes before the pump pays.

## What this repo is

Two copied wallets, kept apart, and the bots that copy them:
- **Wallet 4** = `H9kuqGKNYgPFYCA17uUTkaqXGum7MK8y1GwbS7cxsjDg`: folders `01`-`07`, `docs/20`, most of `analysis/research/`.
- **Rafinhaaaaaa** = `Hn6vBWWySnxA8XjxRQDEmZEuH5QL7KqosnJGcLcUzFJ6`: everything in `rafinhaaaaaa/` (moved in from the
  private copy3 on Nov 3; the owner chose to keep this repo public, so its wallet and rule are public). It is copied by
  **the copier** (`rugsnipe-long copy`, `crates/rugsnipe-long/src/copier.rs` + `jup.rs`, `docs/21-copier.md`,
  `config/copier.example.toml`, unit `rugsnipe-copier`), which trades any venue through Jupiter.
- **The next box** (`08-new-box/`): both bots, 4 SOL. The long copy runs wallet 4's part A at 1 SOL with 2 open. The
  copier runs Rafinhaaaaaa at 1 SOL with 1 open. Prepared Nov 3, not started; the owner says when to deploy live.
- **Robinhood Chain** (chain 4663, Pons V2 launchpad): three wallets, and since Nov 19 11:51 UTC a group of five (wallets
  4-8, `analysis/research/2026-11-19/rh_deep/`), copied by `crates/rh-copier` from ONE wallet at
  0.02 ETH a copy, no paper phase (the owner's call, Nov 18); `docs/23-rh-copier.md`, unit `rh-copier`, check command
  `www`; research `analysis/research/2026-11-18/robinhood/`. **Live since Nov 18 22:10 UTC**, on `fra-long` until Nov 19 ~14:00 UTC and since Nov 19 14:17 UTC on a Cherry Chicago box (`root@eth`; the Frankfurt unit is disabled, never run both) (wallet `0x35bb5c55...`, funded 0.15 ETH from 3.8 SOL
  of wallet 4's bot wallet; the first start crashed on a TLS-engine panic, fixed in `3e1b321`, nothing was sent).
- Keep them apart: a wallet's study, docs and data go in its own folder; shared code stays in `crates/`, `deploy/`,
  `config/`, `docs/`.

Wallet 4's strategies:
- **Strategy A, the long copy:** `crates/rugsnipe-long`. **Live again since Nov 12 01:23 UTC** on a Vultr Frankfurt box
  (`fra-long`, user `ops`, prompt `ops@fra-long`): since Nov 15 18:48 UTC 0.5 SOL × 2 (0.7 from 14:12 to 18:48; its buys of 1.3+ SOL since 14:47), take profit 4.0
  (since Nov 15 19:29 UTC, with the exit signals `sell_pressure = [5, 60, 30]` and `stall_s = 180`;
  `analysis/research/2026-11-16/signals/`; **the exit is frozen since Nov 15 night, the owner's rule: no change until
  about 50 real trades or two weeks have judged it**, `2026-11-16/final_exit/`), no stop, 600 s, daily stop 1.0, the early-sale rule (`follow_early_s = [30, 290]`), 3-hop routes (v0), floats WBTC, PUMP, SPCX, TTWO,
  DJT, HYPE and AAPLx (Apple, since Nov 15 21:38 UTC) (`float_min_frac = 0.5`; `float level MINT SOL` once a day; `analysis/research/2026-11-14/float_exits/`,
  `2026-11-15/all_tokens/`), every fee tier copied (`min_fee_bps = 0`: the 125 bps floor ran Nov 15 13:08 to 15:14 UTC
  and was removed on the owner's call, for fear of overfitting; `2026-11-15/skip_filters/`); the second
  unit `rugsnipe-long-tab` (TAB16RxX) ran live Nov 18 03:52 to ~11:00 UTC on wallet 4's wallet and was removed (31 real,
  −0.88 SOL; README, Nov 18). Since Nov 18 ~11:00 UTC wallet 4's unit: 1.3+ SOL, `max_premium 0.5`, wSOL and floats. Wallet
  `Eao8T2Pk...` (its key copied to the owner's Mac first). Before that, **stopped on Oct 29 ~13:40 UTC: Cherry deleted the hourly
  Frankfurt box (`fra-long`) for a zero balance, and the wallet's only key file with it; 4.5 SOL at `E7KX1hcM...` are
  lost** (`03-strategy-A-long-copy/deploy-frankfurt.md`, top). It had run live Oct 28 18:34 to Oct 29 11:52 UTC at 0.1,
  0.5 and 1 SOL: 13 closed, 7 won, +1.39 SOL before the 1 SOL hours. Ohio and fra1 are terminated too. **Any new box:
  monthly billing or auto-recharge, the wallet file copied off with scp before any SOL goes in.**
- **Since Nov 19 22:53 UTC the unit runs the split** (`dip_stake_sol`, docs/20 §3): leg 1 = the copy above; leg 2 = the
  dip entry, tp 1.5x our fill, 900 s, floats only (`dip_float_only`), its own `max_open`. Daily stop 1.5 over both.
  **Since Nov 20 01:09 UTC: leg 1 at 1.0 SOL, leg 2 at 0.25** (the owner's call after `analysis/research/2026-11-20/split/`:
  leg 1 alone beats the 0.5 + 0.5 split; it was 0.75 before the split). **Floats since Nov 20 ~01:20 UTC: WBTC, PUMP, SPCX,
  TTWO, DJT, HYPE** (AAPLx and USDC sold and removed), each kept at 1.15 SOL by the box's `rugsnipe-float-level` timer
  (every 5 min, sizes in `/etc/rugsnipe/float-levels`: **change that file whenever the floats change**, or the timer
  buys a removed float back, as it did with AAPLx at 01:12:38 UTC). **Since Nov 20 13:23 UTC leg 2 is off** (`dip_drop = 0`, the
  owner will fund its own wallet; floats and the timer's file back to 1.0 SOL). **Since Nov 20 13:32 UTC the unit
  `rugsnipe-tape` records the pump.fun tape on the box** (`/var/lib/rugsnipe-tape`, 14 days) for the wallet search.
  **Since Nov 21 ~13:57 UTC the box is a new Cherry Premium VDS 2 (Frankfurt, monthly billing, same name `fra-long`,
  same wallet and settings: `config/long.live.example.toml`); Vultr was suspended unpaid and given up with its tape;
  the tape restarts 13:59 UTC Nov 21, 60 days kept.**
  **Since Nov 22: floats WBTC, PUMP, SPCX, TTWO, HYPE** (DJT sold and removed, the owner: low on SOL; back once the
  book is up). **Since Nov 23: HYPE swapped for hSOL** (`he1iusmf...`, Helius staked SOL; the owner's call after
  `analysis/research/2026-11-23/w4_floats/`: wallet 4's TTWO coins stopped after Nov 19, it paid with hSOL for 12 buys of
  1.3+ SOL on Nov 21-22, HYPE for none in 6 days), in both units' floats and the timer's file.
  **Since Nov 23: a PAID float** (`98kfF7rm...`, a pump meme coin, 0.6 SOL: one copy; the owner's call after
  `analysis/research/2026-11-20/tape_screen/out_w3/CqCAzte8_uncopied.txt`: CqCAzte8 paid with PAID for 11 buys of 0.5+ SOL
  on Nov 12-20, our replayed copy +65.6% a copy; price risk: a meme coin).
  **Since Nov 22 (the owner's call, no paper phase): wallet 4's unit at 0.5 SOL a copy, and a second unit `rugsnipe-long-cq`
  copying CqCAzte8 on the same wallet** (0.5 SOL, its buys of 0.5+ SOL, tp 3x, 420 s, stall 240, no sell pressure, its sale
  never; `config/long-cq.live.example.toml`; the strict test in `analysis/research/2026-11-20/tape_screen/`; the units skip
  each other's coins; check command `www` on the Frankfurt box since Nov 23, `ccc` still works). Its SOL-priced coins are copied too since `copy_sol_coins` (Nov 22, that unit only), with their own exits
  (`sol_exits`: tp 2x, 120 s; its token coins keep tp 3x, 420 s, stall 240).
  **Since Nov 23 (the owner's call, 0.5 SOL, no paper phase): a third unit `rugsnipe-long-cgy` copying CgyPomTG on the same
  wallet** (its buys of 0.5+ SOL, any coin, tp 3x, 420 s, stall 240, no sell pressure, its sale never; its SOL coins with
  the SAME exit, `sol_exits = false`; `config/long-cgy.live.example.toml`; the test in
  `analysis/research/2026-11-20/tape_screen/` README: it fails the 48-setting pick, passes the pick on all coins, and the
  fixed exit is +12.1% a copy blind; the three units skip each other's coins; check command `eee`, `ggg` still works). **On the Frankfurt box: `qqq` =
  wallet 4, `www` = CqCAzte8, `eee` = CgyPomTG, `rrr` = 3XeFcZKS, `ttt` = 6LwMLkCe, `yyy` = 6nNzEg86, `uuu` = GqWfqfG6, `iii` = Bing35WC (since Nov 25 night; `aaa` before, still works), `ooo` = HtHkKxYN, `ppp` = 3SiQo8MJ, `ddd` = E2XwSeqe, `fff` = E5CLHHz6, `hhh` = 2GJUPUrk, `jjj` = 6K5GCZem, `kkk` = CNQQuavw, `lll` = wik1TBPz, `zzz` = 7ESujFzt, `xxx` = HLZ3wicH, `vvv` = 45JhwE8F, `bbb` = D9UiteKB, `nnn` = 6HpWkb1D, `mmm` = 2AAyebZF, `jam` = JAmx4Wsh, `pnl` = every unit's result in
  one line each and the total (`deploy/bin/rugsnipe-pnl`), `opn` = every running unit's open positions (`deploy/bin/rugsnipe-open`, Nov 29), `deploy/bin/rugsnipe-successor W` = has a quiet wallet moved to a new one (where its SOL went, what its funders funded, its tip sizes; Nov 30), `sss` = the weekly wallet screen, `sss all` = everything in one go (the forward test, live against the model, the screen,
  the candidates' tape verdicts and the exit search on those that pass; Nov 30); `sss features` / `sss discover` = which coin measurements and coin-behaviour exits pick better copies, and a model's search, taught on half 1 and judged on half 2 (`analysis/research/2026-11-30/features/`); `sss risk` = pause / cap rules on the live trades and the tape (no rule passed, Nov 30); `sss search` = the exit search on the copies the last sss saved (131,040 exits, every running unit against its live exit, minutes, no new run; Dec 2 night); on the Chicago box `www` is still
  the Robinhood copier.**
  **Since Nov 23 (the owner's call, 0.5 SOL, no paper phase): units 4 and 5, `rugsnipe-long-3xe` (3XeFcZKS, `rrr`) and
  `rugsnipe-long-6lw` (6LwMLkCe, `ttt`), same wallet, their TOKEN coins only (`copy_sol_coins = false`), tp 3x, 420 s,
  stall 240** (`config/long-3xe.live.example.toml`, `long-6lw`; the test in the tape_screen README: 3XeFcZKS passes both
  pick versions, 6LwMLkCe the strict one; both buy alone, 1.00-1.01x). The five units skip each other's coins.
  **Since Nov 24 (the owner's call, 0.5 SOL): unit 6, `rugsnipe-long-6nn` (6nNzEg86, `yyy`), its TOKEN coins only, tp 3x,
  420 s, stall 240** (`config/long-6nn.live.example.toml`; passes both pick versions, 1.02x; its token coins +17.2% a copy
  but positive only in its last two blocks, Nov 20-24). The six units skip each other's coins.
  **Since Nov 24 (the owner's call, 0.5 SOL): unit 7, `rugsnipe-long-gqw` (GqWfqfG6, `uuu`), all its coins, tp 3x, 420 s,
  stall 240, SOL coins on the same exit** (`config/long-gqw.live.example.toml`; passes both pick versions, +20.5% a copy in
  4 of 4 blocks, 1.00x; about 7 buys a day). **And an NVDAx float** (`Xsc9qvGR...`, NVIDIA xStock, 0.6 SOL; GqWfqfG6's 10
  NVDAx-paid copies +28.2%, 6nNzEg86's 7 +2.5%, the earlier mix in `2026-11-23/w4_floats/`). The seven units skip each
  other's coins.
  **Since Nov 24 evening (the owner's call: "0.1 SOL for 20 trades then raise"): unit 8, `rugsnipe-long-fat` (FatoU1bj,
  `iii`), a 20-second flipper, its SOL coins, 0.1 SOL (0.3 since Nov 25 evening), its own exit: tp 1.5x, 15 s, behind its sale (`follow_its_sell =
  true`), daily stop 0.3 (1.0 since Nov 25 evening, the owner's call); since Nov 25 max_open 4 (its first 21 trades -0.34 SOL, luck in which coins; judge at ~100)** (`config/long-fat.live.example.toml`; `analysis/research/2026-11-24/fatou_exit/`: +11.8% a copy
  at 1 SOL on 256 buys, our sale 2 slots behind its own; +1.5% on 33 later buys; nearly all its buys on Nov 23). The eight
  units skip each other's coins.
  **Since Nov 25 (the owner's call, 0.5 SOL): units 9 and 10, `rugsnipe-long-htk` (HtHkKxYN, `ooo`), all its coins, tp 3x,
  420 s, stall 240, no sell pressure, and `rugsnipe-long-3si` (3SiQo8MJ, `ppp`), its token coins, tp 2x, 120 s, sell
  pressure 5/60, no stall** (`config/long-htk.live.example.toml`, `long-3si`; the Nov 25 screen with the consistency
  ranking, `analysis/research/2026-11-20/tape_screen/README.md`: HtHkKxYN +7.2% a copy in 4 of 4 blocks with the fixed
  exit, 1.09x; 3SiQo8MJ passes the strict test, +5.1% in 3 of 4, 1.03x, +36 SOL itself in 12 days). The ten units skip
  each other's coins.
  **Since Nov 25 late (the owner's call, 0.5 SOL): unit 11, `rugsnipe-long-bng` (Bing35WC, `aaa`), all its coins, tp 3x,
  420 s, stall 240, no sell pressure** (`config/long-bng.live.example.toml`; the deep check in the tape_screen README: PASS,
  +12.8% a copy with the fixed exit, 3 of 4 blocks, 1.02x; it loses -14.83 SOL itself over 13 days). The eleven units skip
  each other's coins.
  **Since Nov 25 night: FatoU1bj's unit `rugsnipe-long-fat` is stopped and disabled** (the owner's call: 28 real, -1.1351 SOL;
  on chain FatoU1bj itself was flat on its morning burst and lost -7.70 SOL on its evening one, its edge is in a few +200%
  coins our 15 s / 1.5x exit cannot hold; its 0.505 SOL buys put exactly 0.5 SOL in the curve and read a hair under
  `min_sol`). `pnl` keeps its record under `fat`; its check command `iii` went to Bing35WC.
  **Since Nov 26: CqCAzte8's unit `rugsnipe-long-cq` (`www`) is stopped and disabled** (the owner's call: 83 real, -0.6648 SOL;
  the weakest of ours in every screen since Nov 25, up 2 of 5 days and negative without its best 2%; its float use
  goes to the other units). `pnl` keeps its record under `www`.
  **Since Nov 29 afternoon: learned prices (new code)**: a buy paid with a token no float covers was skipped as unvalued (ttt:
  23 skipped in 6 days, 5 bought); the oracle now asks for that token's price from then on (`wanted.json`; docs/20 §3).
  **Since Nov 29 afternoon: ooo (HtHkKxYN) at 0.25 SOL, daily stop 0.5, by one rule for every unit** (the owner: "all of it go":
  a unit negative live after 40+ trades whose newest 14-day block is negative goes to 0.25; ooo 59 real -0.1950 SOL, newest block -1.0%).
  The deep test's R1 is now fair to busy wallets (positive without its single best coin instead of its best 2%, 2x+ on half its
  days), `sss` ranks the slice picks by stakes a day, and a busy wallet's trial is judged at 40 trades
  (`analysis/research/2026-11-27/deep_box/` README, Nov 29).
  **Since Nov 29 morning: lll (wik1TBPz), bbb (D9UiteKB) and jjj (6K5GCZem) are stopped and disabled** (the owner, after the
  check: wik1TBPz's last transaction was Nov 26 19:04 UTC, it never bought for lll; bbb 7 real -0.4501 SOL, 6 lost, its wallet selling
  in 6-43 s; jjj 10 real -0.5369 SOL, 8 lost, all 4 since its new exit; `analysis/research/2026-11-27/deep_box/` README). The deep
  test's verdict now prints the wallet's last day with a buy and flags one quiet 2+ days. `pnl` keeps their records.
  **Since Nov 29: unit 21, `rugsnipe-long-d9u` (D9UiteKB, `bbb`), 0.25 SOL, its SOL-priced coins only (`copy_token_coins = false`,
  new code) of 0.5+ SOL, wallet 4's exit (tp 4x / 600 s / sell pressure 5/60 / stall 180 / its early sale under 1.5x), daily stop 0.5,
  the usual stop rule** (the first find of the slice search in `sss`, Nov 29: +11.5% a copy on 129 on the tape, +4.6% without the best
  2%, up 7 of 8 days, blind both ways; no 14-day check, Helius out of credits again; the owner: "add it at 0.25 sol"). `sss slices`
  shows the slices on the tape and since the search (the forward test). The 21 units skip each other's coins.
  **Since Nov 29: a trailing stop (`trail = [arm, drop]`, new code) on qqq ([1.5, 0.4]) and eee ([2.0, 0.4]) only** (the owner, after
  GB27rt2S rose to 1.77x and fell to 1.11x within a second of wallet 4's sale; their 14 days +2.50 / +1.97 SOL at 1 SOL, 3 of 4
  blocks; every other unit neutral or worse; docs/20 §3). Needs the new binary before the config key (deny_unknown_fields).
  **Since Nov 29 (UTC): units 19 and 20, `rugsnipe-long-hlz` (HLZ3wicH, `xxx`, 0.5 SOL, daily stop 1.0, stopped at -2.0 SOL in all or
  if negative after 20 trades) and `rugsnipe-long-45j` (45JhwE8F, `vvv`, 0.25 SOL, daily stop 0.5, -1.0 SOL), their buys of 0.1+ SOL,
  all coins, tp 3x / 420 s / stall 240; and ooo at tp 5x / 600 s** (the deep test on a fresh Helius key, Nov 28 evening,
  `analysis/research/2026-11-27/deep_box/`: HLZ3wicH +21.4% a copy on 100, 4 of 4; 45JhwE8F +5.0% on 411, 3 of 4; ooo's exit search
  A for the second time; the owner set the stakes). The 20 units skip each other's coins.
  **Since Nov 28 night: kkk (CNQQuavw) at 0.5 SOL a copy, daily stop 1.0** (the owner: "raise kkk", before its first live trade, on
  the tape check: +15.5% a copy on 95, +11.3% without the best 2%, up 8 of 8 days; its stop rule -2.0 SOL in all).
  **Since Nov 28 evening: jjj (6K5GCZem) at tp 3x / 300 s / sell pressure 10/120 / stall 60 / behind its sale within 60 s, its buys
  of 1.0+ SOL, and kkk (CNQQuavw) at 180 s** (the Nov 27 deep test's verdicts for them, missed at their start, found on the owner's
  "check for the other too"; following a wallet's quick sale is worse for every other unit; `analysis/research/2026-11-27/deep_box/`
  README, Nov 28).
  **Since Nov 28 afternoon: 7ESujFzt's unit (`zzz`, `rugsnipe-long-7es`) is stopped and disabled, minutes after its start, before any trade**
  (the owner: "ok remove zzz no?", after the confidence review: the thinnest of the three new passes, 45 copies, a -16.4% block, only its
  SOL coins win; retest it in about a week). Before that:
  **Since Nov 28 (UTC): unit 18, `rugsnipe-long-7es` (7ESujFzt, `zzz`), 0.25 SOL, all its coins of 0.5+ SOL, tp 3x / 180 s / stall 240,
  daily stop 0.5, the same stop rule** (`config/long-7es.live.example.toml`; the deep test of the Nov 28 screen: PASS, +13.0% a copy on 45,
  3 of 4, its SOL coins carry it; the exit search's one change, 180 s; 8x1q3VeN FAIL, 2 of 4 blocks; HTYho9io loses -237 SOL itself;
  the Helius key ran out of credits on Nov 28; CCDvgAh1, HLZ3wicH, 45JhwE8F, 6xJwQ5m9 undecided: the public node gave wrong histories, wallet 4 read -177.69 SOL in 10 days against Helius's +267.36; retest on Helius). The 18 units skip each other's coins.
  **Since Nov 28 (UTC): units 16 and 17, `rugsnipe-long-cnq` (CNQQuavw, `kkk`, its buys of 1.0+ SOL) and `rugsnipe-long-wik`
  (wik1TBPz, `lll`), 0.25 SOL, all their coins, tp 3x / 420 s / stall 240, daily stop 0.5, stopped at -1.0 SOL in all or if negative
  after 20 trades** (`analysis/research/2026-11-27/deep_box/`: the full deep test with rules fixed before; 2 of 10 candidates pass).
  **Since Nov 27 night: 3SiQo8MJ's unit (`ppp`, `rugsnipe-long-3si`) and E2XwSeqe's unit (`ddd`, `rugsnipe-long-e2x`) are stopped and
  disabled** (the owner, after the review of all units: ppp 45 real -1.1261 SOL, about -8% a copy, its 14-day edge +0.8% a copy without
  the best 2% and flat in its last two blocks, its stop rule -1.5 SOL or ~50 trades nearly met; ddd 21 real -0.7979 SOL, about -9% a
  copy, its 14-day edge +0.7% without the best 2%). `pnl` keeps their records.
  **Since Nov 27 evening: CqCAzte8's unit (`www`) is stopped and disabled again** (the owner: "lets jsut remove it": back on for
  a few hours at 0.5 SOL, 5 real -1.1226 SOL, 88 in all -1.7875 SOL; on chain the wallet lost on all 5 itself, -2% to -26%, selling
  in 31-84 s, our exit -26% to -69%; the daily stop held it at 1.0; `analysis/research/2026-11-27/stopped/README.md`). Before that:
  **Since Nov 27: CqCAzte8's unit (`www`) is back on, at 0.5 SOL (the owner; 0.25 briefly), its buys of 0.1+ SOL, its SOL coins on the standard exit
  (`sol_exits = false`), daily stop 1.0** (the owner, after `analysis/research/2026-11-27/stopped/`: live -1.6% a copy on 83 against the
  backtest's -0.5% on the same days, the wallet's worst; +11.3% a copy on 39 since the stop; the fixed exit +10.5% over 14 days, 3 of
  4 blocks). Judged at 30 trades.
  **Since Nov 27 (the owner: "okk ad 0.25 sol the one you wanted"): unit 15, `rugsnipe-long-6k5` (6K5GCZem, `jjj`), 0.25 SOL, all
  its coins, tp 3x / 420 s / stall 240, daily stop 0.5, a trial judged at 20 trades** (`config/long-6k5.live.example.toml`; PASS thin
  in the tape_screen README, Nov 27 afternoon: blind +10.7% a copy, 3 of 3, but the fixed exit +0.14 SOL without the best 2%).
  **Since Nov 27: ttt (6LwMLkCe) exits at tp 5x, 600 s, sell pressure 10/120, stall 180, and rrr (3XeFcZKS) copies its SOL coins
  too, the same exit** (the owner ran both; `analysis/research/2026-11-27/exits_all/`: every running unit's exit and rule
  searched, 12,960 exits x floor x coin kind x limit, picked walk-forward and scored blind; the live rule held for 9 of 11;
  ttt's blind +16.6% a copy against +8.1%, +9.0% against +1.9% without the best 2%, 3 of 3; rrr's SOL coins +9.9 stakes in
  14 days, 3 of 4, agreeing with Nov 26; following its sale worse for 10 of 11, smaller buys lose for every unit).
  **Since Nov 27: E5CLHHz6's unit `rugsnipe-long-e5c` (`fff`) is stopped and disabled** (the owner: "just remove it": 6 real,
  all lost, -1.3650 SOL on the morning of Nov 27, the daily stop passed with 2 open; live = the backtest on the same six,
  -45.5% against -45.3% a copy: the bot followed its rules; the wallet sold in 3-48 s on 4 of 6 and lost -0.69 SOL itself on
  them, -1.61 SOL over 11 days). `pnl` keeps its record under `fff`.
  **Since Nov 26: 3SiQo8MJ's unit (`ppp`) at 0.25 SOL a copy** (the owner's call: 10 real, -0.9153 SOL; the wallet itself lost on
  those coins, -25% against our -18%, and our replay of its buys since Nov 25 is -3.2% a copy; stop it at -1.5 SOL in all).
  **Since Nov 26 (the owner: "do whaatever you have to do", 0.5 SOL): units 12 and 13, `rugsnipe-long-e2x` (E2XwSeqe, `ddd`) and
  `rugsnipe-long-e5c` (E5CLHHz6, `fff`), all their coins, tp 3x, 420 s, stall 240, no sell pressure** (`config/long-e2x.live.example.toml`,
  `long-e5c`; the deep check in the tape_screen README, Nov 26: E2XwSeqe +8.2% a copy with the fixed exit, 3 of 4, blind +13.7%;
  E5CLHHz6 +12.5%, 3 of 4, blind +13.5% 3 of 3). The thirteen units (two stopped) skip each other's coins. `sss 20 0.25`
  screens buys of 0.25+ SOL (the default floor stays 0.5).
  **Since Nov 27 (the owner: "go", 0.5 SOL): unit 14, `rugsnipe-long-2gj` (2GJUPUrk, `hhh`), all its coins, tp 3x, 420 s, stall 240**
  (`config/long-2gj.live.example.toml`; PASS on few buys, 36 in 14 days: the fixed exit +16.5% a copy, 3 of 4; own +1.45 SOL).
  **Since Nov 26: smaller buys copied where they replay well** (the owner: "if it is profitable allow it";
  `analysis/research/2026-11-26/small_buys/`): `ppp` (3SiQo8MJ) `min_sol = 0.1` (its 0.1-0.25 SOL buys +10.6% a copy on 168,
  both halves positive), `yyy` (6nNzEg86) `min_sol = 0.25` (its 0.25-0.5 SOL buys +23.2% on 51, one block carrying it). Every
  other unit's smaller buys replayed flat or negative: their floors stay.
  **Since Nov 30 evening: 45JhwE8F's unit (`vvv`, `rugsnipe-long-45j`) is stopped and disabled** (QUIET: 1 live trade in 2 days,
  -0.1752 SOL; on the tape its last trade was Nov 29 01:00 UTC hour, none for 43 hours; the unit review now stops a wallet with no
  buy on the tape for 2+ days). `pnl` keeps its record.
  **Since Nov 30 (the owner: "build JAmx at 0.5"): unit 24, `rugsnipe-long-jam` (JAmx4Wsh, `jam`), 0.5 SOL, its buys of 0.5+ SOL, all coins,
  tp 4x / 420 s / stall 240, max_premium 0.25, daily stop 1.0, stopped at -2.0 SOL in all, judged at 40 trades** (`config/long-jam.live.example.toml`;
  the first `sss all`: the tape verdict PASS, +7.4% a copy on 299, 4 of 4 blocks; its exit search x2 B tp 4x, x4 B limit 1.25x). The 24 units
  skip each other's coins. **And `sss all` / `sss match` end with THE RUNNING UNITS' REVIEW** (the owner: "should we exclude any? do that
  too everytime"): each running unit STOP / CUT / WATCH / KEEP by rules fixed Nov 30 in s1_screen.py (live money first, the tape second).
  **Since Nov 30: hhh's SOL coins (all of its copies so far) on their own exit, tp 1.5x / 600 s / sell pressure 10/120 / no stall**
  (`sol_exits`; `sss grid` on the tape, x4: +1.11 stakes blind against -0.00, 3 of 3; its edge on the last three blocks near zero,
  judged at 20 trades). kkk's grid kept its exit and rule (C / C: +18.6% a copy on 116, 4 of 4 blocks).
  **Since Nov 30: 6HpWkb1D's unit (`nnn`) at 0.5 SOL a copy, daily stop 1.0, stopped at -2.0 SOL in all** (the owner: "nnn is doing
  well, raise to 0.5": 13 real +0.7104 SOL at 0.25, about +22% a copy against the tape's +16.5%, every exit by its rules; its three
  best trades +1.34 SOL, the other ten -0.63).
  **Since Nov 30: 2AAyebZF's unit (`mmm`, `rugsnipe-long-2aa`) is stopped and disabled, and 2GJUPUrk's (`hhh`) is at 0.25 SOL, daily stop
  0.5, with the trial stop rule** (mmm: 8 real -0.5112 SOL, 1 won; the wallet sold in 4-30 s at +23% to +51% on coins where our
  60-90 s exit lost -2% to -36%, the bbb / eee pattern; hhh: 10 real -0.3620 SOL, the wallet itself losing on 4 of the 5 coins it sold).
  **Since Nov 30: wallet 4's unit (`qqq`) has no daily stop** (`daily_stop_sol = 100`, in effect off; the owner: "remove the stop loss
  it can recover", after it held qqq from 02:53 UTC at -2.01 SOL on 10 trades, wallet 4 itself losing on 7 of 9; 0 would stop every buy).
  **Since Dec 1 (UTC, morning; the owner: "BUILD IT LIVE, now no paper"): the hybrid exit, live** on qqq, rrr, uuu, yyy, iii, kkk
  (`/etc/rugsnipe/hybrid-units`, `config/hybrid-units.live`; not xxx, ttt, hhh): the helper `rugsnipe-hybrid` (`deploy/bin/`, run by
  /opt/rugsnipe/rvenv, model `/var/lib/rugsnipe-hybrid/model.pkl` from `analysis/research/2026-11-30/features/d5_train.py`) reads the tape
  live and, while a copy is under 2x our fill, puts SELL/<coin> in the unit's folder when the run-or-dump model says dump (P(dump) -
  P(run) > 0.65); the unit sells it at once, reason `hybrid` (new code, docs/20 §3). Its test: half 2 +5.4% a copy against +2.7%,
  walk-forward 8 of 8 days, it holds at 1-4 slots of delay (`sss paths hybrid`). `/var/lib/rugsnipe-hybrid/OFF` = log only; its log:
  `sudo journalctl -u rugsnipe-hybrid`.
  **Since Dec 1 (UTC, ~02:20): every running unit's stake halved** (the owner, after -5 SOL in a day: qqq, rrr, uuu, iii 1.0 -> 0.5
  SOL, daily stops 2.0 -> 1.0, qqq's stays off; ttt, yyy, kkk, xxx, nnn 0.5 -> 0.25, daily stops 1.0 -> 0.5; hhh stays 0.25) until the
  exit work (`analysis/research/2026-11-30/features/`, `sss paths`) or a pick rule is proven. **6HpWkb1D's unit (`nnn`) stopped and
  disabled with a KILL file** (20 real, -0.8514 SOL, its last 9 lost, the wallet itself losing on them; the Nov 30 review rule: 20+
  trades negative at 0.25 = STOP), and **45JhwE8F's (`vvv`) disabled at last** (its Nov 30 stop had not gone in; its wallet empty since
  Nov 29, no trade lost). Running: qqq, rrr, ttt, yyy, uuu, iii, hhh, kkk, xxx. **No new wallets for now**: the 14 stopped trials
  cost -9.58 SOL before nnn; the morning pick failed on days it never saw (`analysis/research/2026-12-01/pick/`).
  **Since Dec 1 (UTC, late morning): HLZ3wicH's unit (`xxx`, `rugsnipe-long-hlz`) is stopped and disabled** (the owner, on the
  recommendation: 17 real -0.1934 SOL, its last 8 -1.58 SOL, the wallet itself losing on its own coins, -36% / -14% / -44% / -13% on
  Dec 1's; not on the hybrid; its trial rule was 3 trades away). Running: qqq, rrr, ttt, yyy, uuu, iii, hhh, kkk.
  **The hybrid went live Dec 1 09:49 UTC** (11:49 box time); the helper's price fetch was refused at start (Jupiter 429) and
  valued SOL coins only until `e4257db` (09:58 UTC: retries, the tape's 150 commonest quote tokens, 139 of 149 priced).
  **Since Dec 1: `sss` is ONE pipeline** (`analysis/research/2026-12-01/sss/`; the owner: "so we dont have many sss"): the
  wallets over the whole tape, our copy at the end of its slot, the run-or-dump model walk-forward by day on paths built by the
  live helper's own code (`hyb_tape.py`), the exit searched WITH the model and no hold timer (model threshold x cap x tp x
  trail, 30 min cap), the wallets and each running unit judged on the second half; it saves a retrained live model
  (`/var/lib/rugsnipe-screen/sss/hybrid_model.pkl`, installed by hand). `sss` and `sss show` only; the 12 old modes are gone
  from the command. Run it every 3-4 days (the model goes stale). **Its first run (Dec 1, README there): the exit with the
  model -2.0% a copy on unseen days against the standard's -12.4 (no timer adds only ~0.2: the live setup kept); the top 5
  wallets of the first half +6.2% on the second against -2.2 at random; `sss enter` (wait, then enter) no.** **Since Dec 1
  12:01 UTC the helper runs sss's retrained model** (70,738 copies, cuts under 3.0x at 0.65; the old one kept as
  `/var/lib/rugsnipe-hybrid/model.old.pkl`). **Since Dec 1 ~12:30 UTC the tape recorder flushes every message**
  (`df98b71`; its 64 KB buffer reached the disk every 4-6 s, so the helper's first four SELLs were 1.8-9.0 s behind the
  chain; after the fix the tape's newest trade read 0-1 s old).
  **Since Dec 1 afternoon (the owner: "NOT MY CALL, YOUR CALL ... adjust the portfolio"): two 0.25 SOL trials, units 25 and 26,
  `rugsnipe-long-2ks` (2ksQ77e9, `w2k`) and `rugsnipe-long-78o` (78omi7Bp, `w78`)**, every buy of 0.5+ SOL, any coin, the
  standard exit with the hybrid on it, daily stop 0.5, stopped at -1.0 SOL in all or if negative after 20 trades (sss README:
  2ksQ77e9 up in both halves of both Dec 1 runs, 78omi7Bp in the wider second run and among the old screen's best). **And the
  hybrid on every running unit** (ttt and hhh added: the 29,000-copy blind test, -1.8% a copy against the standard's -10.9;
  the per-unit samples too small to tell units apart). qqq checked the same day: it follows its rules; wallet 4 itself lost
  on most of its Dec 1 coins and made few 1.3+ SOL buys after 06:43 UTC. Stakes stay halved; judged again on ~Dec 4 with
  three days of live hybrid trades. **kkk stays on the hybrid** (the owner: "better to have on em all"; off for minutes on Dec 1 evening: its own exit beat it in both
  halves of both sss runs, run 2 +17.7 | +8.1 % a copy against +10.3 | +5.7; the other units are mixed, one half each way, or
  better with it; `080e82e`'s message says "every other unit equal or better", which is wrong for hhh, iii and ttt). The 26 units skip each other's coins (config.rs test: every config lists the other 25).
  **Since Dec 1 15:41 UTC the hybrid runs only where it helped each unit's REAL trades** (sss section 8, the third Dec 1 run, checked
  trade by trade with `analysis/research/2026-12-01/sss/trades.py`: on qqq it would have sold ringsy1T, B9mJvhSC, GrAViTyL and
  6oC9Ka6A in their first seconds, coins that went on to 3.2-8.7x our fill;
  every real trade on the scored days replayed with the hybrid as it runs now and each day's walk-forward model; all units
  +16.40 SOL live against +16.20 with it, 303 trades): on rrr (+1.59 -> +3.59), uuu (+1.44 -> +4.73), hhh (-0.26 -> +0.47), yyy
  (even) and the trials w2k, w78; OFF on qqq (+11.58 -> +6.57 on 99: it cut wallet 4's runners), iii (+0.53 -> -0.05), ttt (+0.34
  -> -0.13), kkk (+1.38 -> +1.23). The same run's method check was weaker: the top 5 / 10 / 20 of the first half +1.8 / +0.1 /
  +0.6 % a copy on the second (without the best 2% -4.1 / -4.7 / -3.6) against about -2.0 at random.
  **Since Dec 3 (UTC, ~00:30): `sss units`** (the owner: "why dont we directly only get the coins the wallets we copy? ... forget about
  the model, just as it is"; `analysis/research/2026-12-01/sss/units.py`): the running units' wallets' coins only, every trade raw, no model,
  then search / best / table / what / land on them, sell pressure working. **rrr: hybrid off, no take profit, 1790 s, stall 240, sell
  pressure [10, 120, 30], its sale followed under 1.5x at any time (`follow_early_s = [0, 1790]`), 0.25 SOL, daily stop 0.5** (its real
  trades: picked on the first 22, -0.16 SOL on the last 22 against the live -1.50; the tape slice's pick +2.62 against +0.81; `sss live`:
  16 trades -1.76 SOL, NOT NORMAL, the wallet now selling in a median 25 s). **t98: hybrid off, tp 4x, 300 s, stall 240, no trail** (the
  tape: +0.93 on the second half against -0.21 without the model and +0.29 with it in the run before; the third test in a row to pick
  tp 4x / 300 s / stall). Every other unit kept: the no-model pick lost on the unseen half to the hybrid live exit for rst (-5.22 against
  +2.48), rgk (+7.99 against +14.43), te8, t7k, rcz; qqq's real trades -3.25 against +2.32. qqq's replay now sells on the same rule as
  the bot on 99 of 125 at the same second, but the tape values its sale a slot later: its sell-pressure exits -3.64 SOL on the tape
  against +1.20 at the bot's own moments (the tape is pessimistic on fast-dump exits).
  **Since Dec 4 morning (`sss units` with the stop loss, and the pass rule on the running bots):** **t7k** on its own coins' best exit,
  trail [1.5, 0.4], its early sale followed (30-290 s, under 1.5x), **stop 0.8** (+2.41 | +1.66 SOL, +1.08 | +1.03 without its best
  copies, against the old exit's +1.16 | +1.95 and -0.17 | +1.32: it held HZAL1Ze7 down to 0.29x); **rgk and rst stopped and disabled**
  with KILL files (+3.4% / +3.1% of the stake a copy on the unseen half, under the new +5% rule; live -0.86 / -0.78 SOL on 14 / 20
  since the start). The pass rule on the running bots: rrr and kkk PASS; qqq fails one thin half (kept: +12.9 SOL real on 126); ttt,
  t98, tgj fail (too few copies), to be replaced by `sss find`'s PASS wallets; rbf has no first half yet.
  **Since Dec 4 (the owner: "add these 4 and remove who we need to remove"): the first units of THE FIXED SETUP's part B.**
  `sss find new`: 1,219 candidates from `sss rich` tested on their raw coins, 61 PASS. Four new units, 0.25 SOL, ONE open, join_others
  off, daily stop 0.5, each on exactly its passed setup (half 1 | unseen half 2, SOL, one copy at a time): **`fe3`** `rugsnipe-long-e3e`
  (E3EaNHA7) buys of 1+ SOL, both coin kinds, cap 1.1x, tp 4x, trail [3.0, 0.4], no timer, sell pressure [5, 120, 30], its early sale
  followed (30-290 s, under 1.5x), stop 0.8 (+6.64 | +4.95, max drawdown -0.75); **`f5y`** `-5y5` (5Y5nsbGf) 1+ SOL, both, cap 1.1x, no tp,
  600 s, stall 180, pressure [5, 120, 30], its sale always followed, no stop (+8.98 | +2.96, dd -0.21); **`f39`** `-39c` (39Ca2AfR)
  0.5+ SOL, SOL coins only, cap 1.5x, tp 5x, 600 s, pressure [10, 120, 30], its sale followed within 60 s at any price
  (`follow_early_s = [0, 60]`, below 99), stop 0.5 (+4.68 | +3.08, dd -0.87); **`f6d`** `-6dq` (6DQAGJT7) 0.5+ SOL, both, cap 1.5x, no
  tp, no timer, stall 240, pressure [5, 120, 30], its early sale followed, stop 0.8 (+3.79 | +1.75, dd -0.59). **ttt, t98, tgj and t7k
  stopped and disabled with KILL files** (the first three fail the pass rule; t7k: the owner, 0 trades on its new exit). Running: qqq,
  rrr, kkk, rbf, fe3, f5y, f39, f6d. The 51 units skip each other's coins (config.rs test: every config lists the other 50).
  **Since Dec 4: rbf (BfHei4cK, `rugsnipe-long-bfh`) stopped and disabled with a KILL file** (the owner: "remove rbf": 0 trades since
  its start on Dec 2 night, never judged by the pass rule, no first half on the tape). Running: qqq, rrr, kkk, fe3, f5y, f39, f6d.
  **Since Dec 4 evening (the owner: "lets remove everyone and only keep qqq, the og, and add live the top 20"): rrr, kkk, fe3, f5y, f39,
  f6d stopped and disabled with KILL files; 20 PICK SLOTS `rugsnipe-long-p01` .. `-p20` (check commands `p01` .. `p20`), the top 20 of
  `sss pick` (`pick.py`), all on ONE fixed exit chosen by `sss find rolling`** (`rolling.py`, `rollrank.py`; the forward tests had shown
  the per-wallet setup search fits luck: +1.56 SOL a wallet where picked, about 0 on unseen days, and qqq itself would fail it): no setup
  fitted to any wallet, each day the wallets ranked on the days before only, the top N scored that day; 9 unseen days, Nov 25 - Dec 3;
  wallets at random lost every day (-0.27 to -0.37 SOL a wallet a day). The exit, from the middle of the block that held (take profit
  1.5x at 60 / 120 s, and 300 s / no timer only with sell pressure; 2x+ weaker): **take profit 1.5x the price its buy left, out at 120 s,
  sell pressure [5, 60, 30], no trail / stall / stop / its sale; its buys of 0.5+ SOL, SOL and token coins, our price at most 1.5x its;
  0.25 SOL, one open, daily stop 0.5** (top 20 by days up: +24.34 SOL, up 9 of 9 days, re-ranked daily; kept 3 days +16.86, 8 of 9; kept 7
  days +7.30, 6 of 9: **the list is re-ranked every ~3 days**). Not proven live; the "one shared exit" of the Never again list was an
  untested exit put on every bot, this one is the thing the rolling test measured. Running: qqq, p01 .. p20.
  **Since Dec 3 evening: the 20 slots at take profit 1.3x** (the rest unchanged: 120 s, sell pressure [5, 60, 30]; the owner: "have we
  tested 1.3 and 1.4x? ... 1.25?"). `sss find rolling` with take profit 1.1-3x, and the round trip charged in full at 0.25 SOL (0.0064 SOL;
  the copies are valued at 0.5 and scaled, which had halved it and flattered every number above, `c9d889c`): top 20 by days up, the list
  kept 3 days, 9 unseen days: 1.1x +22.36, 1.15x +19.81, 1.2x +17.24, 1.25x +15.17, **1.3x +20.00 (8 of 9; kept 1 day +20.54, 9 of 9;
  kept 7 +14.88, 8 of 9)**, 1.4x +11.20, 1.5x +2.59 (6 of 9), 2x+ negative (all with pressure). 1.1-1.3x is one plateau; 1.3x from it for
  the room a bigger win leaves for live latency and fees (+0.075 SOL gross a win against 1.1x's +0.025).
  **Dec 3 evening: the slots re-picked on the exit they trade** (`sss pick 20 t1.3/120+p`; the list had been ranked on 1.5x; the owner:
  "dont stop anything because live was negative ... but if there are duplicates okay do it or any other reason valable"). p03 and p04
  bought the same two coins in the same second (one trader with p01: the units skip a coin only once the other has written it down):
  **p01 and p04 stopped**, p03 (2aawnyky, the highest of the three on 1.3x) kept. Out of the 1.3x top 30: p08, p10, p11, p12, p13, p15,
  p16, p18, p20. New, after `sss recent 24`: **p08 CeeGmyyo, p10 79CPi7ug, p11 H9TMtTxB (+5.66, +0.15 without its best 5), p12 AGM38jsL
  (21% sold within 10 s), p13 5pUgxQGg (about 79 copies a day), p15 G2oZrd1k, p16 2T5NgDDi**; failed: EXyRocWQ (50% within 10 s),
  2pLugeBD (a twin of p09: the same coins at the same times); left out: EgYa22bN (p14's twin), 3XeFcZKS (38%). **p18 and p20 stopped**,
  no candidate left (#23 and below about +0.00 without their best 5). A swapped slot's old trades moved to `closed-MMDDHHMM.jsonl`.
  Running: qqq, p02, p03, p05 .. p17, p19 (16 slots).
  **Dec 3 night (Dec 4 ~01:00 box time): the slots at take profit 1.2x** (the owner on p02: "something is wrong check": with tp 1.3x
  of ITS price and our price allowed up to 1.5x its, 20 of the slots' 66 buys of the evening filled at 1.3x+ its price and sold at once,
  -0.09 SOL net; 28 buys refused at the cap, -0.02). `sss find rolling` with the reach fix (`cb1a4c5`) and the cap / own-price variants
  (`ab7d0cc`), top 20 by days up kept 3 days: tp from OUR price -4.35 (holding an expensive entry for +30% loses), caps 1.1 / 1.2 / 1.25x
  +11.13 / +11.59 / +13.29 against the running +13.54 (no gain: kept the 1.5x cap); and take profit 1.1x +22.76 (9 of 9), 1.15x +18.95,
  **1.2x +18.91 (8 of 9; +17.24 the run before)**, 1.25x +14.06, 1.3x +13.54 (6 of 9; +20.00 the run before, the one that moved), 1.4x
  +10.43, 1.5x -9.49. 1.2x from the 1.1-1.25x block that held in both runs, with twice 1.1x's margin over the 0.0064 SOL round trip.
  **Dec 4 early (box time ~02:00): the slots cut to the top of the ranking, 7 wallets the bot can see** (the owner: "shouldnt we now
  enter the top 10?"). `sss find rolling scale` (`scale.py`, t1.2/120+p, ranked on the days before each of 9 unseen days): the band
  1-10 +0.16 SOL a wallet a day, 9 of 9 days up (+0.21 ranked without the best 5); 11-20 about 0; 21-50 -0.04, 51-100 -0.08, every band
  under it negative 0 of 9 days; at random -0.31: the edge is in the top 10 only, copying hundreds would lose. `sss exec` (`execaudit.py`):
  our buys land in its slot or the next (71 of 73), at 1.000x the tests' entry (median); our sales land 1-2 slots before the tests' fill
  at +1.4% (median), +0.36 SOL better than the tape; p15 (G2oZrd1k) saw none of its wallet's 18 buys: the bot reacts only when the copied
  wallet SIGNS (engine.rs on_tx), and another key signs G2oZrd1k's. `rugsnipe-signer` (deploy/bin, read-only RPC) on `sss pick 10
  t1.2/120+p`'s list: INVISIBLE (0 signed of its last 12 pump.fun transactions) CE44oKS3 (p05), 4EsYuWFZ, 7Dv2Lpxm, yMBRVpuV (twins),
  G2oZrd1k, nearly 9bmZBYi4 (1 of 12); its PART readings count transactions that only mention the wallet (CeeGmyyo 4 of 12, yet p08 saw
  4 of 4 of its buys): trust 0 of N, and `sss exec`'s funnel for running wallets. EvBjVjzD quiet 24 h. Kept: **p02 6DQAGJT7, p03 5q72uEZW
  (swapped in: the trio's highest on 1.2x, signs 11 of 12), p06 CH2iH2W9, p07 5ZuV8eqk, p08 CeeGmyyo, p09 BNnN2Mqf, p14 5Y5nsbGf** (EgYa22bN,
  #1, is its twin and its signer could not be read). **Stopped:** p05 (invisible), p10, p11, p12, p13, p16, p17, p19 (outside the top 20 on
  1.2x: ranks 21+ lose). p15 stopped before (invisible). Running: qqq and 7 slots.
  **Dec 4 (box time ~03:00): relayed buys copied (`a5111e8`), and p05 (CE44oKS3) and p15 (G2oZrd1k) back** (the owner: "do it now",
  on "unlock the invisible top wallets"). The bot now reads any transaction in which the copied wallet is a key and keeps the curve's
  trade events naming it as the user (pump.fun needs that user's signature): a wallet trading through a service that signs first is
  copied like one that signs its own (docs/20 §3; engine test `a_buy_a_trading_service_signs_for_the_wallet_is_copied`). Back in their
  slots: CE44oKS3 (#5 on 1.2x) and G2oZrd1k (#12, +4.08 on 395 copies, +3.67 without its best 5, 11 of 13 days up: the 10th distinct
  trader once twins and the trio count once). Not added: EgYa22bN (#1, 5Y5nsbGf's twin), 4EsYuWFZ (#7, 50% sold within 10 s on Dec 3),
  9bmZBYi4 / 7Dv2Lpxm / yMBRVpuV (#14-16). Running: qqq and 9 slots (p02, p03, p05, p06, p07, p08, p09, p14, p15). To check they are
  seen live: `sss exec 3 p15 p05` (no NOT SEEN in the funnel).
  **And p10 = 4EsYuWFZ (#7)** (the owner: "the top 10? as we found is the best?"): ranks 1-10 on 1.2x are 9 different traders (EgYa22bN /
  5Y5nsbGf twins); with 4EsYuWFZ, visible since `a5111e8` and 0% sold within 10 s on its last 3 coins (50% on Dec 3: judged at 20 trades),
  all 9 run, and G2oZrd1k (#12) holds the twin's seat. Running: qqq and 10 slots (p02, p03, p05, p06, p07, p08, p09, p10, p14, p15).
  **Dec 4 morning: the slots' price cap 1.15x (`max_premium = 0.15`, was 0.5)** (the owner on p14: "how does it hit tp and lose"):
  p14 (5Y5nsbGf, 1.5 SOL buys) filled 17 of 17 of its morning copies at 1.28-1.59x its price, over the 1.2x take profit, and sold each
  in its first second (`held 0s`) at -2% to -8%: 15 lost, -0.18 SOL. A buy over the take profit can only pay the round trip. The tests
  had said a lower cap gains nothing (`ab7d0cc`, at 1.3x), but they value that instant sale at the first trade one slot later, often
  higher in a coin's first seconds: they counted these sure losses as small wins. Now a buy that would fill over 1.15x is refused on
  chain (0.0007 SOL) instead.
  **And the take profit from OUR fill (`tp_from_fill = true`): +20% over the price our buy left** (the owner: "why does it simply not count
  20% after we buy ... just fix it"). The 1.2x take profit was over ITS price; with our fill capped at 1.15x its, that left as little
  as +4% for us before fees. Now the target is 1.2x our own fill whatever we paid. The tests had put the from-fill take profit behind
  (`ab7d0cc`, -4.35 at 1.3x) on the same kind valuation of instant sales; `rolling.py` now has the fair pair, both capped at 1.15x
  (`t1.2/120+p|cap1.15` its price, `|cap1.15fill` our fill), for the next `sss find rolling`.
  **That run (Dec 4, 11:20 box time), top 10 by days up, 9 unseen days, 0.25 SOL:** the old setting +14.84 SOL re-ranked daily (9 of 9
  days up) / +19.86 kept 3 days (9 of 9) / +7.89 kept 7 (5 of 9); cap 1.15x with the target over its price +18.63 (8 of 9) / +25.05
  (8 of 9) / +16.33 (8 of 9); **as the slots run, cap 1.15x and +20% over our fill: +13.30 (9 of 9) / +19.63 (9 of 9) / +13.71 (8 of 9)**;
  10 at random -27.83. Kept as it runs: the row over its price sells a copy bought at 1.14x within a second or two, the near-instant
  sale the tests value too kindly. On the box the journal showed the bug as found: p14's #19 / #23 / #26 filled +55.0% / +48.3% / +50.9%
  over its price and were sold at 1.48x / 1.41x / 1.45x in the same second, -6.5% / -4.2% / -3.3%; about 50 such sales cost about
  -0.25 SOL over Dec 3 evening and Dec 4 morning. Engine tests in docs/20 §3 (`fd9ae62`). Frozen: judged on its live trades.
  **Dec 4 afternoon: p15 (G2oZrd1k) stopped** (the owner: "you're sure he's profitable? his wins are so tiny and his losses are far
  bigger"; live 7 trades -0.15 SOL, all out on the 120 s timer, two at -39% / -41%). `sss find slots` THE SHAPE (`a7df352`, the setup as
  it runs: cap 1.15x, take profit over our fill), 13 saved days, in-sample: p15 394 copies, 79% won, average win +0.031 SOL (+12.6%),
  average loss -0.072 (-29%), 59 losses of -30% or worse (15%), +0.0098 SOL a copy = +3.9% of the stake, under THE FIXED SETUP's +5% a
  copy. The other 9: wins larger than losses, -30% losses 0-2 each; but few copies under the cap (p09 2, p02 14, p05 16 in 13 days) and
  win rates of 95-100% that live will not match. Running: qqq and 9 slots (p02, p03, p05, p06, p07, p08, p09, p10, p14).
  **Dec 4 night: `sss find clean` and the slots re-picked on it** (the owner: "you sure you are searching correctly?"). The rolling
  list had come from sss rich's "made money itself" over the WHOLE tape, the test days included; the clean list keeps every copyable
  wallet with 20+ buys of 0.5+ SOL in each half (3,190, of which 1,876 lost money themselves). On it, the slots' exit (cap 1.15x,
  +20% over our fill), 10 unseen days, 0.25 SOL: top 10 by days up +16.04 (10 of 10 days up) re-ranked daily / +21.69 (10 of 10)
  kept 3 days; by SOL without the best 5 +31.72 / +29.82 (9 of 10); 11-20 about 0, 51+ negative every way, at random -0.26 a wallet
  a day: the edge is real and in the top 10 only. Ranking only wallets that made money themselves on the days before LOWERS it
  (+12.52 / +16.78 / +23.99 / +22.26), and the higher the line the worse (>= 50 SOL: top 10 -5.84, top 20 -75.60; up itself on 60%+
  of its days: lower too; `OWNMINS`, `OWNUP` in scale.py): rank on our copies only. `sss exec` on the refused buys (`85e8745`):
  since the cap (Dec 4 11:00 box time) 9 of the slots' 10 buys were refused on chain; of 30 refused buys in 24 h the test refused
  28 too (its entry, the end of its slot, already over 1.15x): the test is honest, the slots picked on the old exit simply have few
  copies under the cap (p09's BNnN2Mqf: 22 of its 28 buys over it). The 2 the test bought were CeeGmyyo's first buys of new coins
  (snipers in the next slot). The fix held on the 4 trades closed since (0 instant, 0 take-profit losses). The clean top 10 is ~5
  traders: EgYa22bN / 5Y5nsbGf twins, CeeGmyyo, HLcCr92d / C5NxRo1W / Gp6opo73 (one trader), 3GzBLpxT (= BNnN2Mqf, 2pLugeBD), the
  trio BRVfmx2r / 2aawnyky / 5q72uEZW (5q72uEZW 38% sold within 10 s: fails). **Slots now: p14 5Y5nsbGf, p08 CeeGmyyo, p09
  3GzBLpxT, p02 HLcCr92d, p03 2McpFbHb (#11); p05, p06, p07, p10 stopped** (outside the clean top 20 or, p06, #16 with 25% fast).
  **Then (the owner: "we don't even have 10 wallets and you're saying these are the ones that make money"): the bands had counted
  twins and trios as separate wallets.** `sss find clean dedup` (`DEDUP=1` scale.py: each day a likely twin of a wallet above it
  dropped, on the days before only): the top 10 DIFFERENT traders +12.69 (10 of 10 days up) / +18.69 (10 of 10) by days up, re-ranked
  daily / kept 3 days; +30.47 / +26.93 (9 of 10) by SOL without the best 5; 11-20 about 0 (+0.69 / -2.60) or +7.08 / +3.62 (8 of 10);
  51+ negative: the twins added 10-20%, the edge holds for 10 traders. **So 10 slots, the first 10 different traders that pass the
  checklist:** p14 5Y5nsbGf, p08 CeeGmyyo, p02 HLcCr92d, p09 3GzBLpxT, p03 2McpFbHb, **p05 ApRnQN2H, p07 FczAVrSD, p06 CH2iH2W9 (back),
  p10 HqBs3RVM, p11 CyaE1Vxv** (EXyRocWQ quiet, 7q5MVnzD 36% and the trio 38% sold within 10 s: left out). `sss pick` marks likely twins
  and counts DISTINCT TRADERS; `RANK=wo5` ranks by SOL without the best 5.
  **Dec 4 evening: the slots' edge is in the wallet's own slot, which we lose** (the owner: "find the solution ... we found edge with
  the top 10"). Live, the 10 slots' wallets sent 17 copies in 3 hours and 15 were refused by the 1.15x cap. `sss find clean land`
  (`8130df4`, rolling.py `landed()`: our buy priced where it lands, the next slot that trades; land1 = after its first trade,
  landslot = after its last), the top 10 traders each once, 10 unseen days, 0.25 SOL: by days up +2.15 (4 of 10 days up) / +0.32
  (3 of 10) at land1 and +0.51 / -1.86 at landslot, against +12.69 / +18.69 at the end of its slot; by SOL without the best 5
  +12.04 / +9.50 (6 of 10) and +5.07 / +3.61. `sss find clean landall` (`45c8798`, `landrank.py`): wallet 4's exit, the standard,
  the trail and the 1.2x / 1.5x / 2x quick exits, cap 1.15 / 1.5x, all / token / SOL coins, at the landing price: NONE positive in
  all eight cells (the slots' own line the least bad; wallet 4's exit on other wallets' token coins -4 to -10): no wallet list and
  no exit pays a slot late. The test's entry (the end of its slot) is a price the bot gets only when its buy lands in the wallet's
  slot: 3 of 9 in `sss exec` (it SEES the buy in its slot every time and sends in 4-10 ms; the path to the leader is what is late).
  **New code (not yet on the box): a buy goes through several senders as ONE transaction** (docs/20 section 3; `buy_senders` may
  name several), to land more buys in its slot; judged by `sss exec`'s "landed in its slot" and the refused count. The slots are
  left as they are until then (a refusal costs 0.0007 SOL). Not done: qqq to 1.0 SOL (proposed and reverted, `6e90696`).
  The baseline (`sss exec 48`, every unit): our buys landed in its slot 26, a slot later 27, two later 2; on the box only nozomi
  was enabled. **The slots' `buy_senders = ["nozomi", "helius_swqos"]`** (Helius Sender's staked path, 5,000 lamports, the box's
  `/etc/rugsnipe/rugsnipe.toml` `helius_swqos` enabled; jito needs the TLS relay, astralane / blockrazor keys). qqq's 44 NOT SEEN
  in that audit are buys the audit could not value ("its ? SOL": a quote token without a price), not misses of the slots.
  **Live since Dec 4 ~19:00 box time on the 10 slots** (the new binary; start line `buy senders ["helius_swqos", "nozomi"]`; qqq
  too since the same evening, the owner: "it might not trade at all, lets apply to all wallets"). The box has no Helius key: the hot config's `helius`
  key name was blanked (`key = ""`), so `helius_swqos` goes keyless, one send a second (the first start failed on `api key
  "HELIUS_KEY" not in the api-keys credential`; `/etc/rugsnipe/rugsnipe.toml.bak-*` is the file before).
  **Dec 4 night: cap, take profit and ranking at the landing price** (the owner: "raise the cap ... tp 1.25 ... adjust tp by what
  we paid"). `sss find clean landcap` (`d0671fc`): take profit 1.2 / 1.25 / 1.3 / 1.5x over our fill and the adjusting take profit
  (1.2 + K x what we paid over its price, at most M) x cap 1.15 / 1.2 / 1.25 / 1.3x, top 10 traders each once, 10 unseen days: none
  positive in all eight cells; a cap over 1.15x worse everywhere (cap 1.2x, tp 1.25x: -12 to +3); the take profit hardly matters
  (the adjusting one best in two cells, worse in others: luck among 32). What holds is the RANKING: by SOL without the best 5 the
  slots' setting is positive in all four cells (+12.04 / +9.50 land1, +5.07 / +3.61 landslot; 3-6 of 10 days up), by days up about 0.
  The first 2 h of the two relays: 9 buys, 9 refused, 4 at +0 and 5 at +1; `sss exec 2`: of 16 refused, the test refused 13 too
  (over the cap at the end of its slot: not copies the test counts), 3 it bought (p09). **Slots re-picked on `RANK=wo5 sss pick 20
  't1.2/120+p|cap1.15fill|land1' clean`, the checklist, and +5% of the stake a copy:** p02 B8CakvM6 (#1, GPe7LHTt its twin), p03
  5pUgxQGg (#3), p05 ApRnQN2H (#18, kept), p06 GbPLPQEz (#9, 1JhhioaT its twin), p07 CJgQ5tQg (#12), p08 FzVQSzj8 (#13), p09
  BzpJ3CZd (#15); **p10, p11, p14 stopped**. Left out: HLcCr92d / C5NxRo1W / Gp6opo73 (2 coins in 24 h), G2oZrd1k and BJN3k9YV (+1.6%
  a copy), 8eGqytw6 / 7q5MVnzD (36% sold within 10 s), ATDYz66f / EdeuunKv (quiet), 3XeFcZKS (+3.3%), CoSBdHyB (+2.5%).
  **Dec 4 evening, the checklist on the 20 (`sss recent 24`):** p13 (4EsYuWFZ, 50% sold within 10 s) and p17 (3XeFcZKS, 38%) failed, p15
  (EgYa22bN) is a twin of p14 (5Y5nsbGf: the same coins at the same minute): replaced by the reserves that passed, H7CtzZ2s, 8274EUKE,
  9EyPAMyQ. p01 / p03 / p04 (BRVfmx2r, 2aawnyky, 5q72uEZW) are one trader too (kept: the slots skip each other's coins, so only one buys).
  **The coin kinds:** the exit on token coins only lost on the unseen days in every ranking (top 20 by days up -3.55 SOL, 1 of 9 days up;
  SOL coins only +12.63, 7 of 9; all coins +24.34, 9 of 9); `sss find rolling rank` adds the slots' own question (ranked on all coins,
  traded on one kind).
  **Since Dec 3 night: rrr at max_open 1** (`MAXOPEN=1,2,3,5` sss what: 1 coin +1.47 | +3.18 SOL against 2's +1.39 | +3.18, half the
  SOL tied up; for every bot but kkk more coins at once made LESS: rgk +10.23 at 1, +9.4-9.5 at 2-5).
  **Since Dec 3 night: floats NVDAx, USDC and PAID removed and sold** (the owner: "check if any token we hold is losing a lot ... we
  have low sol": plain SOL 0.97 with 8.5 SOL in floats; `UNREACH=reach` sss what, the token coins our bots can buy by the token paid in,
  each unit's live exit, half 1 | half 2 SOL: NVDAx -0.75 | -0.97 on 333 copies, USDC +0.32 | -1.54 on 204, PAID +0.10 | -0.10 on 19;
  kept hSOL +8.78 | +1.52, SPCX -0.50 | +7.60, PUMP +2.22 | +1.99, WBTC +0.88 | +2.32, TTWO +2.02 | -0.18). Floats now WBTC 0.5, PUMP 1.0,
  SPCX 1.0, TTWO 1.5, hSOL 2.0 (`config/float-levels.live`, every config's `floats`). USDC and PAID sold by `float sell`; NVDAx's sale
  was refused by Jupiter (6001) four times, at 50 and 300 bps (`float --slippage`, `7c40690`), and the owner sold it by hand. No unreachable token passes (`UNREACH=1`: positive in
  both halves on 20+ copies; all 1,071 copies -1.52 SOL).
  **Since Dec 3 night: every unit by `sss units`' one-copy-at-a-time test (what.txt), no model anywhere** (the owner: "DO THE TEST ON
  THE REST"; first half | unseen second half, SOL, copies bought): **t7k** its SOL coins of 0.75+ only, max_premium 0.25, its exit
  without the hybrid (+1.16 | +1.95 on 36 | 36, against its live slice -0.44 | -1.06); **t98 back to its old exit without the hybrid** (tp
  none, trail [2.0, 0.4], 1790 s: +0.44 | +0.76 on 10 | 31, one at a time; the tp 4x / 300 s change of an hour before came from the
  all-copies count, which disagreed); **rrr** max_premium 0.25 too (the 1.25x cap picked by both b and c: +1.03 -> +1.38 on half 2);
  **yyy, te8, rcz stopped with KILL files** (no setup positive on the unseen half: yyy best -0.81 on 34, te8 -0.21 on 6 / -1.43 on 98,
  rcz -0.18 on 26); qqq, ttt, kkk, tgj, rbf kept (their live slice and exit positive on the unseen half, or the picks lost). **The
  hybrid helper stopped and disabled**: no unit on it, every unit now runs what was tested.
  **And rst and rgk off the hybrid, on `sss units`' what-to-copy-and-how-to-sell picks** (the owner: no new sss, no model; counted one
  copy at a time as the bot trades): rst its TOKEN coins of 1.3+ SOL, our price at most 1.5x its, no tp / trail / stall / pressure, 120 s,
  its early sale followed (30-290 s, under 1.5x): +3.96 | +3.17 SOL on 319 | 373 bought (+0.0085 SOL a copy on the unseen half, against
  its hybrid live exit's +2.07 on the earlier `sss what`, and +0.0018 a copy over all its copies in the run before); rgk its token coins
  of 0.5+, tp 3x, trail [2.0, 0.3], 420 s, stall 180, sell pressure [5, 30, 30], its sale followed (`follow_its_sell`): +3.46 | +6.59 on
  825 | 821 (+0.0080 a copy against the hybrid's +0.0059 over all its copies in the run before). Not one test: two runs and two measures.
  **Since Dec 3 (UTC, early): `sss what` (what to copy AND how to sell, by SOL, one coin at a time, only coins our routes buy; picked on
  the first half of the tape, judged on the second): rst (STorreSu) buys of 0.75+ SOL, token AND SOL coins, max_premium 0.1, take profit 2x,
  600 s, no trail, the hybrid kept (+10.56 | +5.41 SOL against the live +2.25 | +2.07, 2,000+ copies a half); t7k (7kyv4fyC) its SOL coins
  too, max_premium 0.25 (+1.81 | +1.42 against +1.11 | +0.21, 65 bought in half 2).** Every other unit kept: the pick lost on the unseen
  half, or won by under 0.4 SOL (rrr, yyy); qqq's best pick made +41.5 SOL on half 1 and -11.2 on half 2. `sss best` (each unit's exit
  by SOL on its real trades and its slice) kept every exit too; the hindsight best never repeated.
  **Since Dec 3 night: the rich group's SOL-coin units rgr (Grozoe2L), rbu (BUkpShoE), re2 (E2x1ewwX) stopped, with KILL files** (the owner:
  "they are losing a lot": 47 real -1.37 SOL on their first day, about -12% a copy against the tape's +1-2%, and the tape's edge negative
  without their best 2%: -3.1 / -2.0 / -2.5). **qqq keeps wallet 4's exit**: `sss search` (131,040 exits on the saved copies, no new run)
  picked the hybrid under 1.5x for it on the tape (+10.4% a copy against +2.6 on the second half), but its REAL trades replayed with that
  exit (`trades.py` EXIT=...) made +7.22 SOL against the live +12.57 on 108: the hybrid sold wallet 4's runners in their first seconds, as
  on Dec 1. On the screen's wallets the hybrid is what saves the copies (-0.6% a copy with it, -12.2 without); following the wallet's sale
  lost in every group. No unit's exit changed. **WRONG BASIS (Dec 3): those copies were saved before sss recorded sell pressure, and
  every search read it as never firing (`ca7c551`; the raw tape fires qqq's rule on 6 of its 6 live pressure exits, `sss live`): no sell
  pressure result before the next sss counts; search / best / table / what / land now refuse such copies.**
  **Since Dec 2 night: seven units from `sss rich`** (the owner: "the important is that the wallet by itself makes a lot of money,
  this is how we found qqq"; every wallet ranked by its own realized SOL on the tape, the ones a copy can follow, our copies of it from
  the wide screen; then the checklist `sss recent 24`): `rugsnipe-long-sto` (STorreSu, `rst`, token coins; own +2,341 SOL in 11 days,
  copies +14.8% its token coins), `-gkf` (GKFQoVyW, `rgk`, token; +499, +11.5%), `-czw` (CzwWvTVn, `rcz`, token; +261, +7.6%), and SOL
  coins: `-gro` (Grozoe2L, `rgr`; +1,619, +5.0%), `-buk` (BUkpShoE, `rbu`; +1,675, +3.4%), `-e21` (E2x1ewwX, `re2`; +1,597, +3.4%), `-bfh`
  (BfHei4cK, `rbf`; +398, +29.2% on 54, median buy 14.8 SOL); all 0.25 SOL, one open, the hybrid exit (tp 99x, trail [2.0, 0.4], 1790 s),
  daily stop 0.5, -1.0 SOL each; CCU4M7K2 failed the check (34% sold within 10 s). The rich list's first-slot rule had left out wallet 4
  (59%) and 3XeFcZKS (32%): dropped (`4c74c72`). The 47 units skip each other's coins (config.rs test: every config lists the other 46).
  **Since Dec 2 evening: the token group re-picked by `sss proof wide`** (every wallet, 7,365; token coins our routes can buy, the
  picked exit, picked each day on the days before: top 5 / 10 / 20 +8.0 / +9.0 / +5.7% a copy, +5.2 / +5.1 / +2.3 without the best 2%,
  6 of 8 days; the single-wallet forecast failed the same run, 5 of 12 signs: judge the group) and the checklist (`sss recent 24`):
  units `rugsnipe-long-gij` (GijFWw4o, `tgj`), `-e8b` (E8B7Edi7, `te8`), `-985` (985sqazo, `t98`), `-7ky` (7kyv4fyC, `t7k`), the
  same setup as the token portfolio (0.25 SOL, one open, token coins of 0.5+, the picked exit with the hybrid, join_others off, daily
  stop 0.5, -1.0 SOL each); **tvj, tgu, tdk, t3t stopped** (out of the wide top 20, or no buyable buys in 24 h; GuWqt1S6, Dak1CNLh and
  3oC5pmjN trade as one). Left out of the top 20 by the checklist: Cpx7W5W2 and AG3ngAi7 (40% / 36% sold within 10 s), 8 with nothing
  buyable in 24 h, 3 quiet. The 40 units skip each other's coins (config.rs test: every config lists the other 39).
  **Since Dec 2 afternoon: Bing35WC's unit (`iii`, `rugsnipe-long-bng`) is stopped and disabled** (the owner: "we remove it?": 31 real
  +0.1351 SOL at 0.5, its last 15 -1.23 SOL with 4 won; nearly all SOL coins, the kind `sss proof` shows no pick makes money on;
  the wallet itself sold in 0-2 s on 8 of those 15 while our stall / 420 s exit held: the xxx / nnn / eee pattern).
  **Since Dec 2: `sss wide`** screens every kept wallet in parts that fit the memory (the main run's 70,000-copy cap had left out
  10,558 wallets, the busiest), with the main run's exit; then `sss proof wide` / `sss floats wide` (`analysis/research/2026-12-01/sss/`
  README). New units still pass the checklist below before any deploy.
  **Since Dec 2: the token portfolio cut to four: tvj (VJSDW6S7), tgu (GuWqt1S6), tdk (Dak1CNLh), t3t (3tBPaKKy); wcy, w2x,
  tgr, tcp, tbv, tcm stopped** (the owner: "we are only losing more and more"; `sss recent`: in 12 hours the ten wallets made 22
  buys in our slice, 5 priced in a token our routes reach; `sss proof` on the token coins we can buy, `3dc62c1`: top 5 +10.8% a
  copy, +5.0 without the best 2%, 4 of 6 days, MAKES MONEY; top 10 +2.9 / -0.8 and top 20 +3.8 / -0.5 no; the four running ones
  are four of that top 5; the thinnest pass, 76 copies; judged with the next sss). qqq by day Nov 21 - Dec 2: +7.68 SOL, 7 of 12
  days up (Nov 30 -2.81, Nov 29 +2.99). **`sss floats` (Dec 2): no float added**: DJTu7vi8, ANTBTZQ1, Xsv9hRk1 and NVDAVuiB pass
  on our units' blocked copies (+6.3 / +7.6 / +1.4 / +14.2 without the best 2%, 12-27 copies each) but block mostly stopped or
  trial units' coins; wallet 4's DJT copies -5.2% on 5; every screened wallet's copies in them negative but Xsv9hRk1's (+2.9).
  **Since Dec 1 night: THE TOKEN PORTFOLIO** (the owner: "push your limits"): the top 10 of `sss proof` section 3 (token coins, the
  picked exit), less AmyhpdFR (quiet since Nov 28) and 2xKDETTh (already w2x): 8 new 0.25 SOL units, `rugsnipe-long-guw` (GuWqt1S6,
  `tgu`), `-gr2` (GR2RsM31, `tgr`), `-cpx` (Cpx7W5W2, `tcp`), `-bv6` (Bv6jMTGv, `tbv`), `-cmc` (CMCkuhr8, `tcm`), `-vjs` (VJSDW6S7,
  `tvj`), `-dak` (Dak1CNLh, `tdk`), `-3tb` (3tBPaKKy, `t3t`); with wcy and w2x, ten: their token coins of 0.5+ SOL, ONE open each,
  join_others off (several of them buy the same coins together), the picked exit (the hybrid, tp 99x, trail [2.0, 0.4], 1790 s;
  wcy moved onto it), daily stop 0.5, stopped at -1.0 SOL each; **judged as a group** at ~100 trades (its edge on unseen days
  +1.6-1.8% a copy without the best 2%: no single wallet's 20 trades can tell it). The 36 units skip each other's coins
  (config.rs test: every config lists the other 35).
  **Since Dec 1 night: `sss proof` (`analysis/research/2026-12-01/sss/proof.py`, README there): picking wallets MAKES MONEY on
  their TOKEN coins only** (the pick re-made each day on the days before only: token coins, the picked exit, top 10 / 20 +6.0 /
  +5.7% a copy, +1.8 / +1.6 without the best 2%, against -1.3 for the rest; all coins and SOL coins no money; the tape before a
  unit's start forecast its live result, 7 of 9 signs, rank correlation +0.50). **w2k (2ksQ77e9) and w78 (78omi7Bp) stopped**,
  picked on all coins (w2k 0 trades, w78 3 real +0.3607 SOL). New trials come from proof.py section 3 (the top token-coin wallets).
  **Since Dec 1 night (UTC, ~22:45): 2GJUPUrk's unit (`hhh`, `rugsnipe-long-2gj`) is stopped and disabled, with a KILL file** (its
  trial rule: 21 real -0.3129 SOL, still negative after 20). Running: qqq, rrr, ttt, yyy, iii, kkk and the trials w2k, w78, wcy, w2x.
  **Since Dec 1 night: sss's qqq slice was wrong in every screen until `45b55b3`** (sss read a unit with no `copy_sol_coins`
  key as copying SOL coins; the bot's default is off and qqq never set it: qqq has only ever copied wallet 4's TOKEN coins,
  about a quarter of its buys; `sss check` on the fifth Dec 1 run: the 96 qqq traded +8.8% a copy replayed, the other 580,
  nearly all SOL coins, -1.3; the replay itself held, live +17.1% a trade against +9.9 replayed on 102). **And two 0.25 SOL
  trials of wallets' TOKEN coins (the owner: "build both"), units 27 and 28, daily stop 0.5, stopped at -1.0 SOL in all or if
  negative after 20 trades:** `rugsnipe-long-cya` (CyaE1Vxv, `wcy`), wallet 4's exit, no hybrid, and `rugsnipe-long-2xk`
  (2xKDETTh, `w2x`), sss's picked exit: the hybrid, tp 99x (none), trail [2.0, 0.4], 1790 s, nothing else
  (`config/long-cya.live.example.toml`, `long-2xk`; sss section 10, the token-coin slices, whose method check passed: top 10
  of the first half +11.2% a copy on the second against -1.7 at random; CyaE1Vxv +5.8 | +21.0 on 50 | 47, 5 of 5 days, qqq's
  exit +27.8 against the hybrid's +21.0; 2xKDETTh +19.2 | +15.4 on 65 | 33, qqq's exit -7.4). Watch list for the next sss:
  VJSDW6S7, 3tBPaKKy, GqHU9xJa, 6ngQMfKv, AJ8SJWgX, FqJMNzzY (token coins up in both halves, 10-20 copies a half). The 28
  units skip each other's coins (config.rs test: every config lists the other 27).
  **Since Dec 1 evening: GqWfqfG6's unit (`uuu`, `rugsnipe-long-gqw`) is stopped and disabled** (the owner: "hhh and uuu, worth
  removing?": 84 real +0.2164 SOL, its last 15 -3.27 SOL with 3 won, Dec 1 9 closed -0.8511; the wallet itself lost on 10 of the 12
  of those it sold, -1% to -33%, selling in 3-74 s: the xxx / nnn pattern, no exit saves it). hhh (2GJUPUrk) kept to its trial rule:
  18 real -0.3680 SOL at 0.25, stopped if still negative at 20.
  **Since Dec 1 (UTC, ~01:20): JAmx4Wsh's unit (`jam`, `rugsnipe-long-jam`) is stopped and disabled, with a KILL file** (the owner, on
  "should we stop it?": 18 real, about -1.71 SOL; 16 of them its SOL coins, which lost about -1.8 SOL while the wallet itself lost on
  most of them; 13 sold on the stall rule after peaks of 1.05-1.72x, e.g. #16 peak 1.39x, -64.1%, the wallet out in 2 s at +3.3%). To
  close a stopped unit's open coins: `sudo touch /var/lib/rugsnipe-long-X/KILL`, start it (no new buys, exits run), stop it at `0 open`.
  **Since Nov 30 (UTC, late): CgyPomTG's unit (`eee`, `rugsnipe-long-cgy`) is stopped and disabled** (the owner: "do you think we should
  remove eee?": 42 real +0.0344 SOL, its last 15 two won and -1.20 SOL, 11 of them out on the stall rule at peaks of 1.07-1.6x while
  the wallet itself sold in 2-11 s; the tape verdict FAIL, -0.2% a copy, 2 of 4 blocks). `pnl` keeps its record.
  **Since Nov 29 night (the owner: "still, do the full engineering for both"): units 22 and 23, `rugsnipe-long-6hp` (6HpWkb1D, `nnn`)
  and `rugsnipe-long-2aa` (2AAyebZF, `mmm`), 0.25 SOL trials, daily stop 0.5, stopped at -1.0 SOL in all or if negative after 20
  trades** (Helius out: the tests ran on the box's tape, `sss wallets` TAPE VERDICT and `sss grid`, the exits_all search on the tape's
  coin paths; `analysis/research/2026-11-20/tape_screen/` README, Nov 29). 6HpWkb1D: all its coins of 0.1+ SOL (the rule search's B),
  wallet 4's exit (the exit search's C; +16.6% a copy on 153, +14.3% without its best coin, 4 of 4 blocks, 2x+ on 8 of 9 days; its
  Nov 22 Helius test stopped at -2.8% on 19). 2AAyebZF: all its coins of 0.5+, tp 2.5x / 90 s / sell pressure 8/60 / stall 60 / its
  sale never (the exit search's A, walk-forward +25.7% blind against +13.3%, its twin CyfC2BYE's search picked the same; 42 copies
  in 8 days). The 23 units skip each other's coins (config.rs test: every config lists the other 22).
  **Since Nov 29 evening: HtHkKxYN's unit (`ooo`, `rugsnipe-long-htk`) is stopped and disabled, and CgyPomTG's (`eee`) is at 0.25 SOL,
  daily stop 0.5** (the owner, after the fair-entry screen: ooo 59 real -0.1950 SOL, consistency #452, its slice blind -4.8% / -6.3%,
  live -2.0% a copy against the model's -3.6%; eee 40 real +0.1743 SOL, #616, blind -16.0% / +1.4%, live -0.5% against the model's
  +5.3%, the one unit under every model; judge it again at ~60 trades). `pnl` keeps ooo's record.
  **Since Nov 29 evening: 3XeFcZKS's unit (`rrr`) at 1.0 SOL a copy, daily stop 2.0** (the owner: "shouldnt we put rrr at 1 sol?": 29 real,
  +3.1925 SOL at 0.5; `sss match` live +17.1% a copy on 27 against the model's +20.5%; #1 by consistency on the fair-entry screen, up 9
  of 9 days; `analysis/research/2026-11-20/tape_screen/` README, Nov 29).
  **Since Nov 26 evening: Bing35WC's unit (`iii`) at 1.0 SOL a copy, daily stop 2.0** (the owner's call: 13 real, +1.2060 SOL; PASS
  in the deep test, #1-2 by consistency in every screen since Nov 25).
  **Since Nov 26: GqWfqfG6's unit (`uuu`) at 1.0 SOL a copy, daily stop 2.0** (the owner's call: the only wallet strong in the
  deep test, +20.5% 4 of 4, every screen and live, 18 trades +0.94 SOL).
  **Since Nov 25 evening: wallet 4's unit back at 1.0 SOL a copy** (the owner's call; daily stop 2.0 since Nov 25 late, 1.5 before; its float-paid
  copies are as big as the float allows, down to half the stake).
  **Since Nov 25 night: `join_others = true` in the CqCAzte8, GqWfqfG6, 3XeFcZKS, 6LwMLkCe and 6nNzEg86 units** (a unit buys its
  coin even when another unit holds it: two of our wallets agreeing made +16.7% a copy against +10.8% alone, higher on 5 of 6
  wallets, not CgyPomTG; `analysis/research/2026-11-25/consensus/`, docs/20 §3).
  **Also in the 3SiQo8MJ unit (`ppp`) since Nov 25 late** (its copies after wallet 4 bought: +6.5% against +4.8% alone, 20).
  **Since Nov 26: a USDC float in every unit, and bigger floats** (the owner: "lets add floats ... we have 7 sol free";
  `analysis/research/2026-11-26/uncopied2/` README: TTWO 2.5, hSOL 2.0, NVDAx 1.5, PUMP 1.0, SPCX 1.0, USDC 1.0, PAID 0.6, WBTC 0.5,
  about 10.1 SOL in floats against 5.2; at the old sizes 7 days of copies skipped TTWO 20, hSOL 35, NVDAx 18; USDC-priced
  copies replayed +7.4% a copy on 49; ANT, TSLAx, GTA6 replayed negative or flat, not added).
  **Since Nov 28: floats TTWO 1.5, NVDAx 1.5, PUMP 1.0, USDC 0.5** (the owner ran it: plain SOL had fallen to 0.79 with 11.5 in floats,
  too little for the 1.0 SOL units' SOL coins; ppp, stopped, made about half of the NVDAx, PUMP and USDC copies).
  **Since Nov 27: NVDAx float 2.5 SOL, PUMP 1.5** (the owner: "just add from the sol wallet we have enough"; TTWO kept at 2.5;
  `analysis/research/2026-11-27/floats_per_wallet/`: over Nov 20-27 NVDAx skipped or shrank 16 of its 81 copies at 1.5, PUMP 7
  of 84 at 1.0; no new float: TSLAx, ANT and SQQQ, the only unreached tokens with 10+ copyable coins a week, replay on one or
  two coins each).
  **Since Nov 24 night: TTWO float 1.5 SOL, WBTC 0.3** (the timer's file, `config/float-levels.live`; the owner's call
  after `analysis/research/2026-11-24/uncopied/`: copyable buys paid with each over 7 days, all units: TTWO 239, hSOL 77,
  PUMP 36, NVDAx 34, SPCX 19, PAID 14, WBTC 7). No new float: no unheld token has the buys or the copy result.
- **Strategy D, the launch copy:** the hot copy bot `crates/rugsnipe`, with a `copy_more` entry. It is stopped.

Read `README.md` (status, A-Z index), then `02-decomposition/` (why A and not the rest), then the strategy folder you work
on. The original project docs are in `docs/` (00-08 background, 19, 20). The sister repo **copy1** holds operator 1
("him", AHwJSnFN) and the other copied wallets. The code is identical in both repos.

**Upstream:** the live code is developed in `xin10ylop/rugsnipe`, branch `claude/eloquent-mayer-264bxk`. This repo was a
snapshot at `7184554` (Oct 28); **since Oct 28 evening this repo's `crates/rugsnipe-long` is ahead of upstream** (the
hardening, `07-rework-2026-10-28/`). The Frankfurt box builds from this repo and branch (`~/rugsnipe` on it is a clone
of `claude/magical-einstein-k78idp`). A code change meant to run on the box goes here, then
`03-strategy-A-long-copy/deploy-frankfurt.md` §3 on the box. **The next box builds from the same branch**
(`08-new-box/` §4). The branch `copier` is the copier's first push, now merged into it.

## The owner and how to work with them

- **The Frankfurt box's clock is EET (UTC+2, the same as Beirut; `date` checked Nov 23).** Its `journalctl` times are
  Beirut times. The status tables (`qqq`, `www`, ... `bought`) are UTC: `status` prints UTC unless given `--tz`.
- The owner runs every command on the boxes themselves and pastes the output back. You can't reach the boxes.
  Give one copy-paste block, say what each line should print, and say which machine it runs on
  (`ops@fra-long:~/rugsnipe$` = the Frankfurt box; the old `ubuntu@ip-...` prompt was Ohio, gone). Begin blocks with
  `cd ~/rugsnipe` when they use repo paths. A dropped SSH session lands in `~` (that caused the empty "masked" unit on
  Oct 27). The box's config files are root-only: `sudo grep`, never a bare `grep` (a bare `grep -q || tee -a` appended
  a key twice on Oct 28). After a crash loop, `sudo systemctl reset-failed rugsnipe-long` before the restart.
- **Answer the question asked, directly.** "Did it behave as it should" means "did it follow its rules", not
  "is it the same as the backtest". Lead with yes or no, then the evidence.
- Plain words, short sentences, tables. Times: the owner reads Beirut time (UTC+2 on these dates); say which zone.
- **Never invent numbers.** Every figure in these docs has a source (a doc §, a research script, a pasted output). Keep
  it that way. When a paste and a doc disagree, the chain decides. Fetch it and check (`analysis/research/2026-10-28/`
  shows how).
- **Every decision about a wallet or a bot: THE FIXED SETUP at the top of this file.**
- Be honest about losses and your own bugs. The copy bot lost −5.13 SOL live. The stuck coin was a code bug.

## Security (hard rules)

- **This repo is public.** Never commit private keys, API keys, RPC URLs with keys, `/etc/rugsnipe/*.toml` from a box,
  `*.tok` files, or the fra1 backup. Enable the hook: `git config core.hooksPath .githooks` (it refuses key material).
- Never print or ask for the contents of a key file. The SSH key (`~/.ssh/<...>.pem`) is the owner's; never ask for it or
  display it.
- fra1's backup (wallet and API keys inside) was only on Ohio and is gone with it (Oct 28). None of it is in git; never
  rebuild it on the Frankfurt box. The box's own keys file (`/etc/rugsnipe/keys/api-keys.toml`, root, 0400) never leaves it.
- Don't publish the owner's IP, local username or server addresses in new files.

## Build and test

```
cargo build --release -p rugsnipe-long          # toolchain pinned in rust-toolchain.toml
cargo test -p rh-copier                         # Robinhood copier: 19 engine tests
cargo test -p rugsnipe-long                     # 32 engine tests + 71 library tests (23 of them the copier's)
cargo run --release -p rugsnipe-long -- simulate --rpc RPC_URL --tx SIG --user WALLET --sol 0.1 --buyback 3 --close   # our buy + round trip, simulated
cargo run --release -p rugsnipe-long -- simulate-sell --rpc RPC_URL --mint MINT --quote QUOTE --user HOLDER --graduated --close
cargo test -p pump-codec                        # the route codec (multihop fixtures byte-equal to wallet 4's own)
cargo run -p rugsnipe-long --example scan -- RPC_URL DIR      # the bot's detection over fetched transactions
cargo run -p rugsnipe-long --example curve_path -- DIR MINT WALLET
```
On the box: `sudo bash deploy/install.sh --role hot --force` (`--force` because Ubuntu 26.04 is newer than the installer
knows; `rugsnipe-hot` is installed by that role but must never be enabled there). The installer never
overwrites `/etc/rugsnipe/long.toml`. A changed default (like `max_open`) also needs the box's file edited
(`03-strategy-A-long-copy/deploy-frankfurt.md` §3).

## Datasets

The research scripts (`analysis/research/<date>/<topic>/*.py`) were run in the session scratchpad, and they still
hard-code it: `SP = "/tmp/claude-0/-home-user-rugsnipe/972c43cf-f494-5af4-b87a-fe32117a83be/scratchpad"`. The fetched
data is in `data/datasets/` as `.tar.xz` archives, split into parts under 95 MB. `data/datasets/MANIFEST.md` lists each
archive, what it backs and its checksum.
```
bash data/datasets/unpack.sh            # unpacks every archive into the SP path above, so the scripts run unchanged
bash data/datasets/unpack.sh h9long     # one archive
```
- `fresh3` (the study extended to Oct 28 14:54 UTC, with P3), `more` and `w4wallet` were added on Oct 28 evening; the
  `2026-10-28/fresh/` scripts read `SP/fresh3/h9long/`, the `more/` and `wallet/` scripts their own `SPX` path.
- Each archive is a scratchpad folder as it was on Oct 28: the data plus the scripts and helper modules kept beside it
  (several studies import `SP/month/*.py` and `SP/rivalpnl/*.py`, or `chdir` into `SP/dec/copy`). Logs, `*.tok`,
  `*.toml`, `.triton_url` and `live/` are left out. `analysis/research/_helpers/` has the two helper libraries
  (`month/tri.py`, `rivalpnl/*.py`) as plain files for reading.
- Many scripts also put `/home/user/rugsnipe/analysis` on `sys.path` (the upstream checkout). To run them from this repo:
  `[ -e /home/user/rugsnipe ] || ln -s "$PWD" /home/user/rugsnipe`.
- **Keys are not included.** `month/tri.py` reads a Triton URL from `month/.triton_url`, and `rivalpnl/common.py` a
  Helius key from `live/rivals2.py`. To fetch anew, supply your own. Cached responses (`month/tricache/` ...) let many
  scripts rerun offline. The Oct 28 fetchers (copy2 `analysis/research/2026-10-28/fetch/`) use the public RPC.
- **Rafinhaaaaaa:** its data is plain JSON in `rafinhaaaaaa/data/` (about 0.8 MB), and its pipeline is in
  `rafinhaaaaaa/analysis/final/`. The pipeline needs `GMGN_API_KEY` from the environment, and it hard-codes the Nov 1
  scratchpad paths (`rafinhaaaaaa/README.md`, end).

## Conventions

- Research: one folder per study, `analysis/research/<date>/<topic>/`, with a README that gives the run order and the
  results. Pick on **P1 (Oct 19-22)**, score on **P2 (Oct 23-27)**, and report results without each period's best 2 as
  well. Use the strict exit model (`exits_pess.py`) and the cautious price model (q). Charge 0.0095 SOL a transaction
  and the 0.0155 SOL a fill bias.
- Code: match the surrounding Rust (comment density, naming). Every behaviour change gets an engine test in
  `crates/rugsnipe-long/tests/engine_paper.rs` and a line in `docs/20-long-copy.md` §3.
- Commits: one topic each, the message says what and why (see `git log` upstream).
- Docs here: update the curated page (`03-strategy-A-long-copy/*.md` etc.), add sources, keep the README status
  table current.

## Open items (Oct 28, evening; the plan is `07-rework-2026-10-28/README.md` §6)

1. **Done Oct 28 evening: the Frankfurt box** (`fra-long`, Cherry Cloud VDS 2, hourly; `03-strategy-A-long-copy/deploy-frankfurt.md`)
   runs this branch's hardened `rugsnipe-long` in paper (`mode = "log"`, `follow_its_sell = false`, so the journal
   records both exit policies) on the Triton gRPC feed since 17:58 UTC. **Ohio was terminated the same evening** (the
   owner's decision): no comparison box, and fra1's backup is gone. The box's lag is read from its own journal
   (`long paper-buy ... seen at its slot +N`).
2. **The 0.1 SOL mechanics test passed on Oct 28 evening** (7 sends: 5 in its own slot, 2 in the next, every sell
   landed first try, one buy refused by the premium floor, journal = chain on every trade;
   `03-strategy-A-long-copy/deploy-frankfurt.md` §6). Still unseen: a coin that graduates while we hold it (the pool
   sell is simulated only). **Since 22:04 UTC: 0.5 SOL × 3, daily stop 1.0** (the owner's call; the plan said 0.3 × 3).
3. **1 SOL × 3 since Oct 29 08:21 UTC** (the owner's call at 13 closed, +1.39, positive without the best 2; the plan
   said 40). Watch daily: the book without the best 2, wallet 4's copyable buys a day (2 an hour by evening, 1 every
   2 hours at night on Oct 28-29), its early-sale rate; stop at once if it goes quiet 3 hours or sends 10+ SOL out. Check every trade on chain as `deploy-frankfurt.md` §6 does; the
   backtest under the live conditions is `analysis/research/2026-10-28/fresh/land_cond.py`.
4. Not built: an alarm when wallet 4 goes quiet or sends SOL out (its predecessor was emptied in one evening); a
   successor scan by its fingerprint (`07-rework-2026-10-28/wallet-check.md` §7); the "can wait" list of the code
   review. (3-hop routes: built and live Nov 13, docs/20 §3.)
   **Other wallets to copy: searched Oct 29, none found** (`analysis/research/2026-10-29/wallets/README.md`: six scored
   in full, all flip or sell on short timers; the nearest, `3dwZP6T8`, is worth re-scoring after a week).
5. Strategy D stays stopped. If the hot bot ever runs again, deploy the graduation fix `af681ad` first.
