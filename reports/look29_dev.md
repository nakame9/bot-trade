# Look #29 dev run: Coinbase premium side for the daily 09:30 signal

Registration: reports/look29_registration.md. Run once, 2026-11-29. Holdout untouched.

| | trades | expectancy | PF | max DD | R/day | windows |
|---|---|---|---|---|---|---|
| premium side (#29) | 1989 | -0.055R | 0.83 | 118.1R | -0.0547 | -26.0 -6.8 -57.0 -10.2 -8.9 |
| control: 0-10 score side | 1989 | -0.046R | 0.86 | 99.9R | -0.0463 | -13.6 -23.8 -24.4 -28.1 -2.1 |
| always LONG (diagnostic) | 1989 | -0.062R | 0.81 | 123.2R | -0.0617 | -13.5 -25.2 -47.4 -11.1 -25.5 |

Share LONG under #29: 69%.

| gate | pass | value |
|---|---|---|
| trades >= 200 | yes | 1989 |
| expectancy >= +0.10R | NO | -0.055R |
| max DD <= 25R | NO | 118.1R |
| 2x costs expectancy > 0 | NO | -0.116R |
| R/day > control | NO | -0.0547 vs -0.0463 |
| >= 4/5 windows profitable | NO | -26.0 -6.8 -57.0 -10.2 -8.9 |

**Result: FAIL — not adopted** (1/6 gates).

Diagnostic, mean R of #29 trades by premium quintile (premium in %):

| quintile | n | premium from | to | mean R |
|---|---|---|---|---|
| 1 | 398 | -0.452 | -0.022 | -0.031 |
| 2 | 398 | -0.022 | +0.009 | -0.084 |
| 3 | 399 | +0.009 | +0.032 | -0.072 |
| 4 | 396 | +0.032 | +0.062 | -0.082 |
| 5 | 398 | +0.062 | +1.009 | -0.004 |
