# Confluence scoring, dev run (BTCUSDT perp)

Dev [2020-05-28, 2025-11-28); holdout untouched. Costs: fee 0.0005, slippage 0.0002 per side, funding.
SL 1.5 ATR14, TP 2.0R. Score 0-6 = trend D1 + trend H4 + room to TP + momentum + volume + taker. Grade A >= 5, B >= 4. One position at a time (core.run).

## 1h

| | trades | win | exp | exp_2x | max_dd | total | years_up |
|---|---|---|---|---|---|---|---|
| all triggers (control) | 1498 | 0.342 | -0.141 | -0.276 | 231.510 | -211.321 | 0/6 |
| score >= 4 (A+B) | 864 | 0.354 | -0.108 | -0.252 | 111.262 | -93.623 | 1/6 |
| score >= 5 (A) | 335 | 0.358 | -0.099 | -0.256 | 50.935 | -33.085 | 1/6 |

Expectancy per score level (each trigger alone, overlap allowed):

| score | triggers | mean R |
|---|---|---|
| 1 | 44 | -0.029 |
| 2 | 292 | -0.105 |
| 3 | 703 | -0.154 |
| 4 | 635 | -0.165 |
| 5 | 298 | -0.029 |
| 6 | 57 | -0.273 |

Median cost per trade: 0.119R. Share of triggers meeting each component: {'trend_d1': '54%', 'trend_h4': '69%', 'room': '56%', 'momentum': '74%', 'volume': '59%', 'flow': '38%'}.

## 4h

| | trades | win | exp | exp_2x | max_dd | total | years_up |
|---|---|---|---|---|---|---|---|
| all triggers (control) | 739 | 0.392 | -0.006 | -0.070 | 39.194 | -4.722 | 2/6 |
| score >= 4 (A+B) | 229 | 0.384 | -0.007 | -0.078 | 35.966 | -1.527 | 3/6 |
| score >= 5 (A) | 23 | 0.478 | 0.252 | 0.169 | 3.693 | 5.785 | 6/6 |

Expectancy per score level (each trigger alone, overlap allowed):

| score | triggers | mean R |
|---|---|---|
| 0 | 11 | -0.226 |
| 1 | 84 | -0.356 |
| 2 | 329 | -0.096 |
| 3 | 464 | 0.129 |
| 4 | 242 | -0.022 |
| 5 | 25 | 0.263 |

Median cost per trade: 0.059R. Share of triggers meeting each component: {'trend_d1': '54%', 'trend_h4': '81%', 'room': '13%', 'momentum': '72%', 'volume': '50%', 'flow': '10%'}.
