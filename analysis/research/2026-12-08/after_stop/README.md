# Dec 8: the copied wallets since the bots stopped, and is the market back

The owner's ask (Dec 8, ~17:00 UTC): "i ran out of triton, and everything stopped ... check since we stopped what happened to
our wallets and qqq, if the market is back and if its back so i go back live, use helius". The owner took the SOL out of the
long wallet (`Eao8T2Pk...`: 0.0049 SOL, 1.76 USDT and dust left; its last transaction Dec 5 22:58 UTC).

Window: **Dec 5 00:00 → Dec 8 17:00 UTC** (3.7 days; Dec 8 partial). Times UTC; Beirut = UTC+2.

## How

- Each wallet's trades and every trade of the coins it bought, from **Helius** (`getTransactionsForAddress`), written as tape
  files by the branch's own `analysis/research/2026-12-01/sss/helweek.py`, unchanged: 265 coins, 114,791 trades.
- Replayed by `analysis/research/2026-12-01/sss/qqqexit.py`, unchanged: bought a full slot late, refused over 1.5x its price,
  1.3% fees, 0.25 SOL a copy, each wallet on the exit its unit ran (p06: no take profit / 300 s / its early sale; the others qqq's
  exit), its unit's slice (p06 token coins, p08 SOL coins, the rest all; wallet 4 = qqq's slice, token coins of 1.3+ SOL).
- **Buyable** = SOL coins, coins paid with a float the units held (WBTC, SPCX, NVDAx, hSOL, ANT) or reachable through a
  PumpSwap pool. Prices of quote tokens: Jupiter, Dec 8.
- The market: CoinGecko (SOL), DefiLlama (pump.fun bonding-curve volume, PumpSwap volume, pump.fun fees): `out/market.txt`.

```
HELIUS_URL=... python3 -I ../../2026-12-01/sss/helweek.py TAPE 2026-12-05T00:00 2026-12-08T17:00 \
  CNQQuavw...:0.1:all HYEMVaWY...:0.1:all FkCXpYrp...:0.1:all 3SiQo8MJ...:0.1:tok Ca1AgiyP...:0.1:all EBkuFqMy...:0.1:sol H9kuqGKN...:1.3:tok
PRICES=TAPE/prices.json STAKE=0.25 python3 -I ../../2026-12-01/sss/qqqexit.py TAPE/tape OUT \
  CNQQuavw:all:0.1:qqq HYEMVaWY:all:0.1:qqq FkCXpYrp:all:0.1:qqq 3SiQo8MJ:tok:0.1:3,0,0,0,0,1 Ca1AgiyP:all:0.1:qqq EBkuFqMy:sol:0.1:qqq
python3 -I ours.py WALLET...     # our wallets now (SOL, tokens, last transaction)
```

## The market: not back

| | Mid-Oct (Oct 15-23) | Late Nov (Nov 23-Dec 3) | Dec 4-7 |
|---|---|---|---|
| SOL | $103-107 | $70-73 | $57-69 ($58.9 on Dec 8) |
| pump.fun curve volume a day | $128-168M | $76-108M | $69-84M |
| pump.fun fees a day | $1.75-2.2M | $1.0-1.4M | $0.87-1.09M |

SOL fell 16% on Dec 5 ($68.8 → $57.5). Dec 7 bounced a little ($84M of curve volume, $1.09M of fees).

## The copied wallets

| Unit | Wallet | Its own fills, Dec 5-8 | Our copy, buyable, 0.25 SOL | Copies | Note |
|---|---|---|---|---|---|
| p06 | `3SiQo8MJ` | +6.53 SOL on 122 coins | **+2.73** | 73 | +2.36 of it on Dec 7 |
| p03 | `HYEMVaWY` | +2.69 on 17 | **+0.94** | 22 | |
| p07 | `Ca1AgiyP` | −1.10 on 12 | +0.02 | 18 | |
| p02 | `CNQQuavw` | 0.00 on 6 | −0.20 | 5 | quiet since Dec 7 22:05 |
| p05 | `FkCXpYrp` | — | 0 | 0 | no transaction since Dec 4 22:46 |
| p08 (stopped Dec 5) | `EBkuFqMy` | +1.34 on 102 | −2.17 | 118 | 0 of 4 days up |
| qqq (off since Dec 4) | wallet 4 `H9kuqGKN` | +72.73 on 1,420 | +0.51 | 20 | +1.88 more on 19 copies paid with PUMP (no float since Dec 5) |

The five that ran on Dec 5 (p02, p03, p05, p06, p07), buyable copies, by day: Dec 5 −0.16, Dec 6 +0.06, Dec 7 +2.88, Dec 8
(to 17:00) +0.71: **+3.49 SOL on 118 copies; without the best 2, −0.11; without the best 5, −1.14**; 43 won, the median copy
−0.022 SOL. One p06 copy on Dec 7 made +2.82 alone. Before the stop (the tape, Nov 21 - Dec 4, the same five, buyable): +17.63
in 14 days (`CLAUDE.md`, Dec 5 morning).

## Live again?

- **Not on this evidence.** The market is lower than when the units were picked, p02 / p05 / p07 have nearly stopped trading,
  and the four days' profit is one copy: without the best 2 it is negative (the bar every pick and unit passed: positive without
  its best 2).
- If the owner restarts anyway: p06 and p03 only, at 0.25 SOL, each with its total stop, and the floats bought back (p06's
  profit is on WBTC-paid coins).
- **Helius as the feed:** LaserStream gRPC on mainnet needs Helius's Business plan ($499 a month) or Professional (docs,
  Dec 8). The bot's feed is Yellowstone gRPC, which LaserStream speaks (its endpoint and the key as `x-token`). Topping up
  Triton is the cheaper way back.

## Dec 10: the two days after (Dec 8 17:00 → Dec 10 17:10 UTC), and at 0.5 SOL

The same pipeline on the next two days (102 coins, 32,037 trades). `qqqexit_stake.py` = `qqqexit.py` with our buy's price
impact at STAKE instead of a fixed 0.25 SOL (at 0.5 the results are about double: `out/qqqexit_dec5-8_stake05.txt`).
Buyable copies, a full slot late:

| Unit | Copies | At 0.25 | At 0.5 | Per copy | Dec 5-10 at 0.5 |
|---|---|---|---|---|---|
| p06 `3SiQo8MJ` | 38 | −0.96 | −1.92 | −10.1% | +3.63 |
| p03 `HYEMVaWY` | 19 | −0.36 | −0.70 | −7.4% | +1.20 |
| p05 `FkCXpYrp` | 2 | −0.09 | −0.19 | −18.5% | −0.19 |
| p02 `CNQQuavw` | 0 | 0 | 0 | — | −0.40 |
| p07 `Ca1AgiyP` | 0 | 0 | 0 | — | +0.04 |
| p08 `EBkuFqMy` | 9 | −0.00 | −0.00 | −0.1% | −4.33 |
| qqq (wallet 4) | 11 | +0.18 | +0.37 | +6.7% | +1.39 |

The five that ran on Dec 5, at 0.5: **−2.81 SOL on 59 copies** (−4.73 without the best 2). Dec 5-10 together: +7.09 − 2.81 =
**+4.28**, of which one p06 copy (Dec 7) made +5.71: without it, −1.43. p02 and p07 made no buys in the two days.

## Dec 12: since the stop, to now (Dec 5 00:00 → Dec 12 00:38 UTC), 0.5 SOL a copy

The third window (Dec 10 17:10 → Dec 12 00:38 UTC, 94 coins, 32,673 trades) and the three together, buyable copies (the
pool list of the newest run, 34 tokens checked: it counts a few more copies buyable than the first two runs), a full slot
late (`sumunits.py`, `out/since_stop_dec5-12_stake05.txt`):

| Unit | Copies | SOL at 0.5 | Per copy | Without its best copy | Dec 10-12 alone |
|---|---|---|---|---|---|
| qqq (wallet 4) | 43 | **+4.61** | +21% | +3.02 (best 2: +1.63, best 5: −1.26) | +3.40 on 14 |
| p06 `3SiQo8MJ` | 135 | +2.28 | +3% | −3.44 | −1.43 on 26 |
| p03 `HYEMVaWY` | 50 | +1.77 | +7% | +0.19 | +0.57 on 9 |
| p07 `Ca1AgiyP` | 18 | +0.04 | +1% | −0.30 | no buys |
| p05 `FkCXpYrp` | 2 | −0.19 | −19% | −0.15 | no buys |
| p02 `CNQQuavw` | 5 | −0.40 | −16% | −0.53 | no buys |
| p08 `EBkuFqMy` | 159 | −6.34 | −8% | −7.96 | −2.00 on 32 |

The five that ran on Dec 5: **+3.50 SOL on 210 copies, −3.80 without the best 2, −7.38 without the best 5**; by day −0.32,
+0.13, +5.85, +1.50, −1.98, −1.01, −0.67 (Dec 5 to 11). qqq by day +0.14, −0.07, +1.27, −0.32, −0.28, +1.08, +2.79 (4 of 7 up).
qqq with a PUMP float (19 more copies): +6.24 on 62, +3.19 without the best 2; every copy whatever the token paid: +7.88 on 81,
+4.84 without the best 2.

## Dec 12: the plan, qqq and p03 both at 0.5 SOL, by day

Only the copies the shared wallet can buy with the planned floats (WBTC, PUMP, SPCX, hSOL), Dec 5-11 UTC, a full slot late,
qqq's exit for both (`plan.py`, `out/plan_both05_dec5-11.txt`):

| | Dec 5 | Dec 6 | Dec 7 | Dec 8 | Dec 9 | Dec 10 | Dec 11 | Total | A day | Lowest running total |
|---|---|---|---|---|---|---|---|---|---|---|
| qqq, 61 copies | +0.12 | −0.07 | +3.10 | −0.11 | −0.56 | +1.08 | +2.86 | **+6.42** | +0.92 | −0.38 |
| p03 with PUMP, 52 copies | +0.03 | −0.41 | +0.78 | +1.99 | −0.79 | −1.42 | +0.92 | +1.10 | +0.16 | −0.95 |
| p03 without PUMP, 49 copies | +0.03 | −0.35 | +1.00 | +1.99 | −0.79 | −1.42 | +0.92 | **+1.37** | +0.20 | −0.67 |

Both (p03 without PUMP): +7.79 SOL, about +1.1 a day. p03's SOL coins +2.72 on 33, its float-paid copies −1.35 on 16 (WBTC 14
−0.98, SPCX 2 −0.36): too few copies over 7 days to drop a float. PUMP stays out of p03's list by the Dec 5 rule (the five pick
wallets' PUMP copies −5.0% | −2.7%). qqq by token: WBTC 30 +4.21, PUMP 19 +1.63, SPCX 4 −0.33, hSOL 3 −0.38. A correction:
the 0.25 SOL p03 row given in chat (+0.69) used p03's own float list (NVDAx and ANT, no PUMP); with the shared wallet's floats
it is +0.53.
