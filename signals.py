"""Confluence signal for BTCUSDT perp: trigger + filters + score (trend, key levels, momentum, volume & order flow).
Every value is read on closed bars only. Thresholds are fixed here BEFORE the first dev run (2026-11-29, discussion 16);
changing them after seeing results is a new look, not a fix."""
import numpy as np
import pandas as pd

from core import atr, ema

# ponytail: thresholds are unverified starting values, frozen for the first dev run.
RSI_N, VOL_N, VOL_X, TAKER = 14, 20, 1.5, 0.55
SWING_N = 30            # H4 bars (5 days) for the swing level used by the "room to TP" point
ATR_LO, ATR_HI = 0.5, 2.5  # filter: ATR14 / its 500-bar median must sit inside this band
FUND_MAX = 0.0005       # filter: skip if the last funding rate pays against the trade by more than 0.05%/8h
SL_ATR, TP_R = 1.5, 2.0
GRADE_A, GRADE_B = 5, 4  # score out of 6; below B nothing is sent


def rsi(s, n=RSI_N):
    d = s.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)


def bars(h1, rule):
    """Complete bars of `rule` from H1 (OHLC + volume sums), indexed by open time."""
    g = h1.resample(rule, origin="epoch" if rule.endswith("h") else "start_day")
    df = g.agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum", "taker_buy_base": "sum"})
    n = pd.Timedelta(rule) // pd.Timedelta(hours=1)
    return df[g.size() == n]


def at_close(series, bar, closes):
    """Value of a higher-timeframe series as known at each time in `closes` (bar counted once it has closed)."""
    s = series.copy()
    s.index = s.index + bar
    return s.reindex(s.index.union(closes)).ffill().reindex(closes)


def features(h1, funding, tf="1h"):
    """One row per base bar (open time index), values known at that bar's close."""
    bar = pd.Timedelta(tf)
    b = h1 if tf == "1h" else bars(h1, tf)
    close_t = b.index + bar
    f = pd.DataFrame(index=b.index)
    f["close"], f["atr"] = b.close, atr(b)
    f["atr_rel"] = f.atr / f.atr.rolling(500, min_periods=200).median()
    f["rsi"] = rsi(b.close)
    f["vol_x"] = b.volume / b.volume.shift().rolling(VOL_N).mean()
    f["taker"] = b.taker_buy_base / b.volume
    d1 = bars(h1, "1D")
    day = pd.Timedelta(days=1)
    prev = d1[["high", "low"]]  # the day that closed most recently = prior UTC day
    for k, v in (("pd_high", prev.high), ("pd_low", prev.low),
                 ("d1_close", d1.close), ("d1_ema200", ema(d1.close, 200).where(np.arange(len(d1)) >= 199))):
        f[k] = at_close(v, day, close_t).values
    h4 = bars(h1, "4h")
    e50 = ema(h4.close, 50)
    f["h4_slope"] = at_close(np.sign(e50.diff()), pd.Timedelta(hours=4), close_t).values
    f["swing_high"] = at_close(h4.high.rolling(SWING_N).max(), pd.Timedelta(hours=4), close_t).values
    f["swing_low"] = at_close(h4.low.rolling(SWING_N).min(), pd.Timedelta(hours=4), close_t).values
    f["funding"] = at_close(funding, pd.Timedelta(0), close_t).values
    f["prev_close"] = b.close.shift()
    return f


def evaluate(f):
    """side (+1/-1/0), score 0-6, and per-component flags for every bar. side != 0 only when trigger + filters pass."""
    up = (f.prev_close <= f.pd_high) & (f.close > f.pd_high)    # trigger: close breaks prior-day high
    dn = (f.prev_close >= f.pd_low) & (f.close < f.pd_low)
    side = pd.Series(np.where(up, 1, np.where(dn, -1, 0)), index=f.index)
    d = side.replace(0, np.nan)
    risk = SL_ATR * f.atr
    tp = f.close + d * TP_R * risk
    c = pd.DataFrame(index=f.index)
    c["trend_d1"] = np.sign(f.d1_close - f.d1_ema200) == d
    c["trend_h4"] = f.h4_slope == d
    swing = np.where(d == 1, f.swing_high, f.swing_low)
    c["room"] = np.where(d == 1, (swing <= f.close) | (swing >= tp), (swing >= f.close) | (swing <= tp))  # no H4 swing level before TP
    c["momentum"] = np.where(d == 1, (f.rsi > 50) & (f.rsi <= 70), (f.rsi < 50) & (f.rsi >= 30))
    c["volume"] = f.vol_x > VOL_X
    c["flow"] = np.where(d == 1, f.taker > TAKER, f.taker < 1 - TAKER)
    score = c.sum(axis=1).where(side != 0, 0)
    ok = (f.atr_rel.between(ATR_LO, ATR_HI)) & ~(d * f.funding > FUND_MAX) & f[["d1_ema200", "atr_rel", "vol_x"]].notna().all(axis=1)
    side = side.where(ok, 0)
    return side, score, c


def grade(score):
    return "A" if score >= GRADE_A else "B" if score >= GRADE_B else None


# 10-point scale for the always-on /btc call: points per component (sum 10). Unverified weights, frozen 2026-11-29.
POINTS = {"trend_d1": 2, "trend_h4": 2, "level": 1, "room": 1, "momentum": 2, "volume": 1, "flow": 1}


def points(f, d):
    """Points per component for side d (+1 LONG / -1 SHORT) on every bar. Columns sum to the 0-10 score."""
    risk = SL_ATR * f.atr
    tp = f.close + d * TP_R * risk
    p = pd.DataFrame(index=f.index)
    p["trend_d1"] = 2 * (np.sign(f.d1_close - f.d1_ema200) == d)
    p["trend_h4"] = 2 * (f.h4_slope == d)
    if d == 1:  # level: broke the prior-day high, or sits within 0.5 ATR of the prior-day low (support)
        p["level"] = (f.close > f.pd_high) | ((f.close - f.pd_low).abs() < 0.5 * f.atr)
        p["room"] = (f.swing_high <= f.close) | (f.swing_high >= tp)
        right, extreme = f.rsi > 50, f.rsi > 70
        p["flow"] = f.taker > TAKER
    else:
        p["level"] = (f.close < f.pd_low) | ((f.close - f.pd_high).abs() < 0.5 * f.atr)
        p["room"] = (f.swing_low >= f.close) | (f.swing_low <= tp)
        right, extreme = f.rsi < 50, f.rsi < 30
        p["flow"] = f.taker < 1 - TAKER
    p["momentum"] = 2 * right - (right & extreme)  # right side of 50: 2, but overbought/oversold: 1
    p["volume"] = f.vol_x > VOL_X
    return p.astype(int)


def call(f):
    """Always-on call: side with the higher 0-10 score on each bar (tie -> D1 trend side). Returns side, score, points."""
    pl, ps = points(f, 1), points(f, -1)
    sl_, ss = pl.sum(axis=1), ps.sum(axis=1)
    trend = np.sign(f.d1_close - f.d1_ema200).fillna(1).replace(0, 1)
    side = pd.Series(np.where(sl_ > ss, 1, np.where(ss > sl_, -1, trend)), index=f.index).astype(int)
    score = sl_.where(side == 1, ss)
    pts = pl.where(np.repeat((side == 1).values[:, None], pl.shape[1], axis=1), ps)
    return side, score, pts, sl_, ss


if __name__ == "__main__":
    # self-check on synthetic data: a breakout of the prior-day high gives a LONG trigger, no lookahead on D1
    idx = pd.date_range("2024-01-01", periods=24 * 260, freq="1h", tz="UTC")
    px = 100 + np.sin(np.arange(len(idx)) / 50)
    h1 = pd.DataFrame({"open": px, "high": px + 0.1, "low": px - 0.1, "close": px, "volume": 10.0, "taker_buy_base": 6.0}, index=idx)
    h1.iloc[-5:, h1.columns.get_loc("close")] = 99.5
    h1.iloc[-5:, h1.columns.get_loc("high")] = 99.6
    h1.iloc[-6, h1.columns.get_loc("close")] = 99.0  # previous close below the prior-day high
    fund = pd.Series([0.0001], index=[idx[0]])
    f = features(h1, fund)
    side, score, c = evaluate(f)
    t = idx[-5]
    assert f.pd_high.loc[t] < 99.5 and side.loc[t] == 1 and (side.loc[idx[-4]:] == 0).all(), f.loc[t]
    assert f.pd_high.loc[idx[-2]] == f.pd_high.loc[t]  # same UTC day: prior-day high unchanged, today's 99.6 not used
    assert f.pd_high.loc[idx[-1]] == 99.6  # the 23:00 bar closes at 00:00: the day is complete, its high now counts
    big = h1.copy()
    big.iloc[-5:, big.columns.get_loc("close")] = 105.0
    big.iloc[-5:, big.columns.get_loc("high")] = 105.1
    assert evaluate(features(big, fund))[0].loc[t] == 0  # ATR filter: the bar range is > 2.5x its median
    cs, cscore, cpts, s_l, s_s = call(f)
    assert sum(POINTS.values()) == 10 and cscore.between(0, 10).all() and (cpts.sum(axis=1) == cscore).all()
    assert s_l.loc[t] == s_s.loc[t] == 4 and cs.loc[t] == -1  # tie: follow the D1 trend (below EMA200 here)
    print("ok", side.loc[t], score.loc[t], cscore.loc[t])
