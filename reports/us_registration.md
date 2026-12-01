# US stocks look #D1 (intraday momentum): registration

Status: DRAFT (written 2026-12-01, before any #D1 P&L was computed). Locked by changing this line to
"Status: LOCKED <date>" after the PC dry run (a few sessions, no P&L); nothing below changes after that.

Plan and reasons: discussion_log_19_us_stocks.md, part 19b (Codex 5 turns, Claude 5 turns, Gemini skipped).
User confirmed the hours (2026-12-01): message 21:31 VN (US summer) / 22:31 VN (US winter), close 23:30 / 00:30 VN.
Code: us.py (`python us.py check`; `python us.py dev` runs once and refuses a second run).

## Rule
- Basket: AAPL, GOOGL, META, MSFT, NVDA, QQQ, SPY, TSLA (Binance USD-M equity perps; S&P 500 and Nasdaq-100 via SPY/QQQ).
- Full US sessions only (7 hourly bars 09:30..15:30 ET; early closes skipped).
- Pick: the symbol with the largest s = (H - L) / C of its [09:30, 10:30) ET bar; ties to the first alphabetically.
- Side: sign of (close 10:30 + cash dividend going ex that day) / previous session close - 1; 0 -> no trade.
  (Gao, Han, Li, Zhou 2018, JFE: SPY first half-hour return predicts the last half hour; applying it to 10:30-12:30
  and to single stocks is an untested extrapolation.)
- Entry: dev at the open of the 10:30 ET hourly bar (a stand-in price); holdout/forward at the first perp trade of
  minute 10:31 ET. SL = s x entry; TP = 1R. Exit at 12:30 ET (dev: open of the 12:30 bar; perp: first trade from 12:30).
  SL first when SL and TP fall in one bar; a gap through SL fills at the bar open; TP fills at the TP price.
- Costs: taker 0.04% + 0.02% slippage per side (unverified per symbol); one funding (16:00 UTC is always inside the
  window) - dev assumes 0.01% paid; holdout uses actual funding if the position is open. Stress: all doubled.

## Data
- Dev: Yahoo 1h snapshots data/us/yahoo1h_*.json (2024-01-03..2025-12-31, 494 tradable sessions), previous close and
  dividends from data/us/yahoo_*.json. Yahoo D1 checked against Nasdaq Historical (discussion_log_19, "Kiểm dữ liệu").
- Holdout: Binance perp M1 2026-06-01..2026-11-30 (signal and fills on the perp; previous close = last perp trade of
  the previous US session), opened once.
- Seen before registration (no P&L): 494 dev trades; picks TSLA 309, NVDA 122, GOOGL 25, META 20, AAPL 15, MSFT 3;
  sides +1 261 / -1 233.

## Control
LONG on the same symbol, same entry, SL, TP and exit. Also reported: mean of LONG and SHORT on the same symbol/day.

## Gates
- Dev: >= 200 trades; expectancy >= +0.10R; max DD <= 25R; expectancy > 0 with costs doubled; R/day > LONG control;
  profit in >= 4 of 5 equal dev windows.
- Holdout: >= 100 trades; expectancy > 0; R/day > LONG. Reported: the 10:30 vs 10:31 entry difference and how often
  the perp picks another symbol or side than Yahoo on the same day.
- Forward: paper 12 months, read once with the dev gates; short of trades -> "not enough evidence".

## Stop
Failing dev or holdout ends the US research. No new looks.
