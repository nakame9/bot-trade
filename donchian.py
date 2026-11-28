"""Look #17: W02 Donchian 20/10, BTCUSDT spot, long only (PLAN.md section 15). Dev run once on [2020-05-28, 2025-11-28); holdout never loaded.
Flat and D1 (UTC) close > highest high of the previous 20 D1 -> buy at the 00:01 M1 open next day with 100% of cash. E = fill after slippage.
S0 = max(E - 2 x ATR20, lowest low of the last 10 closed D1); skip if the open <= S0. Each 00:00 UTC raise the stop to the 10-day low if higher.
From the entry minute, M1 low <= stop -> sell at min(open, stop). No TP. Fee 0.10% + slippage 0.02% per side. Cash at 0%.
Benchmark: buy-and-hold 100% from the 00:01 open on day one, same costs. NAV = liquidation value at each D1 close.
Gates (dev): closed trades >= 9 in the 18-month window and >= 6 in each 12-month window; net P&L > 0 in >= 4/5 windows (by exit);
CAGR > 0; Calmar >= benchmark + 0.25; max DD <= 75% of benchmark."""
from pathlib import Path

import numpy as np
import pandas as pd

from carry import cached
from data import quality
from h4d1_dev import CUTS, DEV_END, DEV_START

FEE, SLIP = 0.0010, 0.0002
M = pd.Timedelta(minutes=1)
D = pd.Timedelta(days=1)


def daily(m1):
    """D1 from the minutes that exist. Amendment (PLAN.md section 15): spot M1 has exchange gaps (no bars on re-fetch); they count as
    no-trading time, days with fewer than 1440 minutes are kept and flagged via column n."""
    g = m1.resample("1D")
    d1 = g.agg({"open": "first", "high": "max", "low": "min", "close": "last"})
    d1["n"] = g.size()
    return d1[d1.n > 0]


def simulate(m1, start, end):
    """Returns (trades DataFrame, daily NAV Series). Starts in cash at `start`; liquidates at the last D1 close before `end`."""
    d1 = daily(m1)
    hi20 = d1.high.shift().rolling(20).max()                      # previous 20 D1, excluding the signal day
    tr = pd.concat([d1.high - d1.low, (d1.high - d1.close.shift()).abs(), (d1.low - d1.close.shift()).abs()], axis=1).max(axis=1)
    atr20 = tr.rolling(20).mean()                                  # arithmetic mean through the signal day
    lo10 = d1.low.rolling(10).min()                                # last 10 closed D1, through that day
    mt, o, lo = m1.index, m1.open.to_numpy(), m1.low.to_numpy()
    cash, qty, stop, entry_t, E, S0 = 1.0, 0.0, None, None, None, None
    trades, nav = [], {}
    days = d1.index[(d1.index >= start) & (d1.index < end)]
    for day in days:
        day_end = day + D
        if qty > 0:  # scan the day's minutes (stop raised at 00:00 from the previous days' 10-day low)
            if day > entry_t.normalize():
                stop = max(stop, lo10.at[day - D])
            a, b = mt.searchsorted(max(day, entry_t)), mt.searchsorted(day_end)
            hit = np.flatnonzero(lo[a:b] <= stop)
            if len(hit):
                k = a + hit[0]
                px = min(o[k], stop) * (1 - SLIP)
                cash = qty * px * (1 - FEE)
                trades.append({"entry": entry_t, "exit": mt[k] + M, "E": E, "S0": S0, "exit_px": px,
                               "pnl": cash - trades_cash_in, "R": (px - E) / (E - S0) - FEE * (E + px) / (E - S0)})
                qty, stop = 0.0, None
        if qty == 0 and d1.close.at[day] > hi20.at[day] and day_end < end:  # flat at the close -> signal
            t1 = day_end + M
            k = mt.searchsorted(t1)
            if k < len(mt) and mt[k] == t1:
                fill = o[k] * (1 + SLIP)
                s0 = max(fill - 2 * atr20.at[day], lo10.at[day])
                if o[k] > s0:
                    trades_cash_in = cash
                    qty, E, S0, stop, entry_t = cash / (fill * (1 + FEE)), fill, s0, s0, t1
                    cash = 0.0
        nav[day_end] = cash + qty * d1.close.at[day] * (1 - SLIP) * (1 - FEE)
    if qty > 0:  # period end: liquidate at the last close
        last = days[-1]
        px = d1.close.at[last] * (1 - SLIP)
        cash = qty * px * (1 - FEE)
        trades.append({"entry": entry_t, "exit": last + D, "E": E, "S0": S0, "exit_px": px, "pnl": cash - trades_cash_in,
                       "R": (px - E) / (E - S0) - FEE * (E + px) / (E - S0), "forced": True, "stop": stop})
    nav = pd.concat([pd.Series([1.0], index=[days[0]]), pd.Series(nav)])
    return pd.DataFrame(trades), nav


def status(m1, start, now):
    """Paper-trading state at `now`, from the same simulate() as the backtest. Days count once closed (end = today 00:00 UTC).
    Returns dict: trades (closed), nav, bench, open position (entry, E, stop for today), pending entry for today, breakout level."""
    end = now.normalize()
    d1 = daily(m1[m1.index < end])
    if not ((d1.index >= start) & (d1.index < end)).any():
        return {"started": False, "end": end}
    tr, nav = simulate(m1[m1.index < end], start, end)
    bench = buy_hold(m1[m1.index < end], start, end)
    lo10, last = d1.low.rolling(10).min(), d1.index[-1]
    pos = None
    if len(tr) and tr.iloc[-1].get("forced") == True:  # noqa: E712 (object column: True or NaN)
        t = tr.iloc[-1]
        stop = max(t.stop, lo10.at[last]) if last >= t.entry.normalize() else t.stop  # raised at today's 00:00
        pos = {"entry": t.entry, "E": t.E, "stop": stop, "mark": d1.close.at[last]}
        tr = tr.iloc[:-1]
    hi20 = d1.high.shift().rolling(20).max().at[last]
    pending = pos is None and d1.close.at[last] > hi20
    return {"started": True, "end": end, "trades": tr, "nav": nav, "bench": bench, "pos": pos, "pending": pending,
            "last_close": d1.close.at[last], "hi20_next": d1.high.iloc[-20:].max(), "last_day": last}


def buy_hold(m1, start, end):
    d1 = daily(m1)
    days = d1.index[(d1.index >= start) & (d1.index < end)]
    fill = m1.open.at[days[0] + M] * (1 + SLIP)
    qty = 1.0 / (fill * (1 + FEE))
    nav = qty * d1.close.reindex(days) * (1 - SLIP) * (1 - FEE)
    nav.index = days + D
    return pd.concat([pd.Series([1.0], index=[days[0]]), nav])


def stats(nav):
    yrs = (nav.index[-1] - nav.index[0]).days / 365.25
    cagr = (nav.iloc[-1] / nav.iloc[0]) ** (1 / yrs) - 1
    dd = float((1 - nav / nav.cummax()).max())
    return {"cagr": cagr, "dd": dd, "calmar": cagr / dd if dd else np.inf}


def main():
    m1 = cached("spot_1m.csv", lambda: None)
    m1 = m1[m1.index < DEV_END]
    q = quality(m1, "1min")
    tr, nav = simulate(m1, DEV_START, DEV_END)
    bh = buy_hold(m1, DEV_START, DEV_END)
    s, b = stats(nav), stats(bh)
    win = np.minimum(np.searchsorted(pd.DatetimeIndex(CUTS), pd.DatetimeIndex(tr.exit), side="right") - 1, 4)
    per_n = [int((win == k).sum()) for k in range(5)]
    per_pnl = [round(float(tr.pnl[win == k].sum()), 3) for k in range(5)]
    wins = sum(p > 0 for p in per_pnl)
    top3 = tr.pnl.nlargest(3).sum()
    d1 = daily(m1)
    gap_days = d1.index[(d1.n < 1440) & (d1.index >= DEV_START)]
    tr["gap_flag"] = [bool(((gap_days + pd.Timedelta(days=1) > e) & (gap_days < x)).any()) for e, x in zip(tr.entry, tr.exit)]
    exposure = float((tr.exit - tr.entry).sum() / (DEV_END - DEV_START))
    fails = [k for k, bad in (("trades < 9 in 18m window", per_n[0] < 9), ("trades < 6 in a 12m window", min(per_n[1:]) < 6),
                              ("profitable < 4/5", wins < 4), ("CAGR <= 0", s["cagr"] <= 0),
                              ("Calmar < bench + 0.25", s["calmar"] < b["calmar"] + 0.25), ("DD > 75% bench", s["dd"] > 0.75 * b["dd"])) if bad]
    text = (
        f"# W02 Donchian 20/10 dev report\n\n{__doc__}\n\n"
        f"Spot M1: {q['first']} -> {q['last']} | {q['bars']}/{q['expected']} | missing {q['missing']} | dup {q['duplicates']} | "
        f"invalid {q['invalid_ohlcv']} | gaps (first 10) {q['gaps'][:10]}\n\n"
        f"Amendment: gaps = exchange no-trading time (re-fetch returns nothing); {len(gap_days)} dev days with < 1440 minutes; "
        f"trades holding through a gap day (FLAGGED): {int(tr.gap_flag.sum())}, their P&L {tr.pnl[tr.gap_flag].sum():+.3f}\n\n"
        f"| | CAGR net | max DD | Calmar |\n|---|---|---|---|\n"
        f"| Donchian 20/10 | {s['cagr']:.1%} | {s['dd']:.1%} | {s['calmar']:.2f} |\n"
        f"| Buy & hold | {b['cagr']:.1%} | {b['dd']:.1%} | {b['calmar']:.2f} |\n\n"
        f"Trades {len(tr)} | win {(tr.pnl > 0).mean():.1%} | avg R win {tr.R[tr.R > 0].mean():+.2f}, loss {tr.R[tr.R <= 0].mean():+.2f}, "
        f"mean R {tr.R.mean():+.3f} | exposure {exposure:.0%} | top-3 trades P&L {top3:+.3f} of total {tr.pnl.sum():+.3f}\n\n"
        f"Windows (by exit): trades {per_n}, net P&L (NAV units) {per_pnl} -> profitable {wins}/5\n\n"
        f"## Gates\n{'PASS' if not fails else 'FAIL: ' + ', '.join(fails)}\n\n"
        f"**{'Dev passed -> holdout needs a separate approval' if not fails else 'No candidate -> stop, holdout stays closed'}**\n\n"
        f"## Trades\n{tr.round(4).to_string()}\n")
    Path("reports/donchian_dev.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
