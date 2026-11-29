# Look #31: SMC — H4 break-of-structure bias, first touch of a fresh H1 fair value gap — registration
(written 2026-11-29, before any #31 run)

Look 31 on dev [2020-05-28, 2025-11-28). The holdout was used on 2026-11-29 (reports/holdout_daily.md), so a pass here
can only be confirmed by forward paper trading. Idea from the user's checklist (confluence, H4/H1 structure,
BOS/CHoCH + FVG context, R:R >= 2, freshness). Order blocks and liquidity sweeps are NOT part of this rule.

## Definitions (fixed)
- **Swing (H4):** a 5-bar fractal. Bar k is a swing high if its high is strictly above the highs of the 2 bars before and
  the 2 bars after; swing low likewise with lows. A swing is known only after bar k+2 closes.
- **H4 bias (BOS/CHoCH):** at each H4 close, if close > the latest known unbroken swing high -> bias LONG (that swing
  becomes broken); if close < the latest known unbroken swing low -> bias SHORT. Otherwise the bias stays. Used from the
  H4 close onward; no bias before the first break.
- **FVG (H1):** at the close of H1 bar i: bullish if low[i] > high[i-2], zone [high[i-2], low[i]]; bearish if
  high[i] < low[i-2], zone [high[i], low[i-2]]. Kept only if its height >= 0.25 x ATR14(H1) at bar i.
- **Freshness:** a zone is usable for 48 hours after its creation, for its first touch only. It is dead if an H1 bar closes
  beyond its far edge (bullish: close < bottom) before the touch.

## Rule (#31)
- Trade a bullish FVG only when the H4 bias at its creation is LONG, a bearish one only when SHORT.
- Entry: limit at the near edge (bullish: top; bearish: bottom), filled at the first M1 bar after creation that reaches it
  (bullish: low <= top). Fill at the limit price, maker fee, no slippage.
- SL = far edge -/+ 0.25 x ATR14(H1). TP = entry + 2R (R = entry-to-SL distance), limit (maker). Max hold 48 hours
  from the fill, then market close. In the fill minute only SL counts. SL first if SL and TP share a minute; gaps
  through SL fill at the open. SL and time exits: taker + slippage.
- One position at a time (zones whose fill comes while a trade is open are skipped).
- Costs (assumed Binance VIP0): maker 0.02%, taker 0.05%, slippage 0.02% on market exits; historical funding.
- Control: the same zones and execution with no H4 bias condition (both directions).

## Gates (dev)
1. >= 200 trades. 2. Expectancy >= +0.10R. 3. Max drawdown <= 25R. 4. Expectancy > 0 with fees and slippage doubled.
5. Total R > control. 6. Profit in >= 4 of 5 equal dev windows.

## Reported, not gated
Zones found / used, fill rate, median cost in R, TP / SL / time shares, expectancy by year.

## Stop rule
Fail -> not adopted; stop testing SMC variants on this data (forward data only).
