# H4 prior-day fade dev report

Look #18: H4 fade of the prior-day high/low, BTCUSDT perp (PLAN.md section 17). Dev run once on [2020-05-28, 2025-11-28); holdout cut off first.
Levels: H, L, C of the UTC day before the H4 bar's OPEN; PP = (H + L + C) / 3.
LONG: H4 low < L and L < close < PP. SHORT: H4 high > H and PP < close < H. A bar through both levels is skipped.
Entry: open of the next M1 bar (the one opening at the H4 close), only if it is still inside the same range. SL = L - ATR / H + ATR,
ATR = Wilder(14) on H4 at the signal bar. TP = PP (fixed). One position; signals while in a position are ignored; no time cap; the last open position
closes at the last M1 of the period. SL first if both hit in one minute; a gap through the SL fills at the open. Taker fee + slippage both sides, funding.
Gates (dev): >= 200 trades, net expectancy >= +0.10R, positive in >= 4/5 windows (by exit), expectancy > 0 with fee and slippage doubled.
Primary metric: expectancy per trade (user decision 2026-11-28); win rate reported.

Signals in dev: 1906 (long 902, short 1004); trades 1210

**win rate 64.4% | expectancy -0.056R** | exp 2x costs -0.128R | PF 0.83 | max DD 69.7R | total -67.7R

avg win +0.43R, avg loss -0.93R | exits {'tp': 834, 'sl': 376}

long 579 exp -0.050R | short 631 exp -0.061R

cost in R p50 0.066, p90 0.116 | planned R:R p25/p50/p75 0.25/0.49/0.76

by planned R:R tercile: exp {'low': -0.038, 'mid': -0.033, 'high': -0.097}, win {'low': 0.738, 'mid': 0.69, 'high': 0.504}

windows R [-33.4, 4.8, -28.3, -6.1, -4.7], trades [308, 235, 212, 216, 239] -> positive 1/5

## Gates
FAIL: exp < 0.10R, positive < 4/5, exp 2x <= 0

**No candidate -> stop the search (PLAN.md section 17), holdout stays closed**
