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
    msg = message("BTCUSDT", -1, 60078.0, 55221.0, 62507.0)
    assert msg.split("\n") == ["🔴 SHORT BTCUSDT", "Entry: 60,078.00", "TP: 55,221.00", "SL: 62,507.00"]


if __name__ == "__main__":
    test_resample_full()
    test_outcomes()
    test_truncate()
    test_message()
    print("ok")
