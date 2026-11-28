# Vol targeting dev report

Look #16: BTC spot volatility targeting (PLAN.md section 14). Risk management, not a profit signal. Dev run once; holdout bars never loaded.
Every Monday at the D1 open (UTC) rebalance to w = min(1, 0.30 / sigma), sigma = sample std of the 30 daily log returns through Saturday x sqrt(365)
(sigma == 0 -> w = 1). Rest in USDT at 0%. Spot fee 0.10% + slippage 0.02% per side. Start in USDT on the first Monday, liquidate at the last D1 close.
Benchmark: static weight = mean of the dev Monday target weights, same calendar and costs. Context: buy-and-hold 100%.
Gates (per period): max DD <= 75% of static; net CAGR >= static - 2 pp; net Sharpe >= static.

Period 2020-06-01 -> 2025-11-27 | Mondays 287 | target weight mean 0.617 (min 0.26, max 1.00, at 1.0 on 8% of Mondays)

| | CAGR net | max DD | Sharpe | vol | avg BTC weight |
|---|---|---|---|---|---|
| vol target | 34.6% | 54.6% | 1.04 | 34.0% | 62% |
| static 0.62 | 32.9% | 57.3% | 0.97 | 35.9% | 62% |
| buy & hold 100% | 49.0% | 76.6% | 0.97 | 58.4% | - |

DD ratio dynamic/static 0.95 (gate <= 0.75) | CAGR diff +1.69 pp | Sharpe diff +0.07

Report only - realised vol per 28-day block vs 30% target: mean abs error 7.2%, median vol 31.1%

## Gates
FAIL: max DD not >= 25% smaller

**No candidate -> stop, holdout stays closed**
