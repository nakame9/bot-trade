"""Phase 1: walk-forward of configs A-F on the DEV set only (2023-11-28 -> 2025-11-28). Holdout data is cut off before anything runs.

Selection rule (fixed before the first run):
  test span = 4 windows of 3 months (dev months 13-24), each preceded by 12 months.
  eligible  = net R > 0 in >= 3 of 4 test windows AND expectancy with doubled costs > 0.
  candidate = eligible config with the highest net expectancy on the test span; none eligible -> no candidate (stop per PLAN).
  Diagnostics: walk-forward selection (pick best-in-train per window), random-entry baseline (p95), weekly block bootstrap.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from core import CONFIGS, H, atr, cost_r, metrics, outcomes, run, signals, trend_h4
from data import load, load_funding, quality

DEV_START, DEV_END = pd.Timestamp("2023-11-28", tz="UTC"), pd.Timestamp("2025-11-28", tz="UTC")
WINDOWS = [(DEV_START + pd.DateOffset(months=12 + 3 * k), DEV_START + pd.DateOffset(months=15 + 3 * k)) for k in range(4)]
RNG = np.random.default_rng(7)


def random_baseline(trades, out, h1, trend, n=1000):
    """Mean R of random entries matched by month, direction and volatility tercile, same exits/costs."""
    vol = pd.qcut(atr(h1) / h1.close, 3, labels=False)
    key = pd.DataFrame({"m": h1.index.strftime("%Y-%m"), "v": vol.values, "tr": trend.values}, index=h1.index)
    means = np.zeros(n)
    for _, t in trades.iterrows():
        tag = "R_L" if t.side == 1 else "R_S"
        k = key.loc[t.time]
        pool = out[tag][(key.m == k.m) & (key.v == k.v) & (key.tr == t.side)].dropna().to_numpy()
        if not len(pool):  # no bar with the same volatility tercile that month: drop that match key
            pool = out[tag][(key.m == k.m) & (key.tr == t.side)].dropna().to_numpy()
        means += RNG.choice(pool, n)
    return means / len(trades)


def week_bootstrap(trades, n=2000):
    g = trades.groupby(trades.time.dt.tz_convert(None).dt.to_period("W")).R
    s, c = g.sum().to_numpy(), g.count().to_numpy()
    idx = RNG.integers(0, len(s), (n, len(s)))
    return np.percentile(s[idx].sum(1) / c[idx].sum(1), [5, 95])


def fmt(m):
    if not m.get("trades"):
        return "0 trades"
    return (f"{m['trades']} trades | win {m['win']:.1%} | exp {m['exp']:+.3f}R | exp 2x cost {m['exp_2x']:+.3f}R | "
            f"PF {m['pf']:.2f} | maxDD {m['max_dd']:.1f}R | total {m['total']:+.1f}R | max losing streak {m['max_lose_streak']}")


def main():
    h1 = load()
    h1 = h1[h1.index < DEV_END]  # holdout never loaded past this line
    m1 = load(interval="1m")
    m1 = m1[m1.index < DEV_END]
    fund = load_funding()
    fund = fund[fund.index < DEV_END]
    q = quality(m1, "1min")
    lines = [f"# Phase 1 report (dev only: {DEV_START.date()} -> {DEV_END.date()})\n\n{__doc__}\n",
             f"M1 quality: {q['first']} -> {q['last']} | bars {q['bars']}/{q['expected']} | missing {q['missing']} | "
             f"duplicates {q['duplicates']} | invalid {q['invalid_ohlcv']} | first gaps {q['gaps'][:5]}\n",
             f"Funding records: {len(fund)} ({fund.index[0].date()} -> {fund.index[-1].date()})\n"]

    out = outcomes(h1, m1, fund)
    trend = trend_h4(h1)
    sig = {c: signals(h1, c, fund) for c in CONFIGS}
    res, test_trades, wf_pick = {}, {}, []
    for c in CONFIGS:
        per = [run(sig[c], out, a, b) for a, b in WINDOWS]
        test_trades[c] = pd.concat(per, ignore_index=True)
        res[c] = metrics(test_trades[c]) | {"win_windows": sum(p.R.sum() > 0 for p in per),
                                            "window_R": [float(round(p.R.sum(), 1)) for p in per]}
    for a, b in WINDOWS:
        train = {c: metrics(run(sig[c], out, a - pd.DateOffset(months=12), a)).get("exp", -np.inf) for c in CONFIGS}
        best = max(train, key=train.get)
        wf_pick.append(run(sig[best], out, a, b).assign(cfg=best))

    lines.append("\n## Test span (dev months 13-24), per config\n")
    for c in CONFIGS:
        r = res[c]
        lines.append(f"- **{c}**: {fmt(r)} | profitable windows {r['win_windows']}/4 {r['window_R']}\n")
    wf = pd.concat(wf_pick, ignore_index=True)
    lines.append(f"\nWalk-forward selection (best train config per window: {[w.cfg.iloc[0] if len(w) else '-' for w in wf_pick]}): {fmt(metrics(wf))}\n")

    eligible = [c for c in CONFIGS if res[c].get("trades") and res[c]["win_windows"] >= 3 and res[c]["exp_2x"] > 0]
    cand = max(eligible, key=lambda c: res[c]["exp"]) if eligible else None
    lines.append(f"\n## Selection\neligible: {eligible or 'none'} -> candidate: **{cand or 'NONE (stop per PLAN)'}**\n")

    lines.append("\n## Diagnostics (test span)\n")
    for c in CONFIGS:
        tr = test_trades[c]
        if len(tr) < 10:
            continue
        rb = random_baseline(tr, out, h1, trend)
        lo, hi = week_bootstrap(tr)
        cr = cost_r(h1).reindex(tr.time).to_numpy()
        terc = pd.qcut(cr, 3, labels=["low cost", "mid cost", "high cost"])
        by = tr.R.groupby(terc, observed=True).mean().round(3).to_dict()
        lines.append(f"- {c}: random-entry mean {rb.mean():+.3f}R, p95 {np.percentile(rb, 95):+.3f}R, config beats "
                     f"{(rb < res[c]['exp']).mean():.1%} of random runs | weekly bootstrap 90% CI of exp [{lo:+.3f}, {hi:+.3f}]R "
                     f"| exp by cost tercile {by}\n")

    text = "".join(lines)
    Path("reports").mkdir(exist_ok=True)
    Path("reports/phase1.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
