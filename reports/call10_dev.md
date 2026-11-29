# /btc 10-point call, dev check (BTCUSDT perp, H1)

Every H1 bar in dev [2020-05-28, 2025-11-28), side = higher 0-10 score, entry M1 open 60 s after the close, SL 1.5 ATR, TP 2.0R, max 24 h, fees + slippage + funding. Calls overlap: mean R per call, not a P&L.

| score | calls | win | mean R | mean R (2x costs) |
|---|---|---|---|---|
| 3 | 127 | 13.4% | -0.643 | -0.743 |
| 4 | 4738 | 37.2% | -0.101 | -0.225 |
| 5 | 14876 | 37.3% | -0.104 | -0.250 |
| 6 | 13608 | 35.0% | -0.155 | -0.292 |
| 7 | 10247 | 36.6% | -0.107 | -0.252 |
| 8 | 3380 | 37.2% | -0.094 | -0.241 |
| 9 | 656 | 38.7% | -0.025 | -0.184 |
| 10 | 80 | 37.5% | -0.130 | -0.320 |

All calls: 47712, mean -0.119R. Score >= 7 by year: 2020 +0.072R, 2021 -0.099R, 2022 -0.076R, 2023 -0.163R, 2024 -0.106R, 2025 -0.174R
