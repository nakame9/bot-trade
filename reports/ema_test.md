# EMA component in the daily score: test (user request 2026-12-14)

Rule and component: ema_test.py docstring. Same entries/exits as the bot; only the side can change. BTC is in-sample (the score was built there); ETH/SOL/BNB were used once before, for the exit test.

| exit (SL ATR, TP R, breakeven) | filled | win | TP share | expectancy | 2x costs | max DD | total | windows up |
|---|---|---|---|---|---|---|---|---|
| BTCUSDT bot score 0-10 | 1957 | 47.0% | 4% | -0.016R | -0.045R | 43.9R | -30.8R | 1/5 |
| BTCUSDT + EMA (0-12) | 1961 | 47.5% | 4% | -0.005R | -0.035R | 28.1R | -10.6R | 2/5 |
| ETHUSDT bot score 0-10 | 1965 | 47.5% | 4% | -0.016R | -0.038R | 48.7R | -31.0R | 1/5 |
| ETHUSDT + EMA (0-12) | 1963 | 47.7% | 4% | -0.016R | -0.038R | 51.7R | -31.0R | 1/5 |
| SOLUSDT bot score 0-10 | 1673 | 49.3% | 4% | +0.018R | +0.003R | 18.9R | +29.6R | 5/5 |
| SOLUSDT + EMA (0-12) | 1673 | 49.2% | 4% | +0.013R | -0.002R | 27.4R | +21.7R | 3/5 |
| BNBUSDT bot score 0-10 | 1881 | 46.4% | 6% | -0.008R | -0.034R | 33.4R | -15.9R | 2/5 |
| BNBUSDT + EMA (0-12) | 1875 | 46.1% | 5% | -0.011R | -0.036R | 55.2R | -21.1R | 1/5 |

Share of H4 bars where the EMA point changes the side: BTCUSDT 13%, ETHUSDT 14%, SOLUSDT 14%, BNBUSDT 13%.
ETH/SOL/BNB pooled: bot -0.003R, + EMA -0.006R over 5511 trades.

