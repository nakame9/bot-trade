"""Gold looks #G1 (20-session momentum) and #G2 (DFII10 5-obs change), plan in discussion_log_18_gold.md,
rules in reports/gold_registration.md. Daily 09:30 VN (02:30 UTC) limit, Mon-Fri, close 23:30 VN (16:30 UTC).
  python gold.py check   self-check on synthetic data (no market data)
  python gold.py live    today's #G1/#G2 sides (both failed dev, no longer in the bot)
  python gold.py dev     the single dev run on PAXG spot -> reports/gold_dev.md (refused unless the registration is
                         locked and no dev report exists)"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

import core
import data

T_DEC, T_END = pd.Timedelta(hours=2, minutes=30), pd.Timedelta(hours=16, minutes=30)  # UTC
VALID, TICK, SL_ATR, TP_R, LOOKBACK = 60, 0.01, 1.5, 1.5, 20
SLIP = 0.0002
DEV0, DEV1 = pd.Timestamp("2020-10-01", tz="UTC"), pd.Timestamp("2025-12-11", tz="UTC")
HOLD0, HOLD1 = pd.Timestamp("2026-01-05", tz="UTC"), pd.Timestamp("2026-12-01", tz="UTC")
REG, DEV_REPORT = Path("reports/gold_registration.md"), Path("reports/gold_dev.md")


def fees(day):
    """(maker, taker) for XAUUSDT on a UTC day: assumed before the TradFi promo, then Binance's published promo rates."""
    if day < pd.Timestamp("2026-02-04", tz="UTC"):
        return 0.0002, 0.0005
    return (0.0, 0.00025) if day < pd.Timestamp("2026-03-31", tz="UTC") else (0.0, 0.0004)


def weekday_only(df):
    """Drop bars in the gold weekend [Fri 21:00, Sun 23:00) UTC (covers both DST seasons)."""
    t = df.index
    wk = (t.dayofweek == 5) | ((t.dayofweek == 4) & (t.hour >= 21)) | ((t.dayofweek == 6) & (t.hour < 23))
    return df[~wk]


def atr_h4(h1):
    """ATR14 on full 4h UTC bins of weekday H1 bars, indexed by bin close time."""
    h4 = core.resample_full(weekday_only(h1), "4h", 4)
    a = core.atr(h4)
    a.index = a.index + core.H4
    return a.iloc[13:]  # needs 14 bars


def sessions(start, end):
    return pd.bdate_range(start, end - pd.Timedelta(days=1), tz="UTC")


def side_g1(h1, days):
    """Sign of C[t] / C[t-20 sessions] - 1, C = close of the H1 bar [01:00, 02:00) UTC; all 21 marks must have trades."""
    c = h1.close.where(h1.volume > 0)
    allc = c.reindex(sessions(days[0] - pd.Timedelta(days=40), days[-1] + pd.Timedelta(days=1)) + core.H)
    allc.index = allc.index.normalize()
    r = allc / allc.shift(LOOKBACK) - 1
    full = allc.notna().rolling(LOOKBACK + 1).sum() == LOOKBACK + 1
    return np.sign(r.where(full)).reindex(days).fillna(0).astype(int)


def side_g2(alfred, days):
    """DFII10 as of vintage V = the last finished Chicago day at 02:30 UTC: last 5 numeric obs, d = newest - oldest;
    d < 0 LONG, d > 0 SHORT, 0 / fewer than 5 / newest older than 7 days -> 0."""
    o = pd.DataFrame(alfred)
    o["v"] = pd.to_numeric(o.value, errors="coerce")
    o["date"] = pd.to_datetime(o.date)
    o["rs"] = pd.to_datetime(o.realtime_start)
    o["re"] = pd.to_datetime(o.realtime_end.replace("9999-12-31", "2262-01-01"))
    o = o.dropna(subset=["v"]).sort_values("date")
    out = {}
    for d in days:
        V = pd.Timestamp((d + T_DEC).tz_convert("America/Chicago").date()) - pd.Timedelta(days=1)
        a = o[(o.rs <= V) & (o.re >= V)].tail(5)
        ok = len(a) == 5 and (V - a.date.iloc[-1]).days <= 7
        out[d] = int(-np.sign(a.v.iloc[-1] - a.v.iloc[0])) if ok else 0
    return pd.Series(out).reindex(days).fillna(0).astype(int)


def trades(m1, atr, sides, funding=None, k=1.0, fee_fn=lambda day: (0.0, 0.0004)):
    """One limit per day and side (+1/-1; 0 skipped). Days without the full M1 window [02:29, 16:30) are left out of
    every rule (same days for rule and control). Returns DataFrame day, filled, why, R (unfilled R = 0)."""
    mt = m1.index.values
    o, hi, lo, c, v = (m1[x].to_numpy() for x in ("open", "high", "low", "close", "volume"))
    n_win = int((T_END - T_DEC) / core.M) + 1
    ft = funding.index.values if funding is not None else np.array([], "datetime64[ns]")
    fr = funding.to_numpy() if funding is not None else np.array([])
    out = []
    for day, d in sides.items():
        s0 = np.searchsorted(mt, (day + T_DEC - core.M).to_datetime64())  # M1 [02:29, 02:30): its close is the limit
        if s0 + n_win > len(mt) or mt[s0] != (day + T_DEC - core.M).to_datetime64() or \
                mt[s0 + n_win - 1] != (day + T_END - core.M).to_datetime64():
            continue  # missing M1 in the window
        i_atr = atr.index.searchsorted(day + T_DEC, "right") - 1
        if d == 0 or i_atr < 0:
            continue
        p, risk = c[s0], SL_ATR * atr.iloc[i_atr]
        maker, taker = (k * f for f in fee_fn(day))
        slip = k * SLIP
        s, e = s0 + 1, s0 + n_win  # 02:30 .. 16:29 minutes; fills from 02:31
        w = slice(s + 1, s + 1 + VALID)
        through = ((lo[w] <= p - TICK) if d == 1 else (hi[w] >= p + TICK)) & (v[w] > 0)
        if not through.any():
            out.append({"day": day, "side": d, "filled": False, "why": "", "R": 0.0})
            continue
        j = s + 1 + through.argmax()
        sl, tp = p - d * risk, p + d * TP_R * risk
        hit_sl = (lo[j:e] <= sl) if d == 1 else (hi[j:e] >= sl)
        hit_tp = ((hi[j:e] >= tp + TICK) if d == 1 else (lo[j:e] <= tp - TICK)) & (v[j:e] > 0)
        hit_tp[0] = False  # fill minute: SL only
        n = e - j
        k_sl = hit_sl.argmax() if hit_sl.any() else n
        k_tp = hit_tp.argmax() if hit_tp.any() else n
        if k_sl < n and k_sl <= k_tp:
            q, why = k_sl, "SL"
            px, fee = (min(sl, o[j + q]) if d == 1 else max(sl, o[j + q])) * (1 - d * slip), taker
        elif k_tp < n:
            q, why, px, fee = k_tp, "TP", tp, maker
        else:
            q, why, px, fee = n - 1, "time", c[e - 1] * (1 - d * slip), taker
        t_in, t_out = mt[j], mt[j + q] + np.timedelta64(1, "m")
        fund = fr[(ft > t_in) & (ft <= t_out)].sum() * p
        R = (d * (px - p) - maker * p - fee * px - d * fund) / risk
        out.append({"day": day, "side": d, "filled": True, "why": why, "R": R})
    return pd.DataFrame(out, columns=["day", "side", "filled", "why", "R"])


def stats(t, start, end):
    f = t[t.filled]
    eq = f.R.cumsum()
    edges = pd.date_range(start, end, periods=6)
    return {"n": len(f), "exp": f.R.mean(), "pf": f.R[f.R > 0].sum() / -f.R[f.R <= 0].sum(),
            "dd": (eq.cummax().clip(lower=0) - eq).max(), "per_day": t.R.mean(), "days": len(t),
            "win": [f[(f.day >= a) & (f.day < b)].R.sum() for a, b in zip(edges[:-1], edges[1:])]}


def has_line(text, start):
    """A line of the registration itself, not the draft's sentence that quotes it."""
    return any(line.startswith(start) for line in text.splitlines())


def dev():
    text = REG.read_text(encoding="utf-8") if REG.exists() else ""
    if not has_line(text, "Status: LOCKED") or DEV_REPORT.exists():
        sys.exit("refused: registration not locked or dev already run (one run only)")
    h1 = data.load("PAXGUSDT", "1h", prefix="spot_").loc[:DEV1 - core.H]
    m1 = data.load("PAXGUSDT", "1m", prefix="spot_").loc[:DEV1 - core.M]
    alfred = json.loads(Path("data/DFII10_alfred.json").read_text())
    days = sessions(DEV0, DEV1)
    atr = atr_h4(h1)
    looks = {"G1": side_g1(h1, days)}
    if has_line(text, "#G2: registered"):
        looks["G2"] = side_g2(alfred, days)
    ctrl_side = pd.Series(1, index=days)
    ctrl = trades(m1, atr, ctrl_side)
    keep = set(ctrl.day)  # days with a full window
    c = stats(ctrl, DEV0, DEV1)
    lines = ["# Gold dev run (PAXG spot proxy, XAUUSDT costs)", "",
             f"Registration: {REG}. Run once, {pd.Timestamp.now():%Y-%m-%d}. Dev [{DEV0:%Y-%m-%d}, {DEV1:%Y-%m-%d}).", "",
             "| rule | filled | expectancy | PF | max DD | R/day | 2x costs | windows | gates |", "|---|---|---|---|---|---|---|---|---|"]
    passed, extra = {}, []
    for name, side in looks.items():
        side = side[side.index.isin(keep)]
        t = trades(m1, atr, side)
        t = t.set_index("day").reindex(sorted(keep)).fillna({"filled": False, "R": 0.0}).rename_axis("day").reset_index()
        a = stats(t, DEV0, DEV1)
        t2 = trades(m1, atr, side, k=2.0)
        e2 = t2[t2.filled].R.mean()
        t3 = trades(m1, atr, side, fee_fn=lambda day: (0.0002, 0.0005))  # report only: the fees assumed before the promo
        extra.append(f"{name}: with maker 0.02% / taker 0.05% (no promo) {t3[t3.filled].R.mean():+.3f}R; exits "
                     + ", ".join(f"{w} {n}" for w, n in t[t.filled].why.value_counts().items()))
        g = [a["n"] >= 200, a["exp"] >= 0.10, a["dd"] <= 25, e2 > 0, a["per_day"] > c["per_day"], sum(w > 0 for w in a["win"]) >= 4]
        passed[name] = all(g)
        lines.append(f"| {name} | {a['n']} | {a['exp']:+.3f}R | {a['pf']:.2f} | {a['dd']:.1f}R | {a['per_day']:+.4f} | {e2:+.3f}R | "
                     + " ".join(f"{w:+.1f}" for w in a["win"]) + f" | {sum(g)}/6 |")
    lines.append(f"| control LONG | {c['n']} | {c['exp']:+.3f}R | {c['pf']:.2f} | {c['dd']:.1f}R | {c['per_day']:+.4f} | | "
                 + " ".join(f"{w:+.1f}" for w in c["win"]) + " | |")
    best = next((n for n in ("G1", "G2") if passed.get(n)), None)
    lines += [""] + ["Reported, not a gate. " + x for x in extra] + ["", "Gates: >=200 filled, expectancy >= +0.10R, max DD <= 25R, 2x costs > 0, R/day > control, >=4/5 windows.",
              f"**Result: {'candidate for the holdout: ' + best if best else 'no rule passes, gold research stops'}.**", ""]
    DEV_REPORT.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


def h1_live(now):
    """Closed H1 bars of XAUUSDT perp (last ~41 days); PAXGUSDT spot if Binance Futures is blocked (GitHub: 451)."""
    for url, name in ((f"{data.API}/klines?symbol=XAUUSDT&interval=1h&limit=1000", "XAUUSDT"),
                      ("https://data-api.binance.vision/api/v3/klines?symbol=PAXGUSDT&interval=1h&limit=1000", "PAXG spot")):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                rows = json.load(r)
            break
        except urllib.error.HTTPError as e:
            if e.code not in (403, 451):
                raise
    df = pd.DataFrame(rows, columns=data.COLS)
    df.index = pd.to_datetime(df.open_time, unit="ms", utc=True)
    df = df[df.close_time < now.timestamp() * 1000][["open", "high", "low", "close", "volume"]].astype(float)
    return df, name


def dfii10(day):
    """DFII10 observations as of the vintage #G2 uses for `day` (FRED API, key in FRED_API_KEY)."""
    V = (pd.Timestamp((day + T_DEC).tz_convert("America/Chicago").date()) - pd.Timedelta(days=1)).date().isoformat()
    q = urllib.parse.urlencode({"series_id": "DFII10", "api_key": os.environ["FRED_API_KEY"], "file_type": "json",
                                "realtime_start": V, "realtime_end": V,
                                "observation_start": (day - pd.Timedelta(days=30)).date().isoformat()})
    with urllib.request.urlopen("https://api.stlouisfed.org/fred/series/observations?" + q, timeout=60) as r:
        return json.load(r)["observations"]


def live(now=None):
    """Today's #G1 and #G2 sides with SL/TP as distances. Both rules failed dev (reports/gold_dev.md)."""
    now = now or pd.Timestamp.now(tz="UTC")
    day = (now - pd.Timedelta(hours=2)).normalize()  # the session whose 02:00 UTC close is known
    while day.dayofweek >= 5:
        day -= pd.Timedelta(days=1)
    h1, name = h1_live(now)
    days = sessions(day - pd.Timedelta(days=35), day + pd.Timedelta(days=1))
    g1 = side_g1(h1, days).get(day, 0)
    c = h1.close.reindex(days + core.H)
    mom = c.iloc[-1] / c.iloc[-1 - LOOKBACK] - 1 if len(c) > LOOKBACK else float("nan")
    lines = [f"🟡 GOLD · {name} · phiên {day:%d/%m} · luật đã trượt dev"]
    arrow = {1: "🟢 LONG", -1: "🔴 SHORT", 0: "⚪ đứng ngoài"}
    lines.append(f"#G1 momentum 20 phiên ({mom:+.1%}): {arrow[g1]}")
    try:
        obs = dfii10(day)
        g2 = side_g2(obs, pd.DatetimeIndex([day])).iloc[0]
        v = [float(o["value"]) for o in obs if o["value"] != "."][-5:]
        lines.append(f"#G2 lợi suất thực 10 năm ({v[0]:.2f} → {v[-1]:.2f}): {arrow[g2]}")
    except (KeyError, OSError, IndexError) as e:  # no key / FRED down: G1 still useful
        lines.append(f"#G2 lợi suất thực: không lấy được dữ liệu ({type(e).__name__})")
    a = atr_h4(h1)
    risk = SL_ATR * a.iloc[a.index.searchsorted(day + T_DEC, "right") - 1]
    px = h1.close.iloc[-1]
    lines += [f"Giá {px:,.0f} · SL {risk:,.0f} $ ({risk / px:.2%}) · TP {TP_R * risk:,.0f} $ ({TP_R:g}R) tính từ giá vào",
              "⚠️ Đây không phải lời khuyên đầu tư"]
    return "\n".join(lines)


def check():
    """Synthetic self-check of the limit fill, SL-first, TP through one tick, time exit, funding and costs."""
    day = pd.Timestamp("2026-06-01", tz="UTC")  # Monday
    mi = pd.date_range(day + T_DEC - core.M, day + T_END - core.M, freq="1min")
    m1 = pd.DataFrame({"open": 100.0, "high": 100.2, "low": 99.95, "close": 100.0, "volume": 1.0}, index=mi)
    atr = pd.Series([1.0], index=[day])  # risk 1.5, LONG SL 98.5, TP 102.25
    m1.loc[day + T_DEC + 2 * core.M, "low"] = 99.98  # 02:32: through 100 - 0.01 -> fill
    t = trades(m1, atr, pd.Series({day: 1}))
    assert t.filled[0] and t.why[0] == "time" and abs(t.R[0] - (100 * (1 - SLIP) - 100 - 0.0004 * 100 * (1 - SLIP)) / 1.5) < 1e-9, t
    m1.loc[day + pd.Timedelta(hours=5), "high"] = 102.26  # TP through by one tick
    m1.loc[day + pd.Timedelta(hours=5), "low"] = 98.0  # same minute SL -> SL first
    t = trades(m1, atr, pd.Series({day: 1}))
    assert t.why[0] == "SL" and abs(t.R[0] - (min(98.5, 100.0) * (1 - SLIP) - 100 - 0.0004 * 98.5 * (1 - SLIP)) / 1.5) < 1e-9, t
    m1.loc[day + pd.Timedelta(hours=5), "low"] = 99.95
    fund = pd.Series([0.001], index=[day + pd.Timedelta(hours=4)])
    t = trades(m1, atr, pd.Series({day: 1}), funding=fund)
    assert t.why[0] == "TP" and abs(t.R[0] - (2.25 - 0.1) / 1.5) < 1e-9, t  # maker 0 both sides, funding 0.1 paid
    m1["low"] = 99.995  # never through: not filled, R 0
    t = trades(m1, atr, pd.Series({day: 1}))
    assert not t.filled[0] and t.R[0] == 0
    assert trades(m1.drop(m1.index[100]), atr, pd.Series({day: 1})).empty  # missing M1: day left out
    wk = pd.DataFrame({"close": 1.0}, index=pd.date_range("2026-06-05 20:00", "2026-06-08 00:00", freq="1h", tz="UTC"))
    kept = weekday_only(wk).index
    assert list(kept.strftime("%a %H")) == ["Fri 20", "Sun 23", "Mon 00"], kept
    h1 = pd.DataFrame({"close": np.r_[np.full(LOOKBACK, 100.0), 101.0], "volume": 1.0},
                      index=pd.bdate_range("2026-01-01", periods=LOOKBACK + 1, tz="UTC") + core.H)
    days = h1.index.normalize()
    assert side_g1(h1, days).iloc[-1] == 1 and side_g1(h1, days).iloc[-2] == 0  # 20 sessions back; first marks lack history
    obs = [{"date": f"2026-01-0{i}", "value": str(v), "realtime_start": f"2026-01-0{i}", "realtime_end": "9999-12-31"}
           for i, v in zip(range(1, 6), (2.0, 2.1, 2.1, 2.0, 1.9))]
    g2 = side_g2(obs, pd.DatetimeIndex([pd.Timestamp("2026-01-07", tz="UTC"), pd.Timestamp("2026-01-06", tz="UTC")]))
    assert list(g2) == [1, 0], g2  # 07/01 02:30 UTC -> V = 05/01 (Chicago 06/01 evening): 5 obs, 1.9 - 2.0 < 0 -> LONG
    draft = 'Status: DRAFT. Locked by\n"Status: LOCKED <date>" later\n#G2: pending (becomes "#G2: registered" if'
    assert not has_line(draft, "Status: LOCKED") and not has_line(draft, "#G2: registered") and has_line("#G2: registered", "#G2: registered")
    assert fees(pd.Timestamp("2026-01-10", tz="UTC")) == (0.0002, 0.0005) and fees(pd.Timestamp("2026-04-01", tz="UTC")) == (0.0, 0.0004)
    print("ok")


if __name__ == "__main__":
    {"check": check, "dev": dev, "live": lambda: print(live())}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: print(__doc__))()
