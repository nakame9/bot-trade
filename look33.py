"""Look #33 (reports/look33_registration.md): score v1 with H4/H1 market structure (HH/HL/LH/LL) replacing the EMA50-H4
slope and the prior-day level, for the bot's daily signal (limit entry, look #28). Dev only, run once.
  python look33.py  ->  reports/look33_dev.md"""
from pathlib import Path

import numpy as np
import pandas as pd

import data
import daily_backtest as db
import look28
import signals as sg
from backtest import DEV0, DEV1

TF = "4h"


def points33(f, d):
    p = sg.points(f, d)
    h4 = (f.ms_h4_hi == d).astype(int) + (f.ms_h4_lo == d).astype(int)  # 2 both, 1 one of HH/HL (LH/LL)
    p["trend_h4"] = h4
    p["level"] = (f.ms_h1_hi == d) & (f.ms_h1_lo == d)  # H1 structure in this direction
    return p.astype(int)


def call33(f):
    pl, ps = points33(f, 1), points33(f, -1)
    sl_, ss = pl.sum(axis=1), ps.sum(axis=1)
    trend = np.sign(f.d1_close - f.d1_ema200).fillna(1).replace(0, 1)
    return pd.Series(np.where(sl_ > ss, 1, np.where(ss > sl_, -1, trend)), index=f.index).astype(int), sl_.where(sl_ > ss, ss)


def day_sides(h1, fund):
    f = sg.features(h1, fund, TF)
    side, score = call33(f)
    close_t = f.index + pd.Timedelta(TF)
    days = pd.date_range(DEV0, DEV1 - pd.Timedelta(days=1), freq="D", tz="UTC")
    i = close_t.searchsorted(days + db.DECIDE, "right") - 1
    ok = i >= 0
    return pd.Series(side.to_numpy()[i[ok]], index=days[ok]), pd.Series(score.to_numpy()[i[ok]], index=days[ok])


def main():
    h1 = data.load().loc[:DEV1 - pd.Timedelta(hours=1)]
    m1 = data.load(interval="1m").loc[:DEV1 - pd.Timedelta(minutes=1)]
    fund = data.load_funding().loc[:DEV1 - pd.Timedelta(seconds=1)]
    side, score = day_sides(h1, fund)
    rule, rule2 = look28.limit_trades(h1, m1, fund, day_side=side), look28.limit_trades(h1, m1, fund, k=2.0, day_side=side)
    ctrl = look28.limit_trades(h1, m1, fund)
    days = pd.DatetimeIndex(ctrl.day)
    res = {}
    for name, t in (("rule", rule), ("control", ctrl)):
        f = t[t.filled]
        eq = f.R.cumsum()
        edges = pd.date_range(DEV0, DEV1, periods=6)
        res[name] = {"n": len(f), "exp": f.R.mean(), "pf": f.R[f.R > 0].sum() / -f.R[f.R <= 0].sum(),
                     "dd": (eq.cummax().clip(lower=0) - eq).max(),
                     "per_day": t.set_index("day").R.reindex(days, fill_value=0.0).mean(),
                     "win": [f[(f.day >= a) & (f.day < b)].R.sum() for a, b in zip(edges[:-1], edges[1:])]}
    a, c = res["rule"], res["control"]
    e2 = rule2[rule2.filled].R.mean()
    gates = [("filled trades >= 200", a["n"] >= 200, a["n"]), ("expectancy >= +0.10R", a["exp"] >= 0.10, f"{a['exp']:+.3f}R"),
             ("max DD <= 25R", a["dd"] <= 25, f"{a['dd']:.1f}R"), ("2x costs expectancy > 0", e2 > 0, f"{e2:+.3f}R"),
             ("R/day > control (bot now)", a["per_day"] > c["per_day"], f"{a['per_day']:+.4f} vs {c['per_day']:+.4f}"),
             (">= 4/5 windows profitable", sum(w > 0 for w in a["win"]) >= 4, " ".join(f"{w:+.1f}" for w in a["win"]))]
    passed = sum(p for _, p, _ in gates)
    lines = ["# Look #33 dev run: market structure (HH/HL/LH/LL, H4 + H1) in the daily 09:30 score", "",
             "Registration: reports/look33_registration.md. Run once, 2026-11-29. Holdout already used.", "",
             "| | filled | expectancy | PF | max DD | R/day | windows |", "|---|---|---|---|---|---|---|"]
    for name, s in (("structure score (#33)", a), ("control: v1 score (bot now)", c)):
        lines.append(f"| {name} | {s['n']} | {s['exp']:+.3f}R | {s['pf']:.2f} | {s['dd']:.1f}R | {s['per_day']:+.4f} | "
                     + " ".join(f"{w:+.1f}" for w in s["win"]) + " |")
    lines += ["", f"With fees and slippage doubled: {e2:+.3f}R.", "", "| gate | pass | value |", "|---|---|---|"]
    lines += [f"| {g} | {'yes' if p else 'NO'} | {v} |" for g, p, v in gates]
    lines += ["", f"**Result: {passed}/{len(gates)} gates. Adopted by the bot: "
                  f"{'yes (beats the rule running now)' if gates[4][1] else 'no (does not beat the rule running now)'}.**", ""]
    Path("reports/look33_dev.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
