"""Look #29 (reports/look29_registration.md): side from yesterday's BTC Coinbase premium for the daily 09:30 signal
(H4 ATR, TP 1.5R, close 23:30 VN) vs the bot's 0-10 score side. Dev only, run once.
  python look29.py  ->  reports/look29_dev.md   (needs data/premium-daily.csv)"""
from pathlib import Path

import numpy as np
import pandas as pd

import core
import data
import daily_backtest as db
from backtest import DEV0, DEV1

TF, TP_R = "4h", 1.5


def premium_side():
    p = pd.read_csv("data/premium-daily.csv")
    p = p[p.symbol == "BTC"].set_index("date").premium_pct
    p.index = pd.to_datetime(p.index, utc=True) + pd.Timedelta(days=1)  # known at the start of the next UTC day
    return np.sign(p).astype(int), p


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
    side, prem = premium_side()
    rule = db.trades(h1, m1, fund, TF, TP_R, day_side=side)
    rule2 = db.trades(h1, m1, fund, TF, TP_R, fee=2 * core.FEE, slip=2 * core.SLIP, day_side=side)
    ctrl = db.trades(h1, m1, fund, TF, TP_R)
    long_ = db.trades(h1, m1, fund, TF, TP_R, day_side=pd.Series(1, index=ctrl.day))
    days = pd.DatetimeIndex(ctrl.day)
    a, c, l = summary(rule, days), summary(ctrl, days), summary(long_, days)
    gates = [("trades >= 200", a["n"] >= 200, a["n"]), ("expectancy >= +0.10R", a["exp"] >= 0.10, f"{a['exp']:+.3f}R"),
             ("max DD <= 25R", a["dd"] <= 25, f"{a['dd']:.1f}R"),
             ("2x costs expectancy > 0", rule2.R.mean() > 0, f"{rule2.R.mean():+.3f}R"),
             ("R/day > control", a["per_day"] > c["per_day"], f"{a['per_day']:+.4f} vs {c['per_day']:+.4f}"),
             (">= 4/5 windows profitable", sum(w > 0 for w in a["win"]) >= 4, " ".join(f"{w:+.1f}" for w in a["win"]))]
    passed = sum(p for _, p, _ in gates)
    q = pd.qcut(prem.reindex(pd.DatetimeIndex(rule.day)).values, 5, labels=False, duplicates="drop")
    by_q = pd.DataFrame({"q": q, "R": rule.R.values, "p": prem.reindex(pd.DatetimeIndex(rule.day)).values}).groupby("q").agg(
        n=("R", "size"), p_lo=("p", "min"), p_hi=("p", "max"), R=("R", "mean"))
    lines = ["# Look #29 dev run: Coinbase premium side for the daily 09:30 signal", "",
             "Registration: reports/look29_registration.md. Run once, 2026-11-29. Holdout untouched.", "",
             "| | trades | expectancy | PF | max DD | R/day | windows |", "|---|---|---|---|---|---|---|"]
    for name, s in (("premium side (#29)", a), ("control: 0-10 score side", c), ("always LONG (diagnostic)", l)):
        lines.append(f"| {name} | {s['n']} | {s['exp']:+.3f}R | {s['pf']:.2f} | {s['dd']:.1f}R | {s['per_day']:+.4f} | "
                     + " ".join(f"{w:+.1f}" for w in s["win"]) + " |")
    lines += ["", f"Share LONG under #29: {(rule.R.notna() & (side.reindex(pd.DatetimeIndex(rule.day)).values == 1)).mean():.0%}.", "",
              "| gate | pass | value |", "|---|---|---|"] + [f"| {g} | {'yes' if p else 'NO'} | {v} |" for g, p, v in gates]
    lines += ["", f"**Result: {'PASS' if passed == len(gates) else 'FAIL — not adopted'}** ({passed}/{len(gates)} gates).", "",
              "Diagnostic, mean R of #29 trades by premium quintile (premium in %):", "",
              "| quintile | n | premium from | to | mean R |", "|---|---|---|---|---|"]
    lines += [f"| {int(i) + 1} | {int(r.n)} | {r.p_lo:+.3f} | {r.p_hi:+.3f} | {r.R:+.3f} |" for i, r in by_q.iterrows()]
    Path("reports/look29_dev.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
