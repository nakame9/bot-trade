# Blind test: the bot's daily rule and the BTC-picked exit on ETH, SOL, BNB (run once)

Protocol: reports\blind_registration.md. Pick from reports\blind_search_btc.md: (2.0, 1.5, False). Bot exit: (1.5, 1.5, False). Same dev dates as BTC [2020-05-28, 2025-11-28); a symbol starts when its D1 EMA200 exists.

| exit (SL ATR, TP R, breakeven) | filled | win | TP share | expectancy | 2x costs | max DD | total | windows up |
|---|---|---|---|---|---|---|---|---|
| ETHUSDT (1.5, 1.5, False) (bot) | 1965 | 47.1% | 9% | -0.019R | -0.048R | 58.8R | -38.1R | 1/5 |
| ETHUSDT (2.0, 1.5, False) (pick) | 1965 | 47.5% | 4% | -0.016R | -0.038R | 48.7R | -31.0R | 1/5 |
| SOLUSDT (1.5, 1.5, False) (bot) | 1673 | 49.1% | 9% | +0.022R | +0.003R | 23.2R | +36.9R | 4/5 |
| SOLUSDT (2.0, 1.5, False) (pick) | 1673 | 49.3% | 4% | +0.018R | +0.003R | 18.9R | +29.6R | 5/5 |
| BNBUSDT (1.5, 1.5, False) (bot) | 1881 | 45.9% | 10% | -0.024R | -0.057R | 63.8R | -45.7R | 2/5 |
| BNBUSDT (2.0, 1.5, False) (pick) | 1881 | 46.4% | 6% | -0.008R | -0.034R | 33.4R | -15.9R | 2/5 |

Pooled: bot -0.009R over 5519; pick -0.003R over 5519.

**Result: FAIL** (pass = pooled pick expectancy > 0 and > the bot's).
