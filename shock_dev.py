"""H2 shock reversal, dev run (PLAN.md section 11). Runs once on DEV [2020-05-28, 2025-11-28); holdout cut off before anything runs.
Gates: >= 250 trades, expectancy >= +0.10R, profitable >= 4/5 windows (by exit time), expectancy > 0 with doubled fee+slippage.
Diagnostics only: before/after 2021-07-12 (publication), cost in R, long/short, SL vs time exits."""
from pathlib import Path

import numpy as np
import pandas as pd

from core import H2, metrics, outcomes_shock, run, signals_shock
from data import load, load_funding_mark
from h4d1_dev import CUTS, DEV_END, DEV_START

PUB = pd.Timestamp("2021-07-12", tz="UTC")


def main():
    h1 = load()
    h1 = h1[h1.index < DEV_END]
    m1 = load(interval="1m")
    m1 = m1[m1.index < DEV_END]
    f = load_funding_mark()
    f = f[f.index < DEV_END]
    miss = f.mark.isna()
    f.loc[miss, "mark"] = m1.open.reindex(f.index[miss].floor("min")).values  # open of the M1 bar containing fundingTime
    h2, d, r = signals_shock(h1)
    d = d.where(d.index >= DEV_START, 0)
    out = outcomes_shock(h2, d, r, m1, f)
    tr = run(d, out, DEV_START, DEV_END, bar=H2, reserve=pd.Timedelta(0))
    m = metrics(tr)
    win = pd.Series(np.minimum(np.searchsorted(pd.DatetimeIndex(CUTS), pd.DatetimeIndex(tr.exit), side="right") - 1, 4))
    per_R = [round(float(tr.R[win == k].sum()), 1) for k in range(5)]
    per_n = [int((win == k).sum()) for k in range(5)]
    wins = sum(x > 0 for x in per_R)
    cost = out.cost_R.reindex(tr.time)
    pre, post = tr[tr.exit < PUB], tr[tr.exit >= PUB]

    fails = [k for k, bad in (("trades < 250", m["trades"] < 250), ("exp < 0.10R", m["exp"] < 0.10),
                              ("profitable < 4/5", wins < 4), ("exp 2x <= 0", m["exp_2x"] <= 0)) if bad]
    text = (
        f"# H2 shock reversal dev report\n\n{__doc__}\n\n"
        f"Funding: {len(f)} records, markPrice fallback (M1 open) on {int(miss.sum())}, still missing {int(f.mark.isna().sum())}\n\n"
        f"Signals in dev: {int((d != 0).sum())} (long {int((d == 1).sum())}, short {int((d == -1).sum())}); "
        f"scorable {int(out[['R_L', 'R_S']].notna().any(axis=1).sum())}\n\n"
        f"{m['trades']} trades | win {m['win']:.1%} | exp {m['exp']:+.3f}R | exp 2x cost {m['exp_2x']:+.3f}R | PF {m['pf']:.2f} | "
        f"maxDD {m['max_dd']:.1f}R | total {m['total']:+.1f}R | max losing streak {m['max_lose_streak']}\n\n"
        f"windows R {per_R}, trades {per_n} -> profitable {wins}/5\n\n"
        f"time exits {m['time_exit']:.0%} (exp {m['time_exit_exp']:+.3f}R) | SL exits exp {tr.R[~tr.tx].mean():+.3f}R\n\n"
        f"long {int((tr.side == 1).sum())} trades exp {tr.R[tr.side == 1].mean():+.3f}R | "
        f"short {int((tr.side == -1).sum())} trades exp {tr.R[tr.side == -1].mean():+.3f}R\n\n"
        f"cost in R: median {cost.median():.3f}, p90 {cost.quantile(0.9):.3f}\n\n"
        f"before 2021-07-12: {len(pre)} trades exp {pre.R.mean():+.3f}R | after: {len(post)} trades exp {post.R.mean():+.3f}R\n\n"
        f"## Gates\n{'PASS' if not fails else 'FAIL: ' + ', '.join(fails)}\n\n"
        f"**{'Candidate: H2 shock reversal -> holdout needs a separate approval' if not fails else 'No candidate -> stop this branch, holdout stays closed'}**\n")
    Path("reports/shock_dev.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
