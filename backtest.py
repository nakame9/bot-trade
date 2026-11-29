"""Dev run of the confluence signal (signals.py) on H1 and H4, BTCUSDT perp. Holdout [2025-11-28, ...) is cut on load.
Run once: python backtest.py  ->  reports/scoring_dev.md;  python backtest.py call  ->  reports/call10_dev.md"""
from pathlib import Path

import numpy as np
import pandas as pd

import core
import data
import signals as sg

DEV0, DEV1 = pd.Timestamp("2020-05-28", tz="UTC"), pd.Timestamp("2025-11-28", tz="UTC")
TF = {"1h": 24 * 60, "4h": 72 * 60}  # timeframe -> max hold in minutes


def table(rows):
    keys = list(rows[0][1])
    out = ["| | " + " | ".join(keys) + " |", "|---" * (len(keys) + 1) + "|"]
    for name, m in rows:
        out.append(f"| {name} | " + " | ".join(f"{m[k]:.3f}" if isinstance(m[k], float) else str(m[k]) for k in keys) + " |")
    return "\n".join(out)


def summary(tr):
    m = core.metrics(tr)
    if not m["trades"]:
        return {"trades": 0, "win": np.nan, "exp": np.nan, "exp_2x": np.nan, "max_dd": np.nan, "total": np.nan, "years_up": "0/0"}
    yr = tr.groupby(tr.time.dt.year).R.sum()
    return {k: m[k] for k in ("trades", "win", "exp", "exp_2x", "max_dd", "total")} | {"years_up": f"{(yr > 0).sum()}/{len(yr)}"}


def main():
    h1 = data.load().loc[:DEV1 - pd.Timedelta(hours=1)]
    m1 = data.load(interval="1m").loc[:DEV1 - pd.Timedelta(minutes=1)]
    fund = data.load_funding().loc[:DEV1 - pd.Timedelta(seconds=1)]
    lines = ["# Confluence scoring, dev run (BTCUSDT perp)", "",
             f"Dev [{DEV0.date()}, {DEV1.date()}); holdout untouched. Costs: fee {core.FEE}, slippage {core.SLIP} per side, funding.",
             f"SL {sg.SL_ATR} ATR14, TP {sg.TP_R}R. Score 0-6 = trend D1 + trend H4 + room to TP + momentum + volume + taker. "
             f"Grade A >= {sg.GRADE_A}, B >= {sg.GRADE_B}. One position at a time (core.run).", ""]
    for tf, hold in TF.items():
        bar = pd.Timedelta(tf)
        b = h1 if tf == "1h" else sg.bars(h1, tf)
        f = sg.features(h1, fund, tf)
        side, score, comp = sg.evaluate(f)
        out = core.outcomes(b, m1, fund, sl_atr=sg.SL_ATR, bar=bar, hold_min=hold, tp_r=sg.TP_R, only=(side != 0).values)
        reserve = pd.Timedelta(minutes=hold) + bar
        runs = [("all triggers (control)", side), (f"score >= {sg.GRADE_B} (A+B)", side.where(score >= sg.GRADE_B, 0)),
                (f"score >= {sg.GRADE_A} (A)", side.where(score >= sg.GRADE_A, 0))]
        res = [(n, summary(core.run(s, out, DEV0, DEV1, bar=bar, reserve=reserve))) for n, s in runs]
        # per score level: every trigger on its own (overlapping trades allowed), to see whether score sorts outcomes
        t = side[(side != 0)].loc[DEV0:DEV1 - reserve]
        r = pd.Series([out.at[i, "R_L" if s == 1 else "R_S"] for i, s in t.items()], index=t.index)
        lvl = pd.DataFrame({"R": r, "score": score.loc[t.index]}).dropna()
        by = lvl.groupby("score").R.agg(["count", "mean"]).round(3)
        cost = (2 * (core.FEE + core.SLIP) * f.close / (sg.SL_ATR * f.atr)).loc[t.index].median()
        hit = {k: f"{comp.loc[t.index, k].mean():.0%}" for k in comp}
        lines += [f"## {tf}", "", table(res), "",
                  "Expectancy per score level (each trigger alone, overlap allowed):", "",
                  "| score | triggers | mean R |", "|---|---|---|"] + [f"| {s} | {int(row['count'])} | {row['mean']:.3f} |" for s, row in by.iterrows()] + [
                  "", f"Median cost per trade: {cost:.3f}R. Share of triggers meeting each component: {hit}.", ""]
    Path("reports").mkdir(exist_ok=True)
    Path("reports/scoring_dev.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


def call_check():
    """Always-on /btc call on every dev H1 bar: mean net R by 0-10 score (trades overlap; diagnostic, not a strategy run)."""
    h1 = data.load().loc[:DEV1 - pd.Timedelta(hours=1)]
    m1 = data.load(interval="1m").loc[:DEV1 - pd.Timedelta(minutes=1)]
    fund = data.load_funding().loc[:DEV1 - pd.Timedelta(seconds=1)]
    f = sg.features(h1, fund)
    side, score, _, _, _ = sg.call(f)
    ok = f[["d1_ema200", "atr_rel", "vol_x"]].notna().all(axis=1)
    out = core.outcomes(h1, m1, fund, sl_atr=sg.SL_ATR, hold_min=24 * 60, tp_r=sg.TP_R, only=ok.values)
    t = side.loc[DEV0:DEV1 - pd.Timedelta(hours=26)].index
    R = pd.Series(np.where(side[t] == 1, out.R_L[t], out.R_S[t]), index=t)
    R2 = pd.Series(np.where(side[t] == 1, out.R2_L[t], out.R2_S[t]), index=t)
    df = pd.DataFrame({"score": score[t], "R": R, "R2": R2, "win": R > 0, "year": t.year}).dropna()
    by = df.groupby("score").agg(calls=("R", "size"), win=("win", "mean"), R=("R", "mean"), R2=("R2", "mean"))
    yr = df[df.score >= 7].groupby("year").R.mean()
    lines = ["# /btc 10-point call, dev check (BTCUSDT perp, H1)", "",
             f"Every H1 bar in dev [{DEV0.date()}, {DEV1.date()}), side = higher 0-10 score, entry M1 open 60 s after the close, "
             f"SL {sg.SL_ATR} ATR, TP {sg.TP_R}R, max 24 h, fees + slippage + funding. Calls overlap: mean R per call, not a P&L.", "",
             "| score | calls | win | mean R | mean R (2x costs) |", "|---|---|---|---|---|"]
    lines += [f"| {int(s)} | {int(r.calls)} | {r.win:.1%} | {r.R:+.3f} | {r.R2:+.3f} |" for s, r in by.iterrows()]
    lines += ["", f"All calls: {len(df)}, mean {df.R.mean():+.3f}R. Score >= 7 by year: "
              + ", ".join(f"{y} {v:+.3f}R" for y, v in yr.items()), ""]
    Path("reports/call10_dev.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    import sys
    call_check() if sys.argv[1:] == ["call"] else main()
