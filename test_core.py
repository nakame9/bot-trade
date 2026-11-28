"""No-lookahead checks for H1/H4 alignment. Run: python test_core.py"""
import numpy as np
import pandas as pd

from core import FEE, H2, H4, SLIP, outcomes, outcomes_shock, signals, signals_h4d1, signals_shock, trend_h4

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


def test_h4d1_no_lookahead():
    h1 = make_h1(n=8000, seed=1)  # ~333 days: D1 EMA200 warm-up + room for signals
    _, d0 = signals_h4d1(h1)
    assert (d0 != 0).sum() > 5, "vacuous: no signals"
    for t in pd.date_range(h1.index[6000], periods=20, freq="13h"):
        _, d1 = signals_h4d1(perturb_from(h1, t))
        known = d0.index + H4 <= t  # H4 bars closed at or before t
        assert (d0[known] == d1.reindex(d0.index)[known]).all(), f"H4/D1 leak at {t}"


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


def test_shock_rule():
    h1 = make_h1(n=3000, seed=2)
    h2, d, r = signals_shock(h1)
    a = r.abs()
    for i in range(1081, len(a)):  # signal iff |r| > 1,059th smallest of the PREVIOUS 1,080 |r| (current bar excluded)
        shock = a.iloc[i] > np.sort(a.iloc[i - 1080:i].to_numpy())[1058]
        assert d.iloc[i] == (-np.sign(r.iloc[i]) if shock else 0), i
    assert (d != 0).sum() > 3
    for t in pd.date_range(h1.index[2300], periods=15, freq="7h"):  # no look-ahead
        _, d1, _ = signals_shock(perturb_from(h1, t))
        known = d.index + H2 <= t
        assert (d[known] == d1.reindex(d.index)[known]).all(), f"shock leak at {t}"


def test_shock_exit():
    """Time exit fills at the OPEN of the minute 120 after entry; SL fills at SL level."""
    idx = pd.date_range("2024-01-01", periods=3, freq="2h", tz="UTC")
    h2 = pd.DataFrame({"close": [100.0, 100.0, 100.0]}, index=idx)
    mi = pd.date_range(idx[0], periods=600, freq="1min", tz="UTC")
    m1 = pd.DataFrame({"open": 100.0, "high": 100.5, "low": 99.5, "close": 100.0}, index=mi)
    s = int((idx[0] + H2 + pd.Timedelta(minutes=1) - mi[0]) / pd.Timedelta(minutes=1))
    m1.iloc[s + 119, m1.columns.get_loc("close")] = 50.0  # close of the minute before must NOT be used
    m1.iloc[s + 120, m1.columns.get_loc("open")] = 101.0
    d = pd.Series([1, 0, 0], index=idx)
    r = pd.Series([-0.02, 0, 0], index=idx)  # R = 2.0, SL = 98 not hit
    f = pd.DataFrame({"rate": [], "mark": []}, index=pd.DatetimeIndex([], tz="UTC"))
    out = outcomes_shock(h2, d, r, m1, f)
    e, x = 100 * (1 + SLIP), 101 * (1 - SLIP)
    assert abs(out.R_L.iloc[0] - ((x - e) - FEE * (e + x)) / 2.0) < 1e-9 and out.tx_L.iloc[0] == 1
    m1.iloc[s + 10, m1.columns.get_loc("low")] = 97.0  # SL hit
    out = outcomes_shock(h2, d, r, m1, f)
    e, x = 100 * (1 + SLIP), 98 * (1 - SLIP)
    assert abs(out.R_L.iloc[0] - ((x - e) - FEE * (e + x)) / 2.0) < 1e-9 and out.tx_L.iloc[0] == 0


def test_carry_settle():
    """Flat prices: NAV change = funding received - all fees and slippage (computed by hand)."""
    from carry import FEE_P, FEE_S, SLIP_P, SLIP_S, settle
    nav, q, p, fc = 1000.0, 4.5, 100.0, 0.9
    out, parts = settle(nav, q, p, p, p, p, fc)
    cost = q * p * (SLIP_S * 2 + SLIP_P * 2) + q * p * (1 + SLIP_S) * FEE_S + q * p * (1 - SLIP_S) * FEE_S         + FEE_P * q * p * (1 - SLIP_P) + FEE_P * q * p * (1 + SLIP_P)
    assert abs(out - (nav + fc - cost)) < 1e-9 and abs(parts["costs"] + cost) < 1e-9 and parts["price"] == 0
    up, _ = settle(nav, q, p, p, 2 * p, 2 * p, 0)  # BTC doubles: spot gain offsets perp loss (delta-neutral)
    assert abs(up - out + fc) < q * p * 0.01


def test_orb_calendar_and_dst():
    from datetime import date
    from orb import full_sessions, ny
    ss = set(full_sessions(date(2022, 6, 1), date(2025, 2, 1)))
    assert date(2024, 11, 29) not in ss and date(2025, 1, 9) not in ss and date(2022, 6, 20) not in ss  # early close, mourning, Juneteenth
    assert date(2024, 11, 27) in ss and date(2025, 1, 10) in ss
    assert ny(date(2024, 3, 8), "09:30") == pd.Timestamp("2024-03-08 14:30", tz="UTC")   # EST
    assert ny(date(2024, 3, 11), "09:30") == pd.Timestamp("2024-03-11 13:30", tz="UTC")  # EDT after DST switch


def test_orb_trade():
    from datetime import date
    from orb import orb_trades, ny
    from core import FEE, SLIP
    d = date(2024, 3, 11)
    mi = pd.date_range(ny(d, "09:00"), ny(d, "16:30"), freq="1min")
    m1 = pd.DataFrame({"open": 100.0, "high": 100.0, "low": 100.0, "close": 100.0}, index=mi)
    m1.loc[ny(d, "09:35"), ["high", "low"]] = [101.0, 99.0]           # range 99..101, stop 100
    m1.loc[ny(d, "09:54"), ["close"]] = 102.0                          # M5 bar closing 09:55 closes above 101
    after = mi >= ny(d, "09:55")
    m1.loc[after, ["open", "high", "low", "close"]] = 102.0
    m1.loc[ny(d, "11:00"), "high"] = 110.0                             # target hit
    f = pd.DataFrame({"rate": [], "mark": []}, index=pd.DatetimeIndex([], tz="UTC"))
    t = orb_trades(m1, f, [d]).iloc[0]
    fill = 102 * (1 + SLIP); R = fill - 100; x = (fill + R) * (1 - SLIP)
    assert t.status == "traded" and t.how == "target" and t.entry_time == ny(d, "09:56")
    assert abs(t.R - (x - fill - FEE * (fill + x)) / R) < 1e-9
    m1.loc[ny(d, "09:56"), "open"] = 101.0                            # fades back to the range high before entry
    assert orb_trades(m1, f, [d]).iloc[0].status == "faded before entry"


def test_voltarget():
    """Monday weight uses returns through Saturday only; flat price -> NAV falls only by the entry and exit costs."""
    from voltarget import FEE, SLIP, monday_weights, simulate
    rng = np.random.default_rng(3)
    idx = pd.date_range("2024-01-01", periods=120, freq="D", tz="UTC")
    c = 40000 * np.exp(np.cumsum(rng.normal(0, 0.03, len(idx))))
    d1 = pd.DataFrame({"open": np.r_[c[0], c[:-1]], "close": c}, index=idx)
    w = monday_weights(d1, idx[0], idx[-1])
    m = w.index[3]
    r = np.log(d1.close / d1.close.shift())
    past = r[(r.index <= m - pd.Timedelta(days=2))].dropna().iloc[-30:]
    assert abs(w[m] - min(1, 0.30 / (past.std(ddof=1) * np.sqrt(365)))) < 1e-12
    d2 = d1.copy()
    d2.loc[d2.index >= m - pd.Timedelta(days=1), ["open", "close"]] *= 3  # Sunday onward changes must not move Monday's weight
    assert abs(monday_weights(d2, idx[0], idx[-1])[m] - w[m]) < 1e-12
    flat = pd.DataFrame({"open": 100.0, "close": 100.0}, index=idx)
    nav, _ = simulate(flat, pd.Series(1.0, index=[idx[7]]), idx[-1] + pd.Timedelta(days=1))
    expect = (1 - SLIP) * (1 - FEE) / ((1 + SLIP) * (1 + FEE))
    assert abs(nav.iloc[-1] - expect) < 1e-12


def test_donchian():
    """Breakout entry at the next 00:01 open, initial stop max(E - 2 ATR20, 10-day low), exit at min(open, stop) when the low hits it."""
    from donchian import SLIP, simulate
    mi = pd.date_range("2024-01-01", periods=41 * 1440, freq="1min", tz="UTC")
    m1 = pd.DataFrame({"open": 100.0, "high": 100.0, "low": 100.0, "close": 100.0}, index=mi)
    day = lambda k, minute=0: mi[k * 1440 + minute]
    for k in range(30):
        m1.loc[day(k, 10), "high"], m1.loc[day(k, 20), "low"] = 101.0, 99.0
    m1.loc[day(30, 1439), ["high", "close"]] = [110.0, 110.0]                   # day 30 closes above the 20-day high
    after = mi >= day(31)
    m1.loc[after, ["open", "high", "low", "close"]] = 110.0
    for k in range(31, 41):
        m1.loc[day(k, 10), "high"], m1.loc[day(k, 20), "low"] = 111.0, 109.0
    m1.loc[day(40, 600), "low"] = 50.0                                          # crash through the stop
    tr, nav = simulate(m1, day(0), day(40) + pd.Timedelta(days=1))
    t = tr.iloc[0]
    assert t.entry == day(31, 1) and abs(t.E - 110 * (1 + SLIP)) < 1e-9
    atr = (19 * 2 + 10) / 20  # day 30: high 110, low 100 -> true range 10
    assert abs(t.S0 - max(t.E - 2 * atr, 99.0)) < 1e-9
    assert t.exit == day(40, 601) and abs(t.exit_px - t.S0 * (1 - SLIP)) < 1e-9


def test_donchian_status():
    """Paper state comes from simulate(): open position with today's raised stop, or a pending entry after a breakout close."""
    from donchian import status, simulate
    mi = pd.date_range("2024-01-01", periods=36 * 1440, freq="1min", tz="UTC")
    m1 = pd.DataFrame({"open": 100.0, "high": 100.0, "low": 100.0, "close": 100.0}, index=mi)
    for k in range(30):
        m1.loc[mi[k * 1440 + 10], "high"], m1.loc[mi[k * 1440 + 20], "low"] = 101.0, 99.0
    m1.loc[mi[30 * 1440 + 1439], ["high", "close"]] = [110.0, 110.0]   # breakout close on day 30
    st = status(m1, mi[0], mi[31 * 1440] + pd.Timedelta(hours=5))     # day 31, 05:00: day 30 closed
    assert st["pending"] and st["pos"] is None
    m1.loc[mi >= mi[31 * 1440], ["open", "high", "low", "close"]] = 110.0
    st = status(m1, mi[0], mi[35 * 1440] + pd.Timedelta(hours=5))
    tr, _ = simulate(m1[m1.index < mi[35 * 1440]], mi[0], mi[35 * 1440])
    assert st["pos"] is not None and st["pos"]["entry"] == mi[31 * 1440 + 1] and st["pos"]["stop"] >= tr.iloc[-1].stop


def test_pdfade():
    """Prior-day levels, LONG trigger, entry at the next M1 open, SL = L - ATR, TP = PP; no look-ahead into the signal day."""
    from pdfade import signals, trades
    from core import FEE, SLIP
    mi = pd.date_range("2024-01-01", periods=20 * 1440, freq="1min", tz="UTC")
    m1 = pd.DataFrame({"open": 100.0, "high": 100.0, "low": 100.0, "close": 100.0}, index=mi)
    for k in range(20):
        m1.loc[mi[k * 1440 + 100], "high"], m1.loc[mi[k * 1440 + 200], "low"] = 101.0, 99.0   # each day: H 101, L 99, C 100
    d = mi[18 * 1440]                                                                        # day 18, bar 00:00-04:00
    m1.loc[d + pd.Timedelta(minutes=30), "low"] = 98.0                                       # pierces L = 99
    m1.loc[d + pd.Timedelta(minutes=239), "close"] = 99.5                                    # closes inside (L, PP=100)
    hold = (mi >= d + pd.Timedelta(hours=4)) & (mi < d + pd.Timedelta(hours=5))
    m1.loc[hold, ["open", "high", "low", "close"]] = 99.6                                    # stays inside (L, PP) after the signal
    m1.loc[d + pd.Timedelta(hours=4), "open"] = 99.5                                         # entry minute still inside
    m1.loc[d + pd.Timedelta(hours=5), "high"] = 100.5                                        # TP at PP hit
    sig = signals(m1)
    r = sig.loc[d]
    assert r.side == 1 and abs(r.PP - 100.0) < 1e-12 and r.L == 99.0
    f = pd.DataFrame({"rate": [], "mark": []}, index=pd.DatetimeIndex([], tz="UTC"))
    t = trades(m1, sig, f, d, d + pd.Timedelta(days=1)).iloc[0]
    fill = 99.5 * (1 + SLIP); risk = fill - (99.0 - r.ATR); x = 100.0 * (1 - SLIP)
    assert t.how == "tp" and t.exit == d + pd.Timedelta(hours=5, minutes=1)
    assert abs(t.R - (x - fill - FEE * (fill + x)) / risk) < 1e-9
    m2 = m1.copy(); m2.loc[m2.index >= d + pd.Timedelta(hours=4), ["high", "low"]] *= [1.5, 0.5]  # changes after the signal bar's close
    assert signals(m2).loc[d].side == 1 and abs(signals(m2).loc[d].ATR - r.ATR) < 1e-12


def test_trade_status():
    from bot import trade_status
    idx = pd.date_range("2026-01-01", periods=6, freq="h", tz="UTC")
    h1 = pd.DataFrame({"open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0}, index=idx)
    now, start = idx[-1] + pd.Timedelta(hours=1), idx[1]
    assert "còn mở" in trade_status(h1, start, -1, 105, 90, now)
    h1.loc[idx[3], "low"] = 89  # short hits TP
    assert "chạm TP" in trade_status(h1, start, -1, 105, 90, now)
    h1.loc[idx[3], "high"] = 106  # same bar also hits SL -> SL first
    assert "chạm SL" in trade_status(h1, start, -1, 105, 90, now)
    h1.loc[idx[0], "low"] = 50  # before entry: ignored by a long
    h1.loc[idx[3], ["high", "low"]] = 101, 99
    assert "còn mở" in trade_status(h1, start, 1, 95, 110, now)
    assert "hết 14 ngày" in trade_status(h1, start, 1, 95, 110, start + pd.Timedelta(days=15))


def test_multimarket():
    from multimarket import DAY, round_trips, simulate, targets
    days = pd.date_range("2021-01-01", periods=5, freq="D", tz="UTC")
    close = pd.Series([100.0, 110, 120, 90, 100], index=days)
    fills = pd.Series([100.0, 105, 115, 95, 100], index=days)
    tgt = pd.Series([1.0, 1, 0, 0], index=days[:4])  # buy at fill of day 2, sell at fill of day 4
    nav, expo, tr, liq = simulate(days, close, fills, tgt, 1.0, 0.001, 0.0)
    q = 1 / (105 * 1.001)
    assert abs(nav.iloc[2] - q * 120) < 1e-12 and nav.iloc[0] == 1.0  # spot: coins x close after the buy fee
    assert abs(nav.iloc[3] - q * 95 * 0.999) < 1e-12 and len(tr) == 1 and liq is None  # sold at day 4 fill, fee
    npp, _, _, _ = simulate(days, close, fills, pd.Series([1.0], index=days[:1]), 2.0, 0.001, 0.0, perp=True)
    assert abs(npp.iloc[1] - (1 - 2 * 0.001 + (2 / 105) * (110 - 105))) < 1e-12  # perp: notional = lev x NAV, fee from collateral
    assert round_trips(tgt) == 1 and round_trips(pd.Series([1.0, -1, -1, 0])) == 2
    # funding: a long pays a positive rate, a short receives it; the 00:00 record uses the position before the fill
    f = pd.DataFrame({"rate": [0.01, 0.01], "mark": [100.0, 100.0]}, index=[days[1], days[2] + pd.Timedelta(hours=8)])
    nl, _, _, _ = simulate(days, close, fills, pd.Series([-1.0], index=days[:1]), 1.0, funding=f)
    ns, _, _, _ = simulate(days, close, fills, pd.Series([-1.0], index=days[:1]), 1.0)
    assert abs((nl.iloc[2] - ns.iloc[2]) - (1 / 105) * 100 * 0.01) < 1e-12  # short at day 2 fill: only the 08:00 record
    # liquidation at 10x: long entered at 105, liquidation price 105 * (1 - 0.1 + 0.005)
    mark = pd.DataFrame({"high": close, "low": close}, index=days)
    mark.loc[days[3], "low"] = 105 * 0.905
    nv, _, tr10, liq = simulate(days, close, fills, pd.Series([1.0], index=days[:1]), 10.0, mark=mark)
    assert liq == days[3] and nv.iloc[3:].eq(0).all() and tr10.side.iloc[-1] == 1.0
    mark.loc[days[3], "low"] = 105 * 0.906
    assert simulate(days, close, fills, pd.Series([1.0], index=days[:1]), 10.0, mark=mark)[3] is None
    # weekly rules start in cash until the first Sunday in the period; S2 ignores breakouts before the start
    idx = pd.date_range("2020-10-01", "2021-03-01", freq="D", tz="UTC")
    up = pd.DataFrame({"close": np.linspace(100, 200, len(idx))}, index=idx)
    up["high"], up["low"] = up.close, up.close
    t1 = targets("F1", up, pd.Timestamp("2021-01-01", tz="UTC"))
    first_sun = t1.index[t1.index.dayofweek == 6][0]
    assert (t1[t1.index < first_sun] == 0).all() and t1[first_sun] == 1
    t2 = targets("S2", up, pd.Timestamp("2021-01-01", tz="UTC"))
    assert t2.iloc[0] == 1 and t2.index[0] == pd.Timestamp("2021-01-01", tz="UTC")  # new 55-day high on day 1 is a fresh signal


if __name__ == "__main__":
    test_multimarket()
    test_trade_status()
    test_pdfade()
    test_donchian_status()
    test_donchian()
    test_voltarget()
    test_orb_calendar_and_dst()
    test_orb_trade()
    test_carry_settle()
    test_shock_rule()
    test_shock_exit()
    test_h4d1_no_lookahead()
    test_truncate()
    test_no_lookahead()
    test_h4_boundary()
    test_outcomes()
    print("ok")
