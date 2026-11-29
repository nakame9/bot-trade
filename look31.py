"""Look #31 (reports/look31_registration.md): H4 BOS bias + first touch of a fresh H1 FVG, limit entry, SL beyond the
zone, TP 2R, 48 h max. Dev only, run once.
  python look31.py check   synthetic self-check of swings, bias, FVG and the trade simulation
  python look31.py         dev run -> reports/look31_dev.md"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import core
import data
import signals as sg
from backtest import DEV0, DEV1

H, H4 = pd.Timedelta(hours=1), pd.Timedelta(hours=4)
MIN_GAP, SL_PAD, TP_R, LIFE, HOLD = 0.25, 0.25, 2.0, pd.Timedelta(hours=48), pd.Timedelta(hours=48)
MAKER, TAKER, SLIP = 0.0002, 0.0005, 0.0002


def h4_bias(h4):
    """Bias after each H4 close (+1 LONG, -1 SHORT, 0 none), from 5-bar fractal swings known 2 bars late."""
    hi, lo, cl = h4.high.to_numpy(), h4.low.to_numpy(), h4.close.to_numpy()
    n, bias, state = len(h4), np.zeros(len(h4), int), 0
    sw_hi = sw_lo = None  # latest known unbroken swing levels
    for t in range(n):
        k = t - 2  # bar whose swing status becomes known at the close of bar t
        if k >= 2:
            if hi[k] > hi[k - 2:k].max() and hi[k] > hi[k + 1:t + 1].max():
                sw_hi = hi[k]
            if lo[k] < lo[k - 2:k].min() and lo[k] < lo[k + 1:t + 1].min():
                sw_lo = lo[k]
        if sw_hi is not None and cl[t] > sw_hi:
            state, sw_hi = 1, None
        elif sw_lo is not None and cl[t] < sw_lo:
            state, sw_lo = -1, None
        bias[t] = state
    return pd.Series(bias, index=h4.index + H4)  # indexed by the H4 close time


def fvgs(h1):
    """FVG zones at H1 closes: DataFrame(t = creation time (bar close), side, bottom, top, atr)."""
    a = core.atr(h1)
    hi, lo = h1.high, h1.low
    bull = lo > hi.shift(2)
    bear = hi < lo.shift(2)
    z = pd.DataFrame({"side": np.where(bull, 1, np.where(bear, -1, 0)),
                      "bottom": np.where(bull, hi.shift(2), hi), "top": np.where(bull, lo, lo.shift(2)), "atr": a})
    z = z[(z.side != 0) & ((z.top - z.bottom) >= MIN_GAP * z.atr)].copy()
    z["t"] = z.index + H
    return z.reset_index(drop=True)


def simulate(z, h1, m1, fund, k=1.0, use_bias=None):
    """Trades for zones z (one position at a time). use_bias: Series of H4 bias at each zone (None = no condition)."""
    mt = m1.index.values
    o, hi, lo, c = (m1[x].to_numpy() for x in ("open", "high", "low", "close"))
    h1c = h1.close
    ft, fr = fund.index.values, fund.to_numpy()
    maker, taker, slip = k * MAKER, k * TAKER, k * SLIP
    out, free = [], np.datetime64("NaT")
    for i, r in z.iterrows():
        if use_bias is not None and use_bias.iloc[i] != r.side:
            continue
        d = int(r.side)
        near, far = (r.top, r.bottom) if d == 1 else (r.bottom, r.top)
        s = np.searchsorted(mt, np.datetime64(r.t.tz_localize(None)))
        e = np.searchsorted(mt, np.datetime64((r.t + LIFE).tz_localize(None)))
        touch = lo[s:e] <= near if d == 1 else hi[s:e] >= near
        if not touch.any():
            continue
        j = s + touch.argmax()
        t_fill = mt[j]
        closes = h1c.loc[r.t:pd.Timestamp(t_fill, tz="UTC") - H]  # H1 bars closed before the touch
        if ((closes < far) if d == 1 else (closes > far)).any():
            continue  # zone died before the touch
        if not np.isnat(free) and t_fill < free:
            continue
        entry = near
        sl = far - d * SL_PAD * r.atr
        risk = abs(entry - sl)
        tp = entry + d * TP_R * risk
        e2 = np.searchsorted(mt, t_fill + np.timedelta64(int(HOLD / pd.Timedelta(minutes=1)), "m"))
        n = e2 - j
        if n <= 0:
            continue
        hit_sl = lo[j:e2] <= sl if d == 1 else hi[j:e2] >= sl
        hit_tp = hi[j:e2] >= tp if d == 1 else lo[j:e2] <= tp
        hit_tp[0] = False
        k_sl = hit_sl.argmax() if hit_sl.any() else n
        k_tp = hit_tp.argmax() if hit_tp.any() else n
        if k_sl < n and k_sl <= k_tp:
            q, why = k_sl, "SL"
            px = (min(sl, o[j + q]) if d == 1 else max(sl, o[j + q])) * (1 - d * slip)
            fee = taker
            if q == 0:  # fill minute: the fill itself is at the limit, a gap can only be at a later open
                px = sl * (1 - d * slip)
        elif k_tp < n:
            q, px, fee, why = k_tp, tp, maker, "TP"
        else:
            q, px, fee, why = n - 1, c[e2 - 1] * (1 - d * slip), taker, "time"
        t_out = mt[j + q] + np.timedelta64(1, "m")
        fund_paid = fr[(ft > t_fill) & (ft <= t_out)].sum() * entry
        R = (d * (px - entry) - maker * entry - fee * px - d * fund_paid) / risk
        out.append({"time": pd.Timestamp(t_fill, tz="UTC"), "side": d, "why": why, "R": R,
                    "cost": ((maker + max(fee, maker)) * entry + slip * entry) / risk})
        free = t_out
    return pd.DataFrame(out)


def check():
    """Synthetic: an up-trend with a clear BOS, then a bullish FVG that is touched once and runs to TP."""
    idx4 = pd.date_range("2024-01-01", periods=12, freq="4h", tz="UTC")
    hi4 = [10, 11, 15, 11, 10, 12, 13, 16, 14, 13, 17, 18.0]
    h4 = pd.DataFrame({"high": hi4, "low": [x - 2 for x in hi4], "close": [x - 1 for x in hi4]}, index=idx4)
    b = h4_bias(h4)
    # swing high 15 (bar 2) known at bar 4; swing high 16 (bar 7) known at bar 9 replaces it; bar 10 closes 16 (not
    # above 16), bar 11 closes 17 -> first BOS, bias LONG from bar 11 only
    assert b.tolist() == [0] * 11 + [1], b.tolist()
    idx = pd.date_range("2024-01-01", periods=60, freq="1h", tz="UTC")
    h1 = pd.DataFrame({"open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0}, index=idx)
    h1.iloc[30:33] = [[100, 101, 99, 100.5], [100.5, 104, 100.5, 103.5], [103.5, 105, 102.0, 104.5]]
    h1.iloc[33:] = [103.0, 104.0, 102.5, 103.0]  # stays up: no later gap
    z = fvgs(h1)
    assert len(z) == 1 and z.side[0] == 1 and z.bottom[0] == 101 and z.top[0] == 102 and z.t[0] == idx[32] + H, z
    mi = pd.date_range(idx[0], periods=60 * 60, freq="1min", tz="UTC")
    m1 = pd.DataFrame({"open": 103.0, "high": 103.2, "low": 102.8, "close": 103.0}, index=mi)
    t = z.t[0]
    m1.loc[t + pd.Timedelta(minutes=5), ["low"]] = 101.9  # touch the top (102)
    m1.loc[t + pd.Timedelta(minutes=30):, ["high", "close"]] = [110.0, 109.0]  # run to TP
    tr = simulate(z, h1, m1, pd.Series(dtype=float, index=pd.DatetimeIndex([], tz="UTC")), k=0)
    assert len(tr) == 1 and tr.why[0] == "TP" and abs(tr.R[0] - 2.0) < 1e-9, tr
    print("ok")


def main():
    h1 = data.load().loc[:DEV1 - H]
    m1 = data.load(interval="1m").loc[:DEV1 - pd.Timedelta(minutes=1)]
    fund = data.load_funding().loc[:DEV1 - pd.Timedelta(seconds=1)]
    h1 = h1[["open", "high", "low", "close"]]
    bias = h4_bias(sg.bars(data.load().loc[:DEV1 - H], "4h"))
    z = fvgs(h1)
    z = z[(z.t >= DEV0) & (z.t <= DEV1 - LIFE - HOLD)].reset_index(drop=True)
    zb = bias.reindex(bias.index.union(pd.DatetimeIndex(z.t))).ffill().reindex(pd.DatetimeIndex(z.t)).fillna(0).astype(int)
    zb.index = z.index
    rule, rule2 = simulate(z, h1, m1, fund, use_bias=zb), simulate(z, h1, m1, fund, k=2.0, use_bias=zb)
    ctrl = simulate(z, h1, m1, fund)
    m, mc, m2 = (core.metrics(t.assign(R2=t.R, exit=t.time, tx=t.why == "time")) for t in (rule, ctrl, rule2))
    edges = pd.date_range(DEV0, DEV1, periods=6)
    win = [rule[(rule.time >= a) & (rule.time < b)].R.sum() for a, b in zip(edges[:-1], edges[1:])]
    gates = [("trades >= 200", m["trades"] >= 200, m["trades"]), ("expectancy >= +0.10R", m["exp"] >= 0.10, f"{m['exp']:+.3f}R"),
             ("max DD <= 25R", m["max_dd"] <= 25, f"{m['max_dd']:.1f}R"), ("2x costs expectancy > 0", m2["exp"] > 0, f"{m2['exp']:+.3f}R"),
             ("total R > control", m["total"] > mc["total"], f"{m['total']:+.1f} vs {mc['total']:+.1f}"),
             (">= 4/5 windows profitable", sum(w > 0 for w in win) >= 4, " ".join(f"{w:+.1f}" for w in win))]
    passed = sum(p for _, p, _ in gates)
    yr = rule.groupby(rule.time.dt.year).R.agg(["size", "mean"])
    lines = ["# Look #31 dev run: H4 BOS bias + fresh H1 FVG first touch (SMC)", "",
             "Registration: reports/look31_registration.md. Run once, 2026-11-29. Holdout already used (forward only).", "",
             f"Zones (H1 FVG >= {MIN_GAP} ATR, in range): {len(z)}; with matching H4 bias: {int((zb == z.side).sum())}.", "",
             "| | trades | win | PF | expectancy | 2x costs | max DD | total | TP / SL / 48h | median cost |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for name, t, s, s2 in (("rule #31 (with H4 bias)", rule, m, m2), ("control (no bias)", ctrl, mc, None)):
        x2 = "{:+.3f}R".format(s2["exp"]) if s2 else "—"
        lines.append(f"| {name} | {s['trades']} | {s['win']:.1%} | {s['pf']:.2f} | {s['exp']:+.3f}R | "
                     f"{x2} | {s['max_dd']:.1f}R | {s['total']:+.1f}R | "
                     f"{(t.why == 'TP').mean():.0%} / {(t.why == 'SL').mean():.0%} / {(t.why == 'time').mean():.0%} | {t.cost.median():.3f}R |")
    lines += ["", "| gate | pass | value |", "|---|---|---|"] + [f"| {g} | {'yes' if p else 'NO'} | {v} |" for g, p, v in gates]
    lines += ["", f"**Result: {'PASS — forward paper test next' if passed == len(gates) else 'FAIL — not adopted'}** "
                  f"({passed}/{len(gates)} gates).", "", "By year (rule): " +
              ", ".join(f"{y}: {int(r['size'])} trades {r['mean']:+.3f}R" for y, r in yr.iterrows()), ""]
    Path("reports/look31_dev.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    check() if sys.argv[1:] == ["check"] else main()
