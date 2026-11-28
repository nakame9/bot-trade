"""Funding carry spot-perp, dev run (PLAN.md section 12 + amendment: USDT/USD = 1 before 2021-05-04, flagged).
Monthly: at 00:05 UTC on day 28, if funding settled in the 28 days ending 1h before >= 0.50%, buy spot and short perp with equal BTC
q = 45% NAV / max(spot, perp close of the 00:04 M1 bar); fill at 00:06 M1 open; exit at the 23:59 M1 open on day 27 of next month,
or at the next M1 open if the mark high pushes the perp wallet to <= 25% of notional. Rest of NAV is perp margin; idle NAV = USDT at 0%.
Gates (dev, screening): net CAGR - cash (DGS1MO) >= 2 pp/yr; >= 3/5 windows above cash; no window below cash by > 1 pp/yr;
>= 24 pairs; daily NAV drawdown <= 5%; no liquidation."""
import json
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from data import DATA, _get, load, load_funding_mark
from h4d1_dev import CUTS, DEV_END, DEV_START

SPOT, MARK = "https://api.binance.com/api/v3/klines", "https://fapi.binance.com/fapi/v1/markPriceKlines"
FEE_P, SLIP_P, FEE_S, SLIP_S = 0.0005, 0.0002, 0.0010, 0.0002  # spot fee 0.10% is an assumption
LEG, THRESH, WALLET_STOP = 0.45, 0.005, 0.25
MIN, HR = pd.Timedelta(minutes=1), pd.Timedelta(hours=1)
FX_START = pd.Timestamp("2021-05-04", tz="UTC")  # Coinbase USDT-USD history starts here; before: 1.0 (flagged)


def _ms(t):
    return int(pd.Timestamp(t).timestamp() * 1000)


def klines(url, symbol, interval, start, end, step_ms):
    rows, t = [], _ms(start)
    while t < _ms(end):
        b = [x for x in _get(f"{url}?symbol={symbol}&interval={interval}&startTime={t}&endTime={_ms(end) - 1}&limit=1000") if x[0] < _ms(end)]
        if not b:
            break
        rows += b
        t = b[-1][0] + step_ms
        time.sleep(0.1)
    df = pd.DataFrame([r[:5] for r in rows], columns=["t", "open", "high", "low", "close"]).astype(float)
    df.index = pd.to_datetime(df.t.astype("int64"), unit="ms", utc=True)
    return df.drop(columns="t")


def cached(name, fetch):
    p = DATA / name
    if not p.exists():
        fetch().to_csv(p)
    df = pd.read_csv(p, index_col=0)
    df.index = pd.to_datetime(df.index, utc=True)
    return df


def coinbase_usdt():
    rows, t = [], FX_START
    while t < DEV_END:
        u = min(t + pd.Timedelta(days=299), DEV_END)
        req = urllib.request.Request(
            f"https://api.exchange.coinbase.com/products/USDT-USD/candles?granularity=86400&start={t:%Y-%m-%dT%H:%M:%SZ}&end={u:%Y-%m-%dT%H:%M:%SZ}",
            headers={"User-Agent": "bot-trade-research"})
        with urllib.request.urlopen(req, timeout=30) as r:
            rows += json.load(r)
        t = u
        time.sleep(0.3)
    df = pd.DataFrame(rows, columns=["t", "low", "high", "open", "close", "volume"]).drop_duplicates("t")
    df.index = pd.to_datetime(df.t, unit="s", utc=True)
    return df.sort_index()[["close"]]


def dgs1mo():
    with urllib.request.urlopen("https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS1MO", timeout=30) as r:
        df = pd.read_csv(r)
    df.index = pd.to_datetime(df.observation_date, utc=True)
    return pd.to_numeric(df.DGS1MO, errors="coerce").to_frame("rate")


class SpotMinutes:
    """Spot M1 bars fetched one by one (only the minutes the rule touches), cached in data/spot_minutes.csv."""

    def __init__(self):
        self.path = DATA / "spot_minutes.csv"
        self.df = cached("spot_minutes.csv", lambda: pd.DataFrame(columns=["open", "high", "low", "close"]))

    def bar(self, t):
        if t not in self.df.index:
            k = klines(SPOT, "BTCUSDT", "1m", t, t + MIN, 60_000)
            assert len(k) == 1 and k.index[0] == t, f"spot minute missing at {t}"
            self.df = pd.concat([self.df, k]).sort_index()
            self.df.to_csv(self.path)
        return self.df.loc[t]


def settle(nav, q, ps_in, pp_in, ps_out, pp_out, funding_cash):
    """NAV (USDT) after one pair. Prices are raw M1 opens; slippage and fees applied here. funding_cash = sum(q x rate x mark), short receives."""
    s_in, p_in = ps_in * (1 + SLIP_S), pp_in * (1 - SLIP_P)
    s_out, p_out = ps_out * (1 - SLIP_S), pp_out * (1 + SLIP_P)
    nav_out = (nav - q * s_in * (1 + FEE_S) - FEE_P * q * p_in        # spot bought, perp entry fee
               + funding_cash + q * (p_in - p_out) - FEE_P * q * p_out  # funding, perp P&L, perp exit fee
               + q * s_out * (1 - FEE_S))                               # spot sold
    price_pnl = q * (ps_out - ps_in) + q * (pp_in - pp_out)
    return nav_out, {"funding": funding_cash, "price": price_pnl, "costs": nav_out - nav - funding_cash - price_pnl}


def main():
    m1 = load(interval="1m")
    m1 = m1[m1.index < DEV_END]
    f = load_funding_mark()
    f = f[f.index < DEV_END]
    f.loc[f.mark.isna(), "mark"] = m1.open.reindex(f.index[f.mark.isna()].floor("min")).values
    h1 = load()
    perp_d = h1.close[h1.index < DEV_END].resample("1D").last()
    spot_d = cached("spot_1d.csv", lambda: klines(SPOT, "BTCUSDT", "1d", "2020-05-01", DEV_END, 86_400_000)).close
    mark_h = cached("mark_1h.csv", lambda: klines(MARK, "BTCUSDT", "1h", "2020-05-01", DEV_END, 3_600_000))
    fx = cached("usdt_usd_1d.csv", coinbase_usdt).close
    rf = cached("dgs1mo.csv", dgs1mo).rate
    sm = SpotMinutes()

    days = pd.date_range(DEV_START, DEV_END - pd.Timedelta(days=1), freq="D")
    fx_d = fx.reindex(days).ffill().where(days >= FX_START, 1.0).fillna(1.0)
    nav, trades, skipped, early = 1.0 / fx_d.iloc[0], [], [], []
    hold = []  # (entry, exit, q, wallet0, pp_in_fill) for daily valuation
    for T in pd.date_range(DEV_START.replace(day=1), DEV_END, freq="MS") + pd.Timedelta(days=27, minutes=5):
        exit_t = (T + pd.DateOffset(months=1)).normalize() - pd.Timedelta(days=1) + pd.Timedelta(hours=23, minutes=59)
        if T < DEV_START or exit_t >= DEV_END:
            continue
        fsum = f.rate[(f.index > T - HR - pd.Timedelta(days=28)) & (f.index <= T - HR)].sum()
        if fsum < THRESH:
            skipped.append((str(T.date()), round(float(fsum) * 100, 3)))
            continue
        t4, t6 = T - MIN, T + MIN
        q = LEG * nav / max(sm.bar(t4).close, m1.close.at[t4])
        ps_in, pp_in = sm.bar(t6).open, m1.open.at[t6]
        wallet0 = nav - q * ps_in * (1 + SLIP_S) * (1 + FEE_S) - FEE_P * q * pp_in * (1 - SLIP_P)
        p_fill = pp_in * (1 - SLIP_P)
        # early-exit scan: mark H1 highs; lower of pre/post funding balance within the hour
        fr = f[(f.index > t6) & (f.index <= exit_t)]
        cash = q * fr.rate * fr.mark
        stop_at = None
        for h, bar in mark_h[(mark_h.index >= t6.floor("h")) & (mark_h.index < exit_t)].iterrows():
            w = wallet0 + cash[cash.index < h].sum() + min(0.0, cash[(cash.index >= h) & (cash.index < h + HR)].sum())
            p_star = (w + q * p_fill) / ((1 + WALLET_STOP) * q)
            if bar.high >= p_star:
                mm = klines(MARK, "BTCUSDT", "1m", h, h + HR, 60_000)
                hit = mm[(mm.index >= t6) & (mm.high >= p_star)]
                if len(hit):
                    stop_at = hit.index[0] + MIN
                    break
        out_t = stop_at if stop_at is not None else exit_t
        if stop_at is not None:
            early.append(str(out_t))
        fc = cash[cash.index <= out_t].sum()
        nav_new, parts = settle(nav, q, ps_in, pp_in, sm.bar(out_t).open, m1.open.at[out_t], fc)
        trades.append({"entry": t6, "exit": out_t, "funding_28d_%": fsum * 100, "nav_in": nav, "nav_out": nav_new, **parts})
        hold.append((t6, out_t, q, wallet0, p_fill, cash))
        nav = nav_new

    # daily NAV (USDT) at each day end, then USD
    tr = pd.DataFrame(trades)
    nav_usdt = []
    cur = 1.0 / fx_d.iloc[0]
    for d in days:
        end = d + pd.Timedelta(days=1)
        done = tr[tr.exit < end] if len(tr) else tr
        cur = done.nav_out.iloc[-1] if len(done) else 1.0 / fx_d.iloc[0]
        for t6, out_t, q, w0, p_fill, cash in hold:
            if t6 < end <= out_t:
                cur = w0 + cash[cash.index < end].sum() + q * spot_d.at[d] + q * (p_fill - perp_d.at[d])
        nav_usdt.append(cur)
    V = pd.Series(nav_usdt, index=days + pd.Timedelta(days=1)) * fx_d.values
    V = pd.concat([pd.Series([1.0], index=[DEV_START]), V])
    r_pub = rf.reindex(pd.date_range(rf.index[0], DEV_END, freq="D")).ffill().shift(1)  # last value published before the day
    B = pd.concat([pd.Series([1.0], index=[DEV_START]),
                   (1 + r_pub.reindex(days).values / 100 / 365).cumprod() * pd.Series(1.0, index=days + pd.Timedelta(days=1))])

    def cagr(s, a, b):
        return (s.at[b] / s.at[a]) ** (365.25 / (b - a).days) - 1

    win = [float(cagr(V, a, b) - cagr(B, a, b)) * 100 for a, b in zip(CUTS[:-1], CUTS[1:])]
    excess = (cagr(V, DEV_START, DEV_END) - cagr(B, DEV_START, DEV_END)) * 100
    dd = (1 - V / V.cummax()).max() * 100
    btc = spot_d.reindex(days)
    rets = V.pct_change().iloc[1:].values
    beta = np.polyfit(btc.pct_change().fillna(0).values, rets, 1)[0]
    bh = (btc.iloc[-1] / btc.iloc[0]) ** (365.25 / len(days)) - 1

    fails = [k for k, bad in (("excess CAGR < 2pp", excess < 2), ("windows above cash < 3/5", sum(w > 0 for w in win) < 3),
                              ("a window < cash - 1pp", min(win) < -1), ("pairs < 24", len(tr) < 24), ("DD > 5%", dd > 5),
                              ("liquidation", False)) if bad]
    tot = tr[["funding", "price", "costs"]].sum() if len(tr) else pd.Series(dtype=float)
    text = (
        f"# Funding carry dev report\n\n{__doc__}\n\n"
        f"Data: funding {len(f)} (mark fallback {int(load_funding_mark().mark.isna().sum())} records use perp M1 open) | spot 1d {len(spot_d)} | "
        f"mark 1h {len(mark_h)} | USDT-USD Coinbase from {fx.index[0].date()} (before {FX_START.date()} = 1.0, FLAGGED) | DGS1MO to {rf.dropna().index[-1].date()}\n\n"
        f"Pairs: {len(tr)} of {len(tr) + len(skipped)} months invested ({len(tr) / max(1, len(tr) + len(skipped)):.0%}); early exits (wallet <= 25%): {early or 'none'}; liquidations: none\n\n"
        f"Strategy CAGR (USD) {cagr(V, DEV_START, DEV_END):.2%} | cash (DGS1MO) {cagr(B, DEV_START, DEV_END):.2%} | excess {excess:+.2f} pp/yr\n\n"
        f"Excess by window (pp/yr): {[round(w, 2) for w in win]} -> above cash {sum(w > 0 for w in win)}/5, worst {min(win):+.2f}\n\n"
        f"Max daily NAV drawdown {dd:.2f}% | beta to BTC {beta:+.3f} | BTC buy-and-hold CAGR {bh:.1%} (context only)\n\n"
        f"P&L split (USDT, start NAV ~1): funding {tot.get('funding', 0):+.4f} | spot-perp price {tot.get('price', 0):+.4f} | costs {tot.get('costs', 0):+.4f}\n\n"
        f"Months skipped (28d funding % < 0.50): {skipped}\n\n"
        f"## Gates\n{'PASS' if not fails else 'FAIL: ' + ', '.join(fails)}\n\n"
        f"**{'Candidate: carry -> holdout needs a separate approval' if not fails else 'No candidate -> stop this branch, holdout stays closed'}**\n\n"
        f"## Pairs\n{tr.round(5).to_string() if len(tr) else '-'}\n")
    Path("reports/carry_dev.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
