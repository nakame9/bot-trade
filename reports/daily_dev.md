# Look #22 dev report: daily BTC, 7-day momentum

Look #22 (PLAN.md section 20): one BTCUSDT perp trade every day. Runs once on DEV [2020-05-28, 2025-11-28).
Direction at each D1 close: close >= close 7 days earlier -> LONG, else SHORT. Entry at the 00:01 UTC M1 open,
SL 1 x ATR(14) D1, no TP, exit at SL or at the close of the 23:58 M1 bar. Benchmark: always LONG, same everything.
  python daily.py    -> reports/daily_dev.md

H1 (dev + warm-up): missing 0, invalid 0 | M1 dev: 2894400/2894400 bars, missing 0, dup 0, invalid 0, gaps (first 10) []

Funding: 6812 records, markPrice fallback on 4536

Calendar days in dev: 2010 | signal days with a direction: 2010 (long 1077, short 933)


## Result

2010 trades | win 43.9% | exp -0.020R | exp 2x cost -0.055R | PF 0.92 | maxDD 58.1R | total -39.3R | max losing streak 12 | time exits 89% (exp +0.103R)

Benchmark always LONG: 2010 trades | exp -0.007R | exp 2x -0.042R | maxDD 41.5R | total -13.4R

Window R (by exit) [3.1, -7.4, -6.4, -10.6, -17.9]

Days without a trade: 0


| gate | result |
|---|---|
| >= 1 trade/day on average | PASS |
| 100% of days have a trade | PASS |
| expectancy >= +0.10R | FAIL |
| doubled costs: expectancy > 0 | FAIL |
| profitable >= 4/5 windows | FAIL |
| expectancy > always-LONG benchmark | FAIL |
| max DD <= 40R | FAIL |

**FAILED -> stop the rule, holdout stays closed**


Report only (not gates):

- long: 1077 trades, exp +0.005R; short: 933 trades, exp -0.048R
- cost in R (fee + slip, round trip): median 0.033R
- max DD at doubled costs: 118.1R