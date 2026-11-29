# Look #30 dev run: fade the global long/short account ratio, daily 09:30 signal

Registration: reports/look30_registration.md. Run once, 2026-11-29. Holdout untouched.

| | trades | expectancy | PF | max DD | R/day | windows |
|---|---|---|---|---|---|---|
| fade the crowd (#30) | 1845 | -0.026R | 0.92 | 68.9R | -0.0238 | +8.5 -3.9 -30.4 -13.4 -8.2 |
| control: 0-10 score side | 1989 | -0.046R | 0.86 | 99.9R | -0.0463 | -13.6 -23.8 -24.4 -28.1 -2.1 |

Share SHORT under #30: 55%.

| gate | pass | value |
|---|---|---|
| trades >= 200 | yes | 1845 |
| expectancy >= +0.10R | NO | -0.026R |
| max DD <= 25R | NO | 68.9R |
| 2x costs expectancy > 0 | NO | -0.087R |
| R/day > control | yes | -0.0238 vs -0.0463 |
| >= 4/5 windows profitable | NO | +8.5 -3.9 -30.4 -13.4 -8.2 |

**Result: FAIL — not adopted** (2/6 gates).

Diagnostic, mean R of #30 trades by quintile of ratio / 30-day median (q1 = crowd least long -> LONG):

| quintile | n | ratio/median from | to | mean R |
|---|---|---|---|---|
| 1 | 369 | 0.353 | 0.735 | -0.034 |
| 2 | 369 | 0.735 | 0.952 | -0.045 |
| 3 | 369 | 0.953 | 1.137 | -0.005 |
| 4 | 369 | 1.138 | 1.371 | -0.038 |
| 5 | 369 | 1.371 | 2.635 | -0.008 |
