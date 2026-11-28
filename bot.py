"""Telegram sender for signals whose rule passed its registered tests (PLAN.md section 21). No rule has passed yet,
so nothing is scheduled. Message: symbol, side, Entry, TP, SL only (user request 2026-11-28).
Sending needs TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in the environment."""
import json
import os
import sys
import urllib.parse
import urllib.request


def message(symbol, side, entry, tp, sl):
    return f"{'🟢 LONG' if side == 1 else '🔴 SHORT'} {symbol}\nEntry: {entry:,.2f}\nTP: {tp:,.2f}\nSL: {sl:,.2f}"


def send(text):
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        missing = [k for k, v in (("TELEGRAM_BOT_TOKEN", token), ("TELEGRAM_CHAT_ID", chat)) if not v]
        sys.exit(f"[telegram] chưa gửi: thiếu {', '.join(missing)}. Sau khi setx, hãy mở cửa sổ PowerShell MỚI "
                 f"(hoặc đặt tạm: $env:TELEGRAM_CHAT_ID = \"...\").")
    data = urllib.parse.urlencode({"chat_id": chat, "text": text}).encode()
    with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data=data, timeout=30) as r:
        return json.load(r)["ok"]
