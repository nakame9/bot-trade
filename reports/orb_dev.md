# ORB #15 dev report

ORB #15 on BTCUSDT perp during the NYSE session (PLAN.md section 13). Dev run once on [2020-05-28, 2025-11-28); holdout cut off first.
Range: high/low of M1 bars in [09:30, 09:45) New York. Trigger: first M5 bar closing at 09:50..10:30 with close > range high (once per session).
Entry: M1 open 60s after that close; skip the session if that open <= range high. LONG only. Stop = range midpoint; R = fill - stop; target = fill + 1R;
exit at the 15:55 M1 open otherwise. SL-first in the same minute, gaps through the stop fill at the open. Taker fee + slippage both sides, funding.
Dev gates: >= 200 trades, net expectancy >= +0.05R, positive in >= 4/5 windows (by exit), expectancy > 0 with slippage doubled.

Calendar: 1374 full sessions; 2020-2021 holidays/early closes NOT from an official page (FLAGGED). Calendar vs SPY daily mismatches: none

Sessions: {'no trigger': 740, 'traded': 528, 'faded before entry': 106} | data coverage 100.00%

528 trades | win 47.3% | exp -0.335R | exp 2x slippage -0.430R | PF 0.50 | maxDD 180.6R | total -177.1R | max losing streak 6

exits: {'stop': 271, 'target': 245, '15:55': 12} | exp by exit {'15:55': -0.085, 'stop': -1.293, 'target': 0.712}

gross R -0.001 | cost in R p50 0.283, p90 0.591 | range % p50 0.601

windows R [-58.7, -14.3, -48.4, -25.1, -30.6], trades [148, 85, 84, 109, 102] -> positive 0/5 | trades in unsourced-calendar years: 158 (exp -0.387R)

## Gates
FAIL: exp < 0.05R, positive < 4/5, exp 2x slip <= 0

**No candidate -> stop ORB, holdout stays closed**
