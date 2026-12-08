# Blind test of the bot's daily rule and an exit search: protocol

Status: LOCKED 2026-12-08 (user request 2026-12-08: blind test, as many trades as the bot, exits that raise R:R while
keeping the trade count). Written before the exit search ran and before any ETH/SOL/BNB data was read.
Code: blind_test.py (`check`, `search`, `blind`; `blind` runs once and refuses a second run).

## Why blind
34 looks used BTC dev and the BTC holdout is used. ETH, SOL and BNB perps were never loaded by any look, so they are a
set nobody has seen. The choice below is made on BTC only, written down, and then run once on the three symbols.

## Rule kept from the bot (#28)
At 09:30 VN (02:30 UTC), side of the H4 0-10 score (signals.call) on the last closed H4 bar; limit at the open of the
02:31 UTC minute, valid 60 minutes, filled only when price trades through; close at 23:30 VN. No filter is added, so
every exit variant trades exactly the bot's days (the user's "vẫn đủ lệnh").

## Exit search (BTC dev 2020-05-28 to 2025-11-28, in-sample)
24 exits: SL {1.0, 1.5, 2.0} x ATR14 H4; TP {1.0, 1.5, 2.0, 3.0} R; breakeven {off, on} (after a minute, not the fill
minute, trades to +1R before any exit, the stop moves to the entry). The bot is (1.5, 1.5, off).
Pick: highest expectancy (R per filled trade), ties to the lower max DD. Costs as #28: maker 0.02% on the entry and
TP, taker 0.05% + 0.02% slippage on SL, breakeven and 23:30 exits, actual funding. Stress: all doubled.

## Blind run (once)
ETHUSDT, SOLUSDT, BNBUSDT perps, same dev dates, same code, same costs (fee tiers per symbol not verified). Each
symbol starts when its D1 EMA200 exists. Reported per symbol for the bot exit and the pick, and pooled.
Pass: pooled expectancy of the pick > 0 and > the bot's pooled expectancy.

## What follows
- Pass: forward paper on BTC with the pick next to the bot's current exit (the bot keeps its rule meanwhile).
- Fail: the exit change is dropped; the result also tells whether the bot's rule loses on unseen symbols too.
