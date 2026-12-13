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
    """Automatic H1/H4 signal: side and score, levels, one short reason line (only components that count), warning."""
    from bot import WARN, message
    r = pd.Series({"close": 97450.0, "pd_high": 97200.0, "pd_low": 95000.0, "d1_close": 96000.0, "d1_ema200": 80000.0,
                   "h4_slope": 1.0, "swing_high": 99999.0, "swing_low": 90000.0, "rsi": 62.0, "vol_x": 1.8, "taker": 0.58,
                   "atr_rel": 1.1, "funding": 0.0001, "trend_d1": True, "trend_h4": True, "room": False, "momentum": True,
                   "volume": True, "flow": False, "ms_h4_hi": 1, "ms_h4_lo": 1, "ms_h1_hi": -1, "ms_h1_lo": 1})
    lines = message({"tf": "1h", "side": 1, "entry": 97450.0, "sl": 96300.0, "tp": 99750.0, "score": 5, "grade": "A",
                     "row": r}).split(chr(10))
    assert lines == ["🟢 LONG BTCUSDT · 1H · 5/6", "Entry 97,450 · SL 96,300 · TP 99,750",
                     "Lý do: phá đỉnh hôm qua · D1 tăng · H4 tăng · RSI 62 · vol 1.8×",
                     "Cấu trúc: H4 HH·HL (tăng) · H1 LH·HL (đi ngang)",
                     WARN], lines


def test_r_net():
    """Paper R after costs matches core.outcomes' formula: a 2R TP nets less than 2R, a flat exit is negative."""
    from bot import r_net
    import core
    e, risk = 100.0, 1.0
    E, X = e * (1 + core.SLIP), 102 * (1 - core.SLIP)
    assert abs(r_net(1, e, 102, risk) - (X - E - core.FEE * (E + X))) < 1e-12
    assert 1.8 < r_net(1, e, 102, risk) < 2 and r_net(-1, e, e, risk) < 0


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


def test_btc_tf():
    from bot import btc_tf
    u = lambda text, chat=42, date=1000: {"message": {"text": text, "chat": {"id": chat}, "date": date}}
    assert btc_tf(u("/btc"), "42", 1010) == "1h" and btc_tf(u("/BTC@MyBot 1h"), 42, 1010) == "1h"
    assert btc_tf(u("/btc 4h"), "42", 1010) == "4h" and btc_tf(u("/btc H4"), "42", 1010) == "4h"
    assert btc_tf(u("/btc", chat=7), "42", 1010) is None   # another chat
    assert btc_tf(u("/btc"), "42", 2000) is None           # stale, queued while the bot was off
    assert btc_tf(u("/eth"), "42", 1010) is None and btc_tf({"edited_message": {}}, "42", 1010) is None


def test_streaks():
    from bot import streaks
    s = streaks([1.0, 2.0, -1.0, -1.0, -0.2, 2.0, 2.0, 2.0, -1.0, 0.0])  # 0R (time exit flat) counts as a loss
    assert s == {"current": -2, "max_win": 3, "max_loss": 3, "wins": 5, "losses": 5}, s
    assert streaks([])["current"] == 0 and streaks([0.5])["current"] == 1


def test_daily():
    """One 09:30 VN signal per VN day: not before 09:30, not twice, 'missed' when the hour passes without it;
    tracked to TP from its own entry minute and counted in the streak."""
    import bot
    bot.DB, sent, bot.STREAK_FROM = ":memory:", [], "2026-12-01"
    bot.send = lambda t: sent.append(t) or True
    call = ["🟢 LONG BTCUSDT · 7/10", "Entry 100 · SL 99 · TP 102", "Lý do: D1 tăng", "⚠️ Đây không phải lời khuyên đầu tư"]
    bot.make_call = lambda now, *a: (call, {"side": 1, "score": 7, "entry": 100.0, "sl": 99.0, "tp": 102.0, "risk": 1.0})
    con = bot.db()
    utc = lambda vn: pd.Timestamp(vn, tz="UTC") - bot.VN
    bot.daily(con, utc("2026-12-01 09:29"))
    assert not sent
    bot.daily(con, utc("2026-12-01 09:30"))
    bot.daily(con, utc("2026-12-01 10:29"))
    bot.daily(con, utc("2026-12-01 10:30"))  # after the hour: nothing (already sent anyway)
    assert sent == ["🟢 LONG BTCUSDT · 7/10\nEntry limit 100 (60 phút)\n· TP 102\n· SL 99\nLý do: D1 tăng\n"
                    "📈 Chuỗi: chưa có lệnh đóng\n⚠️ Đây không phải lời khuyên đầu tư"], sent
    assert con.execute("select sent_at from daily").fetchone()[0]  # stamped: Telegram said ok
    mi = pd.date_range(utc("2026-12-01 09:31"), periods=30, freq="1min", tz="UTC")
    m1 = pd.DataFrame({"open": 100.0, "high": 100.5, "low": 99.5, "close": 100.0}, index=mi)
    m1.iloc[10, m1.columns.get_loc("high")] = 102.5
    asked = []
    bot.m1_range = lambda a, b: asked.append((a, b)) or m1[(m1.index >= a) & (m1.index < b)]
    bot.track(con, utc("2026-12-01 10:01"), "daily")
    assert asked[0][0] == utc("2026-12-01 09:31")  # read from the entry minute, not "the last n minutes"
    # limit filled in the 09:31 minute (low 99.5 < 100); TP 102 at 09:41; maker in and out: 2 - 0.0002*(100+102)
    assert con.execute("select entry_at from daily").fetchone()[0] == str(utc("2026-12-01 09:31"))
    assert sent[1] == "🎯 09:30 01/12 LONG: lệnh limit 100 đã khớp lúc 09:31, chờ TP/SL đến 23:30", sent[1]
    assert sent[2].startswith("✅ 09:30 01/12 LONG: TP · +1.96R") and "📈 Chuỗi: thắng 1 · 1W-0L · Lãi/lỗ +1.96R" in sent[2], sent[2]
    bot.daily(con, utc("2026-12-03 11:00"))  # 2 Dec never ran, 3 Dec ran after the window
    assert len(sent) == 4 and con.execute("select status from daily where day='2026-12-03'").fetchone()[0] == "missed"
    assert sent[3] == "⚠️ 09:30 03/12: không có tín hiệu, bot chạy lúc 11:00 (quá khung 09:30-10:29), ngày bị bỏ", sent[3]
    bot.STREAK_FROM = "2026-12-02"  # reset: the 1 Dec TP no longer counts
    assert bot.streak_text(con) == "📈 Chuỗi: chưa có lệnh đóng"
    bot.STREAK_FROM = "2026-12-01"


def test_daily_close_2330():
    """A daily trade with neither SL nor TP closes at 23:30 VN of its day; it adds to the P&L, not to the streak."""
    import bot
    bot.DB, sent = ":memory:", []
    bot.send = lambda t: sent.append(t) or True
    con = bot.db()
    utc = lambda vn: pd.Timestamp(vn, tz="UTC") - bot.VN
    for day, entry, close in (("2026-12-01", 100, 102.5), ("2026-12-02", 100, 100.4)):  # day 1 hits TP, day 2 drifts
        con.execute("""insert into daily (day, time, side, score, entry, sl, tp, risk, status, version)
                       values (?,?,1,7,?,99,102,1,'open',?)""", (day, str(utc(day + " 09:30")), entry, bot.DAILY_VERSION))
        mi = pd.date_range(utc(day + " 09:31"), utc(day + " 23:59"), freq="1min", tz="UTC")
        m1 = pd.DataFrame({"open": 100.0, "high": 100.5, "low": 99.5, "close": 100.0}, index=mi)
        m1.iloc[-1, :] = close
        m1.loc[mi[mi < utc(day + " 23:30")][-1], ["high", "close"]] = [max(100.5, close), close]
        bot.m1_range = lambda a, b, m1=m1: m1[(m1.index >= a) & (m1.index < b)]
        bot.track(con, utc(day + " 23:45"), "daily")
    rows = con.execute("select exit_reason, exit_time from daily order by id").fetchall()
    assert rows[0][0] == "TP" and rows[1][0] == "hết giờ" and rows[1][1] == str(utc("2026-12-02 23:30")), rows
    assert sent[3].startswith("⏹ 09:30 02/12 LONG: đóng 23:30 · +0.31R") and "📈 Chuỗi: thắng 1 · 1W-0L · Lãi/lỗ +2.27R" in sent[3], sent


def test_daily_limit_expires():
    """A limit that price never trades through in 60 minutes expires: no trade, a short notice, nothing in the streak.
    A touch exactly at the limit is not a fill (strictly through only)."""
    import bot
    bot.DB, sent = ":memory:", []
    bot.send = lambda t: sent.append(t) or True
    con = bot.db()
    utc = lambda vn: pd.Timestamp(vn, tz="UTC") - bot.VN
    con.execute("""insert into daily (day, time, side, score, entry, sl, tp, risk, status, version)
                   values ('2026-12-01',?,1,7,100,99,102,1,'pending',?)""", (str(utc("2026-12-01 09:30")), bot.DAILY_VERSION))
    mi = pd.date_range(utc("2026-12-01 09:31"), periods=120, freq="1min", tz="UTC")
    m1 = pd.DataFrame({"open": 101.0, "high": 101.5, "low": 100.0, "close": 101.0}, index=mi)  # low touches 100, never below
    bot.m1_range = lambda a, b: m1[(m1.index >= a) & (m1.index < b)]
    bot.track(con, utc("2026-12-01 10:00"), "daily")
    assert not sent and con.execute("select status from daily").fetchone()[0] == "pending"  # still inside the 60 min
    bot.track(con, utc("2026-12-01 10:31"), "daily")
    assert con.execute("select status from daily").fetchone()[0] == "expired" and sent[0].startswith("⌛ 09:30 01/12"), sent
    assert bot.streak_text(con) == "📈 Chuỗi: chưa có lệnh đóng"


def test_track_after_outage():
    """Bot off for 3 days: the M1 window is read from the entry minute up to the deadline and the trade closes on time
    (the old tracker read the last 1,441 minutes, all after the deadline, and crashed)."""
    import bot
    bot.DB, sent = ":memory:", []
    bot.send = lambda t: sent.append(t) or True
    con = bot.db()
    t0 = pd.Timestamp("2026-12-01 02:30", tz="UTC")
    con.execute("insert into daily (day, time, side, score, entry, sl, tp, risk, status) values ('2026-12-01',?,1,7,100,99,102,1,'open')",
                (str(t0),))
    mi = pd.date_range(t0, periods=4 * 1440, freq="1min", tz="UTC")
    m1 = pd.DataFrame({"open": 100.0, "high": 100.5, "low": 99.5, "close": 100.2}, index=mi)
    bot.m1_range = lambda a, b: m1[(m1.index >= a) & (m1.index < b)]
    bot.track(con, t0 + pd.Timedelta(days=3), "daily")
    row = con.execute("select status, exit_reason, exit_time from daily").fetchone()
    assert row[0] == "closed" and row[1] == "hết giờ" and row[2] == str(t0 + pd.Timedelta(minutes=1) + pd.Timedelta(hours=24))



def test_collect_checksum():
    """collect.fetch writes a file only when its SHA-256 matches the published CHECKSUM, and never rewrites it."""
    import hashlib
    import tempfile
    from pathlib import Path
    import collect
    body = b"zip-bytes"
    good = (hashlib.sha256(body).hexdigest() + "  x.zip").encode()
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "a" / "x.zip"
        collect.get = lambda url: good.replace(b"0", b"1", 1) if url.endswith("CHECKSUM") else body
        assert not collect.fetch("u", p) and not p.exists()  # mismatch: nothing written
        collect.get = lambda url: good if url.endswith("CHECKSUM") else body
        assert collect.fetch("u", p) and p.read_bytes() == body
        collect.get = lambda url: b"other"
        assert not collect.fetch("u", p) and p.read_bytes() == body  # existing file kept


if __name__ == "__main__":
    test_resample_full()
    test_outcomes()
    test_truncate()
    test_message()
    test_r_net()
    test_exit_check()
    test_no_duplicate()
    test_btc_tf()
    test_streaks()
    test_daily()
    test_daily_close_2330()
    test_daily_limit_expires()
    test_track_after_outage()
    test_collect_checksum()
    print("ok")
