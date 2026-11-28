# Phase 0 report

Data: 2023-07-01 00:00:00+00:00 -> 2026-11-28 04:00:00+00:00 | bars 29909/29909 | duplicates 0 | missing 0 | invalid OHLCV 0
Dev set (largest possible, holdout 6m): 2023-11-28 -> 2026-05-28 (exclusive). Holdout not read.

## Config A
raw signals 571 (long 354, short 217) | trades after 24h spacing 257 | months 30.0 | trades/month 8.58 | projected 6-month trades 51
open_time  2023-11  2023-12  2024-01  2024-02  2024-03  2024-04  2024-05  2024-06  2024-07  2024-08  2024-09  2024-10  2024-11  2024-12  2025-01  2025-02  2025-03  2025-04  2025-05  2025-06  2025-07  2025-08  2025-09  2025-10  2025-11  2025-12  2026-01  2026-02  2026-03  2026-04  2026-05
raw              4       26       17       31       26       17       12       22       18       11       29       12       25       15       20       12       13       28       22       13       24       11       13       18       29       14       16       22        9       28       14
trades           1       10        8       13       10        6        6       10        9        5       12        5       12        7       10        6       11       12       10        5       12        5        6        8       13        8        8        9        4       10        6

## Config F
raw signals 1446 (long 892, short 554) | trades after 24h spacing 343 | months 30.0 | trades/month 11.45 | projected 6-month trades 69
open_time  2023-11  2023-12  2024-01  2024-02  2024-03  2024-04  2024-05  2024-06  2024-07  2024-08  2024-09  2024-10  2024-11  2024-12  2025-01  2025-02  2025-03  2025-04  2025-05  2025-06  2025-07  2025-08  2025-09  2025-10  2025-11  2025-12  2026-01  2026-02  2026-03  2026-04  2026-05
raw              6       57       42       69       72       44       45       56       60       39       58       31       65       42       45       35       30       50       67       35       63       29       27       45       66       47       37       56       25       68       35
trades           1       11       10       13       15       10       12       12       12        8       14        7       15        9       12       10       11       13       15        8       19        8        9       10       16       12        8       14        6       14        9

## Decision (pre-registered rule: projected 6m trades of A < 100 -> 12-month holdout)
projected 51 -> holdout 12 months (2025-11-28 -> 2026-11-28); F needed (A short of sample)

## Filter block rates on raw A signals (dev, no P&L looked at)
cost > 0.25R: 9.8% (median cost 0.149R)
taker share <= 50%: 13.0% -> run config (gate 10-60%)
