"""ORB #15 on BTCUSDT perp during the NYSE session (PLAN.md section 13). Dev run once on [2020-05-28, 2025-11-28); holdout cut off first.
Range: high/low of M1 bars in [09:30, 09:45) New York. Trigger: first M5 bar closing at 09:50..10:30 with close > range high (once per session).
Entry: M1 open 60s after that close; skip the session if that open <= range high. LONG only. Stop = range midpoint; R = fill - stop; target = fill + 1R;
exit at the 15:55 M1 open otherwise. SL-first in the same minute, gaps through the stop fill at the open. Taker fee + slippage both sides, funding.
Dev gates: >= 200 trades, net expectancy >= +0.05R, positive in >= 4/5 windows (by exit), expectancy > 0 with slippage doubled."""
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from core import FEE, SLIP, metrics
from data import load, load_funding_mark
from h4d1_dev import CUTS, DEV_END, DEV_START

NY = "America/New_York"
# NYSE/ICE official calendars (2022-2026: ICE releases of 2021-12-27 and 2023-11-10, Carter closure release 2024-12-30).
# 2020-2021: NOT sourced from an official page; closures cross-checked against SPY daily bars, early closes unverified (flagged).
CLOSED = {
    2020: ["01-01", "01-20", "02-17", "04-10", "05-25", "07-03", "09-07", "11-26", "12-25"],
    2021: ["01-01", "01-18", "02-15", "04-02", "05-31", "07-05", "09-06", "11-25", "12-24"],
    2022: ["01-17", "02-21", "04-15", "05-30", "06-20", "07-04", "09-05", "11-24", "12-26"],
    2023: ["01-02", "01-16", "02-20", "04-07", "05-29", "06-19", "07-04", "09-04", "11-23", "12-25"],
    2024: ["01-01", "01-15", "02-19", "03-29", "05-27", "06-19", "07-04", "09-02", "11-28", "12-25"],
    2025: ["01-01", "01-09", "01-20", "02-17", "04-18", "05-26", "06-19", "07-04", "09-01", "11-27", "12-25"],
    2026: ["01-01", "01-19", "02-16", "04-03", "05-25", "06-19", "07-03", "09-07", "11-26", "12-25"],
}
EARLY = {2020: ["11-27", "12-24"], 2021: ["11-26"], 2022: ["11-25"], 2023: ["07-03", "11-24"],
         2024: ["07-03", "11-29", "12-24"], 2025: ["07-03", "11-28", "12-24"], 2026: ["11-27", "12-24"]}
UNSOURCED_YEARS = (2020, 2021)


def full_sessions(start, end):
    """NYSE full sessions (09:30-16:00 ET) as dates in [start, end)."""
    closed = {date.fromisoformat(f"{y}-{d}") for y, ds in CLOSED.items() for d in ds}
    early = {date.fromisoformat(f"{y}-{d}") for y, ds in EARLY.items() for d in ds}
    days = pd.bdate_range(start, end, inclusive="left").date
    return [d for d in days if d not in closed and d not in early]


def ny(d, hhmm):
    return pd.Timestamp(f"{d} {hhmm}", tz=NY).tz_convert("UTC")


def orb_trades(m1, funding, sessions, slip=SLIP, fee=FEE):
    """One row per full session: status and, if traded, net R (base) and R with slippage doubled."""
    mt = m1.index
    o, hi, lo, c = (m1[k].to_numpy() for k in ("open", "high", "low", "close"))
    ft, fcash = funding.index.values, np.r_[0.0, np.cumsum((funding.rate * funding.mark).to_numpy())]
    rows = []
    for d in sessions:
        t0, t_or, t_exit = ny(d, "09:30"), ny(d, "09:45"), ny(d, "15:55")
        a, b, e = mt.searchsorted(t0), mt.searchsorted(t_or), mt.searchsorted(t_exit)
        if e >= len(mt) or mt[e] != t_exit or b - a != 15 or (mt[e] - mt[a]) != pd.Timedelta(minutes=(e - a)):
            rows.append({"date": d, "status": "missing data"})
            continue
        oh, ol = hi[a:b].max(), lo[a:b].min()
        trig = None
        for close_t in pd.date_range(ny(d, "09:50"), ny(d, "10:30"), freq="5min"):  # M5 bar [close-5m, close)
            k = mt.searchsorted(close_t) - 1
            if c[k] > oh:
                trig = close_t
                break
        if trig is None:
            rows.append({"date": d, "status": "no trigger"})
            continue
        s = mt.searchsorted(trig + pd.Timedelta(minutes=1))
        if o[s] <= oh:
            rows.append({"date": d, "status": "faded before entry"})
            continue
        stop = (oh + ol) / 2
        out = {"date": d, "status": "traded", "entry_time": mt[s], "range_pct": (oh - ol) / oh * 100}
        for mult, key in ((1, "R"), (2, "R2")):
            fill = o[s] * (1 + slip * mult)
            R = fill - stop if mult == 1 else out["R0"]
            target = fill + R if mult == 1 else out["target"]
            seg_lo, seg_hi = lo[s:e], hi[s:e]
            hit_sl, hit_tp = seg_lo <= stop, seg_hi >= target
            k_sl = hit_sl.argmax() if hit_sl.any() else e - s
            k_tp = hit_tp.argmax() if hit_tp.any() else e - s
            if k_sl < e - s and k_sl <= k_tp:
                px, t_out, how = min(stop, o[s + k_sl]), mt[s + k_sl] + pd.Timedelta(minutes=1), "stop"
            elif k_tp < e - s:
                px, t_out, how = target, mt[s + k_tp] + pd.Timedelta(minutes=1), "target"
            else:
                px, t_out, how = o[e], mt[e], "15:55"
            x = px * (1 - slip * mult)
            fund = fcash[np.searchsorted(ft, t_out.to_datetime64(), "right")] - fcash[np.searchsorted(ft, mt[s].to_datetime64(), "right")]
            pnl = x - fill - fee * (fill + x) - fund  # long pays positive funding
            out[key] = pnl / R
            if mult == 1:
                out.update({"R0": R, "target": target, "exit": t_out, "how": how,
                            "gross_R": (px - o[s]) / R, "cost_R": 2 * (fee + slip) * o[s] / R})
        rows.append(out)
    return pd.DataFrame(rows)


def main():
    m1 = load(interval="1m")
    m1 = m1[m1.index < DEV_END]
    f = load_funding_mark()
    f = f[f.index < DEV_END]
    f.loc[f.mark.isna(), "mark"] = m1.open.reindex(f.index[f.mark.isna()].floor("min")).values
    sessions = full_sessions(DEV_START.date(), DEV_END.date())
    spy = set(pd.read_csv("data/spy_sessions.csv").date)
    cal = set(str(d) for d in sessions)
    early = {f"{y}-{d}" for y, ds in EARLY.items() for d in ds}
    bdays = set(str(d) for d in pd.bdate_range(DEV_START.date(), DEV_END.date(), inclusive="left").date)
    mismatch = sorted((cal - spy) | ((spy & bdays) - cal - early))  # calendar says open but no SPY bar, or SPY traded on a day we call closed

    df = orb_trades(m1, f, sessions)
    tr = df[df.status == "traded"].copy()
    tr["time"], tr["side"], tr["tx"] = tr.entry_time, 1, tr.how == "15:55"
    m = metrics(tr.rename(columns={"R2": "R2"}))
    win = pd.Series(np.minimum(np.searchsorted(pd.DatetimeIndex(CUTS), pd.DatetimeIndex(tr.exit), side="right") - 1, 4))
    per_R = [round(float(tr.R.values[win.values == k].sum()), 1) for k in range(5)]
    per_n = [int((win == k).sum()) for k in range(5)]
    wins = sum(x > 0 for x in per_R)
    unsourced = tr[pd.to_datetime(tr.date).dt.year.isin(UNSOURCED_YEARS)]
    fails = [k for k, bad in (("trades < 200", m["trades"] < 200), ("exp < 0.05R", m["exp"] < 0.05),
                              ("positive < 4/5", wins < 4), ("exp 2x slip <= 0", m["exp_2x"] <= 0)) if bad]
    text = (
        f"# ORB #15 dev report\n\n{__doc__}\n\n"
        f"Calendar: {len(sessions)} full sessions; 2020-2021 holidays/early closes NOT from an official page (FLAGGED). "
        f"Calendar vs SPY daily mismatches: {mismatch or 'none'}\n\n"
        f"Sessions: {df.status.value_counts().to_dict()} | data coverage {(df.status != 'missing data').mean():.2%}\n\n"
        f"{m['trades']} trades | win {m['win']:.1%} | exp {m['exp']:+.3f}R | exp 2x slippage {m['exp_2x']:+.3f}R | PF {m['pf']:.2f} | "
        f"maxDD {m['max_dd']:.1f}R | total {m['total']:+.1f}R | max losing streak {m['max_lose_streak']}\n\n"
        f"exits: {tr.how.value_counts().to_dict()} | exp by exit {tr.groupby('how').R.mean().round(3).to_dict()}\n\n"
        f"gross R {tr.gross_R.mean():+.3f} | cost in R p50 {tr.cost_R.median():.3f}, p90 {tr.cost_R.quantile(0.9):.3f} | "
        f"range % p50 {tr.range_pct.median():.3f}\n\n"
        f"windows R {per_R}, trades {per_n} -> positive {wins}/5 | trades in unsourced-calendar years: {len(unsourced)} (exp {unsourced.R.mean():+.3f}R)\n\n"
        f"## Gates\n{'PASS' if not fails else 'FAIL: ' + ', '.join(fails)}\n\n"
        f"**{'Candidate: ORB -> holdout needs a separate approval' if not fails else 'No candidate -> stop ORB, holdout stays closed'}**\n")
    Path("reports/orb_dev.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
