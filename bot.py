"""Rekoson SMM — Telegram bot (webhook, Flask orqali).

Foydalanuvchi oqimi:
  /start -> asosiy menyu
  Biznes profili -> 5 qadamli suhbat (nom, nisha, manzil, telefon, mahsulot)
  Post generatori -> mavzu + format tanlash -> tayyor post
  Kontent reja -> 1 haftalik reja
  Hooklar -> nisha bo'yicha hooklar ro'yxati
  Sotuv maslahatlari -> 5 ta maslahat
  Mosi maslahati -> savol yozish -> qoida asosida javob

Bepul limit: haftasiga 3 ta post. Limit tugasa, obuna haqida xabar beriladi.
"""

from __future__ import annotations

import os

from generator import (
    FREE_POSTS_PER_WEEK,
    FORMAT_NAMES,
    NICHES,
    SALES_TIPS,
    TOPIC_NAMES,
    generate_plan,
    generate_post,
    get_hooks,
    mosi_answer,
    week_key,
)
from storage import bump_usage, get_profile, get_usage, save_profile
from telegram_api import answer_callback, send_message

WEBAPP_URL = os.environ.get("WEBAPP_URL", "")

MAIN_MENU_TEXT = (
    "👋 <b>Rekoson SMM</b> — cho'ntakdagi SMM bo'limingiz!\n\n"
    "Oziq-ovqat do'konlari va ovqatlanish maskanlari uchun: "
    "tayyor postlar, kontent reja, hookli ssenariylar va sotuv maslahatlari.\n\n"
    "Avval <b>Biznes profili</b>ni to'ldiring — shunda har bir post "
    "aynan sizning biznesingizga mos yoziladi.\n\n"
    "🆓 Bepul tarif: haftasiga 3 ta post + 1 haftalik reja namunasi."
)


def _keyboard(buttons: list) -> dict:
    """buttons: [(matn, callback_data)] ro'yxati ro'yxati (qatorlar)."""
    return {
        "inline_keyboard": [
            [{"text": text, "callback_data": data} for text, data in row]
            for row in buttons
        ]
    }


def _webapp_keyboard() -> dict:
    kb = [[{"text": "🏠 Biznes profili", "callback_data": "profile"}],
          [{"text": "✍️ Post generatori", "callback_data": "post"},
           {"text": "🗓 Kontent reja", "callback_data": "plan"}],
          [{"text": "🎬 Hooklar", "callback_data": "hooks"},
           {"text": "💰 Sotuv maslahatlari", "callback_data": "tips"}],
          [{"text": "🤖 Mosi maslahati", "callback_data": "mosi"}]]
    if WEBAPP_URL:
        kb.append([{"text": "📱 Mini App ni ochish", "web_app": {"url": WEBAPP_URL}}])
    return {"inline_keyboard": kb}


def _back_keyboard() -> dict:
    return _keyboard([[("⬅️ Asosiy menyu", "menu")]])


def _send_menu(chat_id: int) -> None:
    send_message(chat_id, MAIN_MENU_TEXT, _webapp_keyboard())


# ---------------------------------------------------------------------------
# Profil suhbati
# ---------------------------------------------------------------------------
PROFILE_STEPS = [
    ("name", "Biznesingiz nomi nima? (masalan: Nodir Market)"),
    ("niche", "Biznesingiz qaysi turga kiradi?"),
    ("address", "Manzilingiz qayerda? (masalan: Shahrixon, maktab ro'parasida)"),
    ("phone", "Mijozlar bog'lanadigan telefon raqamingiz?"),
    ("product", "Asosiy mahsulot yoki xizmatingiz nima? (masalan: yangi sabzavotlar, bolalar kiyimlari)"),
]


def _profile_step_text(profile: dict) -> str | None:
    step = profile.get("_state")
    if not step:
        return None
    for key, question in PROFILE_STEPS:
        if key == step:
            return question
    return None


def _next_profile_step(profile: dict) -> str | None:
    keys = [k for k, _ in PROFILE_STEPS]
    current = profile.get("_state")
    if current is None:
        return keys[0]
    idx = keys.index(current)
    return keys[idx + 1] if idx + 1 < len(keys) else None


def _start_profile(chat_id: int, user_id: int) -> None:
    profile = get_profile(user_id)
    profile["_state"] = "name"
    save_profile(user_id, profile)
    send_message(chat_id, "🏠 <b>Biznes profili</b>\n\n" + PROFILE_STEPS[0][1], _back_keyboard())


def _finish_profile(chat_id: int, user_id: int, profile: dict) -> None:
    profile.pop("_state", None)
    save_profile(user_id, profile)
    niche = NICHES.get(profile.get("niche", "other"), "")
    text = (
        "✅ <b>Profil tayyor!</b>\n\n"
        f"🏪 {profile.get('name', '')}\n"
        f"📌 {niche}\n"
        f"📍 {profile.get('address', '')}\n"
        f"📲 {profile.get('phone', '')}\n"
        f"🛒 {profile.get('product', '')}\n\n"
        "Endi <b>Post generatori</b>dan tayyor post oling — "
        "hamma matn shu profilga mos yoziladi."
    )
    send_message(chat_id, text, _webapp_keyboard())


# ---------------------------------------------------------------------------
# Post generatori
# ---------------------------------------------------------------------------
def _ask_post_topic(chat_id: int) -> None:
    buttons = [[(name, f"topic:{key}")] for key, name in TOPIC_NAMES.items()]
    buttons.append([("⬅️ Asosiy menyu", "menu")])
    send_message(chat_id, "✍️ <b>Post generatori</b>\n\nPost mavzusini tanlang:", _keyboard(buttons))


def _ask_post_format(chat_id: int, user_id: int) -> None:
    buttons = [[(name, f"format:{key}")] for key, name in FORMAT_NAMES.items()]
    buttons.append([("⬅️ Asosiy menyu", "menu")])
    send_message(chat_id, "Endi formatni tanlang:", _keyboard(buttons))


def _deliver_post(chat_id: int, user_id: int) -> None:
    profile = get_profile(user_id)
    topic = profile.pop("_topic", None)
    fmt = profile.pop("_format", None)
    save_profile(user_id, profile)
    if not topic or not fmt:
        _ask_post_topic(chat_id)
        return
    used = get_usage(user_id, week_key())
    if used >= FREE_POSTS_PER_WEEK:
        send_message(
            chat_id,
            "🆓 Bepul limit tugadi — bu hafta 3 ta post oldingiz.\n\n"
            "Pulli obuna tez kunda ishga tushadi. Hozircha "
            "<b>Kontent reja</b> va <b>Hooklar</b> bo'limlari ochiq!",
            _webapp_keyboard(),
        )
        return
    bump_usage(user_id, week_key())
    post = generate_post(profile, topic, fmt)
    text = (
        f"✅ <b>{post['topic']} — {post['format']}</b>\n\n"
        f"{post['text']}\n\n"
        f"🎯 <i>Bu post nimani sotadi?</i> {post['sells']}\n\n"
        f"📊 Bu hafta ishlatildi: {used + 1}/{FREE_POSTS_PER_WEEK} ta post."
    )
    send_message(chat_id, text, _webapp_keyboard())


# ---------------------------------------------------------------------------
# Boshqa bo'limlar
# ---------------------------------------------------------------------------
def _send_plan(chat_id: int, user_id: int) -> None:
    profile = get_profile(user_id)
    plan = generate_plan(profile)
    lines = [f"🗓 <b>1 haftalik kontent reja — {plan['business']}</b>\n"]
    for day in plan["days"]:
        lines.append(
            f"<b>{day['day']}</b> — {day['format']}\n"
            f"{day['topic']}\n"
            f"🎯 {day['sells']}\n"
        )
    lines.append("Har bir kunning to'liq matnini <b>Post generatori</b>dan oling.")
    send_message(chat_id, "\n".join(lines), _webapp_keyboard())


def _send_hooks(chat_id: int, user_id: int) -> None:
    profile = get_profile(user_id)
    niche = profile.get("niche") or "grocery"
    hooks = get_hooks(niche)
    lines = ["🎬 <b>Hooklar — Reelsning birinchi 3 soniyasi</b>\n"]
    for i, hook in enumerate(hooks, 1):
        lines.append(f"{i}. \"{hook}\"")
    lines.append(
        "\nHook — tomoshabinni to'xtatadigan birinchi jumla. "
        "Reelsni shu jumladan boshlang."
    )
    send_message(chat_id, "\n".join(lines), _webapp_keyboard())


def _send_tips(chat_id: int) -> None:
    lines = ["💰 <b>Sotuv maslahatlari</b>\n"]
    for tip in SALES_TIPS:
        lines.append(f"<b>{tip['title']}</b>\n{tip['text']}\n")
    send_message(chat_id, "\n".join(lines), _webapp_keyboard())


def _ask_mosi(chat_id: int, user_id: int) -> None:
    profile = get_profile(user_id)
    profile["_state"] = "mosi"
    save_profile(user_id, profile)
    send_message(
        chat_id,
        "🤖 <b>Mosi maslahati</b>\n\n"
        "Men — sizning SMM menejeringiz o'rnida ishlaydigan maslahatchi. "
        "Biznesingizni bilaman, shuning uchun maslahatim ham shunga mos.\n\n"
        "Savolingizni yozing. Masalan:\n"
        "• Narxni qanday e'lon qilaman?\n"
        "• Reels uchun g'oya bering\n"
        "• Aksiyani qanday o'tkazaman?\n"
        "• Direct'ga qanday javob beraman?",
        _back_keyboard(),
    )


# ---------------------------------------------------------------------------
# Update dispatcher
# ---------------------------------------------------------------------------
def handle_update(update: dict) -> None:
    msg = update.get("message") or {}
    cb = update.get("callback_query") or {}

    if cb:
        chat_id = cb.get("message", {}).get("chat", {}).get("id")
        user_id = cb.get("from", {}).get("id")
        data = cb.get("data", "")
        answer_callback(cb.get("id", ""))
        _handle_callback(chat_id, user_id, data)
        return

    if not msg:
        return
    chat_id = msg.get("chat", {}).get("id")
    user_id = msg.get("from", {}).get("id")
    text = (msg.get("text") or "").strip()
    if chat_id is None or user_id is None:
        return

    if text in ("/start", "/menu"):
        profile = get_profile(user_id)
        profile.pop("_state", None)
        profile.pop("_topic", None)
        profile.pop("_format", None)
        save_profile(user_id, profile)
        _send_menu(chat_id)
        return

    profile = get_profile(user_id)
    state = profile.get("_state")

    if state == "mosi":
        profile.pop("_state", None)
        save_profile(user_id, profile)
        send_message(chat_id, f"🤖 <b>Mosi:</b>\n\n{mosi_answer(text, profile)}", _webapp_keyboard())
        return

    if state in ("name", "address", "phone", "product"):
        profile[state] = text
        nxt = _next_profile_step(profile)
        if nxt == "niche":
            profile["_state"] = "niche"
            save_profile(user_id, profile)
            buttons = [[(name, f"niche:{key}")] for key, name in NICHES.items()]
            send_message(chat_id, PROFILE_STEPS[1][1], _keyboard(buttons))
        elif nxt is None:
            _finish_profile(chat_id, user_id, profile)
        else:
            profile["_state"] = nxt
            save_profile(user_id, profile)
            send_message(chat_id, _profile_step_text(profile), _back_keyboard())
        return

    # Hech qanday suhbat ketmayotgan bo'lsa — menyuga yo'naltirish
    _send_menu(chat_id)


def _handle_callback(chat_id: int, user_id: int, data: str) -> None:
    if chat_id is None or user_id is None:
        return
    if data == "menu":
        profile = get_profile(user_id)
        profile.pop("_state", None)
        save_profile(user_id, profile)
        _send_menu(chat_id)
    elif data == "profile":
        _start_profile(chat_id, user_id)
    elif data.startswith("niche:"):
        profile = get_profile(user_id)
        profile["niche"] = data.split(":", 1)[1]
        nxt = _next_profile_step(profile)
        profile["_state"] = nxt
        save_profile(user_id, profile)
        send_message(chat_id, _profile_step_text(profile), _back_keyboard())
    elif data == "post":
        _ask_post_topic(chat_id)
    elif data.startswith("topic:"):
        profile = get_profile(user_id)
        profile["_topic"] = data.split(":", 1)[1]
        save_profile(user_id, profile)
        _ask_post_format(chat_id, user_id)
    elif data.startswith("format:"):
        profile = get_profile(user_id)
        profile["_format"] = data.split(":", 1)[1]
        save_profile(user_id, profile)
        _deliver_post(chat_id, user_id)
    elif data == "plan":
        _send_plan(chat_id, user_id)
    elif data == "hooks":
        _send_hooks(chat_id, user_id)
    elif data == "tips":
        _send_tips(chat_id)
    elif data == "mosi":
        _ask_mosi(chat_id, user_id)
    else:
        _send_menu(chat_id)
