# bot-trade

Research on rule-based BTC signals with strict, pre-registered backtests.
**Status: 21 hypotheses tested, none passed. BTC search stopped (PLAN.md section 17); multi-market phase A failed, phase B (SPY, E1VFVN30, ES, NQ, GC) waits for data (PLAN.md section 19). bot.py is a dry-run demo (prints a Telegram message, sends only with --send).** Details and every result: [PLAN.md](PLAN.md).

Not financial advice. This is research code: simulations of past data, no live orders.

## Pipeline

```
Binance public REST ──> data.py ──> data/*.csv (gitignored, reproducible)
                                       │
                                       ▼
                core.py: indicators, signals (no look-ahead), M1 trade simulator
                (SL-first, gaps, fees, slippage, funding), run(), metrics
                                       │
            ┌──────────────┬───────────┼────────────┬──────────┬────────────┐
            ▼              ▼           ▼            ▼          ▼            ▼
         phase0/1,     h4d1_dev.py  shock_dev.py  carry.py   orb.py   voltarget.py
         round2_dev.py
            │
            ▼
      reports/*.md  ──> PLAN.md (registration before each run, result after)
```

Each hypothesis: registered in PLAN.md (rules + pass gates) → run once on dev
[2020-05-28, 2025-11-28) → only if it passes, a separately approved single run on the
holdout [2025-11-28, 2026-11-28) → only then paper trading. The holdout is still unused.

## Results

| # | Hypothesis | Dev result |
|---|---|---|
| 1-8 | EMA trend, H1 (A-H) | best +0.08R, failed robustness |
| 9-11 | EMA trend, H4/D1 (J/K/L) | -0.05 to +0.04R |
| 12 | H2 shock reversal | -0.09R, 0/5 windows |
| 13 | Funding carry spot-perp | +1.14 pp/yr over cash, below cash 2022-25 |
| 14 | Walk-forward selection | -0.07R |
| 15 | ORB on BTC (NYSE session) | gross 0.00R, net -0.34R |
| 16 | Vol targeting BTC spot | CAGR +1.7 pp, Sharpe +0.07 vs static, DD only -5% (gate -25%) |
| 17 | Donchian 20/10 BTC spot (handbook W02) | +1.14R/trade, DD 42% vs 77%, Calmar +0.17 (gate +0.25), 5 trades in one window (gate 6) |
| 18 | H4 fade of prior-day high/low, TP at pivot | win rate 64.4% but -0.056R/trade, 1/5 windows; search stopped |
| 19 | ETH spot, weekly ETHBTC 28-day momentum (multi-market S1) | CAGR 19.7% vs 69.8% benchmark, delta < 0, 1/4 segments |
| 20 | PAXG spot, Donchian 55/20 (S2) | 9 round trips < 12: insufficient sample |
| 21 | ETH perp long/short, 28-day momentum (F1) | delta < 0, short side ~0; 3x and 10x liquidated in dev |

## Run

Python 3.11, `pip install -r requirements.txt`.

```bash
python test_core.py          # all tests, offline, synthetic data
python data.py               # fetch/refresh H1 klines; see data.py for 1m/funding
python data.py manifest      # SHA-256 of every data file -> reports/data_manifest.md
python voltarget.py          # any research script writes its report to reports/
python multimarket.py        # multi-market phase A (PLAN.md 19): ETH spot, PAXG, ETH perp
python bot.py donchian       # paper trading (PLAN.md section 16): prints the Telegram message, appends paper/journal.md
```

Costs are assumptions (`core.FEE`, `core.SLIP`, `carry.py`, `voltarget.py`): set them to your
real fee tier before any holdout run.
