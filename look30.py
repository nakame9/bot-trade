"""Look #30 (reports/look30_registration.md): fade the Binance global long/short account ratio vs its 30-day median,
daily 09:30 signal (H4 ATR, TP 1.5R, close 23:30 VN) vs the bot's 0-10 score side. Dev only, run once.
  python look30.py  ->  reports/look30_dev.md   (needs data/market from the market-data branch)"""
from pathlib import Path

import numpy as np
import pandas as pd

import collect
import core
import data
import daily_backtest as db
from backtest import DEV0, DEV1

TF, TP_R = "4h", 1.5
CUTOFF = pd.Timedelta(hours=2, minutes=20)  # last usable row for the 02:30 UTC decision
WINDOW, MIN_SHARE = 8640, 0.8  # 30 days of 5-min rows


def ratio_side():
    s = collect.load_metrics("data/market").count_long_short_ratio
    s = s.reindex(pd.date_range(s.index[0], s.index[-1], freq="5min"))  # gaps as NaN so the window is 30 days of time
    med = s.shift(1).rolling(WINDOW, min_periods=int(WINDOW * MIN_SHARE)).median()  # strictly before the row
    days = pd.date_range(DEV0, DEV1 - pd.Timedelta(days=1), freq="D", tz="UTC")
    side, rel = {}, {}
    for day in days:
        w = s.loc[:day + CUTOFF].dropna()
        if w.empty or w.index[-1] < day + CUTOFF - pd.Timedelta(hours=1):  # stale: no recent row
            continue
        t = w.index[-1]
        r, m = w.iloc[-1], med.loc[t]
        if not np.isfinite(m) or r == m:
            continue
        side[day], rel[day] = (-1 if r > m else 1), r / m
    return pd.Series(side, dtype=int), pd.Series(rel)


def summary(t, days):
    r = t.R
    eq = r.cumsum()
    edges = pd.date_range(DEV0, DEV1, periods=6)
    win = [t[(t.day >= a) & (t.day < b)].R.sum() for a, b in zip(edges[:-1], edges[1:])]
    return {"n": len(r), "exp": r.mean(), "pf": r[r > 0].sum() / -r[r <= 0].sum(), "dd": (eq.cummax().clip(lower=0) - eq).max(),
            "per_day": t.set_index("day").R.reindex(days, fill_value=0.0).mean(), "win": win}


def main():
    h1 = data.load().loc[:DEV1 - pd.Timedelta(hours=1)]
    m1 = data.load(interval="1m").loc[:DEV1 - pd.Timedelta(minutes=1)]
    fund = data.load_funding().loc[:DEV1 - pd.Timedelta(seconds=1)]
    side, rel = ratio_side()
    rule = db.trades(h1, m1, fund, TF, TP_R, day_side=side)
    rule2 = db.trades(h1, m1, fund, TF, TP_R, fee=2 * core.FEE, slip=2 * core.SLIP, day_side=side)
    ctrl = db.trades(h1, m1, fund, TF, TP_R)
    days = pd.DatetimeIndex(ctrl.day)
    a, c = summary(rule, days), summary(ctrl, days)
    gates = [("trades >= 200", a["n"] >= 200, a["n"]), ("expectancy >= +0.10R", a["exp"] >= 0.10, f"{a['exp']:+.3f}R"),
             ("max DD <= 25R", a["dd"] <= 25, f"{a['dd']:.1f}R"),
             ("2x costs expectancy > 0", rule2.R.mean() > 0, f"{rule2.R.mean():+.3f}R"),
             ("R/day > control", a["per_day"] > c["per_day"], f"{a['per_day']:+.4f} vs {c['per_day']:+.4f}"),
             (">= 4/5 windows profitable", sum(w > 0 for w in a["win"]) >= 4, " ".join(f"{w:+.1f}" for w in a["win"]))]
    passed = sum(p for _, p, _ in gates)
    rd = pd.DatetimeIndex(rule.day)
    x = pd.DataFrame({"rel": rel.reindex(rd).values, "R": rule.R.values})
    x["q"] = pd.qcut(x.rel, 5, labels=False)
    by_q = x.groupby("q").agg(n=("R", "size"), lo=("rel", "min"), hi=("rel", "max"), R=("R", "mean"))
    lines = ["# Look #30 dev run: fade the global long/short account ratio, daily 09:30 signal", "",
             "Registration: reports/look30_registration.md. Run once, 2026-11-29. Holdout untouched.", "",
             "| | trades | expectancy | PF | max DD | R/day | windows |", "|---|---|---|---|---|---|---|"]
    for name, s in (("fade the crowd (#30)", a), ("control: 0-10 score side", c)):
        lines.append(f"| {name} | {s['n']} | {s['exp']:+.3f}R | {s['pf']:.2f} | {s['dd']:.1f}R | {s['per_day']:+.4f} | "
                     + " ".join(f"{w:+.1f}" for w in s["win"]) + " |")
    lines += ["", f"Share SHORT under #30: {(side.reindex(rd).values == -1).mean():.0%}.", "",
              "| gate | pass | value |", "|---|---|---|"] + [f"| {g} | {'yes' if p else 'NO'} | {v} |" for g, p, v in gates]
    lines += ["", f"**Result: {'PASS' if passed == len(gates) else 'FAIL — not adopted'}** ({passed}/{len(gates)} gates).", "",
              "Diagnostic, mean R of #30 trades by quintile of ratio / 30-day median (q1 = crowd least long -> LONG):", "",
              "| quintile | n | ratio/median from | to | mean R |", "|---|---|---|---|---|"]
    lines += [f"| {int(i) + 1} | {int(r.n)} | {r.lo:.3f} | {r.hi:.3f} | {r.R:+.3f} |" for i, r in by_q.iterrows()]
    Path("reports/look30_dev.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
