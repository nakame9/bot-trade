"""Offline checks of the simulator (core.py) and the Telegram message (bot.py). Run: python test_core.py"""
import numpy as np
import pandas as pd

from core import H4, outcomes, resample_full

H = pd.Timedelta(hours=1)


def test_resample_full():
    idx = pd.date_range("2024-01-01", periods=48, freq="1h", tz="UTC").delete(30)  # day 2 misses one H1 bar
    h1 = pd.DataFrame({"open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5}, index=idx)
    d1 = resample_full(h1, "1D", 24)
    assert list(d1.index) == [pd.Timestamp("2024-01-01", tz="UTC")] and d1.high.iloc[0] == 2.0
    assert len(resample_full(h1, "4h", 4)) == 11  # 12 four-hour bins, one incomplete


def test_outcomes():
    """SL wins when SL and TP hit in the same minute; positive funding costs LONG, pays SHORT."""
    idx = pd.date_range("2024-01-01", periods=40, freq="1h", tz="UTC")
    h1 = pd.DataFrame({"open": 100.0, "high": 100.2, "low": 99.8, "close": 100.0}, index=idx)
    mi = pd.date_range(idx[0], periods=70 * 60, freq="1min", tz="UTC")
    m1 = pd.DataFrame({"open": 100.0, "high": 100.0, "low": 100.0, "close": 100.0}, index=mi)
    spike = idx[0] + H + pd.Timedelta(minutes=6)
    m1.loc[spike, ["high", "low"]] = [110.0, 90.0]
    none = pd.Series(dtype=float, index=pd.DatetimeIndex([], tz="UTC"))
    out = outcomes(h1, m1, none)
    assert -1.3 < out.R_L.iloc[0] < -1 and -1.3 < out.R_S.iloc[0] < -1, out.iloc[0]
    j = 10  # no spike in its window: time exit
    fund = pd.Series([0.001], index=[idx[j] + H + pd.Timedelta(minutes=30)])
    out2 = outcomes(h1, m1, fund)
    assert out2.R_L.iloc[j] < out.R_L.iloc[j] and out2.R_S.iloc[j] > out.R_S.iloc[j]
    assert out.R2_L.iloc[j] < out.R_L.iloc[j]


def test_truncate():
    """Period-end forced exit: with truncate, a trade near the end of M1 data closes at the last minute."""
    idx = pd.date_range("2024-01-01", periods=10, freq="4h", tz="UTC")
    h4 = pd.DataFrame({"open": 100.0, "high": 100.2, "low": 99.8, "close": 100.0}, index=idx)
    mi = pd.date_range(idx[0], periods=10 * 240, freq="1min", tz="UTC")
    m1 = pd.DataFrame({"open": 100.0, "high": 100.0, "low": 100.0, "close": 100.0}, index=mi)
    f = pd.DataFrame({"rate": [], "mark": []}, index=pd.DatetimeIndex([], tz="UTC"))
    a = outcomes(h4, m1, f, bar=H4, hold_min=7 * 1440)
    b = outcomes(h4, m1, f, bar=H4, hold_min=7 * 1440, truncate=True)
    assert a.R_L.isna().iloc[0] and b.tx_L.iloc[0] == 1 and b.exit_L.iloc[0] == mi[-1] + pd.Timedelta(minutes=1)


def test_message():
    from bot import message
    r = pd.Series({"close": 97450.0, "pd_high": 97200.0, "pd_low": 95000.0, "d1_close": 96000.0, "d1_ema200": 80000.0,
                   "h4_slope": 1.0, "swing_high": 99999.0, "swing_low": 90000.0, "rsi": 62.0, "vol_x": 1.8, "taker": 0.58,
                   "atr_rel": 1.1, "funding": 0.0001, "trend_d1": True, "trend_h4": True, "room": False, "momentum": True,
                   "volume": True, "flow": True})
    msg = message({"tf": "1h", "side": 1, "entry": 97450.0, "sl": 96300.0, "tp": 99750.0, "score": 5, "grade": "A",
                   "row": r, "time": pd.Timestamp("2026-11-29 07:00", tz="UTC")})
    lines = msg.split("\n")
    assert lines[0] == "[PAPER] 🟢 LONG BTCUSDT Perp · 1H · Hạng A (5/6)"
    assert lines[1:4] == ["Entry: 97,450.0", "SL: 96,300.0", "TP: 99,750.0  (R:R 1:2)"]
    assert "vượt đỉnh hôm trước 97,200.0" in lines[5] and "⬜ Key level" in msg and "29/11 14:00 giờ VN" in lines[-1]


def test_exit_check():
    """bot.exit_check gives the same exit as core.outcomes: SL first in a minute that hits both, time exit at the cap."""
    from bot import exit_check
    idx = pd.date_range("2024-01-01", periods=40, freq="1h", tz="UTC")
    h1 = pd.DataFrame({"open": 100.0, "high": 100.2, "low": 99.8, "close": 100.0}, index=idx)
    mi = pd.date_range(idx[0], periods=70 * 60, freq="1min", tz="UTC")
    m1 = pd.DataFrame({"open": 100.0, "high": 100.0, "low": 100.0, "close": 100.0}, index=mi)
    spike = idx[0] + H + pd.Timedelta(minutes=6)
    m1.loc[spike, ["high", "low"]] = [110.0, 90.0]
    none = pd.Series(dtype=float, index=pd.DatetimeIndex([], tz="UTC"))
    out = outcomes(h1, m1, none, fee=0, slip=0)
    start = idx[0] + H + pd.Timedelta(minutes=1)
    risk = 1.5 * float(__import__("core").atr(h1).iloc[0])
    t, px, why = exit_check(m1.loc[start:], 1, 100 - risk, 100 + 2 * risk, start + pd.Timedelta(hours=24))
    assert why == "SL" and t == spike and abs((px - 100) / risk - out.R_L.iloc[0]) < 1e-9
    j = 10
    start = idx[j] + H + pd.Timedelta(minutes=1)
    t, px, why = exit_check(m1.loc[start:], 1, 100 - risk, 100 + 2 * risk, start + pd.Timedelta(hours=24))
    assert why == "hết giờ" and out.tx_L.iloc[j] == 1 and abs(out.R_L.iloc[j]) < 1e-9
    assert exit_check(m1.loc[start:start + pd.Timedelta(hours=2)], 1, 90, 110, start + pd.Timedelta(hours=24)) is None


def test_no_duplicate():
    """The (tf, bar) key stops a second insert for the same bar, so a rerun never sends twice."""
    import sqlite3
    import bot
    bot.DB = ":memory:"
    con = bot.db()
    q = "insert into sig (tf, bar, side, entry, sl, tp, risk, score, status) values ('1h','2026-01-01',1,1,1,1,1,5,'open')"
    con.execute(q)
    try:
        con.execute(q)
        raise AssertionError("duplicate accepted")
    except sqlite3.IntegrityError:
        pass


def test_is_btc():
    from bot import is_btc
    u = lambda text, chat=42, date=1000: {"message": {"text": text, "chat": {"id": chat}, "date": date}}
    assert is_btc(u("/btc"), "42", 1010) and is_btc(u("/BTC@MyBot now"), 42, 1010)
    assert not is_btc(u("/btc", chat=7), "42", 1010)   # another chat
    assert not is_btc(u("/btc"), "42", 2000)           # stale, queued while the bot was off
    assert not is_btc(u("/eth"), "42", 1010) and not is_btc({"edited_message": {}}, "42", 1010)


def test_streaks():
    from bot import streaks
    s = streaks([1.0, 2.0, -1.0, -1.0, -0.2, 2.0, 2.0, 2.0, -1.0, 0.0])  # 0R (time exit flat) counts as a loss
    assert s == {"current": -2, "max_win": 3, "max_loss": 3, "wins": 5, "losses": 5}, s
    assert streaks([])["current"] == 0 and streaks([0.5])["current"] == 1


def test_daily():
    """One 09:30 VN signal per VN day: not before 09:30, not twice; tracked to TP and counted in the streak."""
    import bot
    bot.DB, sent = ":memory:", []
    bot.send = sent.append
    bot.make_call = lambda now: (["call"], {"side": 1, "score": 7, "entry": 100.0, "sl": 99.0, "tp": 102.0, "risk": 1.0})
    con = bot.db()
    utc = lambda vn: pd.Timestamp(vn, tz="UTC") - bot.VN
    bot.daily(con, utc("2026-12-01 09:29"))
    assert not sent
    bot.daily(con, utc("2026-12-01 09:30"))
    bot.daily(con, utc("2026-12-01 10:29"))
    bot.daily(con, utc("2026-12-01 10:30"))  # after the hour: nothing (already sent anyway)
    assert len(sent) == 1 and sent[0].startswith("⏰ SIGNAL 09:30") and "chưa có lệnh" in sent[0]
    mi = pd.date_range(utc("2026-12-01 09:31"), periods=30, freq="1min", tz="UTC")
    m1 = pd.DataFrame({"open": 100.0, "high": 100.5, "low": 99.5, "close": 100.0}, index=mi)
    m1.iloc[10, m1.columns.get_loc("high")] = 102.5
    bot.klines = lambda interval, n, end_ms=None: m1
    bot.track(con, utc("2026-12-01 10:01"), "daily")
    assert "TP tại 102.0 (+2.00R)" in sent[1] and "thắng 1" in sent[1] and "1W-0L" in sent[1], sent[1]
    bot.daily(con, utc("2026-12-02 09:45"))
    assert len(sent) == 3 and "Chuỗi hiện tại: thắng 1" in sent[2]


if __name__ == "__main__":
    test_resample_full()
    test_outcomes()
    test_truncate()
    test_message()
    test_exit_check()
    test_no_duplicate()
    test_is_btc()
    test_streaks()
    test_daily()
    print("ok")
