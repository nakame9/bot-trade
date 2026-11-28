"""Indicators and the M1 trade simulator (SL-first, gaps, fees, slippage, funding), trade selection and metrics.
The signal rules of looks 1-24 were removed on 2026-11-28 (all failed; results stay in reports/ and PLAN.md)."""
import numpy as np
import pandas as pd

H = pd.Timedelta(hours=1)
H4 = 4 * H
M = pd.Timedelta(minutes=1)
# ponytail: cost assumptions, not verified against the user's Binance fee tier; lock them before the holdout.
FEE = 0.0005   # taker fee per side
SLIP = 0.0002  # spread + slippage per side
SL_ATR, TP_R, HOLD_H, DAY_STOP_R = 1.5, 2.0, 24, -4.0  # outcomes/run defaults: SL in ATR, TP in R, hold hours, daily stop R


def ema(s, n):
    return s.ewm(span=n, adjust=False).mean()


def ema_sma(s, n):
    """EMA seeded with the SMA of the first n values (NaN before)."""
    x = s.astype(float).copy()
    x.iloc[:n - 1] = np.nan
    x.iloc[n - 1] = s.iloc[:n].mean()
    return x.ewm(span=n, adjust=False, ignore_na=True).mean()


def atr(df, n=14):
    pc = df.close.shift()
    tr = pd.concat([df.high - df.low, (df.high - pc).abs(), (df.low - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def resample_full(h1, rule, n_bars):
    g = h1.resample(rule, origin="epoch" if rule.endswith("h") else "start_day")  # UTC 4h bins / UTC days
    df = g.agg({"open": "first", "high": "max", "low": "min", "close": "last"})
    return df[g.size() == n_bars]


def outcomes(h1, m1, funding, fee=FEE, slip=SLIP, sl_atr=SL_ATR, bar=H, hold_min=HOLD_H * 60, truncate=False, only=None,
             tp_r=TP_R):
    """Net R of a trade at every bar of `h1` (any bar size `bar`, default H1), both directions.
    funding: Series of rates (cash = rate x entry) or DataFrame with columns rate, mark (cash = rate x mark).
    truncate: if the M1 data ends before the holding cap, close at the last minute (forced period-end exit).
    only: optional boolean mask of bars to compute (others NaN). tp_r: TP in R, None = no TP (exit at SL or the time cap).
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
            sl, tp = entry - d * r0[i], entry + d * (np.inf if tp_r is None else tp_r) * r0[i]  # tp_r None: no TP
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
