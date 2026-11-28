"""Look #18: H4 fade of the prior-day high/low, BTCUSDT perp (PLAN.md section 17). Dev run once on [2020-05-28, 2025-11-28); holdout cut off first.
Levels: H, L, C of the UTC day before the H4 bar's OPEN; PP = (H + L + C) / 3.
LONG: H4 low < L and L < close < PP. SHORT: H4 high > H and PP < close < H. A bar through both levels is skipped.
Entry: open of the next M1 bar (the one opening at the H4 close), only if it is still inside the same range. SL = L - ATR / H + ATR,
ATR = Wilder(14) on H4 at the signal bar. TP = PP (fixed). One position; signals while in a position are ignored; no time cap; the last open position
closes at the last M1 of the period. SL first if both hit in one minute; a gap through the SL fills at the open. Taker fee + slippage both sides, funding.
Gates (dev): >= 200 trades, net expectancy >= +0.10R, positive in >= 4/5 windows (by exit), expectancy > 0 with fee and slippage doubled.
Primary metric: expectancy per trade (user decision 2026-11-28); win rate reported."""
from pathlib import Path

import numpy as np
import pandas as pd

from core import FEE, SLIP, atr, resample_full
from data import load, load_funding_mark
from h4d1_dev import CUTS, DEV_END, DEV_START

H4 = pd.Timedelta(hours=4)
M = pd.Timedelta(minutes=1)


def signals(m1):
    """Per H4 bar: side (+1/-1/0), H, L, PP, ATR. Levels come only from the previous complete UTC day."""
    h1 = resample_full(m1, "1h", 60)
    h4, d1 = resample_full(h1, "4h", 4), resample_full(h1, "1D", 24)
    prev = d1.reindex(h4.index.normalize() - pd.Timedelta(days=1))  # the calendar day before the H4 bar's open day (NaN if incomplete)
    prev.index = h4.index
    H, L, C = prev.high, prev.low, prev.close
    pp = (H + L + C) / 3
    long_ = (h4.low < L) & (h4.close > L) & (h4.close < pp)
    short = (h4.high > H) & (h4.close < H) & (h4.close > pp)
    both = (h4.low < L) & (h4.high > H)
    side = (long_.astype(int) - short.astype(int)).where(~both, 0)
    return pd.DataFrame({"side": side, "H": H, "L": L, "PP": pp, "ATR": atr(h4), "close": h4.close}, index=h4.index)


def first_hit(lo, hi, s, sl, tp, side):
    """Index of the first minute from s where SL or TP is touched, and which (SL first in the same minute). None if never."""
    n, step = len(lo), 1440
    while s < n:
        e = min(n, s + step)
        hit_sl = lo[s:e] <= sl if side == 1 else hi[s:e] >= sl
        hit_tp = hi[s:e] >= tp if side == 1 else lo[s:e] <= tp
        if hit_sl.any() or hit_tp.any():
            k_sl = hit_sl.argmax() if hit_sl.any() else e - s
            k_tp = hit_tp.argmax() if hit_tp.any() else e - s
            return (s + k_sl, "sl") if k_sl <= k_tp else (s + k_tp, "tp")
        s, step = e, step * 2
    return None, "end"


def trades(m1, sig, funding, start, end, fee=FEE, slip=SLIP):
    mt = m1.index
    o, hi, lo, c = (m1[k].to_numpy() for k in ("open", "high", "low", "close"))
    ft, fcs = funding.index.values, np.r_[0.0, np.cumsum((funding.rate * funding.mark).to_numpy())]
    rows, free = [], None
    for t, r in sig[(sig.side != 0) & (sig.index >= start) & (sig.index < end)].iterrows():
        T = t + H4
        if free is not None and T < free:
            continue
        s = mt.searchsorted(T)
        if s >= len(mt) or mt[s] != T or np.isnan(r.ATR):
            continue
        side, op = int(r.side), o[s]
        if not ((r.L < op < r.PP) if side == 1 else (r.PP < op < r.H)):
            continue  # left the range before entry
        sl = r.L - r.ATR if side == 1 else r.H + r.ATR
        tp = r.PP
        k, how = first_hit(lo, hi, s, sl, tp, side)
        if how == "sl":
            px = min(o[k], sl) if side == 1 else max(o[k], sl)
        elif how == "tp":
            px = tp
        else:
            k, px = len(mt) - 1, c[-1]  # period end
        t_out = mt[k] + M
        fund = fcs[np.searchsorted(ft, t_out.to_datetime64(), "right")] - fcs[np.searchsorted(ft, mt[s].to_datetime64(), "right")]
        out = {"time": t, "side": side, "how": how, "exit": t_out, "entry_px": op, "sl": sl, "tp": tp}
        for mult, key in ((1, "R"), (2, "R2")):
            e_fill, x_fill = op * (1 + side * slip * mult), px * (1 - side * slip * mult)
            risk = abs(op * (1 + side * slip) - sl)
            pnl = side * (x_fill - e_fill) - fee * mult * (e_fill + x_fill) - side * fund
            out[key] = pnl / risk
        risk = abs(op * (1 + side * slip) - sl)
        out.update({"rr_plan": abs(tp - op * (1 + side * slip)) / risk, "cost_R": 2 * (fee + slip) * op / risk})
        rows.append(out)
        free = t_out
    return pd.DataFrame(rows)


def main():
    m1 = load(interval="1m")
    m1 = m1[m1.index < DEV_END]
    f = load_funding_mark()
    f = f[f.index < DEV_END]
    f.loc[f.mark.isna(), "mark"] = m1.open.reindex(f.index[f.mark.isna()].floor("min")).values
    sig = signals(m1)
    tr = trades(m1, sig, f, DEV_START, DEV_END)
    r = tr.R
    win = np.minimum(np.searchsorted(pd.DatetimeIndex(CUTS), pd.DatetimeIndex(tr.exit), side="right") - 1, 4)
    per_R = [round(float(r[win == k].sum()), 1) for k in range(5)]
    per_n = [int((win == k).sum()) for k in range(5)]
    wins = sum(x > 0 for x in per_R)
    eq = r.cumsum()
    dd = float((eq.cummax().clip(lower=0) - eq).max())
    terc = pd.qcut(tr.rr_plan, 3, labels=["low", "mid", "high"])
    fails = [k for k, bad in (("trades < 200", len(tr) < 200), ("exp < 0.10R", r.mean() < 0.10),
                              ("positive < 4/5", wins < 4), ("exp 2x <= 0", tr.R2.mean() <= 0)) if bad]
    raw = sig[(sig.side != 0) & (sig.index >= DEV_START)]
    text = (
        f"# H4 prior-day fade dev report\n\n{__doc__}\n\n"
        f"Signals in dev: {len(raw)} (long {int((raw.side == 1).sum())}, short {int((raw.side == -1).sum())}); trades {len(tr)}\n\n"
        f"**win rate {(r > 0).mean():.1%} | expectancy {r.mean():+.3f}R** | exp 2x costs {tr.R2.mean():+.3f}R | "
        f"PF {r[r > 0].sum() / -r[r <= 0].sum():.2f} | max DD {dd:.1f}R | total {r.sum():+.1f}R\n\n"
        f"avg win {r[r > 0].mean():+.2f}R, avg loss {r[r <= 0].mean():+.2f}R | exits {tr.how.value_counts().to_dict()}\n\n"
        f"long {int((tr.side == 1).sum())} exp {r[tr.side == 1].mean():+.3f}R | short {int((tr.side == -1).sum())} exp {r[tr.side == -1].mean():+.3f}R\n\n"
        f"cost in R p50 {tr.cost_R.median():.3f}, p90 {tr.cost_R.quantile(0.9):.3f} | planned R:R p25/p50/p75 "
        f"{tr.rr_plan.quantile(0.25):.2f}/{tr.rr_plan.median():.2f}/{tr.rr_plan.quantile(0.75):.2f}\n\n"
        f"by planned R:R tercile: exp {r.groupby(terc, observed=True).mean().round(3).to_dict()}, "
        f"win {r.groupby(terc, observed=True).apply(lambda x: round(float((x > 0).mean()), 3)).to_dict()}\n\n"
        f"windows R {per_R}, trades {per_n} -> positive {wins}/5\n\n"
        f"## Gates\n{'PASS' if not fails else 'FAIL: ' + ', '.join(fails)}\n\n"
        f"**{'Dev passed -> holdout needs a separate approval' if not fails else 'No candidate -> stop the search (PLAN.md section 17), holdout stays closed'}**\n")
    Path("reports/pdfade_dev.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
