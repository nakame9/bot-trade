"""No-lookahead checks for H1/H4 alignment. Run: python test_core.py"""
import numpy as np
import pandas as pd

from core import outcomes, signals, trend_h4

H = pd.Timedelta(hours=1)


def make_h1(n=3000, seed=0):
    rng = np.random.default_rng(seed)
    c = 30000 * np.exp(np.cumsum(rng.normal(0, 0.006, n) + 0.0004 * np.sin(np.arange(n) / 300)))
    o = np.r_[c[0], c[:-1]]
    idx = pd.date_range("2024-01-01", periods=n, freq="1h", tz="UTC")
    df = pd.DataFrame({"open": o, "high": np.maximum(o, c) * 1.002, "low": np.minimum(o, c) * 0.998,
                       "close": c, "volume": 100.0, "taker_buy_base": 50.0}, index=idx)
    return df


def perturb_from(df, t):
    """Change every bar opening at or after t."""
    out = df.copy()
    m = out.index >= t
    out.loc[m, ["open", "high", "low", "close"]] *= 0.7
    return out


def test_no_lookahead():
    h1 = make_h1()
    for t in pd.date_range(h1.index[1200], periods=30, freq="9h"):  # mix of H4 boundaries and mid-bins
        a, b = h1, perturb_from(h1, t)
        known = h1.index + H <= t  # bars whose close is at or before t
        assert (trend_h4(a)[known] == trend_h4(b)[known]).all(), f"trend leak at {t}"
        for cfg in "BCEF":
            assert (signals(a, cfg)[known] == signals(b, cfg)[known]).all(), f"signal leak {cfg} at {t}"
    # sanity: the test is not vacuous, perturbation does change later states
    assert (trend_h4(h1) != trend_h4(perturb_from(h1, h1.index[1200]))).any()


def test_h4_boundary():
    h1 = make_h1()
    tr = trend_h4(h1)
    b = h1.index[1200].floor("4h")
    # H1 bars closing at b..b+3h must all use the H4 bar that closed at b, so they share one state;
    # the H1 bar closing at b+4h may switch to the next H4 bar.
    win = tr[(h1.index + H > b) & (h1.index + H < b + 4 * H)]
    assert win.nunique() == 1 and len(win) == 3
    # incomplete H4 bin (missing H1 bar) is not used
    gap = h1.drop(h1.index[1201])
    assert len(trend_h4(gap)) == len(gap)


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


if __name__ == "__main__":
    test_no_lookahead()
    test_h4_boundary()
    test_outcomes()
    print("ok")
