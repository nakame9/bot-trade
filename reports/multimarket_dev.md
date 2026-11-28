# Multi-market phase A, dev (PLAN.md 19/19c), single run

Run 2026-11-28 11:32 UTC. Dev ends at the close of 2024-11-27; nothing from the holdout was downloaded.


## S1: ETHUSDT spot, dev 2020-01-01 to 2024-11-27

Round trips (counted before P&L): **33** (gate >= 12)

Benchmark weight w = 0.457 (mean daily exposure of the rule)

| | CAGR | max DD | final NAV |
|---|---|---|---|
| rule (1x) | 19.7% | 62.2% | 2.421 |
| benchmark (w) | 69.8% | 76.8% | 13.465 |
| rule, doubled costs | 17.8% | 62.2% | 2.237 |
| buy & hold 100% (reference, no costs) | 97.0% | 79.3% | 27.937 |

Mean daily delta -10.83 bp; doubled costs -11.27 bp; by segment -23.76, +3.82, -6.74, -16.63 bp

| gate | result |
|---|---|
| round trips >= 12 | PASS |
| CAGR > 0 | PASS |
| max DD <= benchmark | PASS |
| mean delta > 0 | FAIL |
| >= 3/4 segments delta > 0 | FAIL |
| doubled costs: mean delta > 0 | FAIL |

**FAILED** (3 gate(s) failed)

Report only (not gates):

- Trades: 33, win rate 45.5%, mean trade +3.99%
- long: 33 trades, win 45.5%, mean +3.99%, sum +1.32
- Yearly return rule / benchmark: 2020 +20.5% / +214.8%; 2021 +69.0% / +330.3%; 2022 +2.2% / -64.8%; 2023 +9.7% / +80.4%; 2024 +6.2% / +56.3%
- Journal, 9 steps per trade: reports/multimarket_S1_trades.csv


## S2: PAXGUSDT spot, dev 2021-01-01 to 2024-11-27

Round trips (counted before P&L): **9** (gate >= 12)

**Thiếu mẫu.** Stopped before computing P&L.


## F1: ETHUSDT perp, dev 2020-01-01 to 2024-11-27

Round trips (counted before P&L): **51** (gate >= 12)

Benchmark weight w = 0.960 (mean daily exposure of the rule)

| | CAGR | max DD | final NAV |
|---|---|---|---|
| rule (1x) | 89.2% | 69.7% | 22.916 |
| benchmark (w) | 76.1% | 99.5% | 16.112 |
| rule, doubled costs | 86.4% | 69.8% | 21.318 |
| buy & hold 100% (reference, no costs) | 97.0% | 79.4% | 27.989 |

Mean daily delta -64.64 bp; doubled costs -65.16 bp; by segment -3.71, +34.39, -252.31, -37.07 bp

| gate | result |
|---|---|
| round trips >= 12 | PASS |
| CAGR > 0 | PASS |
| max DD <= benchmark | PASS |
| mean delta > 0 | FAIL |
| >= 3/4 segments delta > 0 | FAIL |
| doubled costs: mean delta > 0 | FAIL |

**FAILED** (3 gate(s) failed)

Report only (not gates):

- Trades: 51, win rate 43.1%, mean trade +9.63%
- long: 25 trades, win 52.0%, mean +18.63%, sum +4.66
- short: 26 trades, win 34.6%, mean +0.97%, sum +0.25
- Yearly return rule / benchmark: 2020 +323.5% / +381.9%; 2021 +191.5% / +324.5%; 2022 +45.9% / -91.5%; 2023 -2.6% / +398.5%; 2024 +30.7% / +85.6%
- Journal, 9 steps per trade: reports/multimarket_F1_trades.csv

Leverage (report only; gate is 1x). Liquidation: isolated, mark D1 high/low, MMR 0.5% assumed.

| leverage | CAGR | max DD | min NAV | liquidated |
|---|---|---|---|---|
| 1x | 89.2% | 69.7% | 0.894 | no |
| 2x | 142.1% | 91.0% | 0.793 | no |
| 3x | -100.0% | 100.0% | 0.000 | 2021-05-26 |
| 10x | -100.0% | 100.0% | 0.000 | 2020-07-08 |
