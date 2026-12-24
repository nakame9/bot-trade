"""Look #35: daily trend following on a basket of coins (reports/look35_registration.md). Long only, Binance spot D1.
Each month: the 20 USDT coins with the largest quote volume over the previous 30 days, delisted coins included.
Rule = look #17 unchanged: close > highest high of the previous 20 days -> buy the next open; stop max(E - 2 ATR20, 10-day
low), raised daily to the 10-day low; no TP, no time limit.
  python look35.py check  ->  self-check on synthetic data
  python look35.py fetch  ->  data/spot_d1.csv (dev range only, the holdout is not downloaded)
  python look35.py btc    ->  the same code on BTC against look #17's known result
  python look35.py count  ->  reports/look35_count.md (universe and signals, no P&L)
  python look35.py dev    ->  reports/look35_dev.md (once, after the registration is locked)
  python look35.py fetch-holdout / holdout  ->  data/spot_d1_holdout.csv, reports/look35_holdout.md (once, after dev passed
                              and the user approved, 2026-12-24)"""
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import numpy as np
import pandas as pd

import data
from backtest import DEV0, DEV1

API = "https://data-api.binance.vision/api/v3"
CSV, REG, OUT = data.DATA / "spot_d1.csv", Path("reports/look35_registration.md"), Path("reports/look35_dev.md")
HCSV, HOUT, HOLD1 = data.DATA / "spot_d1_holdout.csv", Path("reports/look35_holdout.md"), pd.Timestamp("2026-11-28", tz="UTC")
FETCH0 = pd.Timestamp("2020-01-01", tz="UTC")
CUTS = [DEV0] + [pd.Timestamp(f"{y}-11-28", tz="UTC") for y in range(2021, 2026)]  # 18 months, then 4 x 12
TOP, SLOT, FEE, SLIP, D = 20, 0.05, 0.0010, 0.0010, pd.Timedelta(days=1)
# not a trend bet on a coin: dollar/fiat tokens, gold tokens, wrapped or staked copies; BTC is out (already seen in #17)
EXCLUDE = set("BTC WBTC WBETH BETH BNSOL PAXG XAUT USDC BUSD TUSD PAX USDP USDS USDSB DAI UST USTC FDUSD SUSD AEUR EUR EURI GBP AUD "
              "U USD1 XUSD BFUSD USDE RLUSD UAH TRY BRL".split())


def fetch(start=FETCH0, stop=DEV1, csv=CSV):
    syms = [s for s in data._get(f"{API}/exchangeInfo")["symbols"] if s["quoteAsset"] == "USDT"]
    end = int(stop.timestamp() * 1000)

    def one(s):
        t, rows = int(start.timestamp() * 1000), []
        while t < end:
            b = data._get(f"{API}/klines?symbol={quote(s['symbol'])}&interval=1d&startTime={t}&endTime={end - 1}&limit=1000")
            rows += [(s["baseAsset"], s["status"], *k[:5], k[7]) for k in b]
            if len(b) < 1000:
                break
            t = b[-1][0] + 1
        return rows

    with ThreadPoolExecutor(8) as ex:  # ~2,000 requests of weight 2, under the 6,000/min limit
        rows = [r for rs in ex.map(one, syms) for r in rs]
    df = pd.DataFrame(rows, columns=["base", "status", "t", "open", "high", "low", "close", "qv"])
    df.to_csv(csv, index=False)
    print(f"{len(syms)} symbols, {df.base.nunique()} with bars, {len(df)} rows")


def load(df=None):
    """{base#n: D1 frame}. A missing day or an open 1.5x away from the last close (a new token under an old ticker, a
    redenomination, a halt) starts a new segment: history restarts and an open trade ends at the last close before it."""
    df = pd.read_csv(CSV) if df is None else df
    segs = {}
    for base, g in df.groupby("base"):
        g = g.sort_values("t").set_index(pd.to_datetime(g.sort_values("t").t, unit="ms", utc=True))
        g = g[["open", "high", "low", "close", "qv"]].astype(float)
        jump = g.open / g.close.shift()
        cut = (g.index.to_series().diff() > D) | (jump > 1.5) | (jump < 1 / 1.5)
        for n, s in g.groupby(cut.cumsum()):
            pc = s.close.shift()
            tr = pd.concat([s.high - s.low, (s.high - pc).abs(), (s.low - pc).abs()], axis=1).max(axis=1)
            segs[f"{base}#{n}"] = s.assign(atr=tr.rolling(20).mean(), hi20=s.high.shift().rolling(20).max(),
                                           lo10=s.low.rolling(10).min(), qv30=s.qv.rolling(30).sum())
    return segs


def tradable(bases):
    lev = {b for b in bases if b.endswith(("BULL", "BEAR", "DOWN")) or (b.endswith("UP") and b[:-2] + "DOWN" in bases)}
    return set(bases) - lev - EXCLUDE


def universe(segs):
    """{month start: the TOP segments by quote volume over the 30 days that ended the day before}."""
    ok = tradable({k.split("#")[0] for k in segs})
    out = {}
    for m in pd.date_range(DEV0.normalize().replace(day=1), DEV1, freq="MS"):
        v = {k: s.qv30.get(m - D) for k, s in segs.items() if k.split("#")[0] in ok}
        out[m] = sorted((k for k, x in v.items() if x is not None and x > 0), key=lambda k: -v[k])[:TOP]
    return out


def trade(a, i, slip):
    """Signal at the close of bar i -> buy bar i+1's open. a: dict of arrays of one segment. None if the open is at the stop."""
    o, l = a["open"], a["low"]
    E = o[i + 1] * (1 + slip)
    unit = 2 * a["atr"][i]
    s0 = stop = max(E - unit, a["lo10"][i])
    if o[i + 1] <= s0:
        return None
    for t in range(i + 1, len(o)):
        if t > i + 1:
            stop = max(stop, a["lo10"][t - 1])
        if l[t] <= stop:
            return i + 1, t, E, s0, unit, min(o[t], stop), False
    return i + 1, len(o) - 1, E, s0, unit, a["close"][-1], True  # end of data or of the segment


def run(segs, member, every=False, fee=FEE, slip=SLIP):
    """Trades, one position per segment. every: the control, one trade per member day whatever the price did (they overlap)."""
    rows = []
    for k, s in segs.items():
        a = {c: s[c].to_numpy() for c in ("open", "high", "low", "close", "atr", "hi20", "lo10")}
        free = 0
        for i in range(20, len(s) - 1):
            if i < free or s.index[i] < DEV0 or np.isnan(a["atr"][i]) or not member(k, s.index[i + 1]):
                continue
            if not every and not a["close"][i] > a["hi20"][i]:
                continue
            r = trade(a, i, slip)
            if r is None:
                continue
            e, x, E, s0, unit, raw, forced = r
            px = raw * (1 - slip)
            pnl = px - E - fee * (E + px)
            rows.append((k, s.index[e], s.index[x], E, s0, px, pnl / (E - s0), pnl / unit, forced))
            if not every:
                free = x
    return pd.DataFrame(rows, columns=["seg", "entry", "exit", "E", "S0", "px", "R", "RA", "forced"]).sort_values(["entry", "seg"], ignore_index=True)


def monthly(uni):
    sets = {m: set(v) for m, v in uni.items()}
    return lambda k, day: k in sets.get(day.replace(day=1), ())


def portfolio(tr, segs):
    """Daily NAV: 5% of the last NAV per trade, bought at the open while cash lasts; no leverage, idle cash earns 0%."""
    cash, held, nav, skipped = 1.0, {}, {}, 0
    last, by = 1.0, {d: g for d, g in tr.groupby("entry")}
    for day in pd.date_range(DEV0, DEV1 - D, freq="D"):
        for r in by[day].itertuples() if day in by else ():
            cost = SLOT * last
            if cost > cash:
                skipped += 1
                continue
            held[r.Index] = (r, cost / (r.E * (1 + FEE)))
            cash -= cost
        for j in [j for j, (r, _) in held.items() if r.exit == day]:
            r, q = held.pop(j)
            cash += q * r.px * (1 - FEE)
        last = nav[day] = cash + sum(q * segs[r.seg].close[day] for r, q in held.values())
    return pd.Series(nav), skipped


def basket(uni, segs):
    """Benchmark: all of the money in the month's coins, equal weights, rebalanced at each month's first open."""
    nav, w, out = 1.0, {}, {}
    months = sorted(uni)
    for m, nxt in zip(months, months[1:]):
        a, b = max(m, DEV0), min(nxt, DEV1)
        if a >= b:
            continue
        px = {}
        for k in uni[m]:
            s = segs[k].loc[a:b - D]
            if len(s):  # a coin halted on day one stays out; one halted later keeps its last close
                px[k] = (s.close / s.open.iloc[0]).reindex(pd.date_range(a, b - D, freq="D")).ffill()
        new = {k: 1 / len(px) for k in px}
        nav *= 1 - (FEE + SLIP) * sum(abs(new.get(k, 0) - w.get(k, 0)) for k in set(new) | set(w))
        path = pd.DataFrame(px).mean(axis=1) * nav
        out.update(path)
        end = {k: v.iloc[-1] / len(px) for k, v in px.items()}
        w = {k: v / sum(end.values()) for k, v in end.items()}
        nav = path.iloc[-1]
    return pd.Series(out)


def stats(nav):
    nav = pd.concat([pd.Series([1.0], index=[nav.index[0] - D]), nav])
    cagr = nav.iloc[-1] ** (365.25 / (nav.index[-1] - nav.index[0]).days) - 1
    dd = float((1 - nav / nav.cummax()).max())
    return cagr, dd, cagr / dd if dd else np.inf


def low95(tr, n=10000):
    """One-sided 95% lower bound of mean R: bootstrap of whole entry months, since coins move together."""
    g = tr.groupby(tr.entry.dt.strftime("%Y-%m")).R.agg(["sum", "count"]).to_numpy()
    ix = np.random.default_rng(35).integers(0, len(g), (n, len(g)))
    return float(np.quantile(g[ix, 0].sum(1) / g[ix, 1].sum(1), 0.05))


def window(t):
    return np.minimum(np.searchsorted(pd.DatetimeIndex(CUTS), pd.DatetimeIndex(t), side="right") - 1, 4)


def evaluate(segs):
    uni = universe(segs)
    mem = monthly(uni)
    tr, tr2, ctl = run(segs, mem), run(segs, mem, fee=2 * FEE, slip=2 * SLIP), run(segs, mem, every=True)
    nav, skipped = portfolio(tr, segs)
    s, b = stats(nav), stats(basket(uni, segs))
    per = [float(tr.R[window(tr.exit) == k].sum()) for k in range(5)]
    lo, cut = low95(tr), tr.R.sort_values()[:-max(1, round(0.02 * len(tr)))].mean()
    gates = [(">= 200 trades", len(tr) >= 200, f"{len(tr)}"),
             ("mean R >= +0.10", tr.R.mean() >= 0.10, f"{tr.R.mean():+.3f}"),
             ("95% lower bound of mean R > 0 (month blocks)", lo > 0, f"{lo:+.3f}"),
             ("mean R > 0 at 2x costs", tr2.R.mean() > 0, f"{tr2.R.mean():+.3f}"),
             ("mean R > 0 without the best 2% of trades", cut > 0, f"{cut:+.3f}"),
             ("beats entering every day (units of 2 ATR)", tr.RA.mean() > ctl.RA.mean(), f"{tr.RA.mean():+.3f} vs {ctl.RA.mean():+.3f}"),
             ("sum of R > 0 in >= 4/5 windows", sum(p > 0 for p in per) >= 4, " ".join(f"{p:+.1f}" for p in per)),
             ("Calmar >= basket + 0.25", s[2] >= b[2] + 0.25, f"{s[2]:.2f} vs {b[2]:.2f}"),
             ("max DD <= 75% of the basket's", s[1] <= 0.75 * b[1], f"{s[1]:.1%} vs {b[1]:.1%}")]
    return tr, ctl, s, b, skipped, gates


def dev():
    if "Status: LOCKED" not in REG.read_text(encoding="utf-8"):
        sys.exit("registration is not locked")
    if OUT.exists():
        sys.exit(f"{OUT} exists: dev runs once")
    tr, ctl, s, b, skipped, gates = evaluate(load())
    ok = all(g[1] for g in gates)
    top = tr.groupby(tr.seg.str.split("#").str[0]).R.agg(["count", "sum"]).sort_values("sum")
    text = (f"# Look #35 dev: daily trend on a 20-coin basket\n\nRegistration: {REG.as_posix()}. Run once.\n\n"
            f"| | CAGR | max DD | Calmar |\n|---|---|---|---|\n| rule | {s[0]:.1%} | {s[1]:.1%} | {s[2]:.2f} |\n"
            f"| basket, buy and hold | {b[0]:.1%} | {b[1]:.1%} | {b[2]:.2f} |\n\n"
            f"Trades {len(tr)}, win {(tr.R > 0).mean():.1%}, mean win {tr.R[tr.R > 0].mean():+.2f}R, mean loss {tr.R[tr.R <= 0].mean():+.2f}R, "
            f"median hold {(tr.exit - tr.entry).dt.days.median():.0f} days, {int(tr.forced.sum())} ended by the data, "
            f"{skipped} not bought by the portfolio (no cash). Control: {len(ctl)} trades.\n\n"
            f"| gate | pass | value |\n|---|---|---|\n" + "".join(f"| {n} | {'yes' if p else 'NO'} | {v} |\n" for n, p, v in gates)
            + f"\n**{'PASS: the holdout needs a separate approval' if ok else 'FAIL: stop, the holdout stays closed'}**\n\n"
            f"Coins, sum of R (count):\nworst: " + ", ".join(f"{k} {r['sum']:+.1f} ({r['count']:.0f})" for k, r in top.head(8).iterrows())
            + "\nbest: " + ", ".join(f"{k} {r['sum']:+.1f} ({r['count']:.0f})" for k, r in top.tail(8)[::-1].iterrows()) + "\n")
    OUT.write_text(text, encoding="utf-8")
    print(text)


def holdout_gates(segs, start, stop):
    """evaluate() moved to [start, stop): starts flat and in cash, first signal at the close of `start`, open trades closed
    at the last close. Bars before `start` only feed the indicators and the volume ranking."""
    global DEV0, DEV1
    keep, (DEV0, DEV1) = (DEV0, DEV1), (start, stop)
    try:
        tr, ctl, s, b, skipped, _ = evaluate(segs)
    finally:
        DEV0, DEV1 = keep
    return tr, ctl, s, b, skipped, [
        (">= 60 trades", len(tr) >= 60, f"{len(tr)}"), ("mean R > 0", tr.R.mean() > 0, f"{tr.R.mean():+.3f}"),
        ("beats entering every day (units of 2 ATR)", tr.RA.mean() > ctl.RA.mean(), f"{tr.RA.mean():+.3f} vs {ctl.RA.mean():+.3f}"),
        ("max DD <= 75% of the basket's", s[1] <= 0.75 * b[1], f"{s[1]:.1%} vs {b[1]:.1%}")]


def holdout():
    if "**PASS" not in OUT.read_text(encoding="utf-8"):
        sys.exit("dev did not pass")
    if HOUT.exists():
        sys.exit(f"{HOUT} exists: the holdout runs once")
    segs = load(pd.concat([pd.read_csv(CSV), pd.read_csv(HCSV)], ignore_index=True))
    tr, ctl, s, b, skipped, gates = holdout_gates(segs, DEV1, HOLD1)
    ok = all(g[1] for g in gates)
    text = (f"# Look #35 holdout [{DEV1.date()}, {HOLD1.date()})\n\nRegistration: {REG.as_posix()}. Run once, approved by the user 2026-12-24.\n\n"
            f"| | return | max DD |\n|---|---|---|\n| rule | {s[0]:.1%} | {s[1]:.1%} |\n| basket, buy and hold | {b[0]:.1%} | {b[1]:.1%} |\n\n"
            f"Trades {len(tr)}, win {(tr.R > 0).mean():.1%}, mean win {tr.R[tr.R > 0].mean():+.2f}R, mean loss {tr.R[tr.R <= 0].mean():+.2f}R, "
            f"sum {tr.R.sum():+.1f}R, one-sided 95% lower bound of mean R {low95(tr):+.3f} (report only), {int(tr.forced.sum())} closed by the end "
            f"of the data, {skipped} not bought (no cash). Control: {len(ctl)} trades.\n\n| gate | pass | value |\n|---|---|---|\n"
            + "".join(f"| {n} | {'yes' if p else 'NO'} | {v} |\n" for n, p, v in gates)
            + f"\n**{'PASS: paper signals may start' if ok else 'FAIL: look #35 stops here, no parameter is changed and rerun'}**\n\n"
            f"## Trades\n\n{tr[['seg', 'entry', 'exit', 'E', 'S0', 'px', 'R']].to_string(float_format='%.4g')}\n")
    HOUT.write_text(text, encoding="utf-8")
    print(text)


def count():
    segs = load()
    uni = universe(segs)
    mem, last = monthly(uni), pd.read_csv(CSV).groupby("base").status.last()
    tr = run(segs, mem)[["seg", "entry", "exit"]]  # no price, no R
    ever = sorted({k.split("#")[0] for v in uni.values() for k in v})
    per = np.bincount(window(tr.entry), minlength=5)
    held = [int(((tr.entry <= d) & (tr.exit >= d)).sum()) for d in pd.date_range(DEV0, DEV1 - D, freq="D")]
    calm = sorted({k for v in uni.values() for k in v if segs[k].close.pct_change().std() < 0.015})
    text = (f"# Look #35: universe and signal count on dev (no P&L)\n\n"
            f"- Coins ever in the top {TOP}: {len(ever)}, of which {sum(last[k] != 'TRADING' for k in ever)} no longer trade on Binance spot.\n"
            f"- Smallest month: {min(len(v) for v in uni.values())} coins.\n- Trades: {len(tr)}; by entry window {per.tolist()}.\n"
            f"- Entry months with a trade: {tr.entry.dt.strftime('%Y-%m').nunique()} of {len(uni) - 1}.\n"
            f"- Open positions per day: mean {np.mean(held):.1f}, max {max(held)}; days with none {np.mean([h == 0 for h in held]):.0%}.\n"
            f"- Median hold {(tr.exit - tr.entry).dt.days.median():.0f} days, mean {(tr.exit - tr.entry).dt.days.mean():.1f}.\n"
            f"- Daily volatility under 1.5% (would be a dollar token left in by mistake): {calm or 'none'}.\n\n"
            f"Coins: {' '.join(ever)}\n")
    Path("reports/look35_count.md").write_text(text, encoding="utf-8")
    print(text)


def btc():
    """Look #17 (BTC, M1 fills, slippage 0.02%): 37 trades, mean +1.143R. D1 bars and the 00:00 open should land close to it."""
    segs = {k: s for k, s in load().items() if k.startswith("BTC#")}
    tr = run(segs, lambda k, d: True, slip=0.0002)
    print(len(tr), "trades, mean R", round(tr.R.mean(), 3), "(look #17: 37, +1.143)")
    print(tr[["entry", "exit", "R"]].to_string(float_format="%.2f"))


def check():
    # one hand-made trade: flat 100 (range 99..101, ATR 2), breakout close 102, ride to 120, fall
    n = 40
    c = np.r_[np.full(30, 100.0), 102, np.linspace(104, 120, 9)]
    s = pd.DataFrame({"open": np.r_[100, c[:-1]], "close": c})
    s["high"], s["low"] = s[["open", "close"]].max(axis=1) + 1, s[["open", "close"]].min(axis=1) - 1
    s.loc[n] = [120, 90, 121, 89]  # gap-free crash day: exits at the stop, not at the close
    t0 = int((DEV0 - 25 * D).timestamp() * 1000)
    raw = s.assign(base="AAA", status="TRADING", t=[t0 + i * 86_400_000 for i in range(len(s))], qv=1.0)
    segs = load(raw)
    tr = run(segs, lambda k, d: True, fee=0, slip=0)
    f = segs["AAA#0"]
    assert len(tr) == 1 and tr.entry[0] == f.index[31] and tr.exit[0] == f.index[40]
    assert abs(tr.S0[0] - max(102 - 2 * f.atr.iloc[30], 99)) < 1e-9 and abs(tr.px[0] - f.low.iloc[30:40].min()) < 1e-9
    # a missing day and a redenomination both split
    assert len(load(raw.drop(index=10))) == 2
    r2 = raw.copy()
    r2.loc[20:, ["open", "high", "low", "close"]] /= 1000
    assert len(load(r2)) == 2
    assert tradable({"JUP", "SYRUP", "BTCUP", "BTCDOWN", "ETHBULL", "USDC", "ETH"}) == {"JUP", "SYRUP", "ETH"}
    # random walks with no drift: the whole pipeline runs, no trade starts before its signal, no look-ahead profit
    rng = np.random.default_rng(1)
    days = pd.date_range(FETCH0, DEV1 - D, freq="D")
    rows = []
    for j in range(30):
        # highs and lows come from the day's own path: wicks drawn apart from the close would make every stop sell a false low
        p = 100 * np.exp(np.cumsum(rng.normal(-0.0008 / 96, 0.04 / 96 ** 0.5, len(days) * 96))).reshape(-1, 96)
        o = np.r_[100, p[:-1, -1]]
        rows.append(pd.DataFrame({"base": f"R{j}", "status": "TRADING", "t": [int(d.timestamp() * 1000) for d in days], "open": o,
                                  "high": np.maximum(o, p.max(1)), "low": np.minimum(o, p.min(1)), "close": p[:, -1],
                                  "qv": rng.lognormal(0, 1, len(days))}))
    segs = load(pd.concat(rows, ignore_index=True))
    tr, ctl, s, b, _, gates = evaluate(segs)
    assert (tr.exit >= tr.entry).all() and len(tr) > 200 and all(len(v) == TOP for v in universe(segs).values())
    assert abs(tr.R.mean()) < 0.2 and abs(ctl.RA.mean()) < 0.1, (tr.R.mean(), ctl.RA.mean())  # no drift: about minus the costs
    print("ok; random walks:", len(tr), "trades, mean R", round(tr.R.mean(), 3), "control", round(ctl.RA.mean(), 3), "| NAV stats", np.round(s, 2), "| basket", np.round(b, 2))


if __name__ == "__main__":
    t = time.time()
    {"check": check, "fetch": fetch, "btc": btc, "count": count, "dev": dev,
     "fetch-holdout": lambda: fetch(DEV1, HOLD1, HCSV), "holdout": holdout}[sys.argv[1] if len(sys.argv) > 1 else "check"]()
    print(f"{time.time() - t:.0f}s")
