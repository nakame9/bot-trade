"""Dev backtest of the automatic daily signal as the bot runs it: decide at 09:30 VN (02:30 UTC) on the last closed bar of
the timeframe, enter at the open of the 02:31 UTC M1 bar, SL 1.5 ATR, TP at R:R, close at 23:30 VN (16:30 UTC) if neither
hit. Grid: timeframe {1h, 4h} x TP {1, 1.5, 2, 3}R. Picking the best of 8 on dev inflates it: read the winner as optimistic.
  python daily_backtest.py  ->  reports/daily_choice_dev.md"""
from pathlib import Path

import numpy as np
import pandas as pd

import core
import data
import signals as sg
from backtest import DEV0, DEV1

DECIDE, CLOSE = pd.Timedelta(hours=2, minutes=30), pd.Timedelta(hours=16, minutes=30)  # UTC times of 09:30 / 23:30 VN
GRID_TF, GRID_R = ("1h", "4h"), (1.0, 1.5, 2.0, 3.0)


def trades(h1, m1, fund, tf, tp_r, fee=core.FEE, slip=core.SLIP, day_side=None, start=DEV0, end=DEV1):
    """day_side: optional Series (UTC day -> +1/-1) replacing the 0-10 score side; days missing or 0 are skipped."""
    f = sg.features(h1, fund, tf)
    side, score, *_ = sg.call(f)
    close_t = f.index + pd.Timedelta(tf)
    mt, o, hi, lo, c = m1.index.values, *(m1[k].to_numpy() for k in ("open", "high", "low", "close"))
    ft, fr = fund.index.values, fund.to_numpy()
    out = []
    for day in pd.date_range(start, end - pd.Timedelta(days=1), freq="D", tz="UTC"):
        t_dec = day + DECIDE
        i = close_t.searchsorted(t_dec, "right") - 1  # last bar closed by 02:30 UTC
        if i < 0 or not np.isfinite(f.d1_ema200.iloc[i]) or not np.isfinite(f.atr.iloc[i]):
            continue
        s = np.searchsorted(mt, (t_dec + pd.Timedelta(minutes=1)).to_datetime64())
        e = np.searchsorted(mt, (day + CLOSE).to_datetime64())
        if s >= len(mt) or e - s != int((CLOSE - DECIDE) / pd.Timedelta(minutes=1)) - 1:
            continue  # missing minutes
        d, risk = int(side.iloc[i] if day_side is None else day_side.get(day, 0)), sg.SL_ATR * f.atr.iloc[i]
        if d == 0:
            continue
        entry = o[s] * (1 + d * slip)
        sl, tp = entry - d * risk, entry + d * tp_r * risk
        hit_sl = lo[s:e] <= sl if d == 1 else hi[s:e] >= sl
        hit_tp = hi[s:e] >= tp if d == 1 else lo[s:e] <= tp
        k_sl = hit_sl.argmax() if hit_sl.any() else e - s
        k_tp = hit_tp.argmax() if hit_tp.any() else e - s
        if k_sl < e - s and k_sl <= k_tp:
            k, px, why = k_sl, (min(sl, o[s + k_sl]) if d == 1 else max(sl, o[s + k_sl])), "SL"
        elif k_tp < e - s:
            k, px, why = k_tp, tp, "TP"
        else:
            k, px, why = e - s - 1, c[e - 1], "time"
        x = px * (1 - d * slip)
        t_in, t_out = mt[s], mt[s + k] + np.timedelta64(1, "m")
        fund_paid = fr[(ft > t_in) & (ft <= t_out)].sum() * entry
        out.append({"day": day, "score": int(score.iloc[i]), "why": why,
                    "R": (d * (x - entry) - fee * (entry + x) - d * fund_paid) / risk})
    return pd.DataFrame(out)


def stats(t):
    r = t.R
    eq = r.cumsum()
    hit = t[t.why != "time"]
    yr = t.groupby(t.day.dt.year).R.sum()
    return {"n": len(t), "exp": r.mean(), "pf": r[r > 0].sum() / -r[r <= 0].sum(), "dd": (eq.cummax().clip(lower=0) - eq).max(),
            "time": (t.why == "time").mean(), "winrate_hits": (hit.why == "TP").mean(), "years": f"{(yr > 0).sum()}/{len(yr)}"}


def main():
    h1 = data.load().loc[:DEV1 - pd.Timedelta(hours=1)]
    m1 = data.load(interval="1m").loc[:DEV1 - pd.Timedelta(minutes=1)]
    fund = data.load_funding().loc[:DEV1 - pd.Timedelta(seconds=1)]
    rows, best = [], None
    for tf in GRID_TF:
        for r in GRID_R:
            s = stats(trades(h1, m1, fund, tf, r))
            rows.append((tf, r, s))
            if best is None or s["exp"] > best[2]["exp"]:
                best = (tf, r, s)
    tf, r, _ = best
    s2 = stats(trades(h1, m1, fund, tf, r, fee=2 * core.FEE, slip=2 * core.SLIP))
    lines = ["# Daily 09:30 VN signal: timeframe x R:R, close 23:30 VN (dev, BTCUSDT Perp)", "",
             f"Dev [{DEV0.date()}, {DEV1.date()}), one trade per day, net of fees, slippage and funding. 8 combinations "
             "tried on the same data: the best one is chosen after looking, so its numbers are optimistic.", "",
             "| tf | TP | days | expectancy | PF | max DD | closed 23:30 | TP share of TP/SL | years up |",
             "|---|---|---|---|---|---|---|---|---|"]
    lines += [f"| {t} | {rr:g}R | {s['n']} | {s['exp']:+.3f}R | {s['pf']:.2f} | {s['dd']:.1f}R | {s['time']:.0%} | "
              f"{s['winrate_hits']:.0%} | {s['years']} |" for t, rr, s in rows]
    lines += ["", f"Chosen (highest expectancy): {tf} TP {r:g}R. Same with fee and slippage doubled: {s2['exp']:+.3f}R/trade.", ""]
    Path("reports/daily_choice_dev.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
