# H4/D1 dev report

H4/D1 branch, dev run (PLAN.md section 10). Runs once on DEV [2020-05-28, 2025-11-28); holdout data is cut off before anything runs.
Gates: median trades/yearly window >= 50 (feasibility, reported first), total >= 200, profitable >= 3/5 windows (by exit date),
max DD <= 25R, expectancy >= 0.10R, PF >= 1.2, expectancy with doubled costs > 0. Pick highest expectancy; tie J -> K -> L.

H1: 2019-09-08 17:00:00+00:00 -> 2025-11-27 23:00:00+00:00 | 54535/54535 | missing 0 | invalid 0

M1: 2019-09-08 17:57:00+00:00 -> 2025-11-27 23:59:00+00:00 | 3272042/3272043 | missing 1 | dup 0 | invalid 0 | gaps (first 5) [('2019-09-08 18:59:00+00:00', '0 days 00:02:00')]

Funding: 6812 records, markPrice fallback (M1 close) on 4536, still missing 0

Signals in dev: 508 (long 355, short 153)

## J: SL 2.0 ATR(14) H4, hold <= 7d
feasibility: median trades per yearly window 43 (windows [68, 41, 50, 42, 44])

245 trades | win 38.8% | exp +0.000R | exp 2x cost -0.047R | PF 1.00 | maxDD 19.0R (4.8% at 0.25%/trade) | total +0.1R | max losing streak 6 | time exits 19% (exp +0.345R)

window R [2.7, 3.8, -13.9, 5.4, 2.1] -> profitable 4/5 | long 176 trades exp +0.010R, short 69 trades exp -0.025R

## K: SL 3.0 ATR(14) H4, hold <= 7d
feasibility: median trades per yearly window 38 (windows [56, 37, 39, 36, 41])

209 trades | win 42.1% | exp -0.050R | exp 2x cost -0.081R | PF 0.90 | maxDD 24.1R (6.0% at 0.25%/trade) | total -10.4R | max losing streak 12 | time exits 42% (exp +0.292R)

window R [5.7, -2.2, -9.8, 2.9, -7.0] -> profitable 2/5 | long 147 trades exp -0.043R, short 62 trades exp -0.065R

## L: SL 2.0 ATR(14) H4, hold <= 14d
feasibility: median trades per yearly window 40 (windows [57, 34, 43, 38, 41])

213 trades | win 38.0% | exp +0.036R | exp 2x cost -0.011R | PF 1.06 | maxDD 16.5R (4.1% at 0.25%/trade) | total +7.7R | max losing streak 7 | time exits 8% (exp +0.503R)

window R [3.7, 5.1, -12.5, 5.6, 5.7] -> profitable 4/5 | long 155 trades exp +0.048R, short 58 trades exp +0.003R

## Gates
- J: FAIL: median trades/yr < 50, exp < 0.10R, PF < 1.2, exp 2x <= 0
- K: FAIL: median trades/yr < 50, profitable < 3/5, exp < 0.10R, PF < 1.2, exp 2x <= 0
- L: FAIL: median trades/yr < 50, exp < 0.10R, PF < 1.2, exp 2x <= 0

**Candidate: NONE -> stop the H4/D1 branch, holdout stays closed**
