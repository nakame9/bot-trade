"""PLAN.md section 19, phase A: S1 ETH spot, S2 PAXG spot, F1 ETH perp. One dev run each (19c).
D1 signals at the UTC close, fills at the open of the 00:01 UTC M1 bar the next day.
  python multimarket.py    -> reports/multimarket_dev.md"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from carry import MARK, SPOT, cached, klines
from data import API, DATA, _get, fetch_funding, load_funding_mark, quality

DAY, MIN = pd.Timedelta(days=1), pd.Timedelta(minutes=1)
DEV_END = pd.Timestamp("2024-11-28", tz="UTC")  # holdout starts here: nothing at or after it is downloaded
PERP = API + "/klines"
MMR = 0.005  # maintenance margin rate, assumed (19c), unverified
LEVELS = (1, 2, 3, 10)
RULES = {  # name: (signal symbol/url, traded symbol/url, dev start, fee, slip, perp)
    "S1": ("ETHBTC", SPOT, "ETHUSDT", SPOT, "2020-01-01", 0.0010, 0.0002, False),
    "S2": ("PAXGUSDT", SPOT, "PAXGUSDT", SPOT, "2021-01-01", 0.0010, 0.0010, False),
    "F1": ("ETHUSDT", PERP, "ETHUSDT", PERP, "2020-01-01", 0.0005, 0.0002, True),
}


def d1(url, sym, start):
    kind = {SPOT: "spot", PERP: "perp", MARK: "mark"}[url]
    return cached(f"mm_{kind}_{sym}_1d.csv", lambda: klines(url, sym, "1d", start, DEV_END, 86_400_000))


def targets(name, sig, start):
    """Target position decided at each D1 close (index = signal day), -1/0/1. Only days in [start, DEV_END - 1 day)."""
    c = sig.close
    if name in ("S1", "F1"):
        r28 = c / c.shift(28) - 1  # sig is a full daily index (checked), so 28 rows = 28 days
        on_sunday = r28.where(c.index.dayofweek == 6)
        t = (np.sign(on_sunday) if name == "F1" else (on_sunday > 0).astype(float).where(on_sunday.notna()))
        t = t.ffill().fillna(0.0)
    else:  # S2: Donchian 55/20 long only
        hi55, lo20 = sig.high.shift(1).rolling(55).max(), sig.low.shift(1).rolling(20).min()
        pos, out = 0.0, []
        for d in c.index[c.index >= start]:  # each period starts in cash
            if pos == 0 and c[d] > hi55[d]:
                pos = 1.0
            elif pos == 1 and c[d] < lo20[d]:
                pos = 0.0
            out.append(pos)
        t = pd.Series(out, index=c.index[c.index >= start])
    t = t[(t.index >= start) & (t.index < DEV_END - DAY)]  # the close of the last dev day would fill in the holdout
    return t if name == "S2" else t.where(t.index >= t[t.index.dayofweek == 6].index[0], 0.0)  # cash until the first Sunday


def round_trips(t):
    prev = t.shift(fill_value=0.0)
    return int(((prev != 0) & (t != prev)).sum())


def simulate(days, close, fills, target, lev=1.0, fee=0.0, slip=0.0, funding=None, mark=None, perp=False):
    """Daily NAV. target[d] (decided at close of d) is traded at fills[d + 1 day] (open of 00:01 M1).
    NAV = collateral + q * (price - entry). Spot: q = NAV / (f * (1 + fee)), which equals cash + coins after the buy fee.
    Perp: notional q * f = lev * NAV, fee taken from collateral. Missing funding marks use the last known D1 close.
    funding: DataFrame(rate, mark) by fundingTime; mark: DataFrame(high, low) of the mark price (liquidation check)."""
    coll, q, entry, nav0, t0 = 1.0, 0.0, 0.0, 1.0, None
    navs, expo, trades, liq = [], [], [], None
    for d in days:
        if liq is not None:
            navs.append(0.0), expo.append(0.0)
            continue
        if funding is not None and q:
            for ts, r in funding[(funding.index >= d) & (funding.index < d + DAY)].iterrows():
                if ts < d + MIN:  # 00:00 funding is settled before the 00:01 fill
                    coll -= q * (r.mark if r.mark == r.mark else close[d - DAY]) * r.rate
        want = target.get(d - DAY, 0.0) if (d - DAY) in target.index else np.sign(q)
        if want != np.sign(q):
            if q:  # close leg
                f = fills[d] * (1 - np.sign(q) * slip)
                coll += q * (f - entry) - abs(q) * f * fee
                trades.append((t0, d, np.sign(q), entry, f, coll / nav0 - 1))
                q = 0.0
            if want:  # open leg
                f = fills[d] * (1 + want * slip)
                q, entry, nav0, t0 = want * lev * coll / (f if perp else f * (1 + fee)), f, coll, d
                coll -= abs(q) * f * fee
        if funding is not None and q:
            for ts, r in funding[(funding.index >= d + MIN) & (funding.index < d + DAY)].iterrows():
                coll -= q * (r.mark if r.mark == r.mark else close[d - DAY]) * r.rate
        if mark is not None and q:  # whole D1 bar, including 00:00-00:01 before a same-day entry (conservative, 19c)
            px = entry * (1 - np.sign(q) * (1 / lev - MMR))
            if (q > 0 and mark.low[d] <= px) or (q < 0 and mark.high[d] >= px):
                trades.append((t0, d, np.sign(q), entry, px, -1.0))
                liq, q, coll = d, 0.0, 0.0
                navs.append(0.0), expo.append(0.0)
                continue
        nav = coll + q * (close[d] - entry)
        navs.append(nav), expo.append(abs(q) * close[d] / nav if nav > 0 else 0.0)
    tr = pd.DataFrame(trades, columns=["entry", "exit", "side", "entry_px", "exit_px", "ret"])
    return pd.Series(navs, index=days), pd.Series(expo, index=days), tr, liq


def stats(nav):
    yrs = (nav.index[-1] - nav.index[0] + DAY) / pd.Timedelta(days=365)
    return {"cagr": nav.iloc[-1] ** (1 / yrs) - 1 if nav.iloc[-1] > 0 else -1.0, "dd": float((1 - nav / nav.cummax().clip(lower=1.0)).max())}


def fill_prices(url, sym, days, cache):
    """Open of the first M1 bar at or after 00:01 UTC of each day; cached in data/mm_fills.csv."""
    out = {}
    for d in days:
        key = f"{sym}|{'perp' if url == PERP else 'spot'}|{d:%Y-%m-%d}"
        if key not in cache:
            ms = (d + MIN).value // 1_000_000
            got = _get(f"{url}?symbol={sym}&interval=1m&startTime={ms}&endTime={DEV_END.value // 1_000_000 - 1}&limit=1")
            if not got or got[0][0] >= ms + 86_400_000:
                sys.exit(f"no {sym} M1 bar within a day after {d + MIN}, stopping before scoring")
            b = got[0]
            cache[key] = (float(b[1]), (b[0] - ms) // 60_000, float(b[7]))  # open, minutes late, quote volume
            time.sleep(0.05)
        out[d] = cache[key]
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    cpath = DATA / "mm_fills.csv"
    cache = {r.key: (r.open, r.late, r.qvol) for r in pd.read_csv(cpath).itertuples()} if cpath.exists() else {}
    lines = ["# Multi-market phase A, dev (PLAN.md 19/19c), single run\n",
             f"Run {pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M} UTC. Dev ends at the close of 2024-11-27; nothing from the holdout was downloaded.\n"]
    for name, (ssym, surl, tsym, turl, start, fee, slip, perp) in RULES.items():
        start = pd.Timestamp(start, tz="UTC")
        warm = (start - pd.Timedelta(days=90)).strftime("%Y-%m-%d")
        sig, px = d1(surl, ssym, warm), d1(turl, tsym, warm)
        checks = [("signal", sig), ("traded", px)] + ([("mark", d1(MARK, tsym, warm))] if perp else [])
        for nm, df in checks:
            q = quality(df, "1D")
            if q["missing"] or q["duplicates"] or q["invalid_ohlcv"] or df.index[-1] != DEV_END - DAY:
                sys.exit(f"{name} {nm} data failed the check, stopping before scoring: {q}")
        t = targets(name, sig, start)
        days = px.index[px.index >= start]
        n = round_trips(t)
        lines.append(f"\n## {name}: {tsym} {'perp' if perp else 'spot'}, dev {start:%Y-%m-%d} to 2024-11-27\n")
        lines.append(f"Round trips (counted before P&L): **{n}** (gate >= 12)\n")
        if n < 12:
            lines.append("**Thiếu mẫu.** Stopped before computing P&L.\n")
            continue
        change = t[t != t.shift(fill_value=0.0)].index + DAY
        fills_raw = fill_prices(turl, tsym, list(change) + [days[0]], cache)
        pd.DataFrame([(k, *v) for k, v in cache.items()], columns=["key", "open", "late", "qvol"]).to_csv(cpath, index=False)
        fills = pd.Series({d: v[0] for d, v in fills_raw.items()})
        late = {d: v[1] for d, v in fills_raw.items() if v[1]}
        fund = mark = None
        if perp:
            fp = DATA / "ETHUSDT_funding.csv"
            if not fp.exists():
                fetch_funding("ETHUSDT", warm, DEV_END.strftime("%Y-%m-%d"))
            fund = load_funding_mark("ETHUSDT")
            mark = d1(MARK, "ETHUSDT", warm)
        args = dict(funding=fund, perp=perp)
        nav, expo, tr, liq = simulate(days, px.close, fills, t, 1.0, fee, slip, mark=mark, **args)
        w = min(1.0, float(expo.mean()))
        bench, _, _, _ = simulate(days, px.close, fills, pd.Series(1.0, index=[days[0] - DAY]), w, fee, slip, **args)
        nav2, _, _, _ = simulate(days, px.close, fills, t, 1.0, 2 * fee, 2 * slip, mark=mark, **args)
        bench2, _, _, _ = simulate(days, px.close, fills, pd.Series(1.0, index=[days[0] - DAY]), w, 2 * fee, 2 * slip, **args)
        delta, delta2 = nav.pct_change().fillna(nav.iloc[0] - 1) - bench.pct_change().fillna(bench.iloc[0] - 1), \
            nav2.pct_change().fillna(nav2.iloc[0] - 1) - bench2.pct_change().fillna(bench2.iloc[0] - 1)
        segs = [float(s.mean()) for s in np.array_split(delta, 4)]
        s, sb, s2 = stats(nav), stats(bench), stats(nav2)
        full = stats(pd.Series(px.close[days] / px.close[days[0]]))
        gates = {
            "round trips >= 12": n >= 12,
            "CAGR > 0": s["cagr"] > 0,
            "max DD <= benchmark": s["dd"] <= sb["dd"],
            "mean delta > 0": delta.mean() > 0,
            ">= 3/4 segments delta > 0": sum(x > 0 for x in segs) >= 3,
            "doubled costs: mean delta > 0": delta2.mean() > 0,
        }
        lines += [
            f"Benchmark weight w = {w:.3f} (mean daily exposure of the rule)\n",
            "| | CAGR | max DD | final NAV |\n|---|---|---|---|",
            f"| rule (1x) | {s['cagr']:.1%} | {s['dd']:.1%} | {nav.iloc[-1]:.3f} |",
            f"| benchmark (w) | {sb['cagr']:.1%} | {sb['dd']:.1%} | {bench.iloc[-1]:.3f} |",
            f"| rule, doubled costs | {s2['cagr']:.1%} | {s2['dd']:.1%} | {nav2.iloc[-1]:.3f} |",
            f"| buy & hold 100% (reference, no costs) | {full['cagr']:.1%} | {full['dd']:.1%} | {px.close[days[-1]] / px.close[days[0]]:.3f} |\n",
            f"Mean daily delta {delta.mean() * 1e4:+.2f} bp; doubled costs {delta2.mean() * 1e4:+.2f} bp; "
            f"by segment {', '.join(f'{x * 1e4:+.2f}' for x in segs)} bp\n",
            "| gate | result |\n|---|---|",
            *[f"| {k} | {'PASS' if v else 'FAIL'} |" for k, v in gates.items()],
            f"\n**{'PASSED all dev gates' if all(gates.values()) else 'FAILED'}** ({sum(not v for v in gates.values())} gate(s) failed)\n",
            "Report only (not gates):\n",
            f"- Trades: {len(tr)}, win rate {(tr.ret > 0).mean():.1%}, mean trade {tr.ret.mean():+.2%}",
        ]
        for side, lab in ((1.0, "long"), (-1.0, "short")):
            x = tr[tr.side == side]
            if len(x):
                lines.append(f"- {lab}: {len(x)} trades, win {(x.ret > 0).mean():.1%}, mean {x.ret.mean():+.2%}, sum {x.ret.sum():+.2f}")
        yr = pd.DataFrame({"rule": nav, "bench": bench}).resample("YE").last()
        yr = yr / yr.shift().fillna(1.0) - 1
        lines.append("- Yearly return rule / benchmark: " + "; ".join(f"{i.year} {a:+.1%} / {b:+.1%}" for i, (a, b) in yr.iterrows()))
        if late:
            lines.append(f"- Fills taken after 00:01 (exchange gap): {len(late)} ({', '.join(f'{d:%Y-%m-%d} +{m}m' for d, m in late.items())})")
        if name == "S2":
            qv = [v[2] for v in fills_raw.values()]
            lines.append(f"- PAXG quote volume in the fill minute: median {np.median(qv):,.0f} USDT, min {min(qv):,.0f} USDT")
        if liq is not None:
            lines.append(f"- **Liquidated at 1x on {liq.date()}**; the rule's NAV is 0 from then on.")
        r28 = sig.close / sig.close.shift(28) - 1
        hi55 = sig.high.shift(1).rolling(55).max()
        jr = tr.assign(rule=name, regime="không dùng",
                       bias=[(sig.close if name == "S2" else r28).get(e - DAY) for e in tr.entry],
                       poi=[hi55.get(e - DAY) if name == "S2" else None for e in tr.entry],
                       setup=[e - DAY for e in tr.entry],
                       risk="1x, 100% NAV, " + ("exit below prior 20-day low" if name == "S2" else "no price SL"),
                       management="20-day low trails each D1" if name == "S2" else "none",
                       exit_rule="close below prior 20-day low" if name == "S2" else "bias flips at the weekly check")
        jr.to_csv(f"reports/multimarket_{name}_trades.csv", index=False)
        lines.append(f"- Journal, 9 steps per trade: reports/multimarket_{name}_trades.csv")
        if perp:
            lines.append("\nLeverage (report only; gate is 1x). Liquidation: isolated, mark D1 high/low, MMR 0.5% assumed.\n")
            lines.append("| leverage | CAGR | max DD | min NAV | liquidated |\n|---|---|---|---|---|")
            liqs = {}
            for L in LEVELS:
                nv, _, _, liqs[L] = simulate(days, px.close, fills, t, float(L), fee, slip, mark=mark, **args)
                st, lq = stats(nv), liqs[L]
                lines.append(f"| {L}x | {st['cagr']:.1%} | {st['dd']:.1%} | {nv.min():.3f} | {lq.date() if lq is not None else 'no'} |")
            if liqs[2] is not None:
                lines.append("\n**Không dùng được ở 2×** (bị thanh lý ở dev).")
        lines.append("")
    out = Path("reports/multimarket_dev.md")
    out.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
