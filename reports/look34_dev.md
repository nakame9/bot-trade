# Look #34 dev run: the user's SD indicator (Pine as written), BTCUSDT perp H4

Registration: reports\look34_registration.md. Run once, 2026-12-07. Dev [2020-05-28, 2025-11-28).

Signals: 1253; trades (one position, fill between SL and TP): 889.

| | trades | win | PF | expectancy | 2x costs | max DD | total | TP / SL / 24h |
|---|---|---|---|---|---|---|---|---|
| SD | 889 | 44.1% | 0.75 | -0.076R | -0.121R | 68.3R | -67.6R | 15% / 19% / 66% |
| reverse (control) | 889 | 49.3% | | -0.016R | -0.061R | | -14.5R | |

| gate | pass | value |
|---|---|---|
| >= 200 trades | yes | 889 |
| >= +0.10R | NO | -0.076R |
| max DD <= 25R | NO | 68.3R |
| > 0 at 2x costs | NO | -0.121R |
| mean R(SD) - R(reverse) > 0 | NO | -0.060R |
| >= 4/5 windows up | NO | -12.0 -3.3 -16.6 -15.4 -20.3 |

By side: SELL -0.088R (n=478), BUY -0.062R (n=411).

**Result: FAIL** (1/6 gates).
