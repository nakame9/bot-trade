# Look #31 dev run: H4 BOS bias + fresh H1 FVG first touch (SMC)

Registration: reports/look31_registration.md. Run once, 2026-11-29. Holdout already used (forward only).

Zones (H1 FVG >= 0.25 ATR, in range): 3963; with matching H4 bias: 2215.

| | trades | win | PF | expectancy | 2x costs | max DD | total | TP / SL / 48h | median cost |
|---|---|---|---|---|---|---|---|---|---|
| rule #31 (with H4 bias) | 1411 | 37.6% | 0.97 | -0.024R | -0.153R | 107.8R | -34.2R | 35% / 61% / 4% | 0.109R |
| control (no bias) | 2155 | 38.5% | 1.00 | +0.002R | — | 111.9R | +3.6R | 36% / 60% / 4% | 0.112R |

| gate | pass | value |
|---|---|---|
| trades >= 200 | yes | 1411 |
| expectancy >= +0.10R | NO | -0.024R |
| max DD <= 25R | NO | 107.8R |
| 2x costs expectancy > 0 | NO | -0.153R |
| total R > control | NO | -34.2 vs +3.6 |
| >= 4/5 windows profitable | NO | +47.2 -20.0 -71.0 +5.6 +4.0 |

**Result: FAIL — not adopted** (1/6 gates).

By year (rule): 2020: 148 trades +0.140R, 2021: 269 trades +0.067R, 2022: 254 trades -0.170R, 2023: 228 trades -0.180R, 2024: 272 trades +0.065R, 2025: 240 trades -0.027R
