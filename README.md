# bot-trade

Research on rule-based BTC signals with strict, pre-registered backtests.
**Status: 24 hypotheses tested, none passed. All their rule code was removed on 2026-11-28 at the user's request; core.py keeps only the indicators and the M1 trade simulator. Results stay in reports/ and PLAN.md. No signal is sent until a new rule passes its tests.** Details and every result: [PLAN.md](PLAN.md).

Not financial advice. This is research code: simulations of past data, no live orders.

## Layout

```
Binance public REST ──> data.py ──> data/*.csv (gitignored, reproducible)
core.py   indicators (ema, atr, resample_full), M1 trade simulator outcomes() (SL-first, gaps, fees, slippage,
          funding), run(), metrics(); no signal rules
bot.py    Telegram sender; message = symbol, side, Entry, TP, SL
reports/  results of every look; PLAN.md: registration before each run, result after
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
| 22 | BTC perp, one trade every day, 7-day momentum, SL 1 ATR D1, exit end of day | -0.020R/trade, 1/5 windows, worse than always-LONG; 5/7 gates failed |
| 23 | BTC perp, side of the 00:00-02:00 UTC H2 bar, SL 1 ATR H2, TP 2R, one trade per day (PLAN.md 21) | -0.147R/trade, 0/5 windows, -41% NAV at 0.2% risk; 5/6 gates failed |
| 24 | BTC perp, H1 EMA34 cross in the H4-stack + D1-EMA200 trend, 07:00-22:00 VN, fallback at block end, SL 2 ATR H1, TP 2R (PLAN.md 22) | -0.087R/trade, 0/5 windows, -15% NAV; 82% of entries were fallbacks; 6/7 gates failed |

## Run

Python 3.11, `pip install -r requirements.txt`.

```bash
python test_core.py          # tests, offline, synthetic data
python data.py               # fetch/refresh H1 klines; see data.py for 1m/funding
python data.py manifest      # SHA-256 of every data file -> reports/data_manifest.md
```

Costs are assumptions (`core.FEE`, `core.SLIP`): set them to your real fee tier before any holdout run.
