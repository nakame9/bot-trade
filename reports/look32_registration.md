# Look #32: score v2 (EMA 34/50/89/200, structure H1/H4, price action, OI, ADX14, CVD) for the daily 09:30 signal
— registration (written 2026-11-29, before any #32 run)

Look 32 on dev [2020-05-28, 2025-11-28) (holdout already used: forward data only after this). Requested by the user
for step 1 of the engine. Code: `signals.features2 / points2 / call2` as committed with this file.

## Score v2 (per side, sum 10; tie -> D1 trend side)
| component | pts | LONG gets it when (SHORT mirrored) |
|---|---|---|
| ema | 2 / 1 | EMA34 > EMA50 > EMA89 > EMA200 on the timeframe -> 2; else close > EMA200 -> 1 |
| struct_h4 | 2 | H4 break-of-structure bias LONG (5-bar fractal swings, known 2 bars late) |
| struct_h1 | 1 | H1 break-of-structure bias LONG |
| adx | 1 | ADX14 >= 20 and +DI > -DI |
| pa | 1 | last candle bullish and closes in the top 30% of its range |
| oi | 1 | open interest up over 24 h and price up over 24 h (OI stamped >= 5 min before the close) |
| cvd | 1 | taker buy - taker sell summed over the last 24 h > 0 |
| rsi | 1 | 50 < RSI14 <= 70 |
OI source: `sum_open_interest` from the market-data branch (data.binance.vision metrics, from 2020-09-01; before
that the OI point is 0 for both sides).

## Rule (#32)
The bot's daily signal with the v2 side: decide at 02:30 UTC on the last closed H4 bar (features on H4), market entry at
the 02:31 UTC M1 open, SL 1.5 ATR14 (H4), TP 1.5R, close 16:30 UTC; fees 0.05%/side, slippage 0.02%/side, funding.
Control: the same with the current 0-10 score (v1).

## Gates (dev)
1. >= 200 trades. 2. Expectancy >= +0.10R. 3. Max DD <= 25R. 4. Expectancy > 0 at 2x costs.
5. Mean R/day > control. 6. Profit in >= 4 of 5 equal dev windows.

## Reported, not gated
Expectancy by v2 score; share of days v1 and v2 pick the same side.

## Use in the bot
The user asked for these inputs in the engine. Whatever the result, the report states it; switching the bot to v2 is the
user's call after seeing it.
