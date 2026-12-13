"""Telegram signal bot, BTCUSDT perp (signals.py). Paper only: it sends signals and tracks them to TP/SL/time exit, no orders.
Needs TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in the environment.
  python bot.py test        send one sample message
  python bot.py tick        one check of the H1/H4 signals (every minute)
  python bot.py cron        daily DAILY_AT signal + its tracking (GitHub Actions, .github/workflows/signal.yml)
  python bot.py loop        H1/H4 signals every minute and answer /btc, /gold (the daily signal runs in cron)
  python bot.py status [4h] print what /btc [1h|4h] would answer"""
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
STREAK_FROM = "2026-12-14"  # streak and P&L count daily trades from this VN day (user reset, 2026-12-13)
DAILY_CLOSE = "23:30"  # VN time: an open daily trade is closed here (P&L only, not a win or a loss)
# Daily signal = best backtest found (look #28, reports/look28_dev.md): H4 score side, TP 1.5R, limit entry at the price
# when sent, valid 60 min, filled only when price trades through it; still negative on dev (-0.021R/day)
# SL 2.0 ATR from 2026-12-08: least loss of 24 exits on BTC dev, and less loss than 1.5 ATR on ETH/SOL/BNB in the
# blind test (reports/blind_search_btc.md, reports/blind_test.md); still negative after costs.
DAILY_TF, DAILY_TP_R, DAILY_SL_ATR, DAILY_VERSION = "4h", 1.5, 2.0, "daily-h4-1.5R-limit-sl2-v2"
DAILY_LIMIT = {"daily-h4-1.5R-limit-v1", DAILY_VERSION}  # limit-entry versions (tracked from the fill minute)
DAILY_2330 = {"daily-h4-1.5R-v1", *DAILY_LIMIT}  # versions closed at DAILY_CLOSE
LIMIT_LIFE = pd.Timedelta(minutes=60)
MAKER = 0.0002  # assumed Binance USDⓈ-M VIP0 maker fee (taker = core.FEE)
CALL_VERSION = {"1h": "call10-v1", "4h": "call10-h4-v1"}  # /btc 1h, /btc 4h
SIG_VERSION = "conf6-v1"  # rule versions stored with every trade
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "signals.db")
VN = pd.Timedelta(hours=7)
M = pd.Timedelta(minutes=1)
SPOT_API = "https://data-api.binance.vision/api/v3"
SPOT = False  # set by market() when the futures API is blocked


def fmt(x):
    return f"{x:,.0f}"


def head(side, extra):
    return f"{'🟢 LONG' if side == 1 else '🔴 SHORT'} {SYMBOL}{' (Spot)' if SPOT else ''} · {extra}"


def levels(entry, sl, tp):
    return f"Entry {fmt(entry)} · SL {fmt(sl)} · TP {fmt(tp)}"


WARN = "⚠️ Mọi Tín Hiệu Đều Dựa trên KỸ Thuật - Đây không phải lời khuyên đầu tư"


def why(r, side, flags):
    """One short reason line: only the components that count for this side."""
    up = side == 1
    broke = r.close > r.pd_high if up else r.close < r.pd_low
    txt = {"level": f"{'phá đỉnh' if up else 'thủng đáy'} hôm qua" if broke else "sát hỗ trợ/kháng cự",
           "trend_d1": f"D1 {'tăng' if r.d1_close > r.d1_ema200 else 'giảm'}",
           "trend_h4": f"H4 {'tăng' if r.h4_slope > 0 else 'giảm'}",
           "momentum": f"RSI {r.rsi:.0f}", "volume": f"vol {r.vol_x:.1f}×", "flow": f"taker {r.taker:.0%}",
           "room": "TP thoáng"}
    on = [v for k, v in txt.items() if flags.get(k)]
    return "Lý do: " + (" · ".join(on) if on else "—")


def message(sig):
    """Automatic H1/H4 signal: side, timeframe, score, levels, one reason line, warning."""
    r, d = sig["row"], sig["side"]
    flags = {k: bool(r[k]) for k in ("trend_d1", "trend_h4", "room", "momentum", "volume", "flow")} | {"level": True}
    return "\n".join([head(d, f"{sig['tf'].upper()} · {sig['score']}/6"), levels(sig["entry"], sig["sl"], sig["tp"]),
                      why(r, d, flags), structure(r), WARN])


def structure(r):
    """Market structure line (shown only; the decision does not use it): last two swing highs/lows on H4 and H1."""
    return (f"Cấu trúc: H4 {sg.structure_text(r.get('ms_h4_hi'), r.get('ms_h4_lo'))} · "
            f"H1 {sg.structure_text(r.get('ms_h1_hi'), r.get('ms_h1_lo'))}")


def r_net(side, entry, px, risk, entry_slipped=False):
    """Net R of a paper trade, same costs as core.outcomes: slippage both sides, fee on both fills.
    ponytail: funding left out (~0.01%/8h, small vs a 1.5 ATR stop); the backtest includes it."""
    e = entry if entry_slipped else entry * (1 + side * core.SLIP)
    x = px * (1 - side * core.SLIP)
    return (side * (x - e) - core.FEE * (e + x)) / risk


def r_net_limit(side, entry, px, risk, reason):
    """Net R of a limit-entry trade (look #28 costs): maker on the entry; maker on a TP exit; taker + slippage on an
    SL or time exit."""
    tp = reason == "TP"
    x = px if tp else px * (1 - side * core.SLIP)
    return (side * (x - entry) - MAKER * entry - (MAKER if tp else core.FEE) * x) / risk


def fill_time(m1, side, price):
    """First closed M1 bar that trades strictly through a limit at `price` (long: low < price), or None."""
    hit = m1.low < price if side == 1 else m1.high > price
    return m1.index[hit.argmax()] if hit.any() else None


def send(text):
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        missing = [k for k, v in (("TELEGRAM_BOT_TOKEN", token), ("TELEGRAM_CHAT_ID", chat)) if not v]
        sys.exit(f"[telegram] chưa gửi: thiếu {', '.join(missing)}. Sau khi setx, hãy mở cửa sổ PowerShell MỚI "
                 f"(hoặc đặt tạm: $env:TELEGRAM_CHAT_ID = \"...\").")
    body = urllib.parse.urlencode({"chat_id": chat, "text": text}).encode()
    with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data=body, timeout=30) as r:
        return json.load(r)["ok"]


def send_logged(con, table, row_id, text):
    """Send, and stamp sent_at only when Telegram confirms; a timeout leaves it empty (sent or not: unknown)."""
    try:
        if send(text):
            con.execute(f"update {table} set sent_at=? where id=?", (str(pd.Timestamp.now(tz="UTC")), row_id))
            con.commit()
    except OSError as e:
        print(f"[send] {table} #{row_id}: {e!r}", file=sys.stderr)


def updates(offset, timeout):
    """Telegram long poll: new updates after `offset` (waits up to `timeout` s)."""
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    q = urllib.parse.urlencode({"offset": offset, "timeout": timeout, "allowed_updates": '["message"]'})
    with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/getUpdates?{q}", timeout=timeout + 10) as r:
        return json.load(r)["result"]


def command(update, chat, now_s):
    """Words of a fresh command from the owner chat ("/btc@bot 4h" -> ["/btc", "4h"]), else None: other chats are
    ignored (only the owner gets answers) and stale commands queued while the bot was off are skipped."""
    m = update.get("message") or {}
    words = (m.get("text") or "").lower().split()
    if not words or str(m.get("chat", {}).get("id")) != str(chat) or now_s - m.get("date", 0) >= 120:
        return None
    return [words[0].split("@")[0]] + words[1:]


def btc_tf(update, chat, now_s):
    """Timeframe asked by a fresh /btc from the owner chat: "/btc" or "/btc 1h" -> "1h", "/btc 4h" (or h4, 4) -> "4h"."""
    words = command(update, chat, now_s)
    if not words or words[0] != "/btc":
        return None
    return "4h" if len(words) > 1 and "4" in words[1] else "1h"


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
    """Streak over daily trades closed at TP or SL; trades closed by time only add to the P&L."""
    rows = con.execute("select coalesce(R_net, R), exit_reason from daily where status='closed' and day >= ? order by id",
                       (STREAK_FROM,)).fetchall()
    if not rows:
        return "📈 Chuỗi: chưa có lệnh đóng"
    pnl = sum(r[0] for r in rows)
    hits = [r[0] for r in rows if r[1] in ("TP", "SL", None)]  # None: rows closed before exit_reason existed
    if not hits:
        return f"📈 Chuỗi: chưa có TP/SL · Lãi/lỗ {pnl:+.2f}R"
    s = streaks(hits)
    cur = f"thắng {s['current']}" if s["current"] > 0 else f"thua {-s['current']}"
    return f"📈 Chuỗi: {cur} · {s['wins']}W-{s['losses']}L · Lãi/lỗ {pnl:+.2f}R"


def make_call(now, tf="1h", tp_r=sg.TP_R, sl_atr=sg.SL_ATR):
    """Always one trade: side with the higher 0-10 score on the last closed bar of `tf` (features and ATR on that
    timeframe), entry at the live price, SL sl_atr ATR, TP tp_r R. Returns (short message lines, trade dict)."""
    px = float(market(f"ticker/price?symbol={SYMBOL}")["price"])
    h1, fund = klines("1h", 5500), funding_now()
    f = sg.features(h1, fund, tf)
    side, score, pts, *_ = sg.call(f)
    d, s, p = int(side.iloc[-1]), int(score.iloc[-1]), pts.iloc[-1]
    risk = sl_atr * f.atr.iloc[-1]
    sl, tp = px - d * risk, px + d * tp_r * risk
    out = [head(d, f"{tf.upper()} · {s}/10"), levels(px, sl, tp), why(f.iloc[-1], d, {k: p[k] > 0 for k in p.index}),
           structure(f.iloc[-1]), WARN]
    return out, {"side": d, "score": s, "entry": px, "sl": sl, "tp": tp, "risk": risk,
                 "bar": str(f.index[-1] + pd.Timedelta(tf))}


def status(now=None, tf="1h"):
    """Answer to /btc [1h|4h] (no streak: streaks count the automatic daily signal only). The first call per bar and
    timeframe is journaled in `btc` and tracked to its exit (silently)."""
    now = now or pd.Timestamp.now(tz="UTC")
    out, c = make_call(now, tf)
    con = db()
    con.execute("""insert or ignore into btc (bar, version, source, time, side, score, entry, sl, tp, risk, status, sent_at)
                   values (?,?,?,?,?,?,?,?,?,?,'open',?)""",
                (c["bar"], CALL_VERSION[tf], src(), str(now), c["side"], c["score"], c["entry"], c["sl"], c["tp"], c["risk"],
                 str(now)))
    con.commit()
    con.close()
    return "\n".join(out)


def klines(interval, n, end_ms=None):
    """Last n CLOSED klines before end_ms (default now), oldest first."""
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


def m1_range(start, end):
    """Closed M1 bars opening in [start, end), oldest first (paged forward, so a long outage is read from its start)."""
    t, stop, now_ms, rows = int(start.timestamp() * 1000), int(end.timestamp() * 1000), int(time.time() * 1000), []
    while t < stop:
        batch = [b for b in market(f"klines?symbol={SYMBOL}&interval=1m&startTime={t}&endTime={stop - 1}&limit=1000")
                 if b[6] < now_ms]
        if not batch:
            break
        rows += batch
        t = batch[-1][0] + 60_000
    df = pd.DataFrame(rows, columns=data.COLS)
    df.index = pd.to_datetime(df.open_time, unit="ms", utc=True)
    return df[["open", "high", "low", "close"]].astype(float)


def market(path):
    """Binance futures REST; if it answers 451/403 (blocked location, e.g. US cloud runners such as GitHub Actions),
    switch for the rest of the process to Binance spot public data (data-api.binance.vision, same kline format)."""
    global SPOT
    for attempt in range(3):
        if SPOT:
            break
        try:
            with urllib.request.urlopen(f"{data.API}/{path}", timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code not in (403, 451):
                raise
            SPOT = True
            print(f"[market] futures API {e.code}: using spot data", file=sys.stderr)
        except OSError:  # connection reset / timeout: retry, then give up
            if attempt == 2:
                raise
            time.sleep(1 + attempt)
    return data._get(f"{SPOT_API}/{path}")


def src():
    return "spot" if SPOT else "perp"


def funding_now():
    if SPOT:  # ponytail: no funding on the spot fallback; the funding filter sees 0
        return pd.Series([0.0], index=[pd.Timestamp.now(tz="UTC").floor("h")])
    f = market(f"fundingRate?symbol={SYMBOL}&limit=10")
    return pd.Series([float(x["fundingRate"]) for x in f], index=pd.to_datetime([x["fundingTime"] for x in f], unit="ms", utc=True))


def exit_check(m1, side, sl, tp, deadline, fill_minute=None):
    """First exit in closed M1 bars before `deadline`: SL wins a minute that hits both, gaps through SL fill at the open
    (as core.outcomes); time exit at the close of the last minute before the deadline once that minute is in.
    fill_minute: a limit fill's minute, where only SL counts, at the SL price (look #28).
    Returns (time, price, why) or None if still open."""
    # ponytail: mirrors core.outcomes' exit rule for one trade; keep both in step (test_exit_check checks they agree)
    m1 = m1[m1.index < deadline]
    for t, b in m1.iterrows():
        if (b.low <= sl) if side == 1 else (b.high >= sl):
            return t, (sl if t == fill_minute else min(sl, b.open) if side == 1 else max(sl, b.open)), "SL"
        if t == fill_minute:
            continue
        if (b.high >= tp) if side == 1 else (b.low <= tp):
            return t, tp, "TP"
    if len(m1) and m1.index[-1] == deadline - M:  # ponytail: a missing minute inside the window is skipped, not waited for
        return deadline, m1.close.iloc[-1], "hết giờ"
    return None


LIFE = {"source": "text", "version": "text", "sent_at": "text", "exit_reason": "text", "R_net": "real", "entry_at": "text"}


def migrate(con):
    """Add the lifecycle columns to tables created by older versions (the state on bot-state predates them)."""
    for table in ("sig", "daily", "btc"):
        have = {r[1] for r in con.execute(f"pragma table_info({table})")}
        for col, typ in LIFE.items():
            if have and col not in have:
                con.execute(f"alter table {table} add column {col} {typ}")
    con.commit()


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    life = ", ".join(f"{k} {v}" for k, v in LIFE.items())
    con.execute(f"""create table if not exists sig (id integer primary key, tf text, bar text, side int, entry real, sl real,
                   tp real, risk real, score int, status text, exit_time text, exit_px real, R real, {life}, unique (tf, bar))""")
    con.execute(f"""create table if not exists daily (id integer primary key, day text unique, time text, side int, score int,
                   entry real, sl real, tp real, risk real, status text, exit_time text, exit_px real, R real, {life})""")
    con.execute(f"""create table if not exists btc (id integer primary key, bar text, time text, side int, score int, entry real,
                   sl real, tp real, risk real, status text, exit_time text, exit_px real, R real, {life},
                   unique (version, source, bar))""")
    migrate(con)
    return con


def daily(con, now):
    """DAILY_AT to DAILY_AT + 59 min (VN): one /btc-style call per VN day, sent and stored for tracking.
    Past the window with nothing stored for the day: the day is recorded as 'missed'."""
    vn = now + VN
    t0 = vn.normalize() + pd.Timedelta(DAILY_AT + ":00")
    day = str(vn.date())
    if vn < t0 or con.execute("select 1 from daily where day=?", (day,)).fetchone():
        return
    if vn >= t0 + pd.Timedelta(hours=1):
        con.execute("insert into daily (day, time, status, version) values (?,?,'missed',?)", (day, str(now), DAILY_VERSION))
        con.commit()
        send(f"⚠️ {DAILY_AT} {day[8:]}/{day[5:7]}: không có tín hiệu, bot chạy lúc {vn:%H:%M} (quá khung "
             f"{DAILY_AT}-{(t0 + pd.Timedelta(minutes=59)):%H:%M}), ngày bị bỏ")
        return
    out, c = make_call(now, DAILY_TF, DAILY_TP_R, DAILY_SL_ATR)
    cur = con.execute("""insert into daily (day, time, side, score, entry, sl, tp, risk, status, version, source)
                         values (?,?,?,?,?,?,?,?,'pending',?,?)""",
                      (day, str(now), c["side"], c["score"], c["entry"], c["sl"], c["tp"], c["risk"], DAILY_VERSION, src()))
    con.commit()
    lines = [out[0], f"Entry limit {fmt(c['entry'])} ({int(LIMIT_LIFE / pd.Timedelta(minutes=1))} phút)",
             f"· TP {fmt(c['tp'])}", f"· SL {fmt(c['sl'])}", *out[2:-1], streak_text(con), out[-1]]
    send_logged(con, "daily", cur.lastrowid, "\n".join(lines))


def fill_pending(con, now, row):
    """A pending daily limit: filled -> 'open' with entry_at and a notice; expired after LIMIT_LIFE -> 'expired' (no trade, not in
    the streak or the P&L). Returns the fill minute or None."""
    start = pd.Timestamp(row["time"]).floor("min") + M
    end = start + LIMIT_LIFE
    t = fill_time(m1_range(start, min(now.floor("min"), end)), row["side"], row["entry"])
    if t is not None:
        con.execute("update daily set status='open', entry_at=? where id=?", (str(t), row["id"]))
        con.commit()
        side = "LONG" if row["side"] == 1 else "SHORT"
        send(f"🎯 {DAILY_AT} {row['day'][8:]}/{row['day'][5:7]} {side}: lệnh limit {fmt(row['entry'])} đã khớp lúc "
             f"{(t + VN):%H:%M}, chờ TP/SL đến {DAILY_CLOSE}")
        return t
    if now.floor("min") >= end:
        con.execute("update daily set status='expired' where id=?", (row["id"],))
        con.commit()
        send(f"⌛ {DAILY_AT} {row['day'][8:]}/{row['day'][5:7]}: lệnh limit {fmt(row['entry'])} không khớp, hôm nay không có lệnh")
    return None


def track(con, now, table):
    """Close open trades of `table` at TP/SL/time exit on closed M1 bars read from the trade's own entry minute.
    Sends the result for sig and daily; /btc journal trades (btc) close silently."""
    for row in con.execute(f"select * from {table} where status in ('open', 'pending')").fetchall():
        limit = table == "daily" and row["version"] in DAILY_LIMIT
        fill = None
        if limit:  # limit entry: wait for the fill, track from the fill minute
            fill = pd.Timestamp(row["entry_at"]) if row["entry_at"] else fill_pending(con, now, row)
            if fill is None:
                continue
        if table == "sig":
            start = pd.Timestamp(row["bar"]) + pd.Timedelta(row["tf"]) + M
            deadline = start + pd.Timedelta(minutes=TFS[row["tf"]])
        else:  # entry at the live price when sent: track from the next full minute (limit: from the fill minute)
            start = fill if fill is not None else pd.Timestamp(row["time"]).floor("min") + M
            if table == "daily" and row["version"] in DAILY_2330:  # closed at DAILY_CLOSE VN on its own day
                deadline = pd.Timestamp(row["day"], tz="UTC") + pd.Timedelta(DAILY_CLOSE + ":00") - VN
            else:  # /btc journal: 24 h for 1h calls, 72 h for 4h calls (and older daily rows: 24 h)
                deadline = start + pd.Timedelta(hours=72 if row["version"] == CALL_VERSION["4h"] else 24)
        if now < start + M:
            continue
        hit = exit_check(m1_range(start, min(now.floor("min"), deadline)), row["side"], row["sl"], row["tp"], deadline,
                         fill_minute=fill)
        if not hit:
            continue
        t, px, reason = hit
        R = row["side"] * (px - row["entry"]) / row["risk"]
        Rn = (r_net_limit(row["side"], row["entry"], px, row["risk"], reason) if limit
              else r_net(row["side"], row["entry"], px, row["risk"], entry_slipped=table == "sig"))
        con.execute(f"update {table} set status='closed', exit_time=?, exit_px=?, R=?, R_net=?, exit_reason=? where id=?",
                    (str(t), px, R, Rn, reason, row["id"]))
        con.commit()
        side = "LONG" if row["side"] == 1 else "SHORT"
        if table == "sig":
            send(f"{'✅' if Rn > 0 else '❌'} {row['tf'].upper()} {side}: {reason} · {Rn:+.2f}R")
        elif table == "daily":
            icon = "⏹" if reason == "hết giờ" else "✅" if Rn > 0 else "❌"
            label = f"đóng {DAILY_CLOSE}" if reason == "hết giờ" else reason
            send(f"{icon} {DAILY_AT} {row['day'][8:]}/{row['day'][5:7]} {side}: {label} · {Rn:+.2f}R\n{streak_text(con)}")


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
        t_in = close_t + M  # entry = open of the M1 bar starting 60 s after the close (as the backtest)
        if side.iloc[-1] and g and not is_open and t_in <= now < t_in + 2 * M:  # later (bot was off): skip
            m = market(f"klines?symbol={SYMBOL}&interval=1m&startTime={int(t_in.timestamp() * 1000)}&limit=1")
            if not m or m[0][0] != int(t_in.timestamp() * 1000):
                continue
            d = int(side.iloc[-1])
            entry = float(m[0][1]) * (1 + d * core.SLIP)
            risk = sg.SL_ATR * f.atr.iloc[-1]
            sig = {"tf": tf, "side": d, "entry": entry, "sl": entry - d * risk, "tp": entry + d * sg.TP_R * risk,
                   "score": int(score.iloc[-1]), "grade": g, "row": pd.concat([f.iloc[-1], comp.iloc[-1]])}
            try:
                cur = con.execute("""insert into sig (tf, bar, side, entry, sl, tp, risk, score, status, version, source)
                                     values (?,?,?,?,?,?,?,?,'open',?,?)""",
                                  (tf, str(t), d, entry, sig["sl"], sig["tp"], risk, sig["score"], SIG_VERSION, src()))
                con.commit()
            except sqlite3.IntegrityError:
                continue  # already sent for this bar
            send_logged(con, "sig", cur.lastrowid, message(sig))
    track(con, now, "sig")
    track(con, now, "btc")
    con.close()


CRON_SLOTS = {(2, 36), (3, 37), (16, 37)}  # UTC, 6 min after each signal.yml cron


def kick_cron(now=None):
    """PC backup for GitHub's dropped schedules: if signal.yml has no run in the last 6 min, dispatch it.
    Safe twice: runs queue (concurrency group) and every state change is stored once per day."""
    now = now or pd.Timestamp.now(tz="UTC")
    if (now.hour, now.minute) not in CRON_SLOTS:
        return False
    import subprocess
    last = subprocess.run(["gh", "run", "list", "--workflow", "signal.yml", "--limit", "1", "--json", "createdAt",
                           "--jq", ".[0].createdAt"], capture_output=True, text=True, timeout=60).stdout.strip()
    if last and now - pd.Timestamp(last) < pd.Timedelta("6min"):
        return False
    subprocess.run(["gh", "workflow", "run", "signal.yml", "--ref", "main"], timeout=60, check=True)
    print(f"[kick_cron] {now:%H:%M} UTC: no signal run since {last or '-'}, dispatched")
    return True


def cron(now=None):
    """Scheduled run (GitHub Actions 09:30, 10:31, 23:31 VN): close open daily calls, then send today's DAILY_AT call if due."""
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
                       "score": int(score[i]), "grade": sg.grade(int(score[i])) or "-", "row": pd.concat([f.loc[i], comp.loc[i]])})
        print(msg)
        print("sent:", send("[TEST] tin mẫu\n" + msg))
    elif cmd == "tick":
        tick()
    elif cmd == "cron":
        cron()
    elif cmd == "status":
        print(status(tf=sys.argv[2] if len(sys.argv) > 2 else "1h"))
    elif cmd == "loop":
        chat, offset, next_tick = os.environ.get("TELEGRAM_CHAT_ID"), 0, 0.0
        print("bot chạy: tín hiệu mỗi phút, gõ /btc trong Telegram để xem trạng thái. Ctrl+C để dừng.")
        while True:
            try:
                if time.time() >= next_tick:
                    tick()
                    kick_cron()
                    import us
                    us.tick(send)  # US #D1 dry run: 10:31 ET message, 12:30 ET bid/ask log (data/us/dryrun.csv)
                    next_tick = time.time() - time.time() % 60 + 65  # 5 s after the next minute
                for u in updates(offset, max(1, int(next_tick - time.time()))):  # waits here, answers /btc at once
                    offset = u["update_id"] + 1
                    tf = btc_tf(u, chat, time.time())
                    if tf:
                        send(status(tf=tf))
                    elif (command(u, chat, time.time()) or [""])[0] == "/gold":
                        import gold
                        send(gold.live())
            except KeyboardInterrupt:
                raise
            except Exception:  # network blip, bad reply or a bug: log it and keep the bot alive
                import traceback
                traceback.print_exc()
                time.sleep(5)
    else:
        print(__doc__)
