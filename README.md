# bot-trade

Telegram signal bot for BTCUSDT (Binance USDⓈ-M perpetual), with the research behind it.
**Paper only: it sends signals and tracks them, it places no orders. No rule has an edge after costs that held on new data** (35 looks, one on US stocks, two on gold, see
below). Not financial advice.

## What runs

| Where | What | How |
|---|---|---|
| Your PC (Windows Task Scheduler task `bottrade-bot`, at logon) | `/btc` or `/btc 1h`, `/btc 4h` in Telegram; automatic H1/H4 signals | `start_bot.ps1` -> `python bot.py loop` |
| GitHub Actions `signal` (09:30, 10:31, 23:31 VN) | Daily signal at 09:30 VN, tracked to TP / SL / 23:30 VN close, win/loss streak | `python bot.py cron`, state on branch `bot-state` |
| GitHub Actions `collect` (daily 10:20 VN) | Copy of Binance public futures data: 5-min open interest, long/short ratios, taker ratio (from 2020-09), funding | `python collect.py`, files on branch `market-data` |

Binance Futures blocks GitHub runners (HTTP 451): on GitHub the bot falls back to Binance spot data (no funding).
Secrets: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` (user environment variables on the PC, repository secrets on GitHub).

## How a signal is decided

1. `signals.features`: closed bars only. D1 close vs EMA200, EMA50-H4 slope, prior-day high/low, H4 swings, RSI14,
   volume vs its 20-bar mean, taker buy share, ATR14, funding, market structure (HH/HL/LH/LL on H4 and H1).
2. `signals.points`: score each side 0-10: D1 trend 2, H4 trend 2, RSI 2, level 1, room to TP 1, volume 1, taker 1.
3. `signals.call`: the side with the higher score (tie: D1 trend). There is no minimum score.
4. `bot.make_call`: entry at the live price, SL 1.5 ATR of the timeframe (daily: 2.0 ATR H4 since 2026-12-08), TP 2R (`/btc`) or 1.5R (daily).
   The daily 09:30 signal is a limit at that price, valid 60 min, filled only if traded through (look #28);
   unfilled days are skipped. Market structure is shown in the message but does not decide.

Trades are tracked on M1 bars from their entry minute (`bot.track`): SL first if SL and TP share a minute, gaps
through SL fill at the open; R after fees and slippage uses the backtest's formula. The streak counts daily trades
closed at TP or SL; 23:30 closes only add to the P&L.

## Results (dev 2020-05-28 to 2025-11-28; holdout 2025-11-28 to 2026-11-28, now used)

| Look | Idea | Result per trade | Report |
|---|---|---|---|
| 1-24 | EMA trends, breakouts, ORB, fades, carry, momentum, vol targeting, Donchian (H1 to D1) | all failed | git history at `3f86be4` (README, PLAN.md) |
| 25 / 26 | Prior-day breakout + 0-6 score, H1 / H4 | H1 -0.10R (grade A); H4 A +0.25R on 23 trades only | `reports/scoring_dev.md` |
| /btc | 0-10 score on every H1 bar | every score 3-10 negative, PF < 1, corr(score, R) +0.01 | `reports/score_levels_dev.md`, `reports/gross_net_by_score.md` |
| 27 | 0-10 score on H4 | +0.014R, fails 4/6 gates | `reports/look27_dev.md` |
| daily | 09:30 rule, 2 timeframes x 4 TPs | best H4 TP 1.5R: -0.046R | `reports/daily_choice_dev.md` |
| 28 | Limit entry for the daily rule | -0.021R, fails 4/6, ran in the bot until 2026-12-08 | `reports/look28_dev.md` |
| 29 | Coinbase premium side | -0.055R | `reports/look29_dev.md` |
| 30 | Fade the global long/short ratio | -0.026R | `reports/look30_dev.md` |
| 31 | SMC: H4 BOS bias + fresh H1 FVG | -0.024R (+0.002R without the bias) | `reports/look31_dev.md` |
| 32 | Score v2: EMA 34/50/89/200, structure, PA, OI, ADX, CVD | -0.063R | `reports/look32_dev.md` |
| 33 | Market structure HH/HL/LH/LL in the score | -0.032R | `reports/look33_dev.md` |
| 34 | User's SD indicator (Pine as written), H4, one position, 24h | -0.076R over 889 trades, worse than the reverse side; fails 5/6. Last BTC look (discussion 20 stop rule) | `reports/look34_dev.md` |
| exits | 24 SL/TP/breakeven exits for the daily rule on BTC dev; pick SL 2.0 ATR TP 1.5R | -0.016R (bot -0.021R); **runs in the bot** | `reports/blind_search_btc.md` |
| blind | Daily rule on ETH/SOL/BNB (never used): bot exit vs pick | pooled -0.009R vs -0.003R, fails | `reports/blind_test.md` |
| 35 | Donchian 20/10 (look 17, unchanged) on the 20 largest coins, D1, spot, long only | dev +0.475R over 642 trades, passes 9/9 gates, mostly from 2020-21; **holdout 2026 -0.024R over 104 trades, fails** (no better than buying any day). Stopped | `reports/look35_dev.md`, `reports/look35_holdout.md` |
| D1 (US) | One intraday trade a day on 8 US stock/ETF perps, side of the first hour, 10:30-12:30 ET | -0.023R over 494 trades (gross +0.021R), fails 3/6 gates. US research stopped | `reports/us_dev.md` |
| G1 / G2 (gold) | 09:30 VN limit, closed 23:30, on PAXG 2020-25: 20-session momentum / 10-year real yield change | G1 -0.132R over 1129 trades, G2 -0.064R over 1084 (always LONG -0.052R); both pass 1/6 gates. Gold research stopped | `reports/gold_dev.md` |
| holdout | Daily rule (market entry) on 2026 | -0.041R over 365 trades, matches dev | `reports/holdout_daily.md` |

Costs are the main problem: gross about +0.03R per trade against 0.06R (H4) to 0.48R (M5) of fees and slippage.
Each look was registered before its single dev run (`reports/look*_registration.md`). The holdout is used, so a new
rule can only be confirmed on forward data: the bot journals every trade with net R in `signals.db`.

## Files

| File | Role |
|---|---|
| `bot.py` | Telegram bot: messages, `/btc`, daily signal, tracking, `loop` / `cron` |
| `signals.py` | Features, scores, market structure |
| `core.py` | Indicators and the M1 trade simulator used by every backtest |
| `data.py` | Binance REST download (H1, M1, funding) into `data/` (gitignored) |
| `collect.py` | Binance public-data copy for the `market-data` branch |
| `backtest.py`, `daily_backtest.py`, `look27.py` ... `look35.py`, `blind_test.py`, `ema_test.py`, `us.py`, `gold.py`, `holdout_daily.py` | Research runs, one per look |
| `test_core.py` | Tests: `python test_core.py`; also `python signals.py` and `python look31.py check` |
| `discussion_log_16_*.md`, `discussion_log_17_*.md` | Planning discussions (Codex, Claude; Gemini out of quota) |

## Run

Python 3.11, `pip install -r requirements.txt`.

```
python test_core.py          # tests
python bot.py status 4h      # what /btc 4h would answer now
python bot.py loop           # the PC bot (the scheduled task runs this via start_bot.ps1)
```
