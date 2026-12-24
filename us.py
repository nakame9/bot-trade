"""US stocks look #D1 (intraday momentum), plan in discussion_log_19_us_stocks.md (19b), rules in
reports/us_registration.md. One trade a day on the basket's widest first hour: side = sign(prev close -> 10:30 ET),
enter 10:31 ET, SL = first-hour range, TP 1R, exit 12:30 ET.
  python us.py check     self-check on synthetic data
  python us.py dev       the single dev run on Yahoo 1h 2024-2025 -> reports/us_dev.md (refused unless locked, once)
  python us.py live      what the dry run would send now (Binance perp, PC only)"""
import csv
import json
import sys
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

import data

BASKET = ["AAPL", "GOOGL", "META", "MSFT", "NVDA", "QQQ", "SPY", "TSLA"]  # alphabetical: ties go to the first
ET = "America/New_York"
FEE, SLIP, FUND = 0.0004, 0.0002, 0.0001  # taker, slippage per side; one funding (16:00 UTC) assumed paid
DEV0, DEV1 = pd.Timestamp("2024-01-01").date(), pd.Timestamp("2026-01-01").date()
REG, DEV_REPORT, DRY = Path("reports/us_registration.md"), Path("reports/us_dev.md"), Path("data/us/dryrun.csv")
HOURS = ["09:30", "10:30", "11:30", "12:30", "13:30", "14:30", "15:30"]


def yahoo(sym, kind):
    d = json.loads(Path(f"data/us/{kind}_{sym}.json").read_text())["chart"]["result"][0]
    df = pd.DataFrame(d["indicators"]["quote"][0], index=pd.to_datetime(d["timestamp"], unit="s", utc=True).tz_convert(ET))
    divs = {pd.Timestamp(int(k), unit="s", tz="UTC").tz_convert(ET).date(): v["amount"]
            for k, v in d.get("events", {}).get("dividends", {}).items()}
    return df, divs


def sessions(h1):
    """Full sessions only (7 hourly bars 09:30..15:30): {date: DataFrame of its bars indexed 'HH:MM'}."""
    out = {}
    for day, g in h1.dropna().groupby(h1.dropna().index.date):
        if list(g.index.strftime("%H:%M")) == HOURS:
            out[day] = g.set_axis(HOURS)
    return out


def pick(first, prev_close, divs_today):
    """first: {sym: (open, high, low, close) of [09:30, 10:30)}; returns (sym, side, s) or None.
    s = (H - L) / C; side = sign of (close 10:30 + dividend going ex today) / prev close - 1."""
    sym = max(BASKET, key=lambda k: ((first[k][1] - first[k][2]) / first[k][3], -BASKET.index(k)) if k in first else (-1, 0))
    if sym not in first or sym not in prev_close:
        return None
    o, h, l, c = first[sym]
    side = int(np.sign((c + divs_today.get(sym, 0.0)) / prev_close[sym] - 1))
    return (sym, side, (h - l) / c) if side else None


def trade(bars, side, s, k=1.0):
    """bars: rows [open, high, low, close] from the entry bar to the bar before the exit, then the exit open as last
    row's 'next'. Entry at bars[0].open; SL = entry -/+ s*entry, TP 1R; SL first in a shared bar; a gap through SL
    fills at the bar open. Returns (R, why)."""
    rows, exit_open = bars[:-1], bars[-1][0]
    p = rows[0][0]
    risk = s * p
    sl, tp = p - side * risk, p + side * risk
    pin = p * (1 + side * k * SLIP)
    for i, (o, h, l, c) in enumerate(rows):
        if i and (o <= sl if side == 1 else o >= sl):
            px, why = o, "SL"
        elif (l <= sl) if side == 1 else (h >= sl):
            px, why = sl, "SL"
        elif (h >= tp) if side == 1 else (l <= tp):
            px, why = tp, "TP"
        else:
            continue
        break
    else:
        px, why = exit_open, "time"
    pout = px * (1 - side * k * SLIP)
    return (side * (pout - pin) - k * FEE * (pin + pout) - k * FUND * p) / risk, why


def run(k=1.0, long_only=False):
    h1 = {s: sessions(yahoo(s, "yahoo1h")[0]) for s in BASKET}
    d1 = {s: yahoo(s, "yahoo") for s in BASKET}
    days = sorted(set.intersection(*(set(v) for v in h1.values())))
    out = []
    for day in days:
        if not DEV0 <= day < DEV1:
            continue
        first = {s: tuple(h1[s][day].loc["09:30", ["open", "high", "low", "close"]]) for s in BASKET}
        prev = {s: d1[s][0].close[d1[s][0].index.date < day].iloc[-1] for s in BASKET}
        got = pick(first, prev, {s: d1[s][1].get(day, 0.0) for s in BASKET})
        if not got:
            continue
        sym, side, s = got
        b = h1[sym][day]
        bars = b.loc[["10:30", "11:30", "12:30"], ["open", "high", "low", "close"]].to_numpy().tolist()
        R, why = trade(bars, 1 if long_only else side, s, k)
        out.append({"day": day, "sym": sym, "side": side, "R": R, "why": why})
    return pd.DataFrame(out)


def locked(text):
    """The status line itself, not the draft's sentence that quotes it."""
    return any(line.startswith("Status: LOCKED") for line in text.splitlines())


def dev():
    text = REG.read_text(encoding="utf-8") if REG.exists() else ""
    if not locked(text) or DEV_REPORT.exists():
        sys.exit("refused: registration not locked or dev already run (one run only)")
    t, t2, c = run(), run(k=2.0), run(long_only=True)
    eq = t.R.cumsum()
    edges = pd.date_range(DEV0, DEV1, periods=6).date
    win = [t[(t.day >= a) & (t.day < b)].R.sum() for a, b in zip(edges[:-1], edges[1:])]
    pf = t.R[t.R > 0].sum() / -t.R[t.R <= 0].sum()
    dd = (eq.cummax().clip(lower=0) - eq).max()
    gates = [("trades >= 200", len(t) >= 200, len(t)), ("expectancy >= +0.10R", t.R.mean() >= 0.10, f"{t.R.mean():+.3f}R"),
             ("max DD <= 25R", dd <= 25, f"{dd:.1f}R"), ("2x costs > 0", t2.R.mean() > 0, f"{t2.R.mean():+.3f}R"),
             ("R/day > LONG", t.R.mean() > c.R.mean(), f"{t.R.mean():+.3f} vs {c.R.mean():+.3f}"),
             (">= 4/5 windows", sum(w > 0 for w in win) >= 4, " ".join(f"{w:+.1f}" for w in win))]
    lines = ["# US #D1 dev run (Yahoo 1h, 2024-2025)", "", f"Registration: {REG}. Run once, {pd.Timestamp.now():%Y-%m-%d}.", "",
             f"Trades {len(t)}; PF {pf:.2f}; exits TP {(t.why == 'TP').mean():.0%}, SL {(t.why == 'SL').mean():.0%}, "
             f"12:30 {(t.why == 'time').mean():.0%}; symbols " + ", ".join(f"{k} {v}" for k, v in t.sym.value_counts().items()), "",
             "| gate | pass | value |", "|---|---|---|"] + [f"| {g} | {'yes' if p else 'NO'} | {v} |" for g, p, v in gates]
    passed = all(p for _, p, _ in gates)
    lines += ["", f"**Result: {'PASS — holdout next' if passed else 'FAIL — US research stops'}** ({sum(p for _, p, _ in gates)}/6).", ""]
    DEV_REPORT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


def get(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.load(r)


def m1(sym, start, end):
    """Binance perp M1 bars opening in [start, end) (UTC timestamps), PC only (GitHub runners get HTTP 451)."""
    rows = get(f"{data.API}/klines?symbol={sym}USDT&interval=1m&startTime={int(start.timestamp() * 1000)}"
               f"&endTime={int(end.timestamp() * 1000) - 1}&limit=1500")
    df = pd.DataFrame(rows, columns=data.COLS)
    df.index = pd.to_datetime(df.open_time, unit="ms", utc=True)
    return df[["open", "high", "low", "close"]].astype(float)


def prev_session_end(now_et):
    """End of the previous US session: 16:00 ET of the previous weekday. ponytail: no holiday / early-close
    calendar; a holiday or early close the day before makes the reference price wrong (dry run only, logged)."""
    d = now_et.normalize() - pd.Timedelta(days=1)
    while d.dayofweek >= 5:
        d -= pd.Timedelta(days=1)
    return d + pd.Timedelta(hours=16)


def live(now=None):
    """Dry run message at 10:31 ET from Binance perp M1: the pick, side and levels. Not validated."""
    now = (now or pd.Timestamp.now(tz="UTC")).tz_convert(ET)
    t0 = now.normalize() + pd.Timedelta(hours=9, minutes=30)
    first, prev = {}, {}
    for s in BASKET:
        b = m1(s, t0.tz_convert("UTC"), (t0 + pd.Timedelta(hours=1)).tz_convert("UTC"))
        if len(b) < 60:
            continue
        first[s] = (b.open.iloc[0], b.high.max(), b.low.min(), b.close.iloc[-1])
        pe = prev_session_end(now).tz_convert("UTC")
        prev[s] = m1(s, pe - pd.Timedelta(minutes=5), pe).close.iloc[-1]
    got = pick(first, prev, {})
    if not got:
        return None, "🇺🇸 #D1 chạy thử: không có lệnh hôm nay (thiếu dữ liệu hoặc giá đứng yên)"
    sym, side, s = got
    book = get(f"{data.API}/ticker/bookTicker?symbol={sym}USDT")
    px = float(book["askPrice"] if side == 1 else book["bidPrice"])
    risk = s * px
    msg = "\n".join([f"🇺🇸 {'🟢 LONG' if side == 1 else '🔴 SHORT'} {sym}USDT · #D1 · CHẠY THỬ, chưa kiểm định",
                     f"Entry ~{px:,.2f} · SL {px - side * risk:,.2f} · TP {px + side * risk:,.2f} (±{s:.2%})",
                     f"Lý do: biên độ giờ đầu lớn nhất ({s:.2%}), {'tăng' if side == 1 else 'giảm'} từ close hôm qua → 10:30 ET",
                     f"Đóng lúc 12:30 ET ({(now.normalize() + pd.Timedelta(hours=12, minutes=30)).tz_convert('Asia/Ho_Chi_Minh'):%H:%M} VN) nếu chưa chạm SL/TP",
                     "⚠️ Đây không phải lời khuyên đầu tư"])
    return {"sym": sym, "side": side, "s": s, "bid": book["bidPrice"], "ask": book["askPrice"]}, msg


def log_dry(row):
    DRY.parent.mkdir(parents=True, exist_ok=True)
    new = not DRY.exists()
    with DRY.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["day", "time_utc", "event", "sym", "side", "s", "bid", "ask", "sent"])
        if new:
            w.writeheader()
        w.writerow(row)


def tick(send, now=None):
    """Called every minute by the PC bot: 10:31 ET on weekdays -> dry-run message + log; 12:30 ET -> log bid/ask of
    the day's pick. Once per day each (the log is the state)."""
    now = (now or pd.Timestamp.now(tz="UTC")).tz_convert(ET)
    hm, today = now.strftime("%H:%M"), str(now.date())
    if now.dayofweek >= 5 or hm not in ("10:31", "10:32", "12:30", "12:31"):
        return
    done = list(csv.DictReader(DRY.open())) if DRY.exists() else []
    seen = {(r["day"], r["event"]) for r in done}
    day_utc = str(now.tz_convert("UTC").date())
    if hm in ("10:31", "10:32") and (day_utc, "signal") not in seen:
        info, msg = live(now)
        ok = send(msg)
        log_dry({"day": day_utc, "time_utc": str(pd.Timestamp.now(tz="UTC")), "event": "signal", "sent": ok, **(info or {})})
    elif hm in ("12:30", "12:31") and (day_utc, "exit") not in seen:
        pick_row = next((r for r in reversed(done) if r["event"] == "signal" and r["day"] == day_utc), None)
        if pick_row and pick_row.get("sym"):
            book = get(f"{data.API}/ticker/bookTicker?symbol={pick_row['sym']}USDT")
            log_dry({"day": day_utc, "time_utc": str(pd.Timestamp.now(tz="UTC")), "event": "exit", "sym": pick_row["sym"],
                     "side": pick_row["side"], "bid": book["bidPrice"], "ask": book["askPrice"]})


def check():
    first = {"AAPL": (100, 102, 99, 101), "TSLA": (100, 104, 99, 98), "NVDA": (100, 105, 100, 105)}
    assert pick(first, {"AAPL": 100, "TSLA": 100, "NVDA": 100}, {}) == ("TSLA", -1, 5 / 98)  # TSLA range 5/98 > NVDA 5/105
    assert pick({"AAPL": (100, 104, 100, 100), "NVDA": (100, 104, 100, 100)}, {"AAPL": 101, "NVDA": 99}, {})[:2] == ("AAPL", -1)  # tie -> AAPL
    assert pick({"AAPL": (100, 102, 99, 99.5)}, {"AAPL": 100}, {"AAPL": 0.6})[1] == 1  # dividend gap is not a drop
    assert not locked('Status: DRAFT. Locked by\n"Status: LOCKED <date>" after') and locked("# t\n\nStatus: LOCKED 2026-12-24")
    s = 0.02  # entry 100, risk 2: LONG SL 98, TP 102
    R, why = trade([[100, 101, 99, 100.5], [100.5, 102.5, 97, 101], [101, 0, 0, 0]], 1, s)
    assert why == "SL" and abs(R - ((98 * (1 - SLIP) - 100 * (1 + SLIP)) - FEE * (100 * (1 + SLIP) + 98 * (1 - SLIP)) - FUND * 100) / 2) < 1e-9
    R, why = trade([[100, 101, 99, 100.5], [100.5, 102.5, 99, 101], [101, 0, 0, 0]], 1, s)
    assert why == "TP" and R > 0.9
    R, why = trade([[100, 101, 99, 100.5], [97, 97.5, 96, 97], [97, 0, 0, 0]], 1, s)
    assert why == "SL" and R < -1.4  # gap through SL fills at the open 97
    R, why = trade([[100, 101, 99, 100.5], [100.5, 101, 99.5, 100], [100.8, 0, 0, 0]], -1, s)
    assert why == "time" and abs(R - ((-(100.8 * (1 + SLIP) - 100 * (1 - SLIP))) - FEE * (100 * (1 - SLIP) + 100.8 * (1 + SLIP)) - FUND * 100) / 2) < 1e-9
    assert prev_session_end(pd.Timestamp("2026-12-07 10:31", tz=ET)) == pd.Timestamp("2026-12-04 16:00", tz=ET)  # Monday -> Friday
    print("ok")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "live":
        print(live()[1])
    else:
        {"check": check, "dev": dev}.get(cmd, lambda: print(__doc__))()
