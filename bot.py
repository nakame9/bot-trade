"""Telegram signal bot, BTCUSDT perp (signals.py). Paper only: it sends signals and tracks them to TP/SL/time exit, no orders.
Needs TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in the environment.
  python bot.py test        send one sample message
  python bot.py tick        one check of the H1/H4 signals (every minute)
  python bot.py cron        daily DAILY_AT signal + its tracking (GitHub Actions, .github/workflows/signal.yml)
  python bot.py loop        H1/H4 signals every minute and answer /btc (the daily signal runs in cron)
  python bot.py status      print what /btc would answer"""
import json
import os
import sqlite3
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import pandas as pd

import core
import data
import signals as sg

SYMBOL = "BTCUSDT"
TFS = {"1h": 24 * 60, "4h": 72 * 60}  # timeframe -> max hold (minutes), same as backtest.py
DAILY_AT = "09:30"  # VN time of the automatic daily signal; sent within the following hour
RISK_PCT = 0.5  # ponytail: shown in the message only; position sizing is the reader's job
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "signals.db")
VN = pd.Timedelta(hours=7)
SPOT_API = "https://data-api.binance.vision/api/v3"
STATE_URL = "https://raw.githubusercontent.com/nakame9/bot-trade/bot-state/signals.db"
SPOT = False  # set by market() when the futures API is blocked
NAMES = {"trend_d1": "Xu hướng D1", "trend_h4": "Xu hướng H4", "room": "Key level", "momentum": "Động lượng",
         "volume": "Khối lượng", "flow": "Dòng tiền (taker)"}


def fmt(x):
    return f"{x:,.1f}"


def reasons(side, r):
    """One line per component: ✅/⬜ + the actual values."""
    up = side == 1
    lvl = r.swing_high if up else r.swing_low
    txt = {"trend_d1": f"D1 đóng {fmt(r.d1_close)} {'>' if r.d1_close > r.d1_ema200 else '<'} EMA200 {fmt(r.d1_ema200)}",
           "trend_h4": f"EMA50 H4 {'dốc lên' if r.h4_slope > 0 else 'dốc xuống'}",
           "room": f"swing H4 {fmt(lvl)} {'không chặn' if r.room else 'chặn'} trước TP",
           "momentum": f"RSI14 {r.rsi:.0f}",
           "volume": f"{r.vol_x:.1f}× TB20",
           "flow": f"taker buy {r.taker:.0%}"}
    return [f"{'✅' if r[k] else '⬜'} {NAMES[k]}: {v}" for k, v in txt.items()]


def message(sig):
    """sig: dict with tf, side, entry, sl, tp, score, grade, row (features + component flags), time (bar close, UTC)."""
    side, r = sig["side"], sig["row"]
    lvl = r.pd_high if side == 1 else r.pd_low
    head = f"{'🟢 LONG' if side == 1 else '🔴 SHORT'} {SYMBOL} Perp · {sig['tf'].upper()} · Hạng {sig['grade']} ({sig['score']}/6)"
    return "\n".join([
        f"[PAPER] {head}",
        f"Entry: {fmt(sig['entry'])}",
        f"SL: {fmt(sig['sl'])}",
        f"TP: {fmt(sig['tp'])}  (R:R 1:{sg.TP_R:g})",
        "",
        f"Kích hoạt: nến {sig['tf'].upper()} đóng {fmt(r.close)} {'vượt đỉnh' if side == 1 else 'thủng đáy'} hôm trước {fmt(lvl)}",
        *reasons(side, r),
        f"Bộ lọc: ATR {r.atr_rel:.1f}× trung vị, funding {r.funding:+.4%}",
        "",
        f"Rủi ro gợi ý {RISK_PCT}% vốn · SL {sg.SL_ATR:g} ATR · giữ tối đa {TFS[sig['tf']] // 60}h",
        f"{(sig['time'] + VN):%d/%m %H:%M} giờ VN · chưa kiểm định holdout, không phải lời khuyên đầu tư",
    ])


def result_message(row, exit_px, R, why):
    return (f"{'✅' if R > 0 else '❌'} Đóng #{row['id']} {'LONG' if row['side'] == 1 else 'SHORT'} {SYMBOL} {row['tf'].upper()}: "
            f"{why} tại {fmt(exit_px)} ({R:+.2f}R)")


def send(text):
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        missing = [k for k, v in (("TELEGRAM_BOT_TOKEN", token), ("TELEGRAM_CHAT_ID", chat)) if not v]
        sys.exit(f"[telegram] chưa gửi: thiếu {', '.join(missing)}. Sau khi setx, hãy mở cửa sổ PowerShell MỚI "
                 f"(hoặc đặt tạm: $env:TELEGRAM_CHAT_ID = \"...\").")
    body = urllib.parse.urlencode({"chat_id": chat, "text": text}).encode()
    with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data=body, timeout=30) as r:
        return json.load(r)["ok"]


def updates(offset, timeout):
    """Telegram long poll: new updates after `offset` (waits up to `timeout` s)."""
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    q = urllib.parse.urlencode({"offset": offset, "timeout": timeout, "allowed_updates": '["message"]'})
    with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/getUpdates?{q}", timeout=timeout + 10) as r:
        return json.load(r)["result"]


def is_btc(update, chat, now_s):
    """True for a fresh /btc (or /btc@BotName) from the owner chat; other chats are ignored (only the owner gets answers)."""
    m = update.get("message") or {}
    words = (m.get("text") or "").split()
    return (bool(words) and words[0].split("@")[0].lower() == "/btc" and str(m.get("chat", {}).get("id")) == str(chat)
            and now_s - m.get("date", 0) < 120)  # skip stale commands queued while the bot was off


def streaks(rs):
    """Win/loss streaks of closed trades in time order (win = R > 0): current, longest win, longest loss, counts."""
    n, best_w, best_l = 0, 0, 0  # n > 0: current win streak, n < 0: current loss streak
    for r in rs:
        if r > 0:
            n = n + 1 if n > 0 else 1
        else:
            n = n - 1 if n < 0 else -1
        best_w, best_l = max(best_w, n), max(best_l, -n)
    wins = sum(r > 0 for r in rs)
    return {"current": n, "max_win": best_w, "max_loss": best_l, "wins": wins, "losses": len(rs) - wins}


def streak_text(con):
    rs = [r["R"] for r in con.execute("select R from daily where status='closed' order by id")]
    if not rs:
        return f"📈 Chuỗi: chưa có lệnh {DAILY_AT} nào đóng"
    s = streaks(rs)
    cur = f"thắng {s['current']}" if s["current"] > 0 else f"thua {-s['current']}"
    return (f"📈 Chuỗi hiện tại: {cur} · dài nhất: thắng {s['max_win']} / thua {s['max_loss']} · "
            f"tổng {s['wins']}W-{s['losses']}L ({s['wins'] / len(rs):.0%}) · {sum(rs):+.2f}R")


def remote_streak():
    """Streak line from the state that GitHub Actions keeps on the bot-state branch (the daily signal runs there)."""
    import tempfile
    try:
        with urllib.request.urlopen(STATE_URL, timeout=15) as r, tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            f.write(r.read())
        con = sqlite3.connect(f.name)
        con.row_factory = sqlite3.Row
        try:
            return streak_text(con)
        finally:
            con.close()
            os.unlink(f.name)
    except (OSError, sqlite3.Error):
        return None


def make_call(now):
    """Always one trade: side with the higher 0-10 score on the last closed H1 bar, entry at the live price.
    Returns (message lines, trade dict)."""
    px = float(market(f"ticker/price?symbol={SYMBOL}")["price"])
    h1, fund = klines("1h", 5500), funding_now()
    f = sg.features(h1, fund)
    side, score, pts, s_long, s_short = sg.call(f)
    r, d, s, p = f.iloc[-1], int(side.iloc[-1]), int(score.iloc[-1]), pts.iloc[-1]
    risk = sg.SL_ATR * r.atr
    sl, tp = px - d * risk, px + d * sg.TP_R * risk
    up = d == 1
    lvl = r.pd_high if up else r.pd_low
    txt = {"trend_d1": f"Xu hướng D1: đóng {fmt(r.d1_close)} {'>' if r.d1_close > r.d1_ema200 else '<'} EMA200 {fmt(r.d1_ema200)}",
           "trend_h4": f"Xu hướng H4: EMA50 {'dốc lên' if r.h4_slope > 0 else 'dốc xuống'}",
           "level": f"Key level: {'đỉnh' if up else 'đáy'} hôm trước {fmt(lvl)}",
           "room": f"Khoảng trống tới TP: swing H4 {fmt(r.swing_high if up else r.swing_low)}",
           "momentum": f"Động lượng: RSI14 {r.rsi:.0f}",
           "volume": f"Khối lượng: {r.vol_x:.1f}× TB20",
           "flow": f"Dòng tiền: taker buy {r.taker:.0%}"}
    bar = "█" * s + "░" * (10 - s)
    out = [f"{'🟢 LONG' if up else '🔴 SHORT'} {SYMBOL} {'Spot (futures bị chặn)' if SPOT else 'Perp'} · Điểm {s}/10",
           f"{bar}  (chiều ngược lại: {int(s_short.iloc[-1] if up else s_long.iloc[-1])}/10)",
           f"Entry: {fmt(px)} (giá hiện tại)",
           f"SL: {fmt(sl)}",
           f"TP: {fmt(tp)}  (R:R 1:{sg.TP_R:g})",
           "",
           *[f"{'✅' if p[k] == sg.POINTS[k] else '🟡' if p[k] else '⬜'} {p[k]}/{sg.POINTS[k]} · {v}" for k, v in txt.items()],
           f"Bộ lọc: ATR {r.atr_rel:.1f}× trung vị, funding {fund.iloc[-1]:+.4%}",
           "",
           f"SL {sg.SL_ATR:g} ATR H1 · giữ tối đa 24h · rủi ro gợi ý {RISK_PCT}% vốn",
           f"{(now + VN):%d/%m %H:%M} giờ VN · nến H1 đóng {(f.index[-1] + pd.Timedelta(hours=1) + VN):%H:%M}"]
    return out, {"side": d, "score": s, "entry": px, "sl": sl, "tp": tp, "risk": risk}


def status(now=None):
    """Answer to /btc. Each call is logged in the `call` table so its outcome can be checked later."""
    now = now or pd.Timestamp.now(tz="UTC")
    out, c = make_call(now)
    con = db()
    con.execute("insert into call (time, side, score, entry, sl, tp) values (?,?,?,?,?,?)",
                (str(now), c["side"], c["score"], c["entry"], c["sl"], c["tp"]))
    con.commit()
    out.append(remote_streak() or streak_text(con))
    for row in con.execute("select * from sig where status='open'").fetchall():
        R = row["side"] * (px - row["entry"]) / row["risk"]
        out.append(f"Tín hiệu tự động đang mở #{row['id']} {row['tf'].upper()} {'LONG' if row['side'] == 1 else 'SHORT'}: {R:+.2f}R")
    con.close()
    out.append("⚠️ Điểm số chưa kiểm định · không phải lời khuyên đầu tư")
    return "\n".join(out)


def klines(interval, n, end_ms=None):
    """Last n CLOSED klines from Binance futures REST, oldest first."""
    rows, end = [], end_ms or int(time.time() * 1000)
    while len(rows) < n:
        batch = market(f"klines?symbol={SYMBOL}&interval={interval}&endTime={end - 1}&limit=1000")
        batch = [b for b in batch if b[6] < end]  # closed only
        if not batch:
            break
        rows = batch + rows
        end = batch[0][0]
    df = pd.DataFrame(rows[-n:], columns=data.COLS)
    df.index = pd.to_datetime(df.open_time, unit="ms", utc=True)
    return df[["open", "high", "low", "close", "volume", "taker_buy_base"]].astype(float)


def market(path):
    """Binance futures REST; if it answers 451/403 (blocked location, e.g. US cloud runners such as GitHub Actions),
    switch for the rest of the process to Binance spot public data (data-api.binance.vision, same kline format)."""
    global SPOT
    if not SPOT:
        try:
            with urllib.request.urlopen(f"{data.API}/{path}", timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code not in (403, 451):
                raise
            SPOT = True
            print(f"[market] futures API {e.code}: using spot data", file=sys.stderr)
    return data._get(f"{SPOT_API}/{path}")


def funding_now():
    if SPOT:  # ponytail: no funding on the spot fallback; the funding filter sees 0
        return pd.Series([0.0], index=[pd.Timestamp.now(tz="UTC").floor("h")])
    f = market(f"fundingRate?symbol={SYMBOL}&limit=10")
    return pd.Series([float(x["fundingRate"]) for x in f], index=pd.to_datetime([x["fundingTime"] for x in f], unit="ms", utc=True))


def exit_check(m1, side, sl, tp, deadline):
    """First exit in closed M1 bars: SL wins a minute that hits both, gaps through SL fill at the open (as core.outcomes).
    Returns (time, price, why) or None if still open."""
    # ponytail: mirrors core.outcomes' exit rule for one trade; keep both in step (test_bot checks they agree)
    for t, b in m1.iterrows():
        if t >= deadline:
            return t, m1.close[m1.index < deadline].iloc[-1], "hết giờ"
        if (b.low <= sl) if side == 1 else (b.high >= sl):
            return t, (min(sl, b.open) if side == 1 else max(sl, b.open)), "SL"
        if (b.high >= tp) if side == 1 else (b.low <= tp):
            return t, tp, "TP"
    return None


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("""create table if not exists sig (id integer primary key, tf text, bar text, side int, entry real, sl real,
                   tp real, risk real, score int, status text, exit_time text, exit_px real, R real, unique (tf, bar))""")
    con.execute("create table if not exists call (id integer primary key, time text, side int, score int, entry real, sl real, tp real)")
    con.execute("""create table if not exists daily (id integer primary key, day text unique, time text, side int, score int,
                   entry real, sl real, tp real, risk real, status text, exit_time text, exit_px real, R real)""")
    return con


def daily(con, now):
    """DAILY_AT to DAILY_AT + 59 min (VN): one /btc-style call per VN day, sent and stored for tracking (bot off all that hour: day skipped)."""
    vn = now + VN
    t0 = vn.normalize() + pd.Timedelta(DAILY_AT + ":00")
    if not t0 <= vn < t0 + pd.Timedelta(hours=1) or con.execute("select 1 from daily where day=?", (str(vn.date()),)).fetchone():
        return
    out, c = make_call(now)
    con.execute("insert into daily (day, time, side, score, entry, sl, tp, risk, status) values (?,?,?,?,?,?,?,?,'open')",
                (str(vn.date()), str(now), c["side"], c["score"], c["entry"], c["sl"], c["tp"], c["risk"]))
    con.commit()
    send("\n".join([f"⏰ SIGNAL {DAILY_AT} HẰNG NGÀY", *out, streak_text(con),
                    "⚠️ Điểm số chưa kiểm định · không phải lời khuyên đầu tư"]))


def track(con, now, table):
    """Close open trades of `table` at TP/SL/time exit on closed M1 bars and send the result (with streaks for daily)."""
    for row in con.execute(f"select * from {table} where status='open'").fetchall():
        if table == "sig":
            start, hold = pd.Timestamp(row["bar"]) + pd.Timedelta(row["tf"]) + pd.Timedelta(minutes=1), TFS[row["tf"]]
        else:  # entry at the live price when sent: track from the next full minute
            start, hold = pd.Timestamp(row["time"]).floor("min") + pd.Timedelta(minutes=1), 24 * 60
        deadline = start + pd.Timedelta(minutes=hold)
        n = min(int((now - start) / pd.Timedelta(minutes=1)) + 1, hold + 1)
        hit = exit_check(klines("1m", n).loc[start:], row["side"], row["sl"], row["tp"], deadline) if n > 0 else None
        if not hit:
            continue
        t, px, why = hit
        R = row["side"] * (px - row["entry"]) / row["risk"]  # ponytail: gross R; fees/funding are in the backtest only
        con.execute(f"update {table} set status='closed', exit_time=?, exit_px=?, R=? where id=?", (str(t), px, R, row["id"]))
        con.commit()
        if table == "sig":
            send(result_message(row, px, R, why))
        else:
            send(f"{'✅' if R > 0 else '❌'} Đóng signal {DAILY_AT} ngày {row['day']} {'LONG' if row['side'] == 1 else 'SHORT'} "
                 f"(điểm {row['score']}/10): {why} tại {fmt(px)} ({R:+.2f}R)\n{streak_text(con)}")


def tick(now=None):
    now = now or pd.Timestamp.now(tz="UTC")
    con = db()
    h1 = klines("1h", 5500)  # 200 D1 bars for EMA200 + 500-bar ATR median on H4
    fund = funding_now()
    for tf, hold in TFS.items():
        bar = pd.Timedelta(tf)
        f = sg.features(h1, fund, tf)
        side, score, comp = sg.evaluate(f)
        t = f.index[-1]
        close_t = t + bar
        g = sg.grade(int(score.iloc[-1]))
        is_open = con.execute("select 1 from sig where tf=? and status='open'", (tf,)).fetchone()
        t_in = close_t + pd.Timedelta(minutes=1)  # entry = open of the M1 bar starting 60 s after the close (as the backtest)
        if side.iloc[-1] and g and not is_open and t_in <= now < t_in + pd.Timedelta(minutes=2):  # later (bot was off): skip
            m = market(f"klines?symbol={SYMBOL}&interval=1m&startTime={int(t_in.timestamp() * 1000)}&limit=1")
            if not m or m[0][0] != int(t_in.timestamp() * 1000):
                continue
            d = int(side.iloc[-1])
            entry = float(m[0][1]) * (1 + d * core.SLIP)
            risk = sg.SL_ATR * f.atr.iloc[-1]
            sig = {"tf": tf, "side": d, "entry": entry, "sl": entry - d * risk, "tp": entry + d * sg.TP_R * risk,
                   "score": int(score.iloc[-1]), "grade": g, "row": pd.concat([f.iloc[-1], comp.iloc[-1]]), "time": close_t}
            try:
                con.execute("insert into sig (tf, bar, side, entry, sl, tp, risk, score, status) values (?,?,?,?,?,?,?,?,'open')",
                            (tf, str(t), d, entry, sig["sl"], sig["tp"], risk, sig["score"]))
                con.commit()
            except sqlite3.IntegrityError:
                continue  # already sent for this bar
            send(message(sig))
    track(con, now, "sig")
    con.close()


def cron(now=None):
    """Scheduled run (GitHub Actions every 15 min): close open daily calls, then send today's DAILY_AT call if due."""
    now = now or pd.Timestamp.now(tz="UTC")
    if not (os.environ.get("TELEGRAM_BOT_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID")):
        sys.exit("[cron] thiếu TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID (GitHub: Settings > Secrets > Actions): không chạy, "
                 "để không đóng lệnh mà không gửi được tin")
    con = db()
    track(con, now, "daily")  # close yesterday's daily call before today's is sent
    daily(con, now)
    con.close()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows console: emoji in messages
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "test":
        h1 = klines("1h", 5500)
        f = sg.features(h1, funding_now())
        side, score, comp = sg.evaluate(f)
        i = side[side != 0].index[-1]  # latest real trigger, so the reasons match its side
        d, e, risk = int(side[i]), f.close[i], sg.SL_ATR * f.atr[i]
        msg = message({"tf": "1h", "side": d, "entry": e, "sl": e - d * risk, "tp": e + d * sg.TP_R * risk,
                       "score": int(score[i]), "grade": sg.grade(int(score[i])) or "-", "row": pd.concat([f.loc[i], comp.loc[i]]),
                       "time": i + pd.Timedelta(hours=1)})
        print(msg)
        print("sent:", send("[TEST] tin mẫu: tín hiệu H1 gần nhất, gửi lại để thử định dạng\n" + msg))
    elif cmd == "tick":
        tick()
    elif cmd == "cron":
        cron()
    elif cmd == "status":
        print(status())
    elif cmd == "loop":
        chat, offset, next_tick = os.environ.get("TELEGRAM_CHAT_ID"), 0, 0.0
        print("bot chạy: tín hiệu mỗi phút, gõ /btc trong Telegram để xem trạng thái. Ctrl+C để dừng.")
        while True:
            try:
                if time.time() >= next_tick:
                    tick()
                    next_tick = time.time() - time.time() % 60 + 65  # 5 s after the next minute
                for u in updates(offset, max(1, int(next_tick - time.time()))):  # waits here, answers /btc at once
                    offset = u["update_id"] + 1
                    if is_btc(u, chat, time.time()):
                        send(status())
            except (OSError, ValueError, KeyError) as e:  # network blip / bad reply: retry shortly
                print("[loop]", repr(e), file=sys.stderr)
                time.sleep(5)
    else:
        print(__doc__)
