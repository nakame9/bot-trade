# Look #34: signal count on dev (no P&L)

BTCUSDT perp H4 from H1, dev [2020-05-28, 2025-11-28), rule in look34.py. Candidates before the one-position and fill filters, so an upper bound on trades.

Total: 8 (SELL 5, BUY 3), 1.5 a year.

| window | candidates |
|---|---|
| 2020-06-01 to 2021-12-01 | 1 |
| 2021-12-01 to 2023-06-01 | 0 |
| 2023-06-01 to 2024-12-01 | 5 |
| 2024-12-01 to 2025-11-28 | 2 |

Gate to go on (discussion 20): >= 200 candidates -> NO, stop.

## Why so few, and two other definitions (counted 2026-12-07, still no P&L)

Funnel for the registered first-touch rule on H4 (dev plus 30 warm-up days): 1,515 pivots, 657 zones replaced by a newer
pivot, 382 killed, 618 left their zone, 475 first retests, 188 of them impulse bars, 8 in the zone's direction. The bar
that first reaches a zone is nearly always moving toward it, so it is rarely a reversal candle: the first-touch rule
leaves almost nothing.

| definition | candidates on dev (H4) |
|---|---|
| first touch only (as registered in discussion 20) | 8 |
| touch episode: after the zone was left, any bar of the first run of bars overlapping it; zone used after a signal or when the run ends | 101 |
| the Pine as written (any bar in the zone, zones reused, signal on the bar right after the pivot allowed) | 1,253 |

None reaches 200 except the unmodified Pine.
