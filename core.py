"""Indicators, H1/H4 alignment, signal configs A-F, trade simulation and metrics (PLAN.md). Shared by backtest and bot."""
import numpy as np
import pandas as pd

EMAS = (34, 89, 200)
H = pd.Timedelta(hours=1)
M = pd.Timedelta(minutes=1)
CONFIGS = "ABCDEF"  # round 2 adds G (A + cost filter) and H (A with SL 2.5 ATR, set in outcomes)
# ponytail: cost assumptions, not verified against the user's Binance fee tier; lock them before the holdout.
FEE = 0.0005   # taker fee per side
SLIP = 0.0002  # spread + slippage per side
SL_ATR, TP_R, HOLD_H, DAY_STOP_R = 1.5, 2.0, 24, -4.0  # 0.25% risk/trade, -1%/day stop = -4R


def ema(s, n):
    return s.ewm(span=n, adjust=False).mean()


def atr(df, n=14):
    pc = df.close.shift()
    tr = pd.concat([df.high - df.low, (df.high - pc).abs(), (df.low - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def adx(df, n=14):
    up, dn = df.high.diff(), -df.low.diff()
    pdm = up.where((up > dn) & (up > 0), 0.0)
    ndm = dn.where((dn > up) & (dn > 0), 0.0)
    a = atr(df, n)
    pdi = pdm.ewm(alpha=1 / n, adjust=False).mean() / a
    ndi = ndm.ewm(alpha=1 / n, adjust=False).mean() / a
    return (100 * (pdi - ndi).abs() / (pdi + ndi)).ewm(alpha=1 / n, adjust=False).mean()


def to_h4(h1):
    """UTC 00/04/08.. bins; bins without all 4 H1 bars are dropped."""
    g = h1.resample("4h", origin="epoch")
    h4 = g.agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"})
    return h4[g.size() == 4]


def on_h1(h1, s4):
    """Value of the last H4 bar already closed at each H1 bar's close time (no look-ahead)."""
    s = pd.Series(s4.values, index=s4.index + 4 * H)
    return pd.Series(s.reindex(h1.index + H, method="ffill").values, index=h1.index)


def trend_h4(h1):
    """+1 / -1 / 0: H4 close and EMA34/89/200 stacked up / down."""
    h4 = to_h4(h1)
    c = h4.close
    e34, e89, e200 = (ema(c, n) for n in EMAS)
    state = (((c > e34) & (e34 > e89) & (e89 > e200)).astype(int)
             - ((c < e34) & (e34 < e89) & (e89 < e200)).astype(int))
    state.iloc[:EMAS[-1]] = 0  # EMA200 warm-up
    return on_h1(h1, state).fillna(0).astype(int)


def base(h1, touch=False):
    """A: H4 stack + H1 close crosses EMA34. touch (F): also H1 touches EMA34 and closes on the trend side."""
    e = ema(h1.close, EMAS[0])
    above = h1.close > e
    prev = above.shift(fill_value=False)
    long_t, short_t = above & ~prev, ~above & prev
    if touch:
        long_t |= (h1.low <= e) & above
        short_t |= (h1.high >= e) & ~above
    tr = trend_h4(h1)
    d = (long_t & (tr == 1)).astype(int) - (short_t & (tr == -1)).astype(int)
    contiguous = h1.index.to_series().diff() == H  # cross needs the previous bar
    return d.where(contiguous, 0)


def funding_block(h1, funding, d):
    """Last published rate is in the worst 10% of the previous 90 days for the trade direction."""
    T = h1.index + H
    at = lambda s: pd.Series(s.reindex(T, method="ffill").values, index=h1.index)
    r, hi, lo = at(funding), at(funding.rolling("90D").quantile(0.9)), at(funding.rolling("90D").quantile(0.1))
    return ((d == 1) & (r >= hi)) | ((d == -1) & (r <= lo))


def signals(h1, cfg="A", funding=None):
    """Configs of PLAN.md section 3. +1 LONG / -1 SHORT / 0, decided at each H1 bar close."""
    d = base(h1, touch=cfg == "F")
    if cfg in ("B", "E"):
        d = d.where(on_h1(h1, adx(to_h4(h1))) >= 20, 0)
    if cfg in ("C", "E"):
        d = d.where(h1.volume >= 1.2 * h1.volume.shift().rolling(20).median(), 0)
    if cfg == "D":
        d = d.where(~funding_block(h1, funding, d), 0)
    if cfg == "G":
        d = d.where(cost_r(h1) <= 0.25, 0)
    return d


def cost_r(h1):
    """Round-trip cost in R, with R0 = 1.5 * ATR(14) H1."""
    return 2 * (FEE + SLIP) * h1.close / (SL_ATR * atr(h1))


def taker_share(h1, d):
    buy = h1.taker_buy_base / h1.volume
    return buy.where(d >= 0, 1 - buy)


def space(d, hours=HOLD_H):
    """Greedy one-position-at-a-time with max holding time (phase 0 trade-count estimate)."""
    keep, nxt = [], None
    for t in d[d != 0].index:
        if nxt is None or t >= nxt:
            keep.append(t)
            nxt = t + hours * H
    return d.loc[keep]


def outcomes(h1, m1, funding, fee=FEE, slip=SLIP, sl_atr=SL_ATR, bar=H, hold_min=HOLD_H * 60, truncate=False, only=None):
    """Net R of a trade at every bar of `h1` (any bar size `bar`, default H1), both directions.
    funding: Series of rates (cash = rate x entry) or DataFrame with columns rate, mark (cash = rate x mark).
    truncate: if the M1 data ends before the holding cap, close at the last minute (forced period-end exit).
    only: optional boolean mask of bars to compute (others NaN).
    Entry: open of the M1 bar starting 60s after the H1 close, adverse slippage. SL 1.5 ATR, TP 2R, exit after 24h.
    SL wins when SL and TP are hit in the same minute; gaps through SL exit at the minute open.
    Columns per direction (L/S): R (base costs), R2 (fee and slippage doubled), exit (time), tx (closed by the 24h cap)."""
    mt = m1.index.values
    o, hi, lo, c = (m1[k].to_numpy() for k in ("open", "high", "low", "close"))
    r0 = (sl_atr * atr(h1)).to_numpy()
    entry_t = (h1.index + bar + M).values
    pos = np.searchsorted(mt, entry_t)
    n = hold_min
    ft = funding.index.values
    cash = isinstance(funding, pd.DataFrame)
    fcs = np.r_[0.0, np.cumsum((funding.rate * funding.mark).to_numpy() if cash else funding.to_numpy())]
    only = np.ones(len(h1), bool) if only is None else np.asarray(only)
    res = {k: np.full(len(h1), np.nan) for k in ("R_L", "R2_L", "R_S", "R2_S", "tx_L", "tx_S")}
    ex = {k: np.full(len(h1), np.datetime64("NaT"), dtype="datetime64[ns]") for k in ("exit_L", "exit_S")}
    for i, s in enumerate(pos):
        e = min(s + n, len(mt)) if truncate else s + n
        if (not only[i] or s >= len(mt) or e > len(mt) or mt[s] != entry_t[i]
                or mt[e - 1] - mt[s] != np.timedelta64(e - 1 - s, "m") or not r0[i] > 0):
            continue  # missing minutes or no data: not scorable
        n_i = e - s
        for d, tag in ((1, "L"), (-1, "S")):
            entry = o[s] * (1 + d * slip)
            sl, tp = entry - d * r0[i], entry + d * TP_R * r0[i]
            H_, L_ = hi[s:e], lo[s:e]
            hit_sl = L_ <= sl if d == 1 else H_ >= sl
            hit_tp = H_ >= tp if d == 1 else L_ <= tp
            k_sl = hit_sl.argmax() if hit_sl.any() else n_i
            k_tp = hit_tp.argmax() if hit_tp.any() else n_i
            if k_sl < n_i and k_sl <= k_tp:
                k = k_sl
                px = min(sl, o[s + k]) if d == 1 else max(sl, o[s + k])
            elif k_tp < n_i:
                k, px = k_tp, tp
            else:
                k, px = n_i - 1, c[e - 1]
            exit_fill = px * (1 - d * slip)
            t_in, t_out = mt[s], mt[s + k] + np.timedelta64(1, "m")
            fund = fcs[np.searchsorted(ft, t_out, "right")] - fcs[np.searchsorted(ft, t_in, "right")]
            pnl = d * (exit_fill - entry) - fee * (entry + exit_fill) - d * fund * (1 if cash else entry)  # funding > 0: long pays
            res[f"R_{tag}"][i] = pnl / r0[i]
            res[f"tx_{tag}"][i] = k_sl >= n_i and k_tp >= n_i
            res[f"R2_{tag}"][i] = (pnl - fee * (entry + exit_fill) - slip * (o[s] + px)) / r0[i]
            ex[f"exit_{tag}"][i] = t_out
    out = pd.DataFrame(res, index=h1.index)
    for k, v in ex.items():
        out[k] = pd.DatetimeIndex(v).tz_localize("UTC")
    return out


def run(d, out, start, end, bar=H, reserve=(HOLD_H + 1) * H):
    """Trades for signals d in [start, end - reserve]: one position at a time, daily -4R stop (UTC)."""
    trades, free = [], None
    for t, side in d[(d != 0)].loc[start:end - reserve].items():
        tag = "L" if side == 1 else "S"
        R = out.at[t, f"R_{tag}"]
        T = t + bar
        if np.isnan(R) or (free is not None and T < free):
            continue
        today = [x["R"] for x in trades if x["exit"].normalize() == T.normalize()]
        if sum(today) <= DAY_STOP_R:
            continue
        trades.append({"time": t, "side": side, "R": R, "R2": out.at[t, f"R2_{tag}"], "exit": out.at[t, f"exit_{tag}"],
                       "tx": bool(out.at[t, f"tx_{tag}"])})
        free = trades[-1]["exit"]
    return pd.DataFrame(trades, columns=["time", "side", "R", "R2", "exit", "tx"])


def metrics(tr):
    if tr.empty:
        return {"trades": 0}
    r = tr.R
    eq = r.cumsum()
    losing = (r <= 0).astype(int)
    streak = losing.groupby((losing == 0).cumsum()).sum().max()
    return {"trades": len(r), "win": (r > 0).mean(), "exp": r.mean(), "exp_2x": tr.R2.mean(),
            "pf": r[r > 0].sum() / -r[r <= 0].sum() if (r <= 0).any() else np.inf,
            "max_dd": (eq.cummax().clip(lower=0) - eq).max(), "total": r.sum(), "max_lose_streak": int(streak),
            "time_exit": tr.tx.mean(), "time_exit_exp": tr.R[tr.tx].mean() if tr.tx.any() else np.nan}


# ---- H4/D1 branch (PLAN.md section 10) ----
H4 = 4 * H


def ema_sma(s, n):
    """EMA seeded with the SMA of the first n values (NaN before)."""
    x = s.astype(float).copy()
    x.iloc[:n - 1] = np.nan
    x.iloc[n - 1] = s.iloc[:n].mean()
    return x.ewm(span=n, adjust=False, ignore_na=True).mean()


def resample_full(h1, rule, n_bars):
    g = h1.resample(rule, origin="epoch" if rule.endswith("h") else "start_day")  # UTC 4h bins / UTC days
    df = g.agg({"open": "first", "high": "max", "low": "min", "close": "last"})
    return df[g.size() == n_bars]


def signals_h4d1(h1):
    """Returns (h4 bars, direction per H4 bar). LONG: last D1 closed by the H4 close has close > EMA200(D1)
    and H4 close crosses above EMA34(H4). SHORT mirrored."""
    h4, d1 = resample_full(h1, "4h", 4), resample_full(h1, "1D", 24)
    trend_d1 = np.sign(d1.close - ema_sma(d1.close, 200))  # NaN during warm-up
    t = pd.Series(trend_d1.values, index=d1.index + 24 * H)  # D1 close time
    trend = pd.Series(t.reindex(h4.index + H4, method="ffill").values, index=h4.index).fillna(0)
    e = ema_sma(h4.close, 34)
    above = h4.close > e
    prev_above = h4.close.shift() > e.shift()
    up = above & ~prev_above & e.shift().notna()
    dn = ~above & prev_above & e.notna()
    contiguous = h4.index.to_series().diff() == H4
    d = ((up & (trend == 1)).astype(int) - (dn & (trend == -1)).astype(int)).where(contiguous, 0)
    return h4, d


# ---- H2 shock reversal (PLAN.md section 11) ----
H2 = 2 * H
SHOCK_LOOKBACK, SHOCK_RANK = 1080, 1059  # |r| must exceed the 1,059th smallest of the previous 1,080 (~top 2% of 90 days)
SHOCK_HOLD_MIN = 120


def signals_shock(h1):
    """Returns (h2 bars, direction per H2 bar decided at its close, r). Fade the shock: r < 0 -> LONG, r > 0 -> SHORT."""
    h2 = resample_full(h1, "2h", 2)
    contiguous = h2.index.to_series().diff() == H2
    r = (h2.close / h2.close.shift() - 1).where(contiguous)
    a = r.abs()
    thr = a.shift().rolling(SHOCK_LOOKBACK, min_periods=SHOCK_LOOKBACK).apply(
        lambda x: np.sort(x)[SHOCK_RANK - 1], raw=True)
    d = (-np.sign(r)).where(a > thr, 0).fillna(0).astype(int)
    return h2, d, r


def outcomes_shock(h2, d, r, m1, funding, fee=FEE, slip=SLIP):
    """Net R per signal bar (only its direction). E = open of the M1 bar starting 60s after the H2 close; 1R = E|r|; SL = E -/+ 1R;
    no TP; time exit at the open of the M1 bar 120 minutes after entry, SL active through the minute before.
    funding: DataFrame rate, mark (mark already filled). R2 doubles fee and slippage. Columns match run(): R_L/S, R2_L/S, exit_L/S, tx_L/S."""
    mt = m1.index.values
    o, hi, lo = (m1[k].to_numpy() for k in ("open", "high", "low"))
    ft = funding.index.values
    fcs = np.r_[0.0, np.cumsum((funding.rate * funding.mark).to_numpy())]
    entry_t = (h2.index + H2 + M).values
    pos = np.searchsorted(mt, entry_t)
    n = SHOCK_HOLD_MIN
    cols = {k: np.full(len(h2), np.nan) for k in ("R_L", "R2_L", "R_S", "R2_S", "tx_L", "tx_S", "cost_R")}
    ex = {k: np.full(len(h2), np.datetime64("NaT"), dtype="datetime64[ns]") for k in ("exit_L", "exit_S")}
    for i in np.flatnonzero(d.to_numpy() != 0):
        s, side = pos[i], int(d.iloc[i])
        if s + n >= len(mt) or mt[s] != entry_t[i] or mt[s + n] - mt[s] != np.timedelta64(n, "m"):
            continue  # missing minutes or exit beyond data: not scorable
        E = o[s]
        R = E * abs(r.iloc[i])
        sl = E - side * R
        hit = lo[s:s + n] <= sl if side == 1 else hi[s:s + n] >= sl
        if hit.any():
            k = int(hit.argmax())
            px = min(sl, o[s + k]) if side == 1 else max(sl, o[s + k])  # gap through SL fills at the open
            t_out = mt[s + k] + np.timedelta64(1, "m")
        else:
            px, t_out = o[s + n], mt[s + n]
        fund = fcs[np.searchsorted(ft, t_out, "right")] - fcs[np.searchsorted(ft, mt[s], "right")]
        tag = "L" if side == 1 else "S"
        for mult, key in ((1, "R"), (2, "R2")):
            e_fill, x_fill = E * (1 + side * slip * mult), px * (1 - side * slip * mult)
            pnl = side * (x_fill - e_fill) - fee * mult * (e_fill + x_fill) - side * fund  # funding > 0: long pays
            cols[f"{key}_{tag}"][i] = pnl / R
        cols[f"tx_{tag}"][i] = not hit.any()
        cols["cost_R"][i] = 2 * (fee + slip) * E / R
        ex[f"exit_{tag}"][i] = t_out
    out = pd.DataFrame(cols, index=h2.index)
    for k, v in ex.items():
        out[k] = pd.DatetimeIndex(v).tz_localize("UTC")
    return out
