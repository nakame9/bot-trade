"""Look #27 (reports/look27_registration.md): 0-10 score on H4 vs D1-side control, BTCUSDT Perp, dev only.
  python look27.py count   eligible candidates + median cost in R (no P&L)
  python look27.py run     the single dev run -> reports/look27_dev.md"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import core
import data
import signals as sg
from backtest import DEV0, DEV1

BAR, HOLD = pd.Timedelta(hours=4), 72 * 60
RESERVE = BAR + pd.Timedelta(minutes=1) + pd.Timedelta(minutes=HOLD)


def load():
    h1 = data.load().loc[:DEV1 - pd.Timedelta(hours=1)]
    fund = data.load_funding().loc[:DEV1 - pd.Timedelta(seconds=1)]
    f = sg.features(h1, fund, "4h")
    side, score, *_ = sg.call(f)
    d1 = np.sign(f.d1_close - f.d1_ema200)
    ok = (f[["d1_ema200", "atr_rel", "vol_x"]].notna().all(axis=1) & (d1 != 0) & f.atr_rel.between(sg.ATR_LO, sg.ATR_HI))
    in_dev = (f.index >= DEV0) & (f.index <= DEV1 - RESERVE)
    rule = side.where(ok & ~(side * f.funding > sg.FUND_MAX), 0)
    ctrl = d1.where(ok & ~(d1 * f.funding > sg.FUND_MAX), 0).fillna(0).astype(int)
    return h1, fund, f, score, rule.where(in_dev, 0), ctrl.where(in_dev, 0), ok & in_dev


def daily_r(tr):
    days = pd.date_range(DEV0, DEV1 - pd.Timedelta(days=1), freq="D", tz="UTC")
    return tr.groupby(tr.exit.dt.normalize()).R.sum().reindex(days, fill_value=0.0)


def windows(tr, n=5):
    edges = pd.date_range(DEV0, DEV1, periods=n + 1)
    return [tr[(tr.time >= a) & (tr.time < b)].R.sum() for a, b in zip(edges[:-1], edges[1:])]


def main(cmd):
    h1, fund, f, score, rule, ctrl, ok = load()
    cost = (2 * (core.FEE + core.SLIP) * f.close / (sg.SL_ATR * f.atr))[ok]
    head = f"Eligible H4 candidates: {int(ok.sum())} (rule after funding filter {int((rule != 0).sum())}, " \
           f"control {int((ctrl != 0).sum())}); median cost {cost.median():.3f}R."
    print(head)
    if cmd == "count":
        return
    m1 = data.load(interval="1m").loc[:DEV1 - pd.Timedelta(minutes=1)]
    b4 = sg.bars(h1, "4h")
    mask = (rule != 0) | (ctrl != 0)
    res = {}
    for tag, fee, slip in (("base", core.FEE, core.SLIP), ("2x", 2 * core.FEE, 2 * core.SLIP)):
        out = core.outcomes(b4, m1, fund, fee=fee, slip=slip, sl_atr=sg.SL_ATR, bar=BAR, hold_min=HOLD, tp_r=sg.TP_R,
                            only=mask.reindex(b4.index, fill_value=False).values)
        for name, s in (("rule", rule), ("control", ctrl)):
            res[name, tag] = core.run(s.reindex(b4.index, fill_value=0), out, DEV0, DEV1, bar=BAR, reserve=RESERVE)
        if tag == "base":
            o = out.reindex(f.index)
            cand = rule[rule != 0]
            R = pd.Series(np.where(cand == 1, o.R_L[cand.index], o.R_S[cand.index]), index=cand.index)
            lvl = pd.DataFrame({"score": score[cand.index], "R": R}).dropna()
    tr, tc = res["rule", "base"], res["control", "base"]
    m, mc, m2 = core.metrics(tr), core.metrics(tc), core.metrics(res["rule", "2x"])
    dr, dc = daily_r(tr), daily_r(tc)
    win = windows(tr)
    gates = [("trades >= 200", m["trades"] >= 200, m["trades"]),
             ("expectancy >= +0.10R", m["exp"] >= 0.10, f"{m['exp']:+.3f}R"),
             ("max DD <= 25R", m["max_dd"] <= 25, f"{m['max_dd']:.1f}R"),
             ("2x costs expectancy > 0", m2["exp"] > 0, f"{m2['exp']:+.3f}R"),
             ("R/day > control", dr.mean() > dc.mean(), f"{dr.mean():+.4f} vs {dc.mean():+.4f}"),
             (">= 4/5 windows profitable", sum(w > 0 for w in win) >= 4, " ".join(f"{w:+.1f}" for w in win))]
    lines = ["# Look #27 dev run: 0-10 score on H4 (BTCUSDT Perp)", "",
             "Registration: reports/look27_registration.md. Run once, 2026-11-29. Holdout untouched.", "", head, "",
             "| | trades | win | PF | expectancy | 2x costs | max DD | total |", "|---|---|---|---|---|---|---|---|"]
    for name in ("rule", "control"):
        a, b = core.metrics(res[name, "base"]), core.metrics(res[name, "2x"])
        lines.append(f"| {name} | {a['trades']} | {a['win']:.1%} | {a['pf']:.2f} | {a['exp']:+.3f}R | {b['exp']:+.3f}R | "
                     f"{a['max_dd']:.1f}R | {a['total']:+.1f}R |")
    lines += ["", "| gate | pass | value |", "|---|---|---|"] + [f"| {g} | {'yes' if p else 'NO'} | {v} |" for g, p, v in gates]
    passed = all(p for _, p, _ in gates)
    lines += ["", f"**Result: {'PASS — holdout may be run once after approval' if passed else 'FAIL — stop rule applies'}** "
                  f"({sum(p for _, p, _ in gates)}/{len(gates)} gates).", "",
              "Diagnostic (not gated): rule candidates by score, each alone (overlap allowed).", "",
              "| score | n | win | PF | mean R |", "|---|---|---|---|---|"]
    for s, g in lvl.groupby("score"):
        pf = g.R[g.R > 0].sum() / -g.R[g.R <= 0].sum() if (g.R <= 0).any() else np.inf
        lines.append(f"| {int(s)} | {len(g)} | {(g.R > 0).mean():.1%} | {pf:.2f} | {g.R.mean():+.3f} |")
    Path("reports/look27_dev.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "count")
