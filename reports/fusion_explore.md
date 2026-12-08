# Exploratory fusion of the best dev looks (not registered, in-sample)

Script fusion_explore.py, run 2026-12-07 on dev [2020-05-28, 2025-11-28). The components were chosen after their dev results were known (#25/26 H4 grade A +0.25R on 23 trades, #27 +0.014R, #31 bias, #34), so a good number here is expected by chance and proves nothing; the holdout is used.

Execution for every row: H4, entry 1 min after the close, SL 1.5 ATR, TP 2R, max 72 h, one position, taker 0.05% + 0.02% slippage per side, funding.

| set | trades | win | PF | expectancy | 2x costs | max DD | reversed side | windows up |
|---|---|---|---|---|---|---|---|---|
| breakout #25/26 alone | 739 | 39.2% | 0.99 | -0.006R | -0.066R | 39.2R | -0.096R | 2/5 |
| SD #34 alone | 648 | 39.5% | 0.93 | -0.043R | -0.107R | 53.5R | -0.050R | 2/5 |
| #27 score alone | 1164 | 40.0% | 1.02 | +0.014R | -0.050R | 36.9R | -0.153R | 3/5 |
| breakout + #27 + bias | 612 | 39.7% | 1.01 | +0.004R | -0.055R | 36.1R | -0.100R | 3/5 |
| SD + #27 + bias | 185 | 40.5% | 1.00 | +0.000R | -0.057R | 17.4R | -0.050R | 2/5 |
| fusion: (breakout or SD) + #27 + bias | 654 | 40.4% | 1.03 | +0.019R | -0.046R | 30.0R | -0.101R | 3/5 |

## The bot's daily rule with fusion filters (in-sample, not registered)

Rule #28 as the bot runs it (limit at the 09:30 VN price for 60 min, SL 1.5 ATR H4, TP 1.5R, close 23:30 VN, maker entry/TP, taker SL/close). Filtered days are no trade (0R).

| variant | days traded | filled | expectancy | 2x costs | R/day | max DD | total | windows up |
|---|---|---|---|---|---|---|---|---|
| bot now (#28) | 1989 | 1957 | -0.021R | -0.060R | -0.0207 | 57.2R | -41.7R | 1/5 |
| + bias agrees | 1459 | 1436 | -0.025R | -0.063R | -0.0176 | 51.3R | -35.4R | 1/5 |
| + event (24 h) agrees | 819 | 804 | -0.019R | -0.057R | -0.0075 | 32.1R | -15.1R | 2/5 |
| + bias + event (fusion) | 669 | 659 | -0.011R | -0.049R | -0.0038 | 29.8R | -7.5R | 3/5 |
