# Holdout run: the bot's daily 09:30 signal on [2025-11-28, 2026-11-28)

Registration: reports/holdout_daily_registration.md. Run once, 2026-11-29. The holdout is now used.

| | trades | expectancy | PF | max DD | total | TP / SL / 23:30 | W-L (TP/SL only) | longest W / L |
|---|---|---|---|---|---|---|---|---|
| daily rule (H4, TP 1.5R) | 365 | -0.041R | 0.88 | 29.0R | -15.1R | 11% / 22% / 68% | 39W-79L | 4 / 10 |
| always LONG, same execution | 365 | -0.091R | 0.75 | 34.6R | -33.3R | 10% / 24% / 66% | 35W-88L | 5 / 19 |

With fees and slippage doubled: -0.122R/trade.

| reference gate | pass | value |
|---|---|---|
| >= 100 trades | yes | 365 |
| >= +0.10R | NO | -0.041R |
| DD <= 25R | NO | 29.0R |
| > 0 at 2x costs | NO | -0.122R |
| >= 3/4 quarters up | NO | 2025Q4:-9.8 2026Q1:-0.8 2026Q2:-5.5 2026Q3:-9.3 2026Q4:+10.2 |

By score (holdout):

| score | n | mean R |
|---|---|---|
| 3 | 2 | +0.270 |
| 4 | 111 | -0.088 |
| 5 | 81 | +0.015 |
| 6 | 116 | -0.047 |
| 7 | 48 | -0.002 |
| 8 | 7 | -0.219 |
