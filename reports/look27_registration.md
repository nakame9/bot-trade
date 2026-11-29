# Look #27: 0-10 score on H4, BTCUSDT Perp — registration (written 2026-11-29, before any #27 run)

Agreed in discussion 17 (`discussion_log_17_upgrade.md`, Codex turns 2-5, Claude turns 2-5). Code: `signals.points()` /
`signals.call()` and weights `POINTS` as of commit eb7e9f3, unchanged. This is look 27 on the same dev data.

## Rule
- Every closed H4 bar (UTC 4h bins) in dev [2020-05-28, 2025-11-28). Features from `features(h1, funding, "4h")`:
  RSI14, ATR14, volume/MA20, taker ratio (sum taker buy / sum volume) on H4; D1 close vs EMA200 and H4 swings as now.
- Side = higher 0-10 score of LONG vs SHORT; tie -> D1 side. No score threshold: every eligible bar is a candidate.
- Eligible bar (shared by rule and control): D1 EMA200, ATR ratio and volume ratio defined; D1 close != EMA200;
  ATR14 / its 500-bar median in [0.5, 2.5]. After the side is chosen, each branch drops the bar if
  side x last known funding rate > 0.0005.
- Entry: open of the M1 bar 60 s after the H4 close, adverse slippage. SL 1.5 ATR14 (H4), TP 2R, max hold 72 h.
  One position at a time, daily -4R stop (`core.run`). Fees 0.05%/side, slippage 0.02%/side, historical funding.
- End reserve: signals only up to dev end - (4 h + 60 s + 72 h).

## Control
Side = D1 close vs EMA200 on the same eligible bars, same entry/exit/costs/position rules, own funding filter.

## Gates (all must pass on dev; holdout only after a pass and a separate approval)
1. >= 200 trades.
2. Expectancy >= +0.10R per trade, net.
3. Max drawdown <= 25R (closed-trade equity).
4. Expectancy > 0 when re-simulated with fee and slippage doubled (new fills, policy re-run).
5. Mean net R per UTC calendar day (exit day, empty days 0R) > control.
6. Profit in >= 4 of 5 equal-length dev windows.
Holdout (not run here): >= 100 trades, profit in >= 3/4 quarters, gates 2-4, one-sided 95% lower bound of the daily
R difference vs control > 0 (paired block bootstrap by day).

## Before P&L
Count eligible candidates and median cost in R (2 x (fee + slip) x price / (1.5 ATR)). < 200 candidates -> stop.

## Diagnostic only (not gated)
Expectancy, win rate, PF by score 7-10 on the same H4 candidates (overlap allowed).

## Stop rule
Fail on dev -> stop looking for rules; the bot stays a market monitor with an honest forward journal.
