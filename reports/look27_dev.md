# Look #27 dev run: 0-10 score on H4 (BTCUSDT Perp)

Registration: reports/look27_registration.md. Run once, 2026-11-29. Holdout untouched.

Eligible H4 candidates: 11299 (rule after funding filter 10898, control 10860); median cost 0.059R.

| | trades | win | PF | expectancy | 2x costs | max DD | total |
|---|---|---|---|---|---|---|---|
| rule | 1164 | 40.0% | 1.02 | +0.014R | -0.050R | 36.9R | +16.2R |
| control | 1192 | 39.3% | 0.95 | -0.033R | -0.093R | 84.4R | -38.8R |

| gate | pass | value |
|---|---|---|
| trades >= 200 | yes | 1164 |
| expectancy >= +0.10R | NO | +0.014R |
| max DD <= 25R | NO | 36.9R |
| 2x costs expectancy > 0 | NO | -0.050R |
| R/day > control | yes | +0.0081 vs -0.0193 |
| >= 4/5 windows profitable | NO | +19.1 +3.7 -4.1 +3.0 -5.5 |

**Result: FAIL — stop rule applies** (2/6 gates).

Diagnostic (not gated): rule candidates by score, each alone (overlap allowed).

| score | n | win | PF | mean R |
|---|---|---|---|---|
| 3 | 96 | 27.1% | 0.47 | -0.370 |
| 4 | 2341 | 38.0% | 0.89 | -0.064 |
| 5 | 2082 | 42.8% | 1.06 | +0.034 |
| 6 | 3982 | 39.9% | 0.98 | -0.010 |
| 7 | 1885 | 41.9% | 1.08 | +0.044 |
| 8 | 480 | 39.0% | 0.91 | -0.056 |
| 9 | 32 | 50.0% | 1.63 | +0.300 |
