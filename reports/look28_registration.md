# Look #28: limit-order entry for the daily 09:30 rule — registration (written 2026-11-29, before any #28 run)

Base rule = the bot's daily signal as of commit ce783a1 (`bot.DAILY_*`, simulated in `daily_backtest.py`): decide at
09:30 VN (02:30 UTC) on the last closed H4 bar, 0-10 score side (`signals.call`), SL 1.5 ATR14 (H4), TP 1.5R, close at
23:30 VN (16:30 UTC). Dev [2020-05-28, 2025-11-28). This is look 28 on the same dev data. Idea from the cost diagnostic
(reports/gross_net_by_score.md): costs (~0.15R) dwarf the gross edge (~+0.03R).

## Rule (#28)
- P = open of the 02:31 UTC M1 bar. SL = P - d x 1.5 ATR, TP = P + d x 1.5 x 1.5 ATR (levels fixed from P).
- Entry: limit order at P, valid 60 minutes (02:31-03:30 UTC). Filled only if a later M1 bar trades strictly
  through P (long: low < P; short: high > P), starting with the 02:31 bar itself. Fill price P, maker fee, no slippage.
  Not filled in 60 minutes -> no trade that day (0R).
- After the fill: same exits as the base rule (SL first if SL and TP in the same minute, gaps through SL fill at the open),
  scanning from the fill minute onward (the fill minute counts for SL only, conservatively).
- Costs (assumed, Binance USDⓈ-M VIP0; check the user's tier): maker 0.02%, taker 0.05%. TP exit = maker, no slippage.
  SL and 23:30 exits = taker + 0.02% slippage. Funding as in daily_backtest.py.
- Control = the base rule with market entry (daily_backtest.trades, 4h, TP 1.5R), same days.

## Gates (dev)
1. >= 200 filled trades. 2. Expectancy >= +0.10R per filled trade. 3. Max drawdown <= 25R.
4. Expectancy > 0 with all fees and slippage doubled. 5. Mean R per day (unfilled days 0R) > control.
6. Profit in >= 4 of 5 equal dev windows.

## Reported, not gated
Fill rate; expectancy of the control on the days #28 did not fill (adverse-selection check).

## Stop rule
Fail -> the entry change is not adopted; the bot keeps market entry.
