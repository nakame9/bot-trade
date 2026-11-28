"""Round 2, step 1 (PLAN.md section 9): G and H on the DEV walk-forward windows only. Holdout stays closed.
Pass: >=100 trades, >=3/4 windows profitable, expectancy >= 0.10R, expectancy with doubled costs > 0. Tie -> G."""
from pathlib import Path

import pandas as pd

from core import metrics, outcomes, run, signals
from data import load, load_funding
from phase1 import DEV_END, WINDOWS, fmt


def main():
    h1 = load()
    h1 = h1[h1.index < DEV_END]
    m1 = load(interval="1m")
    m1 = m1[m1.index < DEV_END]
    fund = load_funding()
    fund = fund[fund.index < DEV_END]

    out15, out25 = outcomes(h1, m1, fund), outcomes(h1, m1, fund, sl_atr=2.5)
    variants = {"A (reference)": (signals(h1, "A"), out15), "G": (signals(h1, "G"), out15), "H": (signals(h1, "A"), out25)}
    lines, res = [f"# Round 2 dev report\n\n{__doc__}\n\n"], {}
    for name, (d, out) in variants.items():
        per = [run(d, out, a, b) for a, b in WINDOWS]
        m = metrics(pd.concat(per, ignore_index=True))
        m["win_windows"] = sum(p.R.sum() > 0 for p in per)
        res[name] = m
        lines.append(f"- **{name}**: {fmt(m)} | profitable windows {m['win_windows']}/4 "
                     f"{[float(round(p.R.sum(), 1)) for p in per]} | time exits {m['time_exit']:.0%} (exp {m['time_exit_exp']:+.3f}R)\n")

    ok = [v for v in ("G", "H") if res[v]["trades"] >= 100 and res[v]["win_windows"] >= 3
          and res[v]["exp"] >= 0.10 and res[v]["exp_2x"] > 0]
    cand = max(ok, key=lambda v: (res[v]["exp"], v == "G")) if ok else None
    for v in ("G", "H"):
        r = res[v]
        fails = [k for k, bad in (("trades<100", r["trades"] < 100), ("windows<3/4", r["win_windows"] < 3),
                                  ("exp<0.10R", r["exp"] < 0.10), ("exp 2x<=0", r["exp_2x"] <= 0)) if bad]
        lines.append(f"\n{v}: {'PASS' if not fails else 'FAIL: ' + ', '.join(fails)}")
    lines.append(f"\n\n**Candidate: {cand or 'NONE -> record negative result, stop the H1 branch, holdout stays closed'}**\n")

    text = "".join(lines)
    Path("reports/round2_dev.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
