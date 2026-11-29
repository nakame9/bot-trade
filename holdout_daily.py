"""Single holdout run of the bot's daily 09:30 signal (reports/holdout_daily_registration.md).
  python holdout_daily.py  ->  reports/holdout_daily.md"""
from pathlib import Path

import pandas as pd

import bot
import core
import data
import daily_backtest as db

H0, H1 = pd.Timestamp("2025-11-28", tz="UTC"), pd.Timestamp("2026-11-28", tz="UTC")


def stats(t):
    r = t.R
    eq = r.cumsum()
    hits = t[t.why != "time"]
    s = bot.streaks(list(hits.R))
    q = t.groupby(t.day.dt.to_period("Q")).R.sum()
    return {"n": len(r), "exp": r.mean(), "pf": r[r > 0].sum() / -r[r <= 0].sum(), "dd": (eq.cummax().clip(lower=0) - eq).max(),
            "total": r.sum(), "tp": (t.why == "TP").mean(), "sl": (t.why == "SL").mean(), "time": (t.why == "time").mean(),
            "wl": f"{s['wins']}W-{s['losses']}L", "max_w": s["max_win"], "max_l": s["max_loss"], "q": q}


def main():
    h1 = data.load().loc[:H1 - pd.Timedelta(hours=1)]
    m1 = data.load(interval="1m").loc[:H1 - pd.Timedelta(minutes=1)]
    fund = data.load_funding().loc[:H1 - pd.Timedelta(seconds=1)]
    kw = dict(start=H0, end=H1)
    rule = db.trades(h1, m1, fund, bot.DAILY_TF, bot.DAILY_TP_R, **kw)
    rule2 = db.trades(h1, m1, fund, bot.DAILY_TF, bot.DAILY_TP_R, fee=2 * core.FEE, slip=2 * core.SLIP, **kw)
    long_ = db.trades(h1, m1, fund, bot.DAILY_TF, bot.DAILY_TP_R, day_side=pd.Series(1, index=rule.day), **kw)
    a, l = stats(rule), stats(long_)
    gates = [(">= 100 trades", a["n"] >= 100, a["n"]), (">= +0.10R", a["exp"] >= 0.10, f"{a['exp']:+.3f}R"),
             ("DD <= 25R", a["dd"] <= 25, f"{a['dd']:.1f}R"), ("> 0 at 2x costs", rule2.R.mean() > 0, f"{rule2.R.mean():+.3f}R"),
             (">= 3/4 quarters up", (a["q"] > 0).sum() >= 3, " ".join(f"{p}:{v:+.1f}" for p, v in a["q"].items()))]
    lines = ["# Holdout run: the bot's daily 09:30 signal on [2025-11-28, 2026-11-28)", "",
             "Registration: reports/holdout_daily_registration.md. Run once, 2026-11-29. The holdout is now used.", "",
             "| | trades | expectancy | PF | max DD | total | TP / SL / 23:30 | W-L (TP/SL only) | longest W / L |",
             "|---|---|---|---|---|---|---|---|---|"]
    for name, s in (("daily rule (H4, TP 1.5R)", a), ("always LONG, same execution", l)):
        lines.append(f"| {name} | {s['n']} | {s['exp']:+.3f}R | {s['pf']:.2f} | {s['dd']:.1f}R | {s['total']:+.1f}R | "
                     f"{s['tp']:.0%} / {s['sl']:.0%} / {s['time']:.0%} | {s['wl']} | {s['max_w']} / {s['max_l']} |")
    lines += ["", f"With fees and slippage doubled: {rule2.R.mean():+.3f}R/trade.", "",
              "| reference gate | pass | value |", "|---|---|---|"] + [f"| {g} | {'yes' if p else 'NO'} | {v} |" for g, p, v in gates]
    by = rule.groupby("score").R.agg(["size", "mean"])
    lines += ["", "By score (holdout):", "", "| score | n | mean R |", "|---|---|---|"]
    lines += [f"| {int(sc)} | {int(r['size'])} | {r['mean']:+.3f} |" for sc, r in by.iterrows()]
    Path("reports/holdout_daily.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
