"""Exit search on the bot's daily rule (BTC dev) and a blind test of the pick on symbols never used (ETH, SOL, BNB).
Protocol: reports/blind_registration.md (locked before the blind data is read). Entry is the bot's (#28: side of the
H4 0-10 score at 09:30 VN, limit at that price for 60 min), so every variant trades the same days as the bot.
  python blind_test.py check   self-check
  python blind_test.py search  BTC dev grid -> reports/blind_search_btc.md (in-sample)
  python blind_test.py blind   once: bot vs pick on ETH/SOL/BNB -> reports/blind_test.md"""
import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import daily_backtest as db
import data
import look28
import signals as sg
from backtest import DEV0, DEV1

GRID = list(itertools.product((1.0, 1.5, 2.0), (1.0, 1.5, 2.0, 3.0), (False, True)))  # SL ATR, TP R, breakeven at +1R
BOT = (1.5, 1.5, False)
BLIND = ("ETHUSDT", "SOLUSDT", "BNBUSDT")
REG = Path("reports/blind_registration.md")
SEARCH, OUT = Path("reports/blind_search_btc.md"), Path("reports/blind_test.md")


def exit_of(o, hi, lo, c, d, p, sl, tp, be):
    """Minutes from the fill minute (index 0) to the 23:30 close. Fill minute: SL only. SL first when SL and TP share a
    minute; a gap through SL fills at the open. be: after a minute (not the fill minute) trades to +1R before any exit,
    the stop moves to the entry from the next minute. Returns (minute, price, reason)."""
    n = len(c)
    up = d == 1
    hit_sl = lo <= sl if up else hi >= sl
    hit_tp = hi >= tp if up else lo <= tp
    hit_tp[0] = False
    k_sl = hit_sl.argmax() if hit_sl.any() else n
    k_tp = hit_tp.argmax() if hit_tp.any() else n
    stop = sl
    if be:
        lvl = p + d * abs(p - sl)
        hit_be = hi >= lvl if up else lo <= lvl
        hit_be[0] = False
        k_be = hit_be.argmax() if hit_be.any() else n
        if k_be < min(k_sl, k_tp):
            h2 = lo[k_be + 1:] <= p if up else hi[k_be + 1:] >= p
            k_sl, stop = (k_be + 1 + h2.argmax() if h2.any() else n), p
    if k_sl < n and k_sl <= k_tp:
        return k_sl, (min(stop, o[k_sl]) if up else max(stop, o[k_sl])), "SL" if stop == sl else "BE"
    if k_tp < n:
        return k_tp, tp, "TP"
    return n - 1, c[n - 1], "time"


def trades(h1, m1, fund, sl_atr, tp_r, be, k=1.0, start=DEV0, end=DEV1, caller=None):
    """The bot's daily limit rule with the given exit (look28.limit_trades with SL/TP/breakeven as parameters).
    caller: optional f -> side Series replacing signals.call (used by ema_test.py)."""
    f = sg.features(h1, fund, look28.TF)
    side = sg.call(f)[0] if caller is None else caller(f)
    close_t = f.index + pd.Timedelta(look28.TF)
    mt, o, hi, lo, c = m1.index.values, *(m1[x].to_numpy() for x in ("open", "high", "low", "close"))
    ft, fr = fund.index.values, fund.to_numpy()
    maker, taker, slip = k * look28.MAKER, k * look28.TAKER, k * look28.SLIP
    out = []
    for day in pd.date_range(start, end - pd.Timedelta(days=1), freq="D", tz="UTC"):
        t_dec = day + db.DECIDE
        i = close_t.searchsorted(t_dec, "right") - 1
        if i < 0 or not np.isfinite(f.d1_ema200.iloc[i]) or not np.isfinite(f.atr.iloc[i]):
            continue
        s = np.searchsorted(mt, (t_dec + pd.Timedelta(minutes=1)).to_datetime64())
        e = np.searchsorted(mt, (day + db.CLOSE).to_datetime64())
        if s >= len(mt) or e - s != int((db.CLOSE - db.DECIDE) / pd.Timedelta(minutes=1)) - 1:
            continue
        d, risk, p = int(side.iloc[i]), sl_atr * f.atr.iloc[i], o[s]
        if d == 0:
            continue
        through = lo[s:s + look28.VALID] < p if d == 1 else hi[s:s + look28.VALID] > p
        if not through.any():
            out.append({"day": day, "filled": False, "R": 0.0})
            continue
        j = s + through.argmax()
        q, px, why = exit_of(o[j:e], hi[j:e], lo[j:e], c[j:e], d, p, p - d * risk, p + d * tp_r * risk, be)
        fee = maker if why == "TP" else taker
        if why != "TP":
            px *= 1 - d * slip
        t_in, t_out = mt[j], mt[j + q] + np.timedelta64(1, "m")
        fund_paid = fr[(ft > t_in) & (ft <= t_out)].sum() * p
        out.append({"day": day, "filled": True, "why": why,
                    "R": (d * (px - p) - maker * p - fee * px - d * fund_paid) / risk})
    return pd.DataFrame(out)


def stats(lt, lt2):
    fl = lt[lt.filled]
    r = fl.R
    eq = r.cumsum()
    edges = pd.date_range(DEV0, DEV1, periods=6)
    win = [fl[(fl.day >= a) & (fl.day < b)].R.sum() for a, b in zip(edges[:-1], edges[1:])]
    return {"n": len(r), "exp": r.mean(), "exp2": lt2[lt2.filled].R.mean(), "win": (r > 0).mean(),
            "dd": (eq.cummax().clip(lower=0) - eq).max(), "total": r.sum(), "up": sum(w > 0 for w in win),
            "tp": (fl.why == "TP").mean()}


def row(name, m):
    return (f"| {name} | {m['n']} | {m['win']:.1%} | {m['tp']:.0%} | {m['exp']:+.3f}R | {m['exp2']:+.3f}R | "
            f"{m['dd']:.1f}R | {m['total']:+.1f}R | {m['up']}/5 |")


HEAD = ["| exit (SL ATR, TP R, breakeven) | filled | win | TP share | expectancy | 2x costs | max DD | total | windows up |",
        "|---|---|---|---|---|---|---|---|---|"]


def load(symbol):
    h1 = data.load(symbol).loc[:DEV1 - pd.Timedelta(hours=1)]
    m1 = data.load(symbol, "1m").loc[:DEV1 - pd.Timedelta(minutes=1)]
    fund = data.load_funding(symbol).loc[:DEV1 - pd.Timedelta(seconds=1)]
    return h1, m1, fund


def search():
    h1, m1, fund = load("BTCUSDT")
    res = {g: stats(trades(h1, m1, fund, *g), trades(h1, m1, fund, *g, k=2.0)) for g in GRID}
    pick = max(GRID, key=lambda g: (res[g]["exp"], -res[g]["dd"]))
    lines = ["# Exit search on the bot's daily rule, BTCUSDT dev (in-sample)", "",
             f"Protocol: {REG}. {len(GRID)} exits, same entries as the bot. The best of {len(GRID)} on the same data is "
             "optimistic by construction; the blind test is the real check.", ""] + HEAD
    lines += [row(f"{g}{' (bot)' if g == BOT else ''}{' (pick)' if g == pick else ''}", res[g]) for g in GRID]
    lines += ["", f"Pick (highest expectancy, then lower DD): {pick}."]
    SEARCH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def blind():
    if "Status: LOCKED" not in REG.read_text(encoding="utf-8"):
        sys.exit(f"{REG} is not locked")
    if OUT.exists():
        sys.exit(f"{OUT} exists: the blind test was run once")
    txt = SEARCH.read_text(encoding="utf-8")
    pick = eval(txt.split("Pick (highest expectancy, then lower DD): ")[1].split(".\n")[0])  # our own file, a tuple
    lines = ["# Blind test: the bot's daily rule and the BTC-picked exit on ETH, SOL, BNB (run once)", "",
             f"Protocol: {REG}. Pick from {SEARCH}: {pick}. Bot exit: {BOT}. Same dev dates as BTC "
             f"[{DEV0.date()}, {DEV1.date()}); a symbol starts when its D1 EMA200 exists.", ""] + HEAD
    pooled = {BOT: [], pick: []}
    for sym in BLIND:
        h1, m1, fund = load(sym)
        for g in (BOT, pick):
            lt, lt2 = trades(h1, m1, fund, *g), trades(h1, m1, fund, *g, k=2.0)
            pooled[g].append(lt[lt.filled].R)
            lines.append(row(f"{sym} {g}{' (bot)' if g == BOT else ' (pick)'}", stats(lt, lt2)))
    pb, pp = (pd.concat(pooled[g]) for g in (BOT, pick))
    ok = pp.mean() > 0 and pp.mean() > pb.mean()
    lines += ["", f"Pooled: bot {pb.mean():+.3f}R over {len(pb)}; pick {pp.mean():+.3f}R over {len(pp)}.", "",
              f"**Result: {'PASS' if ok else 'FAIL'}** (pass = pooled pick expectancy > 0 and > the bot's)."]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def check():
    # long at 100, SL 99, TP 102; minute 1 reaches +1R (101) -> stop to 100; minute 2 drops to 99.5 -> exit at 100 (BE)
    o, hi, lo, c = (np.array(v, float) for v in ([100, 100, 100.5, 100], [100.2, 101.2, 100.6, 100.1],
                                                 [99.8, 100.4, 99.5, 99.9], [100, 101, 99.6, 100]))
    assert exit_of(o, hi, lo, c, 1, 100, 99, 102, True) == (2, 100, "BE")
    assert exit_of(o, hi, lo, c, 1, 100, 99, 102, False) == (3, 100, "time")
    # fill minute touches TP: not counted; SL first when both in one minute
    hi2, lo2 = np.array([102.5, 102.5, 100, 100]), np.array([99.9, 98.5, 100, 100])
    assert exit_of(o, hi2, lo2, c, 1, 100, 99, 102, False) == (1, 99, "SL")
    # short mirror with breakeven: +1R is 99 for a short at 100 (SL 101)
    assert exit_of(o, 200 - lo, 200 - hi, c, -1, 100, 101, 98, True)[2] == "BE"
    print("blind_test check ok")


if __name__ == "__main__":
    {"check": check, "search": search, "blind": blind}[sys.argv[1] if len(sys.argv) > 1 else "check"]()
