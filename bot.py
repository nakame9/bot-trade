"""End-to-end dry run: live Binance data -> the same rule code as the backtest -> Telegram message.
  python bot.py donchian Donchian 20/10 paper trading (PLAN.md section 16), appends to paper/journal.md
  python bot.py          Long/Short signal, rule L (h4d1_dev.py): failed its dev gates, labelled as unvalidated
  python bot.py weight   vol-targeting weight (voltarget.py, look #16): failed its dev gate, labelled as unvalidated
Default: print the message only. Sending needs --send plus TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in the environment."""
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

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


VN = pd.Timedelta(hours=7)  # Vietnam has no DST
HOLD = pd.Timedelta(days=14)


def trade_status(h1, start, side, sl, tp, now):
    """Where a rule L trade stands, from closed H1 bars since entry; a bar touching both SL and TP counts as SL."""
    # ponytail: H1 bars, not the backtest's M1 fill; switch to M1 if the status line must match the backtest exactly
    one = pd.Timedelta(hours=1)
    bars = h1[(h1.index >= start) & (h1.index + one <= min(now, start + HOLD))]
    for t, b in bars.iterrows():
        hit_sl = b.high >= sl if side == -1 else b.low <= sl
        hit_tp = b.low <= tp if side == -1 else b.high >= tp
        if hit_sl or hit_tp:
            return f"Trạng thái: {'❌ đã chạm SL' if hit_sl else '✅ đã chạm TP'} trong nến H1 {t + VN:%H:%M %d/%m} giờ VN\n"
    if now >= start + HOLD:
        return f"Trạng thái: ⌛ hết 14 ngày, đóng ở giá {bars.close.iloc[-1]:,.0f}\n"
    last = h1.close[h1.index + one <= now].iloc[-1]
    return f"Trạng thái: ⏳ còn mở, chưa chạm SL/TP; giá gần nhất {last:,.0f}\n"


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
    head = (f"Nến H4 đóng gần nhất: {last_t + H4 + VN:%H:%M %d/%m} giờ VN ({last_t + H4:%H:%M} UTC), giá {close:,.0f}\n"
            f"D1: giá {d1.close.iloc[-1]:,.0f} {'trên' if d1.close.iloc[-1] > e200 else 'dưới'} EMA200 ({e200:,.0f}) | "
            f"H4: giá {'trên' if close > e34 else 'dưới'} EMA34 ({e34:,.0f})\n")
    tail = (f"Kiểm định dev 2020-2025 (biến thể L): {L_DEV}. CHƯA QUA ngưỡng (cần >= +0.10R).\n"
            "⚠️ Tín hiệu mô phỏng từ quy tắc cố định, không phải khuyến nghị đầu tư.")

    def levels(t):
        side, px, risk = int(d.at[t]), h4.close.at[t], 2 * a.at[t]
        sl, tp = px - side * risk, px + side * 2 * risk
        age = (now - (t + H4)) / pd.Timedelta(hours=1)
        return (f"{'🟢 LONG' if side == 1 else '🔴 SHORT'} BTC/USDT perp, tín hiệu H4/D1 lúc {t + H4 + VN:%H:%M %d/%m} giờ VN "
                f"({t + H4:%H:%M} UTC), cách đây {age:.0f} giờ\n"
                f"Entry: ~{px:,.0f} (vào ở giá mở M1, 60 giây sau khi nến H4 đóng)\n"
                f"SL: {sl:,.0f} (2 x ATR H4 = {risk:,.0f})\n"
                f"TP: {tp:,.0f} (2R) | giữ tối đa 14 ngày\n"
                + trade_status(h1, t + H4, side, sl, tp, now))

    if d.iloc[-1] != 0:
        return "📣 TÍN HIỆU MỚI\n" + levels(last_t) + head + tail
    prev = d[d != 0]
    last = ("Tín hiệu gần nhất:\n" + levels(prev.index[-1])) if len(prev) else "Chưa có tín hiệu nào trong dữ liệu tải về.\n"
    return "⏸ Hiện không có tín hiệu (nến H4 vừa đóng không cắt EMA34 theo hướng D1).\n" + head + last + tail


PAPER_START = pd.Timestamp("2026-11-28", tz="UTC")  # registered in PLAN.md section 16; evaluation 2027-11-28
D_DEV = "37 lệnh, win 45.9%, +1.14R/lệnh, CAGR 35.2% vs 51.7%, max DD 42.0% vs 76.6% (mua giữ). TRƯỢT 2/5 ngưỡng."


def paper_message(m1, now):
    """Donchian 20/10 paper signal, state from donchian.status() = the backtest's simulate()."""
    from donchian import status
    st = status(m1, PAPER_START, now)
    head = "🧪 PAPER, Donchian 20/10, BTC/USDT spot, chỉ mua\n"
    tail = (f"Dev 2020-2025: {D_DEV}\n"
            "⚠️ Tín hiệu mô phỏng từ quy tắc cố định, không phải khuyến nghị đầu tư.")
    if not st["started"]:
        return head + f"Chạy giấy bắt đầu {PAPER_START:%d/%m/%Y}; chưa có nến D1 nào đóng trong kỳ.\n" + tail
    day = st["last_day"]
    if st["pos"]:
        p = st["pos"]
        body = (f"📌 ĐANG GIỮ từ {p['entry']:%d/%m %H:%M} UTC, giá vào {p['E']:,.0f}\n"
                f"Stop hôm nay: {p['stop']:,.0f} (nâng theo đáy 10 ngày, không có TP) | giá đóng {day:%d/%m}: {p['mark']:,.0f}\n")
    elif st["pending"]:
        body = (f"🟢 MUA (paper) tại giá mở 00:01 UTC {st['end']:%d/%m}: D1 {day:%d/%m} đóng {st['last_close']:,.0f} "
                f"trên đỉnh 20 ngày trước\nStop ban đầu = max(giá vào - 2 x ATR20; đáy 10 ngày)\n")
    else:
        body = (f"⏸ Đứng ngoài. Cần D1 đóng trên {st['hi20_next']:,.0f} (đỉnh 20 ngày) để có tín hiệu mua. "
                f"Giá đóng {day:%d/%m}: {st['last_close']:,.0f}\n")
    tr = st["trades"]
    if len(tr):
        t = tr.iloc[-1]
        body += f"Lệnh đóng gần nhất: {'lời' if t.pnl > 0 else 'lỗ'} {t.R:+.2f}R, bán {t.exit:%d/%m %H:%M} UTC giá {t.exit_px:,.0f}\n"
    body += (f"Kết quả paper từ {PAPER_START:%d/%m/%Y}: NAV {st['nav'].iloc[-1]:.4f} (mua giữ {st['bench'].iloc[-1]:.4f}), "
             f"{len(tr)} lệnh đóng\n")
    return head + body + tail


def journal(now, msg):
    """Append-only log: proves each signal was recorded before the simulated fill."""
    path = Path(__file__).parent / "paper" / "journal.md"
    path.parent.mkdir(exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(f"\n## run {now:%Y-%m-%d %H:%M:%S} UTC\n\n```\n{msg}\n```\n")


def send(text):
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        missing = [k for k, v in (("TELEGRAM_BOT_TOKEN", token), ("TELEGRAM_CHAT_ID", chat)) if not v]
        sys.exit(f"[telegram] chưa gửi: thiếu {', '.join(missing)}. Sau khi setx, hãy mở cửa sổ PowerShell MỚI "
                 f"(hoặc đặt tạm: $env:TELEGRAM_CHAT_ID = \"...\").")
    data = urllib.parse.urlencode({"chat_id": chat, "text": text}).encode()
    with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data=data, timeout=30) as r:
        return json.load(r)["ok"]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows console defaults to cp1252
    now = pd.Timestamp.now(tz="UTC")
    t0 = time.time()
    if "donchian" in sys.argv:  # paper trading, PLAN.md section 16
        from data import SPOT_API, fetch, load
        fetch(interval="1m", start=(PAPER_START - pd.Timedelta(days=40)).strftime("%Y-%m-%d"), api=SPOT_API, limit=1000, prefix="spot_live_",
              keep=["open_time", "open", "high", "low", "close"])
        m1 = load(interval="1m", prefix="spot_live_")
        msg = paper_message(m1, now)
        print(f"[data] {len(m1)} spot M1 bars, last {m1.index[-1]}, updated in {time.time() - t0:.1f}s\n")
        journal(now, msg)
    elif "weight" in sys.argv:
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
