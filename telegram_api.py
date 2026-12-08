"""Telegram Bot API ga minimal ulanish.

Token faqat BOT_TOKEN env o'zgaruvchisidan olinadi — kodda, faylda yoki
logda token bo'lmaydi. Test rejimida (REKOSON_TEST_MODE=1) hech qanday
so'rov yuborilmaydi, yuboriladigan xabarlar xotirada saqlanadi.
"""

from __future__ import annotations

import json
import os
import urllib.request

API_BASE = "https://api.telegram.org/bot"

TEST_MODE = os.environ.get("REKOSON_TEST_MODE") == "1"
SENT_MESSAGES: list = []  # faqat test rejimida


def _token() -> str:
    token = os.environ.get("BOT_TOKEN", "")
    if not token and not TEST_MODE:
        raise RuntimeError("BOT_TOKEN env o'zgaruvchisi o'rnatilmagan")
    return token


def call_api(method: str, payload: dict) -> dict:
    """Bot API chaqiruvi. Test rejimida so'rov yubormaydi."""
    if TEST_MODE:
        SENT_MESSAGES.append({"method": method, "payload": payload})
        return {"ok": True, "result": {"message_id": len(SENT_MESSAGES)}}
    url = f"{API_BASE}{_token()}/{method}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def send_message(chat_id: int | str, text: str, reply_markup: dict | None = None) -> dict:
    payload: dict = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    return call_api("sendMessage", payload)


def answer_callback(callback_query_id: str, text: str = "") -> dict:
    return call_api(
        "answerCallbackQuery", {"callback_query_id": callback_query_id, "text": text}
    )
