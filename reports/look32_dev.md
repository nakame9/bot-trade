# Look #32 dev run: score v2 for the daily 09:30 signal

Registration: reports/look32_registration.md. Run once, 2026-11-29. Holdout already used.

| | trades | expectancy | PF | max DD | R/day | windows |
|---|---|---|---|---|---|---|
| score v2 (#32) | 1989 | -0.063R | 0.81 | 134.8R | -0.0632 | -24.1 -20.6 -46.6 -24.1 -10.3 |
| control: score v1 (current) | 1989 | -0.046R | 0.86 | 99.9R | -0.0463 | -13.6 -23.8 -24.4 -28.1 -2.1 |

Share LONG under v2: 54%.

| gate | pass | value |
|---|---|---|
| trades >= 200 | yes | 1989 |
| expectancy >= +0.10R | NO | -0.063R |
| max DD <= 25R | NO | 134.8R |
| 2x costs expectancy > 0 | NO | -0.125R |
| R/day > control (v1) | NO | -0.0632 vs -0.0463 |
| >= 4/5 windows profitable | NO | -24.1 -20.6 -46.6 -24.1 -10.3 |

**Result: FAIL** (1/6 gates).

By v2 score:

| score | n | mean R |
|---|---|---|
| 3 | 5 | +0.107 |
| 4 | 123 | +0.029 |
| 5 | 364 | -0.089 |
| 6 | 489 | -0.111 |
| 7 | 442 | -0.077 |
| 8 | 377 | -0.034 |
| 9 | 160 | +0.040 |
| 10 | 29 | -0.089 |
