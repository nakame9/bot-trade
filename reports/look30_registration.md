# Look #30: contrarian on the Binance global long/short account ratio, daily 09:30 signal — registration
(written 2026-11-29, before any #30 run)

Look 30 on dev [2020-05-28, 2025-11-28); metrics exist from 2020-09-01. New information source: crowd positioning.
Data: `count_long_short_ratio` (Binance BTCUSDT global long/short account ratio, 5-min) from the market-data branch
(data.binance.vision metrics). Checked before the run: values match the REST endpoint `globalLongShortAccountRatio`
at the same timestamps (max abs diff 0.0008 over 361 rows); whether a timestamp is the start or the end of its
5 minutes is not documented, so only rows stamped <= 02:20 UTC are used for a 02:30 UTC decision.

## Idea (stated before looking)
When more accounts than usual are long, the crowd is positioned for a rise: fade it. Measured against the trader's
own recent norm, not a fixed level (the ratio drifts over years).

## Rule (#30)
- Each dev day X: r = last ratio stamped <= 02:20 UTC of day X; m = median of the ratio over the 30 days before that
  row (8,640 five-minute rows; >= 80% present, else no trade).
- Side = SHORT if r > m, LONG if r < m, no trade if equal or missing.
- Execution identical to the bot's daily signal (daily_backtest.py): market entry at the 02:31 UTC M1 open, SL 1.5 ATR14
  of the last closed H4 bar, TP 1.5R, close 16:30 UTC (23:30 VN); fees 0.05%/side, slippage 0.02%/side, funding.
- Control = the bot's current daily rule (0-10 score side), same execution, same days.

## Gates (dev)
1. >= 200 trades. 2. Expectancy >= +0.10R. 3. Max drawdown <= 25R. 4. Expectancy > 0 with fees and slippage doubled.
5. Mean R per day (no-trade days 0R) > control. 6. Profit in >= 4 of 5 equal dev windows.

## Reported, not gated
Share SHORT; mean R by quintile of r / m; the opposite side (follow the crowd) is NOT run as a separate rule.

## Stop rule
Fail -> not adopted; the bot keeps its current daily rule.
