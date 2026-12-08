"""Exploratory fusion of the best dev looks (user request 2026-12-07). NOT a registered look: the components were picked
after seeing their dev results and the holdout is used, so any dev result here is in-sample and cannot be confirmed
except on forward data.
Rule (fixed before the run): on a closed H4 bar, an event side E from the prior-day breakout trigger (#25/26,
signals.evaluate) or the SD indicator (#34, Pine as written); trade only when the #27 H4 score side and the #31 H4 BOS
bias both equal E. Execution as #27 (core.outcomes: SL 1.5 ATR H4, TP 2R, max 72 h; core.run: one position).
  python fusion_explore.py        ->  reports/fusion_explore.md
  python fusion_explore.py daily  ->  appends the bot's daily rule with fusion filters"""
from pathlib import Path

import numpy as np
import pandas as pd

import core
import data
import look27
import look31
import look34
import signals as sg
from backtest import DEV0, DEV1


def main():
    h1, fund, f, score, rule27, ctrl, ok = look27.load()
    b4 = sg.bars(h1, "4h")
    bias = look31.h4_bias(b4)
    bias.index = bias.index - look27.BAR  # close time -> bar open, as the other series
    brk = sg.evaluate(f)[0].reindex(b4.index, fill_value=0)
    sd = look34.signals(b4)
    sd = sd[~sd.time.duplicated(keep=False)].set_index("time").side.reindex(b4.index, fill_value=0)
    v27 = rule27.reindex(b4.index, fill_value=0)
    vb = bias.reindex(b4.index, fill_value=0)
    in_dev = (b4.index >= DEV0) & (b4.index <= DEV1 - look27.RESERVE)
    sets = {
        "breakout #25/26 alone": brk,
        "SD #34 alone": sd,
        "#27 score alone": v27,
        "breakout + #27 + bias": brk.where((v27 == brk) & (vb == brk), 0),
        "SD + #27 + bias": sd.where((v27 == sd) & (vb == sd), 0),
        "fusion: (breakout or SD) + #27 + bias": brk.where(brk != 0, sd).pipe(lambda e: e.where((v27 == e) & (vb == e), 0)),
    }
    sets = {k: v.where(in_dev, 0).astype(int) for k, v in sets.items()}
    m1 = data.load(interval="1m").loc[:DEV1 - pd.Timedelta(minutes=1)]
    mask = np.zeros(len(b4), bool)
    for v in sets.values():
        mask |= (v != 0).to_numpy()
    rows = []
    out = {t: core.outcomes(b4, m1, fund, fee=fe, slip=sl, sl_atr=sg.SL_ATR, bar=look27.BAR, hold_min=look27.HOLD,
                            tp_r=sg.TP_R, only=mask) for t, fe, sl in (("base", core.FEE, core.SLIP),
                                                                        ("2x", 2 * core.FEE, 2 * core.SLIP))}
    for name, s in sets.items():
        tr = core.run(s, out["base"], DEV0, DEV1, bar=look27.BAR, reserve=look27.RESERVE)
        rev = core.run(-s, out["base"], DEV0, DEV1, bar=look27.BAR, reserve=look27.RESERVE)
        m, m2, mr = core.metrics(tr), core.metrics(core.run(s, out["2x"], DEV0, DEV1, bar=look27.BAR,
                                                             reserve=look27.RESERVE)), core.metrics(rev)
        if not m["trades"]:
            rows.append(f"| {name} | 0 | | | | | | | |")
            continue
        win = look27.windows(tr)
        rows.append(f"| {name} | {m['trades']} | {m['win']:.1%} | {m['pf']:.2f} | {m['exp']:+.3f}R | {m2['exp']:+.3f}R | "
                    f"{m['max_dd']:.1f}R | {mr.get('exp', np.nan):+.3f}R | {sum(w > 0 for w in win)}/5 |")
    lines = ["# Exploratory fusion of the best dev looks (not registered, in-sample)", "",
             "Script fusion_explore.py, run 2026-12-07 on dev [2020-05-28, 2025-11-28). The components were chosen "
             "after their dev results were known (#25/26 H4 grade A +0.25R on 23 trades, #27 +0.014R, #31 bias, #34), "
             "so a good number here is expected by chance and proves nothing; the holdout is used.", "",
             "Execution for every row: H4, entry 1 min after the close, SL 1.5 ATR, TP 2R, max 72 h, one position, "
             "taker 0.05% + 0.02% slippage per side, funding.", "",
             "| set | trades | win | PF | expectancy | 2x costs | max DD | reversed side | windows up |",
             "|---|---|---|---|---|---|---|---|---|", *rows]
    Path("reports/fusion_explore.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def daily():
    """The bot's rule (#28: 09:30 VN = 02:30 UTC, H4 score side, limit at the price, 60 min, SL 1.5 ATR H4, TP 1.5R,
    close 23:30 VN) with fusion filters known at 02:30 UTC: the #31 H4 bias, and the latest breakout/SD event in the
    previous 24 h (6 H4 bars), must agree with the side. Same caveat: in-sample, not registered."""
    import daily_backtest as db
    import look28
    h1 = data.load().loc[:DEV1 - pd.Timedelta(hours=1)]
    m1 = data.load(interval="1m").loc[:DEV1 - pd.Timedelta(minutes=1)]
    fund = data.load_funding().loc[:DEV1 - pd.Timedelta(seconds=1)]
    f = sg.features(h1, fund, look28.TF)
    side = sg.call(f)[0]
    b4 = sg.bars(h1, "4h")
    bias = look31.h4_bias(b4)  # by close time
    brk = sg.evaluate(f)[0]
    sd = look34.signals(b4)
    sd = sd[~sd.time.duplicated(keep=False)].set_index("time").side.reindex(f.index, fill_value=0)
    ev = brk.where(brk != 0, sd).replace(0, np.nan)
    ev.index = ev.index + look27.BAR  # by close time
    last_ev = ev.ffill(limit=5).fillna(0)  # latest event among the last 6 closed H4 bars
    close_t = f.index + look27.BAR
    days = pd.date_range(DEV0, DEV1 - pd.Timedelta(days=1), freq="D", tz="UTC")
    rows = {}
    for day in days:
        t = day + db.DECIDE
        i = close_t.searchsorted(t, "right") - 1
        if i < 0:
            continue
        ct = close_t[i]
        rows[day] = (int(side.iloc[i]), int(bias.get(ct, 0)), int(last_ev.get(ct, 0)))
    st = pd.DataFrame(rows, index=["side", "bias", "event"]).T
    variants = {
        "bot now (#28)": st.side,
        "+ bias agrees": st.side.where(st.bias == st.side, 0),
        "+ event (24 h) agrees": st.side.where(st.event == st.side, 0),
        "+ bias + event (fusion)": st.side.where((st.bias == st.side) & (st.event == st.side), 0),
    }
    lines = ["", "## The bot's daily rule with fusion filters (in-sample, not registered)", "",
             "Rule #28 as the bot runs it (limit at the 09:30 VN price for 60 min, SL 1.5 ATR H4, TP 1.5R, close 23:30 VN, "
             "maker entry/TP, taker SL/close). Filtered days are no trade (0R).", "",
             "| variant | days traded | filled | expectancy | 2x costs | R/day | max DD | total | windows up |",
             "|---|---|---|---|---|---|---|---|---|"]
    for name, ds in variants.items():
        lt = look28.limit_trades(h1, m1, fund, day_side=ds)
        lt2 = look28.limit_trades(h1, m1, fund, k=2.0, day_side=ds)
        r = lt[lt.filled].R
        eq = r.cumsum()
        dd_ = (eq.cummax().clip(lower=0) - eq).max()
        fl = lt[lt.filled]
        edges = pd.date_range(DEV0, DEV1, periods=6)
        win = [fl[(fl.day >= a) & (fl.day < b)].R.sum() for a, b in zip(edges[:-1], edges[1:])]
        lines.append(f"| {name} | {len(lt)} | {len(r)} | {r.mean():+.3f}R | {lt2[lt2.filled].R.mean():+.3f}R | "
                     f"{r.sum() / len(days):+.4f} | {dd_:.1f}R | {r.sum():+.1f}R | {sum(w > 0 for w in win)}/5 |")
    with open("reports/fusion_explore.md", "a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    import sys
    daily() if sys.argv[1:] == ["daily"] else main()
