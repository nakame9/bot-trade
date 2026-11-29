"""Look #32 (reports/look32_registration.md): score v2 side for the daily 09:30 signal vs the current score (v1).
Dev only, run once.  python look32.py  ->  reports/look32_dev.md   (needs data/market for open interest)"""
from pathlib import Path

import pandas as pd

import collect
import core
import data
import daily_backtest as db
import signals as sg
from backtest import DEV0, DEV1

TF, TP_R = "4h", 1.5


def v2_side(h1, fund, oi):
    f = sg.features2(h1, fund, TF, oi)
    side, score, *_ = sg.call2(f)
    close_t = f.index + pd.Timedelta(TF)
    days = pd.date_range(DEV0, DEV1 - pd.Timedelta(days=1), freq="D", tz="UTC")
    i = close_t.searchsorted(days + db.DECIDE, "right") - 1
    ok = i >= 0
    return (pd.Series(side.to_numpy()[i[ok]], index=days[ok]), pd.Series(score.to_numpy()[i[ok]], index=days[ok]))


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
    oi = collect.load_metrics("data/market").sum_open_interest.loc[:DEV1]
    oi = oi[oi > 0]
    side, score = v2_side(h1, fund, oi)
    rule = db.trades(h1, m1, fund, TF, TP_R, day_side=side)
    rule2 = db.trades(h1, m1, fund, TF, TP_R, fee=2 * core.FEE, slip=2 * core.SLIP, day_side=side)
    ctrl = db.trades(h1, m1, fund, TF, TP_R)
    days = pd.DatetimeIndex(ctrl.day)
    a, c = summary(rule, days), summary(ctrl, days)
    gates = [("trades >= 200", a["n"] >= 200, a["n"]), ("expectancy >= +0.10R", a["exp"] >= 0.10, f"{a['exp']:+.3f}R"),
             ("max DD <= 25R", a["dd"] <= 25, f"{a['dd']:.1f}R"),
             ("2x costs expectancy > 0", rule2.R.mean() > 0, f"{rule2.R.mean():+.3f}R"),
             ("R/day > control (v1)", a["per_day"] > c["per_day"], f"{a['per_day']:+.4f} vs {c['per_day']:+.4f}"),
             (">= 4/5 windows profitable", sum(w > 0 for w in a["win"]) >= 4, " ".join(f"{w:+.1f}" for w in a["win"]))]
    passed = sum(p for _, p, _ in gates)
    rd = pd.DatetimeIndex(rule.day)
    by =pd.DataFrame({"score": score.reindex(rd).values, "R": rule.R.values}).groupby("score").R.agg(["size", "mean"])
    lines = ["# Look #32 dev run: score v2 for the daily 09:30 signal", "",
             "Registration: reports/look32_registration.md. Run once, 2026-11-29. Holdout already used.", "",
             "| | trades | expectancy | PF | max DD | R/day | windows |", "|---|---|---|---|---|---|---|"]
    for name, s in (("score v2 (#32)", a), ("control: score v1 (current)", c)):
        lines.append(f"| {name} | {s['n']} | {s['exp']:+.3f}R | {s['pf']:.2f} | {s['dd']:.1f}R | {s['per_day']:+.4f} | "
                     + " ".join(f"{w:+.1f}" for w in s["win"]) + " |")
    lines += ["", f"Share LONG under v2: {(side.reindex(rd).values == 1).mean():.0%}.", "",
              "| gate | pass | value |", "|---|---|---|"] + [f"| {g} | {'yes' if p else 'NO'} | {v} |" for g, p, v in gates]
    lines += ["", f"**Result: {'PASS' if passed == len(gates) else 'FAIL'}** ({passed}/{len(gates)} gates).", "",
              "By v2 score:", "", "| score | n | mean R |", "|---|---|---|"]
    lines += [f"| {int(s)} | {int(r['size'])} | {r['mean']:+.3f} |" for s, r in by.iterrows()]
    Path("reports/look32_dev.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
