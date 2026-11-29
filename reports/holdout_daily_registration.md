# Holdout run of the bot's daily 09:30 signal — registration (written 2026-11-29, before downloading holdout data)

The user asked to run the live rule on 2026. This uses the holdout [2025-11-28, 2026-11-28) once. The rule failed its dev
gates (reports/daily_choice_dev.md: -0.046R/day), so this is a measurement of the rule as it runs, not an approval step.
After this run the holdout counts as used: it cannot validate any later rule.

## Rule (exactly as in bot.py at commit ace8f2c, simulated by daily_backtest.trades)
Decide at 02:30 UTC on the last closed H4 bar, side = higher 0-10 score (`signals.call`), market entry at the 02:31 UTC
M1 open with adverse slippage, SL 1.5 ATR14 (H4), TP 1.5R, close at 16:30 UTC (23:30 VN) if neither is hit; fees
0.05%/side, slippage 0.02%/side, historical funding. Perp data (Binance USDⓈ-M), not spot.

## Reported (no gate changes, no tuning)
Trades, expectancy, PF, max drawdown, total R, share of TP / SL / 23:30 closes, win/loss streaks over TP/SL trades,
expectancy with fees and slippage doubled, by quarter; always-LONG with the same execution for context; expectancy by
score 7-10. The dev gates are applied for reference: >= 100 trades, >= +0.10R, DD <= 25R, > 0 at 2x costs,
>= 3/4 quarters profitable.
