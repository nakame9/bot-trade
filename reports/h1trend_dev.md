# Look #24 dev report: H1 with the H4 + D1 trend (PLAN.md 22)

Look #24 (PLAN.md section 22), BTCUSDT perp: H1 entries 07:00-22:00 Vietnam time (H1 closes 00:00-15:00 UTC),
only when the H4 EMA stack (core.trend_h4) and D1 close vs EMA200 agree. In the first aligned H4 block of the day:
the first H1 EMA34 cross with the trend (core.base), else the block's last H1 bar (fallback). SL 2 ATR(14) H1, TP 2R,
hold <= 480 min, at most one trade per day. One dev run.
  python h1trend.py    -> reports/h1trend_dev.md

M1 dev: 2894400/2894400 bars, missing 0, dup 0, invalid 0 | funding 6812 records, markPrice fallback 4536

Aligned days 1053/2010 (52.4%); rule signals 1053, of which fallback 868


1053 trades | win 41.7% | exp -0.087R | exp 2x re-filled -0.182R | PF 0.74 | maxDD 96.2R | total -91.3R | max losing streak 12 | time exits 77% (exp +0.048R)

Fallback-only benchmark: 1053 trades on 1053/1053 aligned days | exp -0.082R | total -86.4R

Window R (by exit) [-18.0, -26.5, -22.6, -6.7, -17.5]

Aligned days without a trade: 0


| gate | result |
|---|---|
| a trade on 100% of aligned days | PASS |
| expectancy >= +0.10R | FAIL |
| doubled costs (re-filled): expectancy > 0 | FAIL |
| R per calendar day > fallback-only benchmark | FAIL |
| profitable >= 4/5 windows | FAIL |
| max DD <= 25R | FAIL |
| NAV max DD <= 5% (1x and 2x costs) | FAIL |

**FAILED -> stop the rule, holdout stays closed**


Report only (not gates):

- EMA34-cross entries: 185 trades, exp -0.167R; fallback entries: 868 trades, exp -0.070R
- long 688 trades exp -0.089R; short 365 trades exp -0.083R
- D1 direction at 00:01 UTC every day: 2010 trades, exp -0.116R
- cost in R (round trip): median 0.085R
- NAV (0.20% risk/trade): final 0.8482, max DD 15.95%, blocked 0; at 2x costs final 0.7311, max DD 27.41%, blocked 0