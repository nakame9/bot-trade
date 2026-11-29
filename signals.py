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


def swing_structure(b):
    """Market structure from 5-bar fractal swings (known 2 bars after the swing bar), at each close of bars b:
    hi = +1 if the latest swing high is above the one before (HH), -1 if below (LH), 0 if fewer than two yet;
    lo = +1 if the latest swing low is above the one before (HL), -1 if below (LL). Indexed by close time."""
    h, l = b.high.to_numpy(), b.low.to_numpy()
    hi, lo = np.zeros(len(b), int), np.zeros(len(b), int)
    highs, lows = [], []
    for t in range(len(b)):
        k = t - 2
        if k >= 2:
            if h[k] > h[k - 2:k].max() and h[k] > h[k + 1:t + 1].max():
                highs.append(h[k])
            if l[k] < l[k - 2:k].min() and l[k] < l[k + 1:t + 1].min():
                lows.append(l[k])
        hi[t] = np.sign(highs[-1] - highs[-2]) if len(highs) > 1 else 0
        lo[t] = np.sign(lows[-1] - lows[-2]) if len(lows) > 1 else 0
    bar = b.index[1] - b.index[0] if len(b) > 1 else pd.Timedelta(hours=1)
    return pd.DataFrame({"hi": hi, "lo": lo}, index=b.index + bar)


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
    for name, src in (("ms_h1", h1), ("ms_h4", h4)):  # HH/LH (hi) and HL/LL (lo), as known at this close
        ms = swing_structure(src)
        f[f"{name}_hi"] = at_close(ms.hi, pd.Timedelta(0), close_t).values
        f[f"{name}_lo"] = at_close(ms.lo, pd.Timedelta(0), close_t).values
    return f


def structure_text(hi, lo):
    """'HH·HL (tăng)', 'LH·LL (giảm)', mixed -> 'đi ngang', not enough swings -> '—'."""
    if not hi or not lo or not np.isfinite(hi) or not np.isfinite(lo):
        return "—"
    a, b = ("HH" if hi > 0 else "LH"), ("HL" if lo > 0 else "LL")
    trend = "tăng" if hi > 0 and lo > 0 else "giảm" if hi < 0 and lo < 0 else "đi ngang"
    return f"{a}·{b} ({trend})"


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


# ---- Score v2 (look #32): EMA 34/50/89/200, market structure H1/H4, price action, OI, ADX14, CVD. Frozen 2026-11-29.
POINTS2 = {"ema": 2, "struct_h4": 2, "struct_h1": 1, "adx": 1, "pa": 1, "oi": 1, "cvd": 1, "rsi": 1}
ADX_MIN, CLV_HI, OI_LAG = 20, 0.7, pd.Timedelta(minutes=5)


def structure_bias(b):
    """Break-of-structure bias after each close of bars b (+1/-1/0): 5-bar fractal swings, known 2 bars late; a close
    above the latest unbroken swing high -> +1, below the latest unbroken swing low -> -1. Indexed by close time."""
    hi, lo, cl = b.high.to_numpy(), b.low.to_numpy(), b.close.to_numpy()
    bias, state, sw_hi, sw_lo = np.zeros(len(b), int), 0, None, None
    for t in range(len(b)):
        k = t - 2
        if k >= 2:
            if hi[k] > hi[k - 2:k].max() and hi[k] > hi[k + 1:t + 1].max():
                sw_hi = hi[k]
            if lo[k] < lo[k - 2:k].min() and lo[k] < lo[k + 1:t + 1].min():
                sw_lo = lo[k]
        if sw_hi is not None and cl[t] > sw_hi:
            state, sw_hi = 1, None
        elif sw_lo is not None and cl[t] < sw_lo:
            state, sw_lo = -1, None
        bias[t] = state
    bar = b.index[1] - b.index[0] if len(b) > 1 else pd.Timedelta(hours=1)
    return pd.Series(bias, index=b.index + bar)


def adx(b, n=14):
    """Wilder ADX with +DI / -DI."""
    up, dn = b.high.diff(), -b.low.diff()
    pdm = up.where((up > dn) & (up > 0), 0.0)
    ndm = dn.where((dn > up) & (dn > 0), 0.0)
    tr = atr(b, n)
    pdi = 100 * pdm.ewm(alpha=1 / n, adjust=False).mean() / tr
    ndi = 100 * ndm.ewm(alpha=1 / n, adjust=False).mean() / tr
    dx = 100 * (pdi - ndi).abs() / (pdi + ndi)
    return dx.ewm(alpha=1 / n, adjust=False).mean(), pdi, ndi


def features2(h1, funding, tf="1h", oi=None):
    """features() plus EMA 34/50/89/200 (on tf), H1 and H4 structure bias, candle direction and close location,
    ADX14 with DI, CVD over the last 24 h (taker buy - taker sell), and the 24 h open-interest change.
    oi: Series of open interest (UTC timestamps), or None -> NaN (no OI point)."""
    f = features(h1, funding, tf)
    bar = pd.Timedelta(tf)
    b = h1 if tf == "1h" else bars(h1, tf)
    close_t = b.index + bar
    n24 = int(pd.Timedelta(hours=24) / bar)
    for n in (34, 50, 89, 200):
        f[f"ema{n}"] = ema(b.close, n).where(np.arange(len(b)) >= n - 1)
    f["struct_h1"] = at_close(structure_bias(h1), pd.Timedelta(0), close_t).values
    f["struct_h4"] = at_close(structure_bias(bars(h1, "4h")), pd.Timedelta(0), close_t).values
    rng = (b.high - b.low).replace(0, np.nan)
    f["clv"] = (b.close - b.low) / rng
    f["body"] = np.sign(b.close - b.open)
    f["adx"], f["pdi"], f["ndi"] = adx(b)
    delta = 2 * b.taker_buy_base - b.volume  # taker buy - taker sell
    f["cvd24"] = delta.rolling(n24).sum()
    f["ret24"] = b.close / b.close.shift(n24) - 1
    if oi is not None and len(oi):
        now = at_close(oi, OI_LAG, close_t).values  # only rows stamped >= 5 min before the close
        ago = at_close(oi, OI_LAG, close_t - pd.Timedelta(hours=24)).values
        f["oi24"] = now / ago - 1
    else:
        f["oi24"] = np.nan
    return f


def points2(f, d):
    """Score v2 points for side d on every bar (columns sum to 0-10)."""
    p = pd.DataFrame(index=f.index)
    stack = (f.ema34 > f.ema50) & (f.ema50 > f.ema89) & (f.ema89 > f.ema200)
    if d == -1:
        stack = (f.ema34 < f.ema50) & (f.ema50 < f.ema89) & (f.ema89 < f.ema200)
    beyond200 = (f.close - f.ema200) * d > 0
    p["ema"] = np.where(stack, 2, np.where(beyond200, 1, 0))
    p["struct_h4"] = 2 * (f.struct_h4 == d)
    p["struct_h1"] = f.struct_h1 == d
    p["adx"] = (f.adx >= ADX_MIN) & ((f.pdi - f.ndi) * d > 0)
    p["pa"] = (f.body == d) & ((f.clv >= CLV_HI) if d == 1 else (f.clv <= 1 - CLV_HI))
    p["oi"] = (f.oi24 > 0) & (f.ret24 * d > 0)  # open interest rising with price moving this way: new positions
    p["cvd"] = f.cvd24 * d > 0
    p["rsi"] = ((f.rsi > 50) & (f.rsi <= 70)) if d == 1 else ((f.rsi < 50) & (f.rsi >= 30))
    return p.fillna(0).astype(int)


def call2(f):
    """Score v2 call: side with the higher 0-10 score (tie -> D1 trend side)."""
    pl, ps = points2(f, 1), points2(f, -1)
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
    # score v2: points sum to 0-10, BOS bias goes LONG after a close above a confirmed swing high, OI used only if given
    f2 = features2(h1, fund, oi=pd.Series(np.linspace(100, 120, len(idx)), index=idx))
    s2, sc2, p2, *_ = call2(f2)
    assert sum(POINTS2.values()) == 10 and sc2.between(0, 10).all() and (p2.sum(axis=1) == sc2).all()
    assert f2.oi24.iloc[-1] > 0 and features2(h1, fund).oi24.isna().all()
    b = pd.DataFrame({"high": [10, 11, 15, 11, 10, 12, 13, 16, 14, 13, 17, 18.0]}, index=pd.date_range("2024", periods=12, freq="4h"))
    b["low"], b["close"] = b.high - 2, b.high - 1
    assert structure_bias(b).tolist() == [0] * 11 + [1]
    # market structure: highs 15 then 16 -> HH; lows 8 (bar 4) then 11 (bar 9) -> HL; known 2 bars after each swing
    ms = swing_structure(b)
    assert ms.hi.tolist() == [0] * 9 + [1] * 3 and ms.lo.iloc[-1] == 1, ms
    assert structure_text(1, 1) == "HH·HL (tăng)" and structure_text(-1, -1) == "LH·LL (giảm)"
    assert structure_text(1, -1) == "HH·LL (đi ngang)" and structure_text(0, 1) == "—"
    assert {"ms_h1_hi", "ms_h4_lo"} <= set(f.columns)
    print("ok", side.loc[t], score.loc[t], cscore.loc[t], sc2.iloc[-1])
