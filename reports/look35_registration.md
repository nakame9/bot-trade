# Look #35: daily trend following on a 20-coin basket (Binance spot, long only): registration

Status: LOCKED 2026-12-24 (user approved; written before any #35 P&L on the basket was computed; nothing below changes).

Planned by Claude alone: Codex and Gemini were not consulted (paused since 2026-12-14).
Code: look35.py (`check`, `fetch`, `btc`, `count`; `dev` refuses to run while this file is a draft and never runs twice).

## Why
- Discussion 20 closed the search for general BTC rules. This is a new hypothesis on data the project has not used: other
  coins, chosen by the user on 2026-12-24 after the EMA test.
- Costs were larger than the gross edge on H1 and H4. Median cost of a 2 ATR stop on BTC (perp costs): 0.092R on H1,
  0.045R on H4, 0.017R on D1.
- Look #17 (Donchian 20/10 on BTC D1) came closest: +1.14R over 37 trades, but 3 trades made about 89% of the profit and it
  failed two gates. More coins give more trades; the rule itself is not changed.
- Outside evidence: Zarattini, Pagani, Barbon, "Catching Crypto Trends" (Swiss Finance Institute 25-80), an ensemble of
  Donchian channels on the 20 most liquid coins, reports a net Sharpe above 1.5. That is the authors' own backtest and a
  different variant (several lookbacks, volatility sizing); only its abstract was read.

## Approaches considered
- One Donchian 20/10, exactly #17 (chosen): nothing left to tune.
- An ensemble of lookbacks with volatility sizing, as in the paper: more choices to make after seeing #17; deferred.
- The daily 09:30 rule on more coins: already tested on ETH/SOL/BNB (reports/blind_test.md), -0.003R.

## Universe
- Every USDT pair on Binance spot, delisted ones included (`exchangeInfo` still lists them and serves their bars).
- On the first day of each month: the 20 largest by quote volume over the 30 days that ended the day before; 30 bars needed.
- Left out: BTC (already seen in #17), dollar/fiat tokens, gold tokens, wrapped or staked copies, leveraged tokens
  (`EXCLUDE` and `tradable` in look35.py).
- A missing day, or an open 1.5x away from the last close, starts a new history (LUNA 2022-05-31, FTT 2023-09-22): no signal
  uses bars from before it, and an open trade ends at the last close before it.

## Rule (look #17, unchanged)
- D1 bars, UTC. Flat in the coin, coin in this month's 20, close > highest high of the previous 20 days: buy the next open.
- Stop S0 = max(E - 2 x ATR20, lowest low of the last 10 days). No trade if the open is at or under it.
- Each day the stop rises to the 10-day low if that is higher. Exit when the day's low touches the stop, at min(open, stop).
  No TP, no time limit. A coin that leaves the 20 keeps its open trade.
- R = net P&L / (E - S0). Trades open on 2025-11-27 are closed at that close.
- Costs per side: fee 0.10% + slippage 0.10% (#17 used 0.02% on BTC; altcoins are thinner). Assumed, not measured.
- Portfolio: 5% of NAV per trade, no leverage, idle cash at 0%; a signal without cash is skipped.

## Difference from #17
D1 bars instead of M1, and the 00:00 open instead of 00:01. The same code on BTC gives 37 trades and +1.146R against
#17's 37 and +1.143R.

## Dev [2020-05-28, 2025-11-28), one run, every gate must pass
1. At least 200 trades.
2. Mean R >= +0.10.
3. One-sided 95% lower bound of mean R > 0, bootstrap of whole entry months (coins move together).
4. Mean R > 0 with fee and slippage doubled.
5. Mean R > 0 without the best 2% of trades (the weakness of #17).
6. Better than the control: the same stop and exit, bought on every day a coin is in the 20, both in units of 2 ATR. This
   separates the breakout from simply holding coins in a rising market.
7. Sum of R > 0 in at least 4 of 5 windows by exit (18 months, then 4 x 12).
8. Calmar at least 0.25 above the basket (equal weights, all money in, rebalanced monthly, same costs).
9. Max drawdown at most 75% of the basket's. Weak: about 5 positions of 5% keep the portfolio mostly in cash.

## Holdout [2025-11-28, 2026-11-28)
Not downloaded. Opened once, only after dev passes and with a separate approval. Gates: at least 60 trades; mean R > 0;
better than the control (gate 6); max drawdown at most 75% of the basket's. BTC fell over that year (known from the bot), so
a long-only rule may lose there; that counts as a fail, not as an excuse.

## Stop rule
Any failed dev gate: stop, the holdout stays closed, and the lookbacks, stops, basket size and gates are not adjusted and
rerun. Pass: holdout, then paper signals next to the daily bot.

## Seen before registration
- Counts only (reports/look35_count.md): 642 trades on 174 coins (37 of them no longer trade), all 66 months, by window
  203 / 86 / 109 / 149 / 95.
- BTC result of the same rule (#17). Earlier looks on ETH (#19, #21) and ETH/SOL/BNB (exits, EMA) used other rules.
- The five windows and the rough path of these coins in 2020-2025 are public knowledge: dev is not blind.

## Notes added 2026-12-24 after dev passed, before any holdout P&L was computed
- The user approved opening the holdout. It starts flat and in cash; the first signal can come at the close of 2025-11-28;
  trades open on 2026-11-27 are closed at that close. Earlier bars only feed the indicators and the volume ranking.
- `U` was added to `EXCLUDE`: a dollar token listed 2026-01-13 (daily volatility 0.02%), in the registered "dollar/fiat tokens"
  group but unknown to the list. It has no bars on dev, so dev does not change.
- `SNDKB` and `SPCXB` look like stock tokens. The registration does not leave such tokens out, so they stay in.
