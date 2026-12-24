"""User request 2026-12-14: add an EMA component to the 0-10 score of the daily signal, test before it goes in the bot.
Component (as look #32, signals.points2, fixed before this run): on the H4 bars of the score, EMA 34/50/89/200 stacked
in the side's direction -> 2 points; else close beyond EMA200 on that side -> 1; else 0. Score 0-12, side = higher score
(tie: D1 trend), the rest of the bot's rule unchanged (limit 09:30 VN, SL 2.0 ATR H4, TP 1.5R, close 23:30 VN).
Run on BTC dev and on ETH/SOL/BNB (used once before, for the exit test only). In the bot only if it does not do worse.
  python ema_test.py  ->  reports/ema_test.md"""
from pathlib import Path

import numpy as np
import pandas as pd

import blind_test as bt
import core
import signals as sg

EMAS = (34, 50, 89, 200)
EXIT = (2.0, 1.5, False)  # the bot's exit since 2026-12-08


def ema_points(f, d):
    e = {n: core.ema(f.close, n).where(np.arange(len(f)) >= n - 1) for n in EMAS}
    stack = (e[34] - e[50]) * d > 0
    for a, b in ((50, 89), (89, 200)):
        stack &= (e[a] - e[b]) * d > 0
    return pd.Series(np.where(stack, 2, np.where((f.close - e[200]) * d > 0, 1, 0)), index=f.index)


def call_ema(f):
    sl_ = sg.points(f, 1).sum(axis=1) + ema_points(f, 1)
    ss = sg.points(f, -1).sum(axis=1) + ema_points(f, -1)
    trend = np.sign(f.d1_close - f.d1_ema200).fillna(1).replace(0, 1)
    return pd.Series(np.where(sl_ > ss, 1, np.where(ss > sl_, -1, trend)), index=f.index).astype(int)


def check():
    idx = pd.date_range("2024", periods=300, freq="4h", tz="UTC")
    up = pd.DataFrame({"close": np.linspace(100, 200, 300)}, index=idx)
    assert ema_points(up, 1).iloc[-1] == 2 and ema_points(up, -1).iloc[-1] == 0
    assert ema_points(up, 1).iloc[:199].max() == 0  # no points before EMA200 exists
    down = up.iloc[::-1].set_axis(idx)
    assert ema_points(down, -1).iloc[-1] == 2


def main():
    check()
    lines = ["# EMA component in the daily score: test (user request 2026-12-14)", "",
             "Rule and component: ema_test.py docstring. Same entries/exits as the bot; only the side can change. "
             "BTC is in-sample (the score was built there); ETH/SOL/BNB were used once before, for the exit test.", ""]
    lines += bt.HEAD
    pooled = {"bot": [], "ema": []}
    changed = []
    for sym in ("BTCUSDT", *bt.BLIND):
        h1, m1, fund = bt.load(sym)
        for tag, caller in (("bot", None), ("ema", call_ema)):
            lt = bt.trades(h1, m1, fund, *EXIT, caller=caller)
            lt2 = bt.trades(h1, m1, fund, *EXIT, k=2.0, caller=caller)
            if sym != "BTCUSDT":
                pooled[tag].append(lt[lt.filled].R)
            lines.append(bt.row(f"{sym} {'bot score 0-10' if tag == 'bot' else '+ EMA (0-12)'}", bt.stats(lt, lt2)))
        f = sg.features(h1, fund, "4h")
        changed.append(f"{sym} {(sg.call(f)[0] != call_ema(f)).mean():.0%}")
    pb, pe = (pd.concat(pooled[k]) for k in ("bot", "ema"))
    lines += ["", f"Share of H4 bars where the EMA point changes the side: {', '.join(changed)}.",
              f"ETH/SOL/BNB pooled: bot {pb.mean():+.3f}R, + EMA {pe.mean():+.3f}R over {len(pe)} trades.", ""]
    Path("reports/ema_test.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
