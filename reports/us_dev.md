# US #D1 dev run (Yahoo 1h, 2024-2025)

Registration: reports\us_registration.md. Run once, 2026-12-24.

Trades 494; PF 0.87; exits TP 4%, SL 2%, 12:30 94%; symbols TSLA 309, NVDA 122, GOOGL 25, META 20, AAPL 15, MSFT 3

| gate | pass | value |
|---|---|---|
| trades >= 200 | yes | 494 |
| expectancy >= +0.10R | NO | -0.023R |
| max DD <= 25R | yes | 13.0R |
| 2x costs > 0 | NO | -0.067R |
| R/day > LONG | yes | -0.023 vs -0.033 |
| >= 4/5 windows | NO | -2.4 -7.5 +6.2 +1.3 -8.9 |

**Result: FAIL — US research stops** (3/6).

## Reading (after the run, not gates)
- A separate implementation from the raw Yahoo files gives the same 494 trades with identical R.
- Before costs +0.021R per trade, costs 0.044R. 95% interval of the net mean: -0.060R to +0.013R, so the +0.10R the gate asks
  for is ruled out on this sample; this is not a lack of trades.
- 94% of trades end at 12:30: the first hour's direction says close to nothing about the next two hours.
- By symbol (net): TSLA -0.018R (309), NVDA -0.018R (122), the other 63 trades negative together. LONG -0.015R, SHORT -0.031R.
- Per the registration the US research ends here; the holdout (Binance perp, 2026-06 to 2026-11) stays closed.
