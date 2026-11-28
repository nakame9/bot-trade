# BTC H2 rule dev report (PLAN.md 21)

PLAN.md section 21, BTC: the H2 bar 00:00-02:00 UTC sets the side (close >= open -> LONG, else SHORT).
Entry at the 02:01 M1 open, SL 1 x ATR(14) H2, TP 2R, exit at the 23:58 M1 close. One dev run.
  python h2rule.py    -> reports/h2rule_btc_dev.md

M1 dev: 2894400/2894400 bars, missing 0, dup 0, invalid 0 | funding records 6812, markPrice fallback 4536


2010 trades | win 34.7% (TP hit 24.7%) | exp -0.147R | exp 2x re-filled -0.290R | PF 0.78 | maxDD 305.1R | total -296.4R | time exits 18% (exp +0.213R)

Always LONG: exp -0.117R | maxDD 238.4R | total -234.9R

Window R (by exit) [-83.6, -29.3, -71.4, -58.0, -54.1]

Days without a trade: 0


| gate | result |
|---|---|
| trade on 100% of days | PASS |
| expectancy >= +0.10R | FAIL |
| doubled costs (re-filled): expectancy > 0 | FAIL |
| expectancy > always-LONG | FAIL |
| profitable >= 4/5 windows | FAIL |
| max DD <= 25R | FAIL |

**BTC: FAILED -> stop BTC, holdout stays closed**


Report only (not gates):

- long 1008 trades exp -0.138R; short 1002 trades exp -0.157R
- cost in R (round trip): median 0.125R
- longest losing streak 13; 95th percentile from block bootstrap 19
- BTC-only portfolio (0.20% risk/trade, day/week locks): final NAV 0.5944, max DD 41.44%, trades blocked by locks 0