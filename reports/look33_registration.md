# Look #33: market structure (HH/HL/LH/LL on H4 and H1) in the score of the daily 09:30 signal — registration
(written 2026-11-29, before any #33 run)

Look 33 on dev [2020-05-28, 2025-11-28) (holdout already used). Requested by the user; adopted only if it beats the
rule the bot runs now (the user's rule: use only the best backtest result).

## Structure (signals.swing_structure, fixed)
5-bar fractal swings, known 2 bars after the swing bar. hi = HH (+1) if the latest swing high is above the previous one,
LH (-1) if below; lo = HL (+1) / LL (-1) the same for swing lows; 0 until two swings exist. Values as known at the
bar's close.

## Score #33 (per side, sum 10; tie -> D1 trend side)
The bot's score v1 (`signals.points`) with two components replaced:
- trend_h4 (2): was EMA50 H4 slope; now H4 structure: 2 if HH and HL (LONG) / LH and LL (SHORT), 1 if one of the two.
- level (1): was prior-day high/low; now H1 structure: 1 if HH and HL (LONG) / LH and LL (SHORT).
Everything else unchanged (D1 trend 2, RSI 2, room 1, volume 1, taker 1).

## Rule and control
Rule: the bot's daily signal as it runs now (look #28: H4 features, limit entry at the 02:31 UTC M1 open valid 60 min,
fill only when traded through, SL 1.5 ATR H4, TP 1.5R, close 16:30 UTC; maker 0.02% on entry/TP, taker 0.05% +
0.02% slippage on SL/time; funding) with the #33 side. Control: the same with the v1 side (the bot now).

## Gates (dev)
1. >= 200 filled trades. 2. Expectancy >= +0.10R. 3. Max DD <= 25R. 4. Expectancy > 0 at 2x costs.
5. Mean R/day (unfilled days 0) > control. 6. Profit in >= 4 of 5 equal dev windows.

## Adoption
The bot switches its decision to #33 only if gate 5 passes (better than what runs now), as the user asked; the report
states the other gates either way. The structure line stays in the messages as information.
