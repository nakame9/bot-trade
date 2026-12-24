# Gold looks #G1 and #G2: registration

Status: LOCKED 2026-12-24 (user approved; rules written 2026-12-01 before any gold P&L was computed; nothing below changes).
#G2: registered
(2026-12-24: the condition is met, the fred-check workflow passed 15 scheduled runs in a row, 2026-12-03 to 2026-12-23.)

Plan and reasons: discussion_log_18_gold.md (Codex 5 turns, Claude 5 turns, Gemini skipped: out of quota).
Code: gold.py (`python gold.py check` self-check; `python gold.py dev` runs once and refuses a second run).

## Data
- Dev: PAXGUSDT Binance spot H1 + M1, sessions Mon-Fri (UTC date) in [2020-10-01, 2025-12-11). Proxy for gold:
  vs XAUUSDT on 8,512 shared H1 bars, price diff mean -0.041%, sd 0.305%, corr of H1 returns 0.978.
- Holdout: XAUUSDT Binance USD-M perp, [2026-01-05, 2026-12-01), opened once for one locked rule.
- DFII10 vintages from ALFRED (data/DFII10_alfred.json, downloaded 2026-12-01; no value revised since 2020).
- Seen before registration (no P&L): data quality, fill-rate estimate (84% of XAU days traded through the 02:30 price
  both ways within 60 min), signal counts on dev (G1 +1 791 / -1 537 / 0 27; G2 -1 676 / +1 622 / 0 57), 1,347 of
  1,355 dev days have the full M1 window.

## Common trade rule (rule and control)
- Decision 02:30 UTC (09:30 VN) on Mon-Fri. Days without every M1 bar in [02:29, 16:30) UTC are left out of every rule.
- Limit price P = close of the M1 bar [02:29, 02:30). Valid in minutes 02:31-03:30. Filled when price trades
  through by >= 1 tick (0.01) in a minute with volume > 0. Unfilled day = 0R.
- SL = P -/+ 1.5 x ATR14 of full 4h UTC bins built from H1 bars outside [Fri 21:00, Sun 23:00) UTC, latest bin
  closed by 02:30. TP = 1.5R, needs a touch through by 1 tick in a minute with volume > 0, not in the fill minute.
  SL first when both in one minute; a gap through SL exits at the minute open. Time exit at the close of M1 16:29.
- Costs: maker 0% on entry and TP; taker 0.04% + 0.02% slippage on SL and time exits (Binance promo rate since
  2026-03-31, "until further notice"; XAUUSDT not named in the notice: unverified). Dev funding 0 (spot).
  Holdout: fees by period (before 2026-02-04 assumed 0.02/0.05%; 2026-02-04 to 03-31 0/0.025%; then 0/0.04%) and
  actual XAUUSDT funding. Check: all fees and slippage doubled.

## Sides
- #G1: sign of C[t] / C[t-20] - 1, C = close of the H1 bar [01:00, 02:00) UTC on Mon-Fri sessions; all 21 marks
  must exist with volume > 0, else no trade. + LONG, - SHORT, 0 no trade.
- #G2: DFII10 as of vintage V = the last finished America/Chicago day at 02:30 UTC; last 5 numeric observations;
  delta = newest - oldest. delta < 0 LONG, > 0 SHORT, 0 or fewer than 5 obs or newest older than 7 days: no trade.
- Control: LONG every day.

## Gates
- Dev (each look): >= 200 filled trades; expectancy >= +0.10R; max DD <= 25R; expectancy > 0 with costs doubled;
  R/day (unfilled = 0) > control on the same days; profit in >= 4 of 5 equal dev windows.
- Only one candidate opens the holdout; #G1 first if both pass.
- Holdout: >= 100 filled trades; expectancy > 0; R/day > LONG control on the same days. Reported, not a gate:
  PAXG-XAU R/day difference on the same days with a weekly block bootstrap interval.
- Forward (paper bot): read at the 200th filled trade or month 18 with the dev gates; short of trades -> "not enough
  evidence".

## Forward bot (step 3, only if a rule passes the holdout)
- The bot only sends signals; the user trades XAUUSDT perp. Binance Futures blocks GitHub runners (HTTP 451), so the
  bot on GitHub computes the side, ATR and levels from PAXGUSDT spot (data-api.binance.vision) and DFII10 (FRED API,
  secret FRED_API_KEY).
- PAXG is not XAU: on XAU M1 2025-12 to 2026-11, PAXG/XAU-1 at 02:30 UTC had |median| 0.19% (sd 0.25%), and moved by
  a median 0.12% (90th pct 0.28%) between 02:30 and 16:30 UTC, against a typical SL distance of 0.86%. So the message
  gives SL and TP as distances from the entry (in $ and %), with the PAXG price as a reference only; the user applies
  them to the XAU price at entry.
- The journal (fill, TP/SL, 23:30 close, R after XAU costs) runs on PAXG prices and is approximate. When XAU data is
  available (PC download), the forward report also gives the same trades re-simulated on XAU and the difference.

## Stop
A look failing dev, or the candidate failing the holdout, ends the gold research. No new looks.

## Check before the lock (2026-12-24, no gold P&L computed)
- fred-check ran 1 to 19 hours after its planned 02:20 UTC because GitHub delays schedules. What it shows is that a runner can
  read the vintage; reading it at the exact decision time is not shown and only matters for a forward bot.
- Sides and ATR rebuilt from data cut at the decision time on 4 dates equal the full-data ones (no look-ahead). Counts equal
  the ones registered above. The two rules take the same side on 51% of days.
- The trade engine on driftless random minutes, no costs: LONG +0.025R, SHORT -0.005R, both within +-0.05R of zero.
- PAXG M1: 1,444 minutes missing, none invalid, 23% of minutes without a trade. Median SL distance 0.95%; an SL or time exit
  costs 0.063R.
- The stress gate doubles a maker fee of 0, so it stays 0. Reported next to the gates, not a gate: the same trades with maker
  0.02% / taker 0.05% (no promo).
- The lock guards in gold.py now read the status lines only; the draft text itself contained the words they looked for.
