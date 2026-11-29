# Look #29: Coinbase premium side for the daily 09:30 signal — registration (written 2026-11-29, before any #29 run)

Look 29 on the same dev data [2020-05-28, 2025-11-28). New information source: the BTC Coinbase premium
(Coinbase BTC-USD daily close vs Binance BTCUSDT spot daily close), file `premium-daily.csv` from
github.com/bykarantelicom/crypto-datasets (frozen 2026-09-10, CC0 for their computations; stored locally in data/,
not redistributed). Checked before the run: row D holds the closes of UTC day D (matches Binance spot and Coinbase
daily candles to the cent for 2024-01-01..08), so at 02:30 UTC of day D+1 the row for D is known.

## Rule (#29)
- Each dev day X: p = premium_pct of BTC for UTC day X-1. Side = LONG if p > 0, SHORT if p < 0; p = 0 or missing -> no trade.
- Execution identical to the bot's daily signal (daily_backtest.py): market entry at the open of the 02:31 UTC M1 bar
  (adverse slippage), SL 1.5 ATR14 of the last closed H4 bar, TP 1.5R, close at 16:30 UTC (23:30 VN) if neither hit;
  fees 0.05%/side, slippage 0.02%/side, historical funding.
- Control = the bot's current daily rule (0-10 score side, same execution), same days.

## Gates (dev)
1. >= 200 trades. 2. Expectancy >= +0.10R. 3. Max drawdown <= 25R. 4. Expectancy > 0 with fees and slippage doubled.
5. Mean R per day (no-trade days 0R) > control. 6. Profit in >= 4 of 5 equal dev windows.

## Reported, not gated
Always-LONG with the same execution; mean R by premium quintile (sign-adjusted for the rule's side).

## Stop rule
Fail -> not adopted; the bot keeps its current daily rule.
