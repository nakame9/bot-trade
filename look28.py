"""Look #28 (reports/look28_registration.md): limit entry at P for the daily 09:30 rule (4h, TP 1.5R, close 23:30 VN)
vs the same rule with market entry. Dev only, run once.  python look28.py  ->  reports/look28_dev.md"""
from pathlib import Path

import numpy as np
import pandas as pd

import data
import daily_backtest as db
import signals as sg
from backtest import DEV0, DEV1

TF, TP_R, VALID = "4h", 1.5, 60
MAKER, TAKER, SLIP = 0.0002, 0.0005, 0.0002  # assumed VIP0 fees (registration)


def limit_trades(h1, m1, fund, k=1.0, day_side=None):
    """k scales all fees and slippage (k=2: doubled-cost check). day_side: optional Series (UTC day -> +1/-1) replacing the score side
    (used by later looks; days missing or 0 are skipped)."""
    f = sg.features(h1, fund, TF)
    side, score, *_ = sg.call(f)
    close_t = f.index + pd.Timedelta(TF)
    mt, o, hi, lo, c = m1.index.values, *(m1[x].to_numpy() for x in ("open", "high", "low", "close"))
    ft, fr = fund.index.values, fund.to_numpy()
    maker, taker, slip = k * MAKER, k * TAKER, k * SLIP
    out = []
    for day in pd.date_range(DEV0, DEV1 - pd.Timedelta(days=1), freq="D", tz="UTC"):
        t_dec = day + db.DECIDE
        i = close_t.searchsorted(t_dec, "right") - 1
        if i < 0 or not np.isfinite(f.d1_ema200.iloc[i]) or not np.isfinite(f.atr.iloc[i]):
            continue
        s = np.searchsorted(mt, (t_dec + pd.Timedelta(minutes=1)).to_datetime64())
        e = np.searchsorted(mt, (day + db.CLOSE).to_datetime64())
        if s >= len(mt) or e - s != int((db.CLOSE - db.DECIDE) / pd.Timedelta(minutes=1)) - 1:
            continue
        d, risk, p = int(side.iloc[i] if day_side is None else day_side.get(day, 0)), sg.SL_ATR * f.atr.iloc[i], o[s]
        if d == 0:
            continue
        sl, tp = p - d * risk, p + d * TP_R * risk
        through = lo[s:s + VALID] < p if d == 1 else hi[s:s + VALID] > p
        if not through.any():
            out.append({"day": day, "filled": False, "R": 0.0})
            continue
        j = s + through.argmax()  # fill minute
        hit_sl = lo[j:e] <= sl if d == 1 else hi[j:e] >= sl
        hit_tp = (hi[j:e] >= tp) if d == 1 else (lo[j:e] <= tp)
        hit_tp[0] = False  # fill minute: SL only (we cannot know the order inside the minute)
        n = e - j
        k_sl = hit_sl.argmax() if hit_sl.any() else n
        k_tp = hit_tp.argmax() if hit_tp.any() else n
        if k_sl < n and k_sl <= k_tp:
            q, px, fee, why = k_sl, (min(sl, o[j + k_sl]) if d == 1 else max(sl, o[j + k_sl])), taker, "SL"
            px *= 1 - d * slip
        elif k_tp < n:
            q, px, fee, why = k_tp, tp, maker, "TP"
        else:
            q, px, fee, why = n - 1, c[e - 1] * (1 - d * slip), taker, "time"
        t_in, t_out = mt[j], mt[j + q] + np.timedelta64(1, "m")
        fund_paid = fr[(ft > t_in) & (ft <= t_out)].sum() * p
        R = (d * (px - p) - maker * p - fee * px - d * fund_paid) / risk
        out.append({"day": day, "filled": True, "why": why, "R": R})
    return pd.DataFrame(out)


def main():
    h1 = data.load().loc[:DEV1 - pd.Timedelta(hours=1)]
    m1 = data.load(interval="1m").loc[:DEV1 - pd.Timedelta(minutes=1)]
    fund = data.load_funding().loc[:DEV1 - pd.Timedelta(seconds=1)]
    lt, lt2 = limit_trades(h1, m1, fund), limit_trades(h1, m1, fund, k=2.0)
    ctrl = db.trades(h1, m1, fund, TF, TP_R).set_index("day")
    filled = lt[lt.filled]
    r = filled.R
    eq = r.cumsum()
    dd = (eq.cummax().clip(lower=0) - eq).max()
    per_day = lt.set_index("day").R.reindex(ctrl.index, fill_value=0.0)
    edges = pd.date_range(DEV0, DEV1, periods=6)
    win = [filled[(filled.day >= a) & (filled.day < b)].R.sum() for a, b in zip(edges[:-1], edges[1:])]
    unfilled = ctrl.R.reindex(lt[~lt.filled].day)
    gates = [("filled trades >= 200", len(r) >= 200, len(r)),
             ("expectancy >= +0.10R", r.mean() >= 0.10, f"{r.mean():+.3f}R"),
             ("max DD <= 25R", dd <= 25, f"{dd:.1f}R"),
             ("2x costs expectancy > 0", lt2[lt2.filled].R.mean() > 0, f"{lt2[lt2.filled].R.mean():+.3f}R"),
             ("R/day > control (market entry)", per_day.mean() > ctrl.R.mean(), f"{per_day.mean():+.4f} vs {ctrl.R.mean():+.4f}"),
             (">= 4/5 windows profitable", sum(w > 0 for w in win) >= 4, " ".join(f"{w:+.1f}" for w in win))]
    passed = sum(p for _, p, _ in gates)
    lines = ["# Look #28 dev run: limit entry for the daily 09:30 rule (H4, TP 1.5R, close 23:30 VN)", "",
             "Registration: reports/look28_registration.md. Run once, 2026-11-29. Holdout untouched.", "",
             f"Days: {len(lt)}; filled {len(r)} ({len(r) / len(lt):.0%}); exits TP {(filled.why == 'TP').mean():.0%}, "
             f"SL {(filled.why == 'SL').mean():.0%}, 23:30 {(filled.why == 'time').mean():.0%}.",
             f"Control (market entry) on the same days: {ctrl.R.mean():+.3f}R/day; on the days the limit did not fill: "
             f"{unfilled.mean():+.3f}R (n={unfilled.notna().sum()}).", "",
             "| gate | pass | value |", "|---|---|---|"] + [f"| {g} | {'yes' if p else 'NO'} | {v} |" for g, p, v in gates]
    lines += ["", f"**Result: {'PASS' if passed == len(gates) else 'FAIL — market entry kept'}** ({passed}/{len(gates)} gates).", ""]
    Path("reports/look28_dev.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
