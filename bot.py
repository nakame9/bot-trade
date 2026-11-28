"""End-to-end dry run: live Binance data -> the same rule code as the backtest -> Telegram message.
  python bot.py          Long/Short signal, rule L (h4d1_dev.py): failed its dev gates, labelled as unvalidated
  python bot.py weight   vol-targeting weight (voltarget.py, look #16): failed its dev gate, labelled as unvalidated
Default: print the message only. Sending needs --send plus TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in the environment."""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd

from carry import SPOT, klines
from voltarget import TARGET, WINDOW, monday_weights

# from reports/voltarget_dev.md (dev 2020-06-01 -> 2025-11-27), static benchmark = 0.62 BTC
DEV = {"cagr": "34.6% vs 32.9%", "dd": "54.6% vs 57.3%", "sharpe": "1.04 vs 0.97"}


def latest_daily(days=60):
    now = pd.Timestamp.now(tz="UTC")
    d1 = klines(SPOT, "BTCUSDT", "1d", now.normalize() - pd.Timedelta(days=days), now, 86_400_000)
    return d1[d1.index + pd.Timedelta(days=1) <= now]  # closed days only


def build_message(d1, now):
    this_monday = now.normalize() - pd.Timedelta(days=now.dayofweek)
    d = d1.copy()
    if this_monday not in d.index:  # Monday's bar still open: its weight only needs closes through Saturday
        d.loc[this_monday] = [np.nan] * len(d.columns)
    w = monday_weights(d.sort_index(), this_monday, this_monday + pd.Timedelta(days=1))
    weight = float(w.iloc[0])
    r = np.log(d1.close / d1.close.shift())
    sigma = r[r.index <= this_monday - pd.Timedelta(days=2)].dropna().iloc[-WINDOW:].std(ddof=1) * np.sqrt(365)
    last = d1.index[-1]
    return (
        "⚠️ THỬ NGHIỆM, CHƯA QUA KIỂM ĐỊNH (look #16 trượt ngưỡng drawdown)\n"
        f"📊 BTC/USDT, tỷ trọng tuần {this_monday:%d/%m/%Y}\n"
        f"Biến động 30 ngày (đến hết thứ Bảy): {sigma:.1%}/năm\n"
        f"Tỷ trọng BTC mục tiêu: {weight:.0%}, USDT: {1 - weight:.0%}\n"
        f"Quy tắc: min(1; {TARGET:.0%} / biến động), cân bằng mỗi thứ Hai lúc mở cửa D1 (UTC)\n"
        f"Giá đóng D1 gần nhất ({last:%d/%m}): {d1.close.iloc[-1]:,.0f} USDT\n"
        f"Kiểm định dev 2020-2025, so với giữ cố định 62% BTC: CAGR {DEV['cagr']}, max DD {DEV['dd']}, Sharpe {DEV['sharpe']}\n"
        "Tín hiệu mô phỏng từ quy tắc cố định, không phải khuyến nghị đầu tư."
    )


# from reports/h4d1_dev.md, variant L (dev 2020-05-28 -> 2025-11-28): failed its gates
L_DEV = "213 lệnh, win 38.0%, kỳ vọng +0.036R/lệnh, PF 1.06, nhân đôi phí -0.011R"


def signal_message(h1, now):
    """Rule L (h4d1_dev.py): D1 close vs EMA200 + H4 close crossing EMA34; SL 2 x ATR(14) H4, TP 2R, hold <= 14 days."""
    from core import H4, atr, ema_sma, resample_full, signals_h4d1
    h4, d = signals_h4d1(h1)
    h4 = h4[h4.index + H4 <= now]  # closed H4 bars only
    d = d.reindex(h4.index)
    a = atr(h4)
    d1 = resample_full(h1, "1D", 24)
    e200, e34 = ema_sma(d1.close, 200).iloc[-1], ema_sma(h4.close, 34).iloc[-1]
    last_t, close = h4.index[-1], h4.close.iloc[-1]
    head = (f"Nến H4 đóng gần nhất: {last_t + H4:%d/%m %H:%M} UTC, giá {close:,.0f}\n"
            f"D1: giá {d1.close.iloc[-1]:,.0f} {'trên' if d1.close.iloc[-1] > e200 else 'dưới'} EMA200 ({e200:,.0f}) | "
            f"H4: giá {'trên' if close > e34 else 'dưới'} EMA34 ({e34:,.0f})\n")
    tail = (f"Kiểm định dev 2020-2025 (biến thể L): {L_DEV}. CHƯA QUA ngưỡng (cần >= +0.10R).\n"
            "⚠️ Tín hiệu mô phỏng từ quy tắc cố định, không phải khuyến nghị đầu tư.")

    def levels(t):
        side, px, risk = int(d.at[t]), h4.close.at[t], 2 * a.at[t]
        sl, tp = px - side * risk, px + side * 2 * risk
        return (f"{'🟢 LONG' if side == 1 else '🔴 SHORT'} BTC/USDT perp, tín hiệu H4/D1 lúc {t + H4:%d/%m %H:%M} UTC\n"
                f"Entry: ~{px:,.0f} (vào ở giá mở M1, 60 giây sau khi nến H4 đóng)\n"
                f"SL: {sl:,.0f} (2 x ATR H4 = {risk:,.0f})\n"
                f"TP: {tp:,.0f} (2R) | giữ tối đa 14 ngày\n")

    if d.iloc[-1] != 0:
        return "📣 TÍN HIỆU MỚI\n" + levels(last_t) + head + tail
    prev = d[d != 0]
    last = ("Tín hiệu gần nhất:\n" + levels(prev.index[-1])) if len(prev) else "Chưa có tín hiệu nào trong dữ liệu tải về.\n"
    return "⏸ Hiện không có tín hiệu (nến H4 vừa đóng không cắt EMA34 theo hướng D1).\n" + head + last + tail


def send(text):
    token, chat = os.environ["TELEGRAM_BOT_TOKEN"], os.environ["TELEGRAM_CHAT_ID"]
    data = urllib.parse.urlencode({"chat_id": chat, "text": text}).encode()
    with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data=data, timeout=30) as r:
        return json.load(r)["ok"]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows console defaults to cp1252
    now = pd.Timestamp.now(tz="UTC")
    t0 = time.time()
    if "weight" in sys.argv:
        d1 = latest_daily()
        msg = build_message(d1, now)
        print(f"[data] {len(d1)} closed D1 bars, last {d1.index[-1].date()}, fetched in {time.time() - t0:.1f}s\n")
    else:  # default: Long/Short signal, rule L
        from data import fetch, load
        fetch()  # append newly closed H1 bars to data/BTCUSDT_1h.csv
        h1 = load()  # full history since 2019, so EMA seeds match the backtest exactly
        msg = signal_message(h1, now)
        print(f"[data] {len(h1)} H1 bars, last {h1.index[-1]}, updated in {time.time() - t0:.1f}s\n")
    print(msg)
    if "--send" in sys.argv:
        print("\n[telegram] sent:", send(msg))
