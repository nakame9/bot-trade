# Look #34: the user's SD indicator (myindicator.txt, Pine as written), BTCUSDT perp H4: registration

Status: LOCKED 2026-12-07 (user approved; written before any #34 P&L was computed; nothing below changes).

Plan and reasons: discussion_log_20_sd_indicator.md (Codex 5 turns, Claude 5 turns, Gemini skipped: HTTP 503).
Change after the discussion: the first-retest rule agreed there gave 8 candidates on dev (reports/look34_count.md),
under the 200 needed; the user chose (2026-12-07) to test the Pine as written instead. Only counts were seen.
Code: look34.py (`python look34.py check`; `python look34.py dev` runs once and refuses a second run).

## Rule (the Pine as written, on closed H4 bars)
- Bars: BTCUSDT perp H4 from Binance H1, UTC bins 00/04/08/12/16/20, complete bins only (signals.bars).
- ATR15 = ta.atr: RMA of the true range seeded with the SMA of the first 15 (look34.wilder_atr).
- Pivot: bar i-1 high strictly above the 15 bars before it and bar i (ta.pivothigh(high, 15, 1)); lows mirrored.
  TradingView's tie handling is not verified; exact ties are rare on BTC prices.
- Zones: supply [min(low of the pivot bar, pivot - ATR), pivot], demand [pivot, max(high of the pivot bar, pivot + ATR)],
  ATR of bar i. A new pivot replaces the same side's zone. Killed when close > supply top + 0.3 ATR (demand mirrored).
- Signal: the bar overlaps a live zone, body >= 60% of its range, and closes beyond its midpoint in the zone's
  direction (SELL in supply: close < open and close < (high+low)/2; BUY mirrored). Zones are reused; the bar right
  after the pivot can signal. A bar with both a BUY and a SELL is not traded.
- Levels (fixed at the signal bar): SELL SL = high + 1.2 ATR, TP = close - 2.3 ATR; BUY SL = low - 1.2 ATR,
  TP = close + 2.3 ATR. Fixed-RR option off.

## Execution (Pine has none; agreed in discussion 20)
- Entry: open of the M1 bar starting 1 minute after the H4 close, adverse slippage. Skipped if that fill is not
  strictly between SL and TP, or any minute of the next 24 h is missing. R measured from the fill to SL.
- One position at a time: a signal whose entry is before the open trade's exit is skipped.
- Exit on M1: SL first when SL and TP fall in one minute; a gap through SL fills at the minute open; TP at its price;
  else the close of the last minute after 24 h.
- Costs (core.py): taker 0.05% + slippage 0.02% per side, actual funding (rate x entry, longs pay a positive rate).
  Stress: fee and slippage doubled. The user's real fee tier is not verified.

## Control
Paired reverse: at each traded entry, the opposite side at the same minute with the same SL and TP distances, same
costs. Also reported: results by side.

## Data
Dev [2020-05-28, 2025-11-28) (backtest.DEV0/DEV1), Binance perp H1, M1, funding in data/. The holdout
[2025-11-28, 2026-11-28) is used (reports/holdout_daily.md) and is not opened for #34.
Seen before registration (no P&L): 1,253 Pine signals on dev H4 (reports/look34_count.md).

## Gates (dev, run once)
>= 200 trades; expectancy >= +0.10R; max DD <= 25R; expectancy > 0 with costs doubled; mean R(SD) - R(reverse) > 0;
total R > 0 in >= 4 of 5 equal dev windows.

## After dev
- Pass: measure spot vs perp signal agreement on dev (no P&L), write myindicator_v2.pine (zones, signals, levels,
  alerts on bar close only), add the SD branch to the bot (cron-job.org every 4 h, signals from spot on GitHub,
  official journal recomputed on perp), forward paper read once at 12 months and 200 closed trades, cap 18 months,
  with the dev gates.
- Fail, or short of trades: the BTC rule research ends (discussion 20 stop rule). Gold and #D1 continue.
