# Look #35 dev: daily trend on a 20-coin basket

Registration: reports/look35_registration.md. Run once.

| | CAGR | max DD | Calmar |
|---|---|---|---|
| rule | 21.3% | 40.4% | 0.53 |
| basket, buy and hold | -0.8% | 92.2% | -0.01 |

Trades 642, win 32.6%, mean win +3.13R, mean loss -0.80R, median hold 11 days, 2 ended by the data, 16 not bought by the portfolio (no cash). Control: 40139 trades.

| gate | pass | value |
|---|---|---|
| >= 200 trades | yes | 642 |
| mean R >= +0.10 | yes | +0.475 |
| 95% lower bound of mean R > 0 (month blocks) | yes | +0.150 |
| mean R > 0 at 2x costs | yes | +0.433 |
| mean R > 0 without the best 2% of trades | yes | +0.063 |
| beats entering every day (units of 2 ATR) | yes | +0.474 vs +0.132 |
| sum of R > 0 in >= 4/5 windows | yes | +181.0 -36.5 +33.0 +54.1 +73.2 |
| Calmar >= basket + 0.25 | yes | 0.53 vs -0.01 |
| max DD <= 75% of the basket's | yes | 40.4% vs 92.2% |

**PASS: the holdout needs a separate approval**

Coins, sum of R (count):
worst: LTC -8.5 (27), ARB -6.6 (10), BCH -6.1 (11), WLD -5.8 (8), ORDI -5.3 (7), BOME -5.2 (6), ATOM -4.3 (9), FIL -3.9 (8)
best: XRP +62.4 (31), SOL +44.9 (26), BNB +38.7 (39), ADA +37.7 (27), ETH +36.4 (34), DOGE +29.5 (21), VET +23.8 (7), AVAX +16.0 (19)

## Diagnostics after the run (not gates; computed after seeing the result, nothing was changed or rerun)

Correctness:
- No look-ahead: with the data cut at 2021-06-10, 2022-09-03, 2023-12-17 and 2025-02-20, all earlier trades are identical.
- A separate implementation in plain loops gives the same 640 closed trades and the same mean R (+0.4735).
- Survivorship: Binance's file archive has 794 USDT spot pairs; one (NBTUSDT) is missing from the API used here.
- A second replay of the cash gives the same final NAV (2.896).

How strong the pass is:

| exit window | trades | mean R | NAV contribution |
|---|---|---|---|
| 2020-05 to 2021-11 | 201 | +0.900 | +1.417 |
| 2021-11 to 2022-11 | 88 | -0.415 | -0.247 |
| 2022-11 to 2023-11 | 102 | +0.323 | +0.088 |
| 2023-11 to 2024-11 | 149 | +0.363 | +0.002 |
| 2024-11 to 2025-11 | 102 | +0.718 | +0.277 |

- **Most of the money was made in 2020-21.** NAV peaked on 2021-09-06 and never passed that peak on dev. From 2021-11-28 the
  portfolio returned -1.1% a year with a 35.1% drawdown.
- Without the first window: 441 trades, mean +0.281R, one-sided 95% lower bound -0.130R, so not significant.
- One trade (XRP, 2024-11-11, +51.2R) is 17% of the total R. The median trade is -0.63R.
- NAV by calendar year, rule / basket: 2020 +10% / +51%, 2021 +165% / +245%, 2022 -24% / -84%, 2023 +39% / +71%,
  2024 -8% / +26%, 2025 +2% / -46%.
- This is look 35 on overlapping history; one pass among many tries is weaker evidence than a single test.
