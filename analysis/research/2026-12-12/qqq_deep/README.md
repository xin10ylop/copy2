# qqq, the deep search (Dec 12)

The owner, Dec 12: "stop the wallet search, and do a very deep search on qqq", "check if the frozen rule is still the best on
qqq, tp sell pressure timer and these stuff", "check qqq's sol coins not floats", and on the take profit: "2.5, 3?", "if coins
jump really rapidly to more than 2x can we catch more?".

Wallet 4's own buys, Nov 14 - Dec 12 (4 weeks: W1 Nov 14-21, W2 Nov 21-28, W3 Nov 28 - Dec 5, W4 Dec 5-12), fetched from Helius
(`helweek.py`, `analysis/research/2026-12-01/sss/`) and replayed by qqq's replay (`qqqdeep.py` = `after_stop/qqqexit_stake.py`
with LAND, PMAX and each buy's features): 0.5 SOL a copy, LAND 1 = bought a full slot late, LAND 0 = at the end of its own slot,
refused over 1.5x its price, 1.3% fees. "Buyable" = a SOL coin, a coin paid with WBTC / PUMP / SPCX / hSOL, or one with a PumpSwap
pool. Every table by week: a slice or an exit is believed only when it holds week by week and without its best copies.

## Run order (in the scratchpad, `SP` in CLAUDE.md; the Helius URL in `dec8/.helius_url`, never in git)

1. `fetch2.sh`: the downloads (steps 1-4 done Dec 12; 5-6, the older weeks' buys under 1.0 SOL and SOL coins, overnight; step 6
   stopped when Helius ran out of credits, finished from the cache by `run_oldsol.sh` with `helweek_cached.py`).
2. Each tape copied aside (each helweek run rewrites its `tape/`), then for LAND 0 and 1:
   `LAND=L TPS=2,2.5,3,3.5,4,5,6,none STAKE=0.5 PRICES=... python3 -I qqqdeep.py TAPE OUT H9kuqGKN:all:0.1:qqq`
   (the report after the pickle fails on one wallet, "need at least one array": harmless, the pickle is saved first).
3. `python3 -I deep.py LAND0_PICKLES LAND1_PICKLES` (comma lists): what to copy, by token paid with, by what is known at its buy,
   the exit one setting at a time, landing. `out/deep_*.txt`.
4. `qqqfast.py` (the same replay, the take profit swapped for the variants below) then `python3 -I fastrep.py LAND0 LAND1`:
   `out/fast_4w.txt`.
5. Dec 16 (the owner: "since our last check how much did qqq make"): `helweek_cached.py OUT 2026-12-12T00:38 2026-12-16T16:29
   H9kuqGKN...:1.3:tok` (Helius, the owner's new key), `qqqfast.py` at LAND 0 and 1, `poolchk.py` (the pools on chain, against wSOL
   and the floats held now), `rep16.py`: `out/dec12_16.txt`.

## Results (a slot late | in its own slot; 0.5 SOL a copy; SOL)

**What to copy** (`out/deep_4w_token10_sol_dec5-12.txt`): keep its token coins of 1.3+ SOL, nothing else.

| its buys | copies | a slot late | own slot | weeks up (late) | without best 5 |
|---|---|---|---|---|---|
| token coins 1.3+ (as qqq runs) | 284 | +13.80 | +18.36 | 2/4 | +5.51 |
| token coins 1.0-1.3 | 242 | -5.44 | -3.10 | 1/4 | -11.42 |
| token coins 1.0+ | 526 | +8.35 | +15.26 | 2/4 | +0.07 |
| SOL coins 1.3+, Dec 5-12 only | 200 | -12.45 | -10.62 | (2 of 7 days) | -18.59 |

Its SOL coins lose at every size and on every exit tried (2x, none, its sale off). **The older weeks' SOL coins** (step 6,
`out/deep_4w_oldsol.txt`; Helius ran out of credits at 4,197 of 4,570 coins: the 373 left out are the last ones, so W3's Dec 1-4
is thin, 20-37k tape rows a day against 60-110k; written from the cache by `helweek_cached.py`, `CACHE_ONLY=1`), a slot late, 4 weeks:
SOL coins 1.3+ -5.21 on 797 (W1 +7.08, W2 +3.25, W3 -3.09, W4 -12.45; -14.00 without the best 5), 1.0-1.3 -12.91 on 611, 2.0+
-1.23 on 211; token 1.3+ with SOL 1.3+ +8.31 against token 1.3+ alone +13.52. Positive in the first two weeks, negative since and
worst in the last: the rule holds, no SOL coins. The token buys under 1.0 SOL are only in W4 so far (0.1-0.5 +0.69 on 70, 0.5-1.0 +2.68 on 224, both negative without the best 5).

**Floats** (`out/deep_4w_token13.txt` section 2): hSOL +6.87 on 54 (3/4 weeks), WBTC +5.69 on 55 (3/4), PUMP +0.87 on 82 (2/4),
**SPCX -2.44 on 59, 0/4 weeks, both halves negative: drop it**. TTWO +13.76 on 206, all of it W1-W2 (wallet 4 stopped paying with it).

**The exit, one setting at a time** (`out/deep_4w_token13.txt` section 4; 283 copies a slot late): qqq's frozen exit (tp 4x / 600 s /
stall 180 / sell pressure [5, 60, 30] / trail [1.5, 0.4] / its early sale) +13.75. Each alternative rests on a few coins: 5x +15.32
(+0.08 without its 3 biggest gains), no tp +16.08 (-2.22), 300 s +15.12 (+0.26), its sale off +15.73 (-0.83, better in W4 only);
stall off +12.65 (worse every week), pressure off +10.60, trail off +13.87. qqq's exit ranks 138 of 384; the walk-forward picks lose
-7.80 against it. Kept.

**The take profit** (283 copies a slot late; days up of 28; the lowest point; without the best 5):

| tp | total | W1 | W2 | W3 | W4 | weeks up | days up | lowest | -best 5 | own slot |
|---|---|---|---|---|---|---|---|---|---|---|
| 2x | +11.05 | +0.91 | +3.22 | +4.27 | +2.65 | 4/4 | 21 | +0.06 | +6.98 | +15.23 |
| 2.5x | +10.18 | -0.22 | +5.66 | +0.55 | +4.19 | 3/4 | 15 | -0.26 | +4.68 | +14.72 |
| 3x | +11.03 | -0.04 | +5.39 | +0.15 | +5.54 | 3/4 | 15 | -0.37 | +4.97 | +15.82 |
| 4x (qqq) | +13.75 | -0.59 | +7.05 | -0.70 | +7.98 | 2/4 | 14 | -0.92 | +5.46 | +18.27 |
| 5x | +15.32 | -0.13 | +7.67 | -0.26 | +8.05 | 2/4 | 14 | -0.84 | +5.92 | +19.95 |

2.5x and 3x are the worst of both: they lose the runners and win less often than 2x.

**The fast take profit** (`out/fast_4w.txt`; the owner: "if coins jump really rapidly to more than 2x can we catch more?"). Of the
77 copies that reached 2x its price, by how fast:

| 2x reached after its buy | coins | went on to 4x+ (600 s) | sold at 2x | sold at 4x | no tp |
|---|---|---|---|---|---|
| within 30 s | 27 | 12 (44%) | +11.37 | +15.10 | +17.51 |
| after 30 s | 50 | 6 (12%) | +13.13 | +12.11 | +12.03 |

The rule "2x, but held for 4x when 2x came within T s" (the rest of qqq's exit unchanged), a slot late: T = 20 / 30 / 60 s +14.39 /
**+14.78** / +14.75, 4 of 4 weeks up each; T = 30: W1-W4 +0.03 / +6.14 / +2.11 / +6.51, 17 of 28 days, worst day -0.63 (4x -1.05),
+6.70 without the best 5; in its own slot +19.00 (4x +18.27, 2x +15.23). Against 4x it wins W3-W4 (+8.62 against +7.28) and trails
W1-W2 (+6.17 against +6.46): its gain is steadiness, at no cost in money. Found on the copies it was scored on: proven only by
live trades. Trails armed at 2x or 3x (drops 0.15-0.4) jump between neighbours (+11.6 to +16.8): no rule.

**Built** (the owner: "yes ofcourse"): `tp_fast = [2.0, 30.0, 4.0]` (docs/20 section 3, `config/long.live.example.toml`).

The copy counts differ by one or two between the files (283 / 284 / 285): each tape was fetched separately and the 1.0+ fetch held
one more 1.3+ buy.

**By week and the max drawdown, at 0.5 and 1 SOL a copy** (`dd.py`, `out/dd_05_vs_1sol.txt`; the owner: "each week made how much?
and at one sol, what is the max drawdown?"; each stake replayed at its own size; max drawdown = the deepest fall of the running
total from its high, every copy counted in the order of its buy). A slot late, 1 SOL: tp 2x +2.15 / +6.55 / +8.61 / +5.19 = +22.49,
drawdown -2.63, worst day -1.27; tp 4x -0.86 / +14.32 / -1.39 / +15.96 = +28.03, -3.64, -2.10; the fast rule +0.37 / +12.46 /
+4.27 / +12.99 = +30.08, -2.63, -1.27. At 0.5 SOL the drawdowns are -1.27 / -1.82 / -1.27. On the same 282 copies the replay gives
1 SOL +10.74% a copy against +10.58% at 0.5 (on a constant-product curve a bigger stake gains more on a rise and loses more on a
fall): count 1 SOL as twice 0.5, no more. Two buys of 1.300 SOL fall either side of the 1.3 floor between the runs.

**Its smaller token buys over all 4 weeks** (step 5; `out/deep_4w_token01.txt`, then `qqqhold.py` = qqqfast.py keeping each copy's
hold time and `holdsim.py`: a buy skipped while max_open coins are open or while the coin is held; `out/holdsim_maxopen.txt`).
A slot late, 0.5 SOL, qqq's exit: 0.1-0.5 SOL -3.73 on 243 (1 of 4 weeks up); **0.5-1.0 +11.64 on 618, 4 of 4 weeks (+0.98 / +4.55 /
+3.60 / +2.51), +3.89 without the best 5, +3.8% a copy** (in its own slot +20.37, +6.6%); 1.0-1.3 -5.35 on 235 (1 of 4). The 0.5-1.0
band by the token paid with: WBTC 184 +5.85, hSOL 66 +4.69, SPCX 114 +2.40, PUMP 207 -0.65, pools 47 -0.64; none of its coins are
ones it also bought at 1.3+. Copied with the 1.3+ at max_open 2: tp 4x +23.45 on 909 against +13.55 on 294, max drawdown -5.84
against -1.90; the fast rule +21.80 (it costs the small band -2.67). Max open 2 skips none of the 1.3+ copies (294 of 294; 1 open
288). NOT ADDED: +3.8% a copy a slot late is under THE FIXED SETUP's +5% bar, the bands either side of it lose (one positive slice of
three), it triples the drawdown and the trades. Re-check it on the days after Dec 12, which no test has seen.

## Dec 12 00:38 - Dec 16 16:29 UTC: days no test had seen (`out/dec12_16.txt`)

Wallet 4 made 59 token buys of 1.3+ SOL; qqq could buy 32 of them (WBTC 15, PUMP 13, a PumpSwap pool 4; 22 paid with tokens it can
no longer buy, 5 with SPCX). 0.5 SOL a copy, a slot late | in its own slot: **qqq's exit (tp 4x) +2.31 | +2.76 SOL**, 11 of 32 won,
without the best 2 -0.48 | -0.12, without the best 5 -1.65 | -1.49; by day (UTC) Dec 12 +1.07, Dec 13 -0.36, Dec 14 +0.96, Dec 15
-0.85, Dec 16 +1.50 (a slot late). Two coins made +2.80 of it (9ZYYEJPn +1.21 on Dec 12, CNXJPLgh +1.59 on Dec 16). The fast rule
now in the box's config +2.18 | +2.62 (it sold 9yzeeFKk at 2x, +0.33 against +0.66, and held GReNVstX, +0.50 against +0.31); tp 2x
+0.64 | +1.04. Never 3 copies open at once (max_open 2 skips none). The old floats' copies lost: SPCX 5 -0.08, ANT 6 -0.19, TTWO 1,
NVDAx 1 (a slot late). The bot was not running: these are the tape's numbers, the same replay as the 4-week study.
At 1 SOL a copy (the replay run at STAKE=1, our buy moving the curve; `out/dec12_16_1sol.txt`): qqq's exit +4.67 | +5.59 SOL,
without the best 2 -0.96 | -0.23, max drawdown -2.03 | -1.99 (-1.01 at 0.5), the running total never under -0.45; the fast rule
+4.41 | +5.30. 28 of the 32 copies are paid with WBTC or PUMP: at the floats' 0.5 SOL in `config/float-levels.live` the bot makes
those copies 0.5 SOL (`float_min_frac = 0.5`), about +2.6 in all; a full 1 SOL copy needs each float at about 1 SOL or more.

## Extended to Dec 18 18:37 UTC (`out/dec12_18.txt`, `out/dec12_18_1sol.txt`; the same run, `helweek_cached.py ... 2026-12-18T18:37`)

39 copies qqq could buy, 0.5 SOL | 1 SOL a copy, a slot late: qqq's exit **+2.18 | +4.40**, without the best 2 -0.62 | -1.22, max
drawdown -0.97 | -1.94; in its own slot +2.67 | +5.41; the fast rule +2.05 | +4.16. Since the Dec 16 16:29 UTC check: 6 copies,
-0.24 | -0.48 (4JXhyJPV -0.21 and 8MyWcM8C -0.16 at 0.5; Dec 17 +0.10, Dec 18 -0.13). **The 1.3 SOL line is valued at the day's
Jupiter price of the token paid with** (prices.json, as the box's sss), not its price at the buy: between the Dec 16 and Dec 18
downloads PUMP rose 10% against SOL and 5yC9BM8K fell 52%, so 13 buys near the line changed sides (all small trades, -0.21 to
+0.15) and Dec 12 00:38 - Dec 16 16:29 reads +2.42 on 33 copies in this run against +2.31 on 32 in the first. The wallet's own
trades were the same in both (5,376 curve events, every one equal). The live bot values each buy at its price at the time.

## Since the stop: Dec 5 00:00 UTC (qqq off since Dec 4 night) to Dec 18 18:58 UTC (`out/since_stop.txt`)

The owner, Dec 18: "so since we stopped how much in total". One run over the whole span (`helweek_cached.py` Dec 5 00:00 to now, 176
coins), and **the 1.3 SOL line drawn at the price of each buy's hour** (the bot draws it live with its oracle): `histprice.py` (each
token qqq can buy, hourly from GeckoTerminal; SOL hourly from CoinGecko), `hpsel.py` (the buys 1.3+ at their hour or today's), then
`WANT=... helweek_cached.py`, `qqqfast.py`, `poolchk.py`, `rep17.py`. Against today's price: PUMP was 6-19% cheaper in SOL over these
days (so 32 buys read 1.3+ today but were under it at their hour, 14 the other way), WBTC and hSOL within 4%.

qqq's exit, 90 copies (WBTC 47, PUMP 27, pools 12, hSOL 4 of the 1.3+ buys; 45 paid with tokens it cannot buy, 8 SPCX), a slot late |
in its own slot: **0.5 SOL +6.90 | +7.94, 1 SOL +13.92 | +16.02**; Dec 5-11 +5.08, Dec 12-18 +1.82 (at 0.5, a slot late); without
the best 2 +3.72, **without the best 5 -0.23**; max drawdown -0.96 (-1.92 at 1 SOL); 30 of 90 won. The fast rule +5.10 | +6.12 (it
sold Dec 10-11's runners at 2x), tp 2x +2.04. The total turns on one coin: GN94udKp (Dec 7, PUMP,
+1.46 at 0.5) read 1.29 SOL at its hour (1.64 at today's price, 1.38-1.40 at Dec 12's, so the Dec 12 study's W4 counted it). Priced
at Dec 12's prices 38 WBTC buys pass the line, exactly that study's count (29 at their hour): the two agree. (Corrected Dec 23: this
said about 1.43, and that the WBTC buys cluster near 1.3 SOL; 7 of its 225 of Dec 5-12 are within 3% of it.) With today's prices the
same span reads +7.81 (104 copies), the Dec 12 study's W4 (Dec 12 prices) +8.39 without SPCX.
Dec 12-18 at the hour's price +1.82 against +2.18 at today's (above).

## To Dec 23 12:06 UTC (`out/to_dec23.txt`), each buy at the price of its MINUTE: replaces the section above

`jupsize.py` sizes every token buy (1,410 of 174 tokens) with Jupiter's charts, the bot's own price source, by the minute (40 s, no key;
GeckoTerminal's hours took about 30 minutes, and on a volatile token an hour's price can be far from the minute's: 1.45 against 0.39 SOL on one buy). `qqqfast.py` takes `SIZES`: the
buy's size and our stake in the token both at that minute's price. `rep18.py` prints it.

Dec 5 00:00 - Dec 23 12:06 UTC, 115 buys qqq could route, 114 copied (WBTC 52, PUMP 33, pools 25, hSOL 4), never 3 within 600 s; a slot
late | in its own slot: **0.5 SOL +8.56 | +9.88, 1 SOL +17.33 | +19.98**; 39 won; without the best 2 +5.39, the best 5 +1.18 (0.5, a slot
late); max drawdown -0.95 (-1.90 at 1 SOL). The fast rule +7.10, tp 2x +3.85. **Since the Dec 18 18:58 check: +0.14 on 23 (8 won), +0.31
at 1 SOL**; tp 2x +0.93 there (coins that touched 2x and fell back), 23 copies, no reason to change the exit. GN94udKp reads 1.3005 SOL
at its minute: in, by a hair (without it +7.10); iFHG2KY1 at 1.2725 is out (+1.66). 13 of the 23 new copies go through a pool hop,
whose fee and price impact the replay does not charge.
