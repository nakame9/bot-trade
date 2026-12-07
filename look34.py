"""Look #34 (discussion_log_20_sd_indicator.md): the user's supply/demand indicator (myindicator.txt), first retest only,
BTCUSDT perp H4. The user chose the Pine as written (2026-12-07) after the first-retest rule gave 8 signals.
  python look34.py check  ->  self-check
  python look34.py count  ->  reports/look34_count.md (candidates on dev, no P&L)
  python look34.py dev    ->  reports/look34_dev.md (once, after the registration is locked)"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import data
import signals as sg
from backtest import DEV0, DEV1
from core import FEE, SLIP

LOOKBACK, ATR_N, TP_ATR, SL_ATR, BODY, KILL = 15, 15, 2.3, 1.2, 0.6, 0.3


def wilder_atr(df, n=ATR_N):
    """ta.atr: RMA of the true range, seeded with the SMA of the first n true ranges (bar 0's TR is high - low)."""
    pc = df.close.shift()
    tr = pd.concat([df.high - df.low, (df.high - pc).abs(), (df.low - pc).abs()], axis=1).max(axis=1).to_numpy()
    out = np.full(len(tr), np.nan)
    if len(tr) >= n:
        out[n - 1] = tr[:n].mean()
        for i in range(n, len(tr)):
            out[i] = (out[i - 1] * (n - 1) + tr[i]) / n
    return pd.Series(out, df.index)


def signals(h4, atr=None, retest=False):
    """Signals at each closed H4 bar i, on the Pine rule with the registered first-retest change.
    Pivot: bar i-1's high is strictly above the 15 bars before it and bar i (ta.pivothigh(high, 15, 1); tie handling of
    TradingView not verified). Zone made at bar i, replaces the same side's zone, killed when close goes 0.3 ATR past it.
    A zone 'leaves' on a later bar entirely beyond it (supply: high < bottom); the first bar after that which overlaps it
    uses it up, signal or not. Signal: that bar is an impulse (body >= 60% of range) closing in the zone's direction
    beyond the bar's midpoint. Levels as Pine: sell SL = high + 1.2 ATR, TP = close - 2.3 ATR (buy mirrored)."""
    atr = wilder_atr(h4) if atr is None else atr
    o, h, l, c = (h4[k].to_numpy() for k in ("open", "high", "low", "close"))
    a = atr.to_numpy()
    zone = {-1: None, 1: None}  # side -> dict(top, bot, made, left)
    out = []
    for i in range(LOOKBACK + 1, len(h4)):
        if np.isnan(a[i]):
            continue
        p = i - 1
        if h[p] > h[p - LOOKBACK:p].max() and h[p] > h[i]:
            zone[-1] = {"top": h[p], "bot": min(l[p], h[p] - a[i]), "made": i, "left": False}
        if l[p] < l[p - LOOKBACK:p].min() and l[p] < l[i]:
            zone[1] = {"bot": l[p], "top": max(h[p], l[p] + a[i]), "made": i, "left": False}
        if zone[-1] and c[i] > zone[-1]["top"] + KILL * a[i]:
            zone[-1] = None
        if zone[1] and c[i] < zone[1]["bot"] - KILL * a[i]:
            zone[1] = None
        rng = h[i] - l[i]
        impulse = rng > 0 and abs(c[i] - o[i]) / rng >= BODY
        mid = (h[i] + l[i]) / 2
        if not retest:  # the Pine as written: any bar in a live zone, zones reused, the bar after the pivot allowed
            sell = zone[-1] and h[i] >= zone[-1]["bot"] and l[i] <= zone[-1]["top"] and impulse and c[i] < o[i] and c[i] < mid
            buy = zone[1] and l[i] <= zone[1]["top"] and h[i] >= zone[1]["bot"] and impulse and c[i] > o[i] and c[i] > mid
            for side, ok in ((-1, sell), (1, buy)):
                if ok:
                    sl = h[i] + SL_ATR * a[i] if side == -1 else l[i] - SL_ATR * a[i]
                    out.append({"time": h4.index[i], "side": side, "close": c[i], "sl": sl,
                                "tp": c[i] + side * TP_ATR * a[i], "atr": a[i]})
            continue
        for side, z in zone.items():
            if not z or i == z["made"]:
                continue
            if not z["left"]:
                z["left"] = h[i] < z["bot"] if side == -1 else l[i] > z["top"]
                continue
            if h[i] >= z["bot"] and l[i] <= z["top"]:  # first retest: the zone is used up
                zone[side] = None
                ok = impulse and (c[i] < o[i] and c[i] < mid if side == -1 else c[i] > o[i] and c[i] > mid)
                if ok:
                    sl = h[i] + SL_ATR * a[i] if side == -1 else l[i] - SL_ATR * a[i]
                    out.append({"time": h4.index[i], "side": side, "close": c[i], "sl": sl,
                                "tp": c[i] + side * TP_ATR * a[i], "atr": a[i]})
    return pd.DataFrame(out, columns=["time", "side", "close", "sl", "tp", "atr"])


def check():
    # ATR: n=3, TR = 2, 4, 6 (seed 4), then 1 -> (4*2+1)/3 = 3
    df = pd.DataFrame({"open": [10, 10, 10, 10], "high": [11, 13, 14, 10.5], "low": [9, 9, 8, 9.5],
                       "close": [10, 10, 10, 10]}, index=pd.date_range("2024", periods=4, freq="4h", tz="UTC"))
    assert np.allclose(wilder_atr(df, 3).to_numpy()[2:], [4, 3]), wilder_atr(df, 3)
    # supply: flat bars at 100 (range 99-101), pivot 110, a bar below the zone, then a bearish impulse into it
    n = LOOKBACK + 1
    hi = [101] * n + [110, 105, 100, 109, 100]
    lo = [99] * n + [104, 99, 95, 103, 95]
    op = [100] * n + [105, 104, 99, 108, 99]
    cl = [100] * n + [108, 100, 96, 104, 96]
    df = pd.DataFrame({"open": op, "high": hi, "low": lo, "close": cl},
                      index=pd.date_range("2024", periods=len(hi), freq="4h", tz="UTC"))
    atr = pd.Series(2.0, df.index)
    s = signals(df, atr, retest=True)
    # pivot at n (110), zone made at n+1: [min(104, 108), 110]; n+2 high 100 < 104 leaves; n+3 overlaps and is a
    # bearish impulse (body 4/6) below its midpoint 106 -> one SELL; the zone is used, so n+4 gives nothing
    assert len(s) == 1 and s.side[0] == -1 and s.time[0] == df.index[n + 3], s
    assert s.sl[0] == 109 + 2.4 and s.tp[0] == 104 - 4.6, s
    # no 'leave' bar: the overlap right after the pivot is not a signal
    hi2, lo2, op2, cl2 = hi[:n + 2] + hi[n + 3:], lo[:n + 2] + lo[n + 3:], op[:n + 2] + op[n + 3:], cl[:n + 2] + cl[n + 3:]
    df2 = pd.DataFrame({"open": op2, "high": hi2, "low": lo2, "close": cl2},
                       index=pd.date_range("2024", periods=len(hi2), freq="4h", tz="UTC"))
    assert signals(df2, pd.Series(2.0, df2.index), retest=True).empty
    # the Pine as written also fires on the bar right after the pivot (n+1: bearish impulse inside the new zone)
    p = signals(df, atr)
    assert list(p.time) == [df.index[n + 1], df.index[n + 3]] and (p.side == -1).all(), p
    # simulator: SELL at 100, SL 102, TP 96; minute 2 trades through TP -> exit at 96; SL-first when both in a minute
    mi = pd.date_range("2024-01-01 04:01", periods=5, freq="1min", tz="UTC")
    m1 = pd.DataFrame({"open": [100, 99, 97, 97, 97], "high": [100.5, 99.5, 97.5, 97, 97],
                       "low": [99, 98, 95, 97, 97], "close": [99, 98, 96, 97, 97]}, index=mi)
    sig = pd.DataFrame({"time": [pd.Timestamp("2024-01-01", tz="UTC")], "side": [-1], "close": [100.0], "sl": [102.0],
                        "tp": [96.0], "atr": [1.0]})
    fund = pd.Series(dtype=float, index=pd.DatetimeIndex([], tz="UTC"))
    t = simulate(sig, m1, fund, fee=0, slip=0, hold=5)
    assert len(t) == 1 and t.R[0] == 2.0 and t.exit_reason[0] == "TP" and t.R_rev[0] == -1.0, t
    m1.loc[mi[1], "high"] = 102.5  # minute 1 hits SL 102 and (minute 2) TP: SL first
    t = simulate(sig, m1, fund, fee=0, slip=0, hold=5)
    assert t.R[0] == -1.0 and t.exit_reason[0] == "SL", t
    print("look34 check ok")


HOLD = 24 * 60  # minutes
REG, DEV_OUT = Path("reports/look34_registration.md"), Path("reports/look34_dev.md")


def _exit(o, hi, lo, c, s, e, d, sl, tp):
    """First exit in minutes [s, e): SL first in a minute that hits both, a gap through SL fills at the open, TP at
    its price, else the close of the last minute. Returns (minute index, price, reason)."""
    hit_sl = lo[s:e] <= sl if d == 1 else hi[s:e] >= sl
    hit_tp = hi[s:e] >= tp if d == 1 else lo[s:e] <= tp
    n = e - s
    k_sl = hit_sl.argmax() if hit_sl.any() else n
    k_tp = hit_tp.argmax() if hit_tp.any() else n
    if k_sl < n and k_sl <= k_tp:
        return s + k_sl, (min(sl, o[s + k_sl]) if d == 1 else max(sl, o[s + k_sl])), "SL"
    if k_tp < n:
        return s + k_tp, tp, "TP"
    return e - 1, c[e - 1], "24h"


def simulate(sig, m1, funding, fee=FEE, slip=SLIP, hold=HOLD):
    """One position at a time. Entry: open of the M1 bar starting 1 min after the H4 close (signal time + 4h), adverse
    slippage; skipped if that fill is not strictly between the Pine SL and TP, or minutes are missing. R from the fill.
    Taker fee + slippage on both sides, funding (rate x entry, longs pay a positive rate). R2: fee and slippage doubled.
    R_rev: the paired control, the opposite side at the same minute with the same SL and TP distances."""
    mt = m1.index.values
    o, hi, lo, c = (m1[k].to_numpy() for k in ("open", "high", "low", "close"))
    ft = funding.index.values
    fcs = np.r_[0.0, np.cumsum(funding.to_numpy())]
    rows, free = [], None
    for x in sig.itertuples():
        t_in = (x.time + pd.Timedelta(hours=4) + pd.Timedelta(minutes=1)).to_datetime64()
        if free is not None and t_in < free:
            continue
        s = np.searchsorted(mt, t_in)
        e = s + hold
        if s >= len(mt) or e > len(mt) or mt[s] != t_in or mt[e - 1] - mt[s] != np.timedelta64(hold - 1, "m"):
            continue
        d = int(x.side)
        res = {}
        for tag, dd in (("", d), ("_rev", -d)):
            entry = o[s] * (1 + dd * slip)
            if tag == "":
                if not (min(x.sl, x.tp) < entry < max(x.sl, x.tp)):
                    break
                sl_dist, tp_dist = abs(entry - x.sl), abs(x.tp - entry)
            sl, tp = entry - dd * sl_dist, entry + dd * tp_dist
            k, px, why = _exit(o, hi, lo, c, s, e, dd, sl, tp)
            fill = px * (1 - dd * slip)
            t_out = mt[k] + np.timedelta64(1, "m")
            fund = fcs[np.searchsorted(ft, t_out, "right")] - fcs[np.searchsorted(ft, mt[s], "right")]
            pnl = dd * (fill - entry) - fee * (entry + fill) - dd * fund * entry
            res["R" + tag] = pnl / sl_dist
            res["R2" + tag] = (pnl - fee * (entry + fill) - slip * (o[s] + px)) / sl_dist
            if tag == "":
                res.update(exit=pd.Timestamp(t_out, tz="UTC"), exit_reason=why)
        if "R_rev" not in res:
            continue
        rows.append({"time": x.time, "side": d, **res})
        free = res["exit"].to_datetime64()
    return pd.DataFrame(rows, columns=["time", "side", "R", "R2", "exit", "exit_reason", "R_rev", "R2_rev"])


def dev():
    """Run once: refuses unless the registration is locked and no dev report exists."""
    if "Status: LOCKED" not in REG.read_text(encoding="utf-8"):
        sys.exit(f"{REG} is not locked")
    if DEV_OUT.exists():
        sys.exit(f"{DEV_OUT} exists: the dev run was done once")
    h1 = data.load("BTCUSDT", "1h")
    h4 = sg.bars(h1[h1.index < DEV1], "4h")
    sig = signals(h4)
    sig = sig[(sig.time >= DEV0) & (sig.time + pd.Timedelta(hours=4) + pd.Timedelta(minutes=1 + HOLD) <= DEV1)]
    sig = sig[~sig.time.duplicated(keep=False)]  # a bar with both a BUY and a SELL: no trade
    m1 = data.load("BTCUSDT", "1m")
    m1 = m1[(m1.index >= DEV0) & (m1.index < DEV1)]
    tr = simulate(sig, m1, data.load_funding("BTCUSDT"))
    r = tr.R
    eq = r.cumsum()
    dd_ = (eq.cummax().clip(lower=0) - eq).max()
    edges = pd.date_range(DEV0, DEV1, periods=6)
    win = [r[(tr.time >= a) & (tr.time < b)].sum() for a, b in zip(edges[:-1], edges[1:])]
    paired = (tr.R - tr.R_rev).mean()
    gates = [(">= 200 trades", len(tr) >= 200, f"{len(tr)}"),
             (">= +0.10R", r.mean() >= 0.10, f"{r.mean():+.3f}R"),
             ("max DD <= 25R", dd_ <= 25, f"{dd_:.1f}R"),
             ("> 0 at 2x costs", tr.R2.mean() > 0, f"{tr.R2.mean():+.3f}R"),
             ("mean R(SD) - R(reverse) > 0", paired > 0, f"{paired:+.3f}R"),
             (">= 4/5 windows up", sum(w > 0 for w in win) >= 4, " ".join(f"{w:+.1f}" for w in win))]
    passed = sum(g[1] for g in gates)
    lines = ["# Look #34 dev run: the user's SD indicator (Pine as written), BTCUSDT perp H4", "",
             f"Registration: {REG}. Run once, {pd.Timestamp.now(tz='UTC'):%Y-%m-%d}. Dev [{DEV0.date()}, {DEV1.date()}).", "",
             f"Signals: {len(sig)}; trades (one position, fill between SL and TP): {len(tr)}.", "",
             "| | trades | win | PF | expectancy | 2x costs | max DD | total | TP / SL / 24h |", "|---|---|---|---|---|---|---|---|---|",
             f"| SD | {len(tr)} | {(r > 0).mean():.1%} | {r[r > 0].sum() / -r[r <= 0].sum():.2f} | {r.mean():+.3f}R | "
             f"{tr.R2.mean():+.3f}R | {dd_:.1f}R | {r.sum():+.1f}R | "
             + " / ".join(f"{(tr.exit_reason == k).mean():.0%}" for k in ("TP", "SL", "24h")) + " |",
             f"| reverse (control) | {len(tr)} | {(tr.R_rev > 0).mean():.1%} | | {tr.R_rev.mean():+.3f}R | "
             f"{tr.R2_rev.mean():+.3f}R | | {tr.R_rev.sum():+.1f}R | |", "",
             "| gate | pass | value |", "|---|---|---|"]
    lines += [f"| {g} | {'yes' if ok else 'NO'} | {v} |" for g, ok, v in gates]
    lines += ["", f"By side: SELL {r[tr.side == -1].mean():+.3f}R (n={int((tr.side == -1).sum())}), "
              f"BUY {r[tr.side == 1].mean():+.3f}R (n={int((tr.side == 1).sum())}).", "",
              f"**Result: {'PASS' if passed == len(gates) else 'FAIL'}** ({passed}/{len(gates)} gates)."]
    DEV_OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def count():
    h1 = data.load("BTCUSDT", "1h")
    h4 = sg.bars(h1[h1.index < DEV1], "4h")
    s = signals(h4, retest=True)
    s = s[(s.time >= DEV0) & (s.time < DEV1)]
    edges = pd.date_range(DEV0, DEV1, freq="18MS", tz="UTC").append(pd.DatetimeIndex([DEV1]))
    lines = ["# Look #34: signal count on dev (no P&L)", "",
             f"BTCUSDT perp H4 from H1, dev [{DEV0.date()}, {DEV1.date()}), rule in look34.py. Candidates before the "
             "one-position and fill filters, so an upper bound on trades.", "",
             f"Total: {len(s)} (SELL {int((s.side == -1).sum())}, BUY {int((s.side == 1).sum())}), "
             f"{len(s) / ((DEV1 - DEV0).days / 365.25):.1f} a year.", "", "| window | candidates |", "|---|---|"]
    for a, b in zip(edges[:-1], edges[1:]):
        lines.append(f"| {a.date()} to {b.date()} | {int(((s.time >= a) & (s.time < b)).sum())} |")
    lines += ["", f"Gate to go on (discussion 20): >= 200 candidates -> {'yes' if len(s) >= 200 else 'NO, stop'}."]
    Path("reports/look34_count.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    {"check": check, "count": count, "dev": dev}[sys.argv[1] if len(sys.argv) > 1 else "check"]()
