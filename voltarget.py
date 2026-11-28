"""Look #16: BTC spot volatility targeting (PLAN.md section 14). Risk management, not a profit signal. Dev run once; holdout bars never loaded.
Every Monday at the D1 open (UTC) rebalance to w = min(1, 0.30 / sigma), sigma = sample std of the 30 daily log returns through Saturday x sqrt(365)
(sigma == 0 -> w = 1). Rest in USDT at 0%. Spot fee 0.10% + slippage 0.02% per side. Start in USDT on the first Monday, liquidate at the last D1 close.
Benchmark: static weight = mean of the dev Monday target weights, same calendar and costs. Context: buy-and-hold 100%.
Gates (per period): max DD <= 75% of static; net CAGR >= static - 2 pp; net Sharpe >= static."""
from pathlib import Path

import numpy as np
import pandas as pd

from carry import SPOT, cached, klines
from h4d1_dev import DEV_END, DEV_START

FEE, SLIP, TARGET, WINDOW = 0.0010, 0.0002, 0.30, 30


def monday_weights(d1, start, end):
    """Target weight for each Monday open in [start, end), using closes through the previous Saturday only."""
    r = np.log(d1.close / d1.close.shift())
    w = {}
    for m in d1.index[(d1.index >= start) & (d1.index < end) & (d1.index.dayofweek == 0)]:
        past = r[r.index <= m - pd.Timedelta(days=2)].dropna().iloc[-WINDOW:]  # through Saturday
        if len(past) < WINDOW:
            continue
        sigma = past.std(ddof=1) * np.sqrt(365)
        w[m] = 1.0 if sigma == 0 else min(1.0, TARGET / sigma)
    return pd.Series(w)


def simulate(d1, weights, end):
    """Daily NAV (close) for weekly rebalancing to `weights` (index = Monday opens). Starts in cash at the first Monday; liquidates at the last close."""
    cash, q, nav, held = 1.0, 0.0, {}, {}
    days = d1.index[(d1.index >= weights.index[0]) & (d1.index < end)]
    for t in days:
        if t in weights.index:
            o = d1.open.at[t]
            target_q = weights.at[t] * (cash + q * o) / o
            dq = target_q - q
            if dq > 0:
                dq = min(dq, cash / (o * (1 + SLIP) * (1 + FEE)))
                cash -= dq * o * (1 + SLIP) * (1 + FEE)
            else:
                cash += -dq * o * (1 - SLIP) * (1 - FEE)
            q += dq
        c = d1.close.at[t]
        nav[t], held[t] = cash + q * c, q * c / (cash + q * c)
    last = days[-1]
    nav[last] = cash + q * d1.close.at[last] * (1 - SLIP) * (1 - FEE)  # liquidate at the last close
    return pd.Series(nav), pd.Series(held)


def stats(nav):
    days = (nav.index[-1] - nav.index[0]).days
    ret = nav.pct_change().dropna()
    return {"cagr": (nav.iloc[-1] / nav.iloc[0]) ** (365.25 / days) - 1, "max_dd": float((1 - nav / nav.cummax()).max()),
            "sharpe": ret.mean() / ret.std() * np.sqrt(365), "vol": ret.std() * np.sqrt(365)}


def main():
    d1 = cached("spot_1d_2019.csv", lambda: klines(SPOT, "BTCUSDT", "1d", "2019-09-01", DEV_END, 86_400_000))
    d1 = d1[d1.index < DEV_END]
    w = monday_weights(d1, DEV_START, DEV_END)
    w_static = float(w.mean())
    nav_d, held_d = simulate(d1, w, DEV_END)
    nav_s, held_s = simulate(d1, pd.Series(w_static, index=w.index), DEV_END)
    nav_b, _ = simulate(d1, pd.Series(1.0, index=w.index[:1]), DEV_END)  # buy once, hold
    sd, ss, sb = stats(nav_d), stats(nav_s), stats(nav_b)
    blocks = np.log(nav_d).diff().dropna().groupby(np.arange(len(nav_d) - 1) // 28).std() * np.sqrt(365)
    fails = [k for k, bad in (("max DD not >= 25% smaller", sd["max_dd"] > 0.75 * ss["max_dd"]),
                              ("CAGR > 2pp below static", sd["cagr"] < ss["cagr"] - 0.02),
                              ("Sharpe below static", sd["sharpe"] < ss["sharpe"])) if bad]
    row = lambda n, s, h: (f"| {n} | {s['cagr']:.1%} | {s['max_dd']:.1%} | {s['sharpe']:.2f} | {s['vol']:.1%} | "
                           f"{'-' if h is None else f'{h.mean():.0%}'} |\n")
    text = (f"# Vol targeting dev report\n\n{__doc__}\n\n"
            f"Period {nav_d.index[0].date()} -> {nav_d.index[-1].date()} | Mondays {len(w)} | target weight mean {w_static:.3f} "
            f"(min {w.min():.2f}, max {w.max():.2f}, at 1.0 on {(w == 1).mean():.0%} of Mondays)\n\n"
            f"| | CAGR net | max DD | Sharpe | vol | avg BTC weight |\n|---|---|---|---|---|---|\n"
            + row("vol target", sd, held_d) + row(f"static {w_static:.2f}", ss, held_s) + row("buy & hold 100%", sb, None) +
            f"\nDD ratio dynamic/static {sd['max_dd'] / ss['max_dd']:.2f} (gate <= 0.75) | CAGR diff {100 * (sd['cagr'] - ss['cagr']):+.2f} pp | "
            f"Sharpe diff {sd['sharpe'] - ss['sharpe']:+.2f}\n\n"
            f"Report only - realised vol per 28-day block vs 30% target: mean abs error {np.abs(blocks - TARGET).mean():.1%}, "
            f"median vol {blocks.median():.1%}\n\n"
            f"## Gates\n{'PASS' if not fails else 'FAIL: ' + ', '.join(fails)}\n\n"
            f"**{'Dev passed -> holdout needs a separate approval' if not fails else 'No candidate -> stop, holdout stays closed'}**\n")
    Path("reports/voltarget_dev.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
