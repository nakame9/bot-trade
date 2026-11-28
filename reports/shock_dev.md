# H2 shock reversal dev report

H2 shock reversal, dev run (PLAN.md section 11). Runs once on DEV [2020-05-28, 2025-11-28); holdout cut off before anything runs.
Gates: >= 250 trades, expectancy >= +0.10R, profitable >= 4/5 windows (by exit time), expectancy > 0 with doubled fee+slippage.
Diagnostics only: before/after 2021-07-12 (publication), cost in R, long/short, SL vs time exits.

Funding: 6812 records, markPrice fallback (M1 open) on 4536, still missing 0

Signals in dev: 527 (long 260, short 267); scorable 527

505 trades | win 45.5% | exp -0.090R | exp 2x cost -0.138R | PF 0.58 | maxDD 47.9R | total -45.4R | max losing streak 9

windows R [-8.4, -15.4, -3.1, -9.0, -9.5], trades [148, 91, 79, 97, 90] -> profitable 0/5

time exits 91% (exp +0.006R) | SL exits exp -1.049R

long 254 trades exp -0.074R | short 251 trades exp -0.106R

cost in R: median 0.047, p90 0.072

before 2021-07-12: 125 trades exp -0.050R | after: 380 trades exp -0.103R

## Gates
FAIL: exp < 0.10R, profitable < 4/5, exp 2x <= 0

**No candidate -> stop this branch, holdout stays closed**
