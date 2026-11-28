"""Phase 0: data quality + signal counts on the DEV set only (holdout is never touched here)."""
from pathlib import Path

import pandas as pd

from core import cost_r, signals, space, taker_share
from data import load, quality

END = pd.Timestamp("2026-11-28", tz="UTC")
START = END - pd.DateOffset(months=36)
HOLDOUT_6 = END - pd.DateOffset(months=6)
HOLDOUT_12 = END - pd.DateOffset(months=12)


def main():
    h1 = load()
    q = quality(h1)
    out = [f"# Phase 0 report\n\nData: {q['first']} -> {q['last']} | bars {q['bars']}/{q['expected']} | "
           f"duplicates {q['duplicates']} | missing {q['missing']} | invalid OHLCV {q['invalid_ohlcv']}\n",
           f"Dev set (largest possible, holdout 6m): {START.date()} -> {HOLDOUT_6.date()} (exclusive). Holdout not read.\n"]
    dev = slice(START, HOLDOUT_6 - pd.Timedelta(hours=1))

    rows = {}
    for name, touch in (("A", False), ("F", True)):
        d = signals(h1, touch)[dev]  # indicators use full history up to each bar; counts only on dev
        s = space(d)
        rows[name] = (d, s)
        months = (HOLDOUT_6 - START).days / 30.44  # partial first/last months
        out.append(f"\n## Config {name}\nraw signals {int((d != 0).sum())} (long {int((d == 1).sum())}, short {int((d == -1).sum())}) | "
                   f"trades after 24h spacing {len(s)} | months {months:.1f} | trades/month {len(s) / months:.2f} | "
                   f"projected 6-month trades {6 * len(s) / months:.0f}\n")
        per = pd.DataFrame({"raw": (d != 0).resample("MS").sum(), "trades": (s != 0).resample("MS").sum()}).fillna(0).astype(int)
        per.index = per.index.strftime("%Y-%m")
        out.append(per.T.to_string() + "\n")

    d_a, s_a = rows["A"]
    proj = 6 * len(s_a) / ((HOLDOUT_6 - START).days / 30.44)
    holdout = 6 if proj >= 100 else 12
    out.append(f"\n## Decision (pre-registered rule: projected 6m trades of A < 100 -> 12-month holdout)\n"
               f"projected {proj:.0f} -> holdout {holdout} months"
               + (f" ({HOLDOUT_12.date()} -> {END.date()})" if holdout == 12 else "")
               + ("; F needed (A short of sample)\n" if proj < 100 else "\n"))

    sig = d_a[d_a != 0]
    c = cost_r(h1).reindex(sig.index)
    tk = taker_share(h1, d_a).reindex(sig.index)
    tb = (tk <= 0.5).mean()
    out.append(f"\n## Filter block rates on raw A signals (dev, no P&L looked at)\n"
               f"cost > 0.25R: {(c > 0.25).mean():.1%} (median cost {c.median():.3f}R)\n"
               f"taker share <= 50%: {tb:.1%} -> {'run' if 0.10 <= tb <= 0.60 else 'drop'} config (gate 10-60%)\n")

    text = "".join(out)
    Path("reports").mkdir(exist_ok=True)
    Path("reports/phase0.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
