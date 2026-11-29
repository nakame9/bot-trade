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
CALL_VERSION, SIG_VERSION = "call10-v1", "conf6-v1"  # rule versions stored with every trade
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "signals.db")
VN = pd.Timedelta(hours=7)
M = pd.Timedelta(minutes=1)
SPOT_API = "https://data-api.binance.vision/api/v3"
STATE_URL = "https://raw.githubusercontent.com/nakame9/bot-trade/bot-state/signals.db"
SPOT = False  # set by market() when the futures API is blocked
# Dev stats per 0-10 score (H1 Perp, one position, net of costs): trades, win, PF, R/trade. reports/score_levels_dev.md
# ponytail: frozen numbers; replace with forward stats once the journal has enough closed trades per score
SCORE_STATS = {3: (45, .200, .44, -.434), 4: (1003, .387, .88, -.074), 5: (2652, .378, .87, -.085),
               6: (3157, .370, .86, -.096), 7: (2503, .375, .89, -.075), 8: (1399, .375, .87, -.086),
               9: (495, .382, .94, -.044), 10: (77, .377, .82, -.129)}
PAPER = "📝 Paper · chưa có lợi thế đã kiểm định"


def fmt(x):
    return f"{x:,.0f}"


def head(side, extra):
    return f"{'🟢 LONG' if side == 1 else '🔴 SHORT'} {SYMBOL}{' (Spot)' if SPOT else ''} · {extra}"


def levels(entry, sl, tp):
    return f"Entry {fmt(entry)} · SL {fmt(sl)} · TP {fmt(tp)}"


def history(score):
    s = SCORE_STATS.get(score)
    return f"Lịch sử {score}/10: win {s[1]:.0%} · PF {s[2]:.2f} · {s[3]:+.2f}R/lệnh" if s else f"Lịch sử {score}/10: chưa có"


def why(r, side, flags):
    """Short reasons: only the components that count for this side."""
    up = side == 1
    txt = {"level": f"{'phá đỉnh' if up else 'thủng đáy'} hôm qua {fmt(r.pd_high if up else r.pd_low)}"
                    if (r.close > r.pd_high if up else r.close < r.pd_low) else "sát vùng hỗ trợ/kháng cự",
           "trend_d1": f"D1 {'tăng' if r.d1_close > r.d1_ema200 else 'giảm'}",
           "trend_h4": f"H4 {'tăng' if r.h4_slope > 0 else 'giảm'}",
           "room": "đường tới TP trống", "momentum": f"RSI {r.rsi:.0f}",
           "volume": f"vol {r.vol_x:.1f}×", "flow": f"taker {r.taker:.0%}"}
    on = [v for k, v in txt.items() if flags.get(k)]
    return "Lý do: " + (" · ".join(on) if on else "—")


def message(sig):
    """Automatic H1/H4 signal. sig: tf, side, entry, sl, tp, score, grade, row (features + component flags)."""
    r, d = sig["row"], sig["side"]
    flags = {k: bool(r[k]) for k in ("trend_d1", "trend_h4", "room", "momentum", "volume", "flow")} | {"level": True}
    return "\n".join([head(d, f"{sig['tf'].upper()} · Hạng {sig['grade']} {sig['score']}/6"),
                      levels(sig["entry"], sig["sl"], sig["tp"]), why(r, d, flags), PAPER])


def r_net(side, entry, px, risk, entry_slipped=False):
    """Net R of a paper trade, same costs as core.outcomes: slippage both sides, fee on both fills.
    ponytail: funding left out (~0.01%/8h, small vs a 1.5 ATR stop); the backtest includes it."""
    e = entry if entry_slipped else entry * (1 + side * core.SLIP)
    x = px * (1 - side * core.SLIP)
    return (side * (x - e) - core.FEE * (e + x)) / risk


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
    rs = [r[0] for r in con.execute("select coalesce(R_net, R) from daily where status='closed' order by id")]
    if not rs:
        return f"📈 Chuỗi {DAILY_AT}: chưa có lệnh đóng"
    s = streaks(rs)
    cur = f"thắng {s['current']}" if s["current"] > 0 else f"thua {-s['current']}"
    return f"📈 Chuỗi {DAILY_AT}: {cur} (max {s['max_win']}W/{s['max_loss']}L) · {s['wins']}W-{s['losses']}L · {sum(rs):+.1f}R"


def remote_streak():
    """Streak line from the state that GitHub Actions keeps on the bot-state branch (the daily signal runs there)."""
    import tempfile
    try:
        with urllib.request.urlopen(STATE_URL, timeout=15) as r, tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            f.write(r.read())
        con = sqlite3.connect(f.name)
        try:
            migrate(con)
            return streak_text(con)
        finally:
            con.close()
            os.unlink(f.name)
    except (OSError, sqlite3.Error):
        return None


def make_call(now):
    """Always one trade: side with the higher 0-10 score on the last closed H1 bar, entry at the live price.
    Returns (short message lines, trade dict)."""
    px = float(market(f"ticker/price?symbol={SYMBOL}")["price"])
    h1, fund = klines("1h", 5500), funding_now()
    f = sg.features(h1, fund)
    side, score, pts, _, _ = sg.call(f)
    r, d, s, p = f.iloc[-1], int(side.iloc[-1]), int(score.iloc[-1]), pts.iloc[-1]
    risk = sg.SL_ATR * r.atr
    sl, tp = px - d * risk, px + d * sg.TP_R * risk
    out = [head(d, f"{s}/10"), levels(px, sl, tp), why(r, d, {k: p[k] > 0 for k in p.index}), history(s), PAPER]
    return out, {"side": d, "score": s, "entry": px, "sl": sl, "tp": tp, "risk": risk,
                 "bar": str(f.index[-1] + pd.Timedelta(hours=1))}


def status(now=None):
    """Answer to /btc. The first call per H1 bar is journaled in `btc` and tracked to its exit (silently)."""
    now = now or pd.Timestamp.now(tz="UTC")
    out, c = make_call(now)
    con = db()
    con.execute("""insert or ignore into btc (bar, version, source, time, side, score, entry, sl, tp, risk, status, sent_at)
                   values (?,?,?,?,?,?,?,?,?,?,'open',?)""",
                (c["bar"], CALL_VERSION, src(), str(now), c["side"], c["score"], c["entry"], c["sl"], c["tp"], c["risk"], str(now)))
    con.commit()
    out.insert(-1, remote_streak() or streak_text(con))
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


def src():
    return "spot" if SPOT else "perp"


def funding_now():
    if SPOT:  # ponytail: no funding on the spot fallback; the funding filter sees 0
        return pd.Series([0.0], index=[pd.Timestamp.now(tz="UTC").floor("h")])
    f = market(f"fundingRate?symbol={SYMBOL}&limit=10")
    return pd.Series([float(x["fundingRate"]) for x in f], index=pd.to_datetime([x["fundingTime"] for x in f], unit="ms", utc=True))


def exit_check(m1, side, sl, tp, deadline):
    """First exit in closed M1 bars before `deadline`: SL wins a minute that hits both, gaps through SL fill at the open
    (as core.outcomes); time exit at the close of the last minute before the deadline once that minute is in.
    Returns (time, price, why) or None if still open."""
    # ponytail: mirrors core.outcomes' exit rule for one trade; keep both in step (test_exit_check checks they agree)
    m1 = m1[m1.index < deadline]
    for t, b in m1.iterrows():
        if (b.low <= sl) if side == 1 else (b.high >= sl):
            return t, (min(sl, b.open) if side == 1 else max(sl, b.open)), "SL"
        if (b.high >= tp) if side == 1 else (b.low <= tp):
            return t, tp, "TP"
    if len(m1) and m1.index[-1] == deadline - M:  # ponytail: a missing minute inside the window is skipped, not waited for
        return deadline, m1.close.iloc[-1], "hết giờ"
    return None


LIFE = {"source": "text", "version": "text", "sent_at": "text", "exit_reason": "text", "R_net": "real"}


def migrate(con):
    """Add the lifecycle columns to tables created by older versions (the state on bot-state predates them)."""
    for table in ("sig", "daily"):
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
        con.execute("insert into daily (day, time, status, version) values (?,?,'missed',?)", (day, str(now), CALL_VERSION))
        con.commit()
        return
    out, c = make_call(now)
    cur = con.execute("""insert into daily (day, time, side, score, entry, sl, tp, risk, status, version, source)
                         values (?,?,?,?,?,?,?,?,'open',?,?)""",
                      (day, str(now), c["side"], c["score"], c["entry"], c["sl"], c["tp"], c["risk"], CALL_VERSION, src()))
    con.commit()
    send_logged(con, "daily", cur.lastrowid, "\n".join([f"⏰ {DAILY_AT} · " + out[0], *out[1:-1], streak_text(con), out[-1]]))


def track(con, now, table):
    """Close open trades of `table` at TP/SL/time exit on closed M1 bars read from the trade's own entry minute.
    Sends the result for sig and daily; /btc journal trades (btc) close silently."""
    for row in con.execute(f"select * from {table} where status='open'").fetchall():
        if table == "sig":
            start, hold = pd.Timestamp(row["bar"]) + pd.Timedelta(row["tf"]) + M, TFS[row["tf"]]
        else:  # entry at the live price when sent: track from the next full minute
            start, hold = pd.Timestamp(row["time"]).floor("min") + M, 24 * 60
        deadline = start + pd.Timedelta(minutes=hold)
        if now < start + M:
            continue
        hit = exit_check(m1_range(start, min(now.floor("min"), deadline)), row["side"], row["sl"], row["tp"], deadline)
        if not hit:
            continue
        t, px, reason = hit
        R = row["side"] * (px - row["entry"]) / row["risk"]
        Rn = r_net(row["side"], row["entry"], px, row["risk"], entry_slipped=table == "sig")
        con.execute(f"update {table} set status='closed', exit_time=?, exit_px=?, R=?, R_net=?, exit_reason=? where id=?",
                    (str(t), px, R, Rn, reason, row["id"]))
        con.commit()
        side = "LONG" if row["side"] == 1 else "SHORT"
        if table == "sig":
            send(f"{'✅' if Rn > 0 else '❌'} Đóng #{row['id']} {row['tf'].upper()} {side}: {reason} {fmt(px)} · {Rn:+.2f}R")
        elif table == "daily":
            send(f"{'✅' if Rn > 0 else '❌'} {DAILY_AT} ngày {row['day'][8:]}/{row['day'][5:7]} {side} {row['score']}/10: "
                 f"{reason} {fmt(px)} · {Rn:+.2f}R\n{streak_text(con)}")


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
                       "score": int(score[i]), "grade": sg.grade(int(score[i])) or "-", "row": pd.concat([f.loc[i], comp.loc[i]])})
        print(msg)
        print("sent:", send("[TEST] tin mẫu\n" + msg))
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
            except KeyboardInterrupt:
                raise
            except Exception:  # network blip, bad reply or a bug: log it and keep the bot alive
                import traceback
                traceback.print_exc()
                time.sleep(5)
    else:
        print(__doc__)
