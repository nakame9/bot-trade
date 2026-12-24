# Gold dev run (PAXG spot proxy, XAUUSDT costs)

Registration: reports\gold_registration.md. Run once, 2026-12-24. Dev [2020-10-01, 2025-12-11).

| rule | filled | expectancy | PF | max DD | R/day | 2x costs | windows | gates |
|---|---|---|---|---|---|---|---|---|
| G1 | 1129 | -0.132R | 0.63 | 157.3R | -0.1105 | -0.191R | -36.8 -21.0 -33.8 -38.4 -18.8 | 1/6 |
| G2 | 1084 | -0.064R | 0.80 | 70.4R | -0.0519 | -0.122R | -20.3 -2.0 -11.6 -10.4 -25.6 | 1/6 |
| control LONG | 1124 | -0.052R | 0.84 | 78.5R | -0.0437 | | -13.6 -19.4 -28.5 -13.3 +15.8 | |

Reported, not a gate. G1: with maker 0.02% / taker 0.05% (no promo) -0.164R; exits time 811, SL 243, TP 75
Reported, not a gate. G2: with maker 0.02% / taker 0.05% (no promo) -0.097R; exits time 784, SL 214, TP 86

Gates: >=200 filled, expectancy >= +0.10R, max DD <= 25R, 2x costs > 0, R/day > control, >=4/5 windows.
**Result: no rule passes, gold research stops.**

## Reading (after the run, not gates)
- A separate minute-by-minute implementation gives the same trades with identical R (G1 1129, G2 1084, LONG 1124).
- Net 95% intervals: G1 -0.174R to -0.089R, G2 -0.109R to -0.020R, LONG -0.096R to -0.009R. All below zero, so far from the
  +0.10R asked for; this is not a lack of trades.
- Before costs: G1 -0.073R, G2 -0.007R, LONG +0.005R. Neither rule has a gross edge for costs to eat.
- The limit entry picks the worse days: the move from 02:30 to 16:30 UTC in the rule's direction averages, filled vs
  unfilled, -0.07R vs +0.17R (G1), +0.01R vs +0.14R (G2), 0.00R vs +0.16R (LONG). Counting every day it is still only
  -0.03R, +0.03R and +0.02R, under the cost of a trade.
- G1 losing more than its costs is not a reason to trade the reverse: that would be a new look, and the registration ends here.
- Per the registration the gold research stops; the XAUUSDT holdout stays closed.
