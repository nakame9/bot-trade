"""H4/D1 branch, dev run (PLAN.md section 10). Runs once on DEV [2020-05-28, 2025-11-28); holdout data is cut off before anything runs.
Gates: median trades/yearly window >= 50 (feasibility, reported first), total >= 200, profitable >= 3/5 windows (by exit date),
max DD <= 25R, expectancy >= 0.10R, PF >= 1.2, expectancy with doubled costs > 0. Pick highest expectancy; tie J -> K -> L."""
from pathlib import Path

import numpy as np
import pandas as pd

from core import H4, M, metrics, outcomes, run, signals_h4d1
from data import load, load_funding_mark, quality

DEV_START, DEV_END = pd.Timestamp("2020-05-28", tz="UTC"), pd.Timestamp("2025-11-28", tz="UTC")
CUTS = [DEV_START, pd.Timestamp("2021-11-28", tz="UTC"), pd.Timestamp("2022-11-28", tz="UTC"),
        pd.Timestamp("2023-11-28", tz="UTC"), pd.Timestamp("2024-11-28", tz="UTC"), DEV_END]
VARIANTS = {"J": (2.0, 7), "K": (3.0, 7), "L": (2.0, 14)}  # SL x ATR(14) H4, max hold days


def main():
    h1 = load()
    h1 = h1[h1.index < DEV_END]
    m1 = load(interval="1m")
    m1 = m1[m1.index < DEV_END]
    f = load_funding_mark()
    f = f[f.index < DEV_END]
    fallback = f.mark.isna()
    f.loc[fallback, "mark"] = m1.close.asof(f.index[fallback] - M).values  # last closed minute at/before fundingTime
    q1, qm = quality(h1), quality(m1, "1min")
    lines = [f"# H4/D1 dev report\n\n{__doc__}\n\n",
             f"H1: {q1['first']} -> {q1['last']} | {q1['bars']}/{q1['expected']} | missing {q1['missing']} | invalid {q1['invalid_ohlcv']}\n\n",
             f"M1: {qm['first']} -> {qm['last']} | {qm['bars']}/{qm['expected']} | missing {qm['missing']} | dup {qm['duplicates']} | "
             f"invalid {qm['invalid_ohlcv']} | gaps (first 5) {qm['gaps'][:5]}\n\n",
             f"Funding: {len(f)} records, markPrice fallback (M1 close) on {int(fallback.sum())}, still missing {int(f.mark.isna().sum())}\n\n"]

    h4, d = signals_h4d1(h1)
    d = d[(d.index >= DEV_START)]
    lines.append(f"Signals in dev: {int((d != 0).sum())} (long {int((d == 1).sum())}, short {int((d == -1).sum())})\n\n")
    only = (d.reindex(h4.index).fillna(0) != 0).to_numpy()

    res = {}
    for name, (sl, days) in VARIANTS.items():
        out = outcomes(h4, m1, f, sl_atr=sl, bar=H4, hold_min=days * 1440, truncate=True, only=only)
        tr = run(d, out, DEV_START, DEV_END, bar=H4, reserve=pd.Timedelta(0))
        m = metrics(tr)
        # window by exit time; a forced exit exactly at DEV_END belongs to the last window
        win = pd.Series(np.minimum(np.searchsorted(pd.DatetimeIndex(CUTS), pd.DatetimeIndex(tr.exit), side="right") - 1, 4))
        per_R = [float(tr.R[win == k].sum()) for k in range(5)]
        per_n = [int((win == k).sum()) for k in range(5)]
        m |= {"win_windows": sum(r > 0 for r in per_R), "median_year_trades": float(np.median(per_n[1:])),
              "long_exp": tr.R[tr.side == 1].mean(), "short_exp": tr.R[tr.side == -1].mean(),
              "n_long": int((tr.side == 1).sum()), "n_short": int((tr.side == -1).sum())}
        res[name] = m
        lines.append(
            f"## {name}: SL {sl} ATR(14) H4, hold <= {days}d\n"
            f"feasibility: median trades per yearly window {m['median_year_trades']:.0f} (windows {per_n})\n\n"
            f"{m['trades']} trades | win {m['win']:.1%} | exp {m['exp']:+.3f}R | exp 2x cost {m['exp_2x']:+.3f}R | PF {m['pf']:.2f} | "
            f"maxDD {m['max_dd']:.1f}R ({m['max_dd'] * 0.25:.1f}% at 0.25%/trade) | total {m['total']:+.1f}R | "
            f"max losing streak {m['max_lose_streak']} | time exits {m['time_exit']:.0%} (exp {m['time_exit_exp']:+.3f}R)\n\n"
            f"window R {[round(r, 1) for r in per_R]} -> profitable {m['win_windows']}/5 | "
            f"long {m['n_long']} trades exp {m['long_exp']:+.3f}R, short {m['n_short']} trades exp {m['short_exp']:+.3f}R\n\n")

    lines.append("## Gates\n")
    passed = []
    for name, m in res.items():
        fails = [k for k, bad in (("median trades/yr < 50", m["median_year_trades"] < 50), ("trades < 200", m["trades"] < 200),
                                  ("profitable < 3/5", m["win_windows"] < 3), ("maxDD > 25R", m["max_dd"] > 25),
                                  ("exp < 0.10R", m["exp"] < 0.10), ("PF < 1.2", m["pf"] < 1.2), ("exp 2x <= 0", m["exp_2x"] <= 0)) if bad]
        lines.append(f"- {name}: {'PASS' if not fails else 'FAIL: ' + ', '.join(fails)}\n")
        if not fails:
            passed.append(name)
    cand = max(passed, key=lambda v: (res[v]["exp"], -"JKL".index(v))) if passed else None
    lines.append(f"\n**Candidate: {cand or 'NONE -> stop the H4/D1 branch, holdout stays closed'}**\n")

    text = "".join(lines)
    Path("reports/h4d1_dev.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
