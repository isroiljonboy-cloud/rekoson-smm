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
    generate_trial_reel,
    get_hooks,
    mosi_answer,
    score_virality,
    trial_verdict,
    week_key,
)
from storage import (
    approve_day,
    bump_usage,
    get_approved,
    get_plan_override,
    get_profile,
    get_usage,
    save_profile,
    set_plan_override,
)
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
          [{"text": "🎬 Sinov Reels", "callback_data": "trial"},
           {"text": "🗓 Hafta rejasi", "callback_data": "week"}],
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
# Kutib olish voronkasi — yangi foydalanuvchini bepul qiymatdan obunaga olib borish
# 1. /start (yangi) -> xush kelibsiz + 3 ta bepul post taklifi
# 2. Namuna / Tariflar -> ishonch
# 3. Profil -> birinchi bepul post -> limit tugaganda Start taklifi
# ---------------------------------------------------------------------------
WELCOME_TEXT = (
    "👋 <b>Assalomu alaykum! Rekoson SMM — cho'ntakdagi SMM bo'limingiz!</b>\n\n"
    "Do'kon yoki kafengiz uchun har hafta tayyor postlar, kontent reja "
    "va sotuv maslahatlari — siz faqat joylaysiz.\n\n"
    "🎁 <b>Hozir bepul:</b> haftasiga 3 ta tayyor post + 1 haftalik reja namunasi.\n"
    "🤖 <b>Mosi maslahatchi:</b> narx, aksiya, Direct javoblari bo'yicha savolingizga javob beradi.\n\n"
    "Boshlash uchun biznes profilingizni to'ldiring — 1 daqiqa kifoya."
)

PRICING_TEXT = (
    "💰 <b>Tariflar</b>\n\n"
    "🆓 <b>Bepul:</b> haftasiga 3 ta post + reja namunasi.\n\n"
    "⭐ <b>Start — 149 000 so'm/oy</b>\n"
    "Haftasiga 5 ta post, to'liq kontent reja, hooklar, Mosi maslahati.\n"
    "Kuniga ~5 000 so'm — bitta non narxida do'koningiz har kuni mijozlar oldida.\n\n"
    "👑 <b>Biznes — 299 000 so'm/oy</b>\n"
    "Start'dagi hammasiga qo'shimcha: haftalik hisobot va aksiya mexanikalari.\n\n"
    "To'lov hozircha karta o'tkazmasi orqali. Obuna uchun Mosi'ga yozing — "
    "savolingizni shu botda qoldiring."
)

SAMPLE_POST_TEXT = (
    "👀 <b>Namuna post — Nodir Market uslubida</b>\n\n"
    "🛒 <b>Bugun do'konimizda yangi mahsulotlar keldi!</b>\n\n"
    "Yangi sabzavotlar, non va sut mahsulotlari — barchasi bugun ertalab yetkazildi. "
    "Mahallamiz do'koni sifatida sifat va arzon narxga kafolat beramiz.\n\n"
    "📍 Shahrixon, maktab ro'parasida\n"
    "📲 Buyurtma uchun Direct'ga yozing — eltib beramiz!\n\n"
    "📊 Viral ball: 72/100 — hook kuchli, lekin narx qo'shsangiz yana yuqori bo'ladi.\n\n"
    "Sizning do'koningiz uchun ham shunday postlar — 1 daqiqada profil to'ldiring, "
    "birinchi postingizni hozir oling."
)


def _send_welcome(chat_id: int) -> None:
    buttons = [
        [("🎁 3 ta bepul post olish", "welcome_start")],
        [("👀 Namuna post ko'rish", "welcome_sample")],
        [("💰 Tariflar", "welcome_pricing")],
    ]
    send_message(chat_id, WELCOME_TEXT, _keyboard(buttons))


def _send_pricing(chat_id: int) -> None:
    buttons = [
        [("🎁 3 ta bepul post olish", "welcome_start")],
        [("⬅️ Asosiy menyu", "menu")],
    ]
    send_message(chat_id, PRICING_TEXT, _keyboard(buttons))


def _send_sample(chat_id: int) -> None:
    buttons = [
        [("🎁 3 ta bepul post olish", "welcome_start")],
        [("💰 Tariflar", "welcome_pricing")],
        [("⬅️ Asosiy menyu", "menu")],
    ]
    send_message(chat_id, SAMPLE_POST_TEXT, _keyboard(buttons))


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
        "hamma matn shu profilga mos yoziladi.\n\n"
        "🎁 Sizda bu hafta <b>3 ta bepul post</b> bor — birinchi postni hozir oling.\n"
        "Haftasiga 5 ta post va haftalik hisobot kerak bo'lsa, "
        "<b>Start — 149 000 so'm/oy</b>."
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
            "⭐ <b>Start — 149 000 so'm/oy:</b> haftasiga 5 ta post, "
            "to'liq kontent reja, hooklar, Mosi maslahati.\n"
            "👑 <b>Biznes — 299 000 so'm/oy:</b> Start + haftalik hisobot.\n\n"
            "Obuna uchun Mosi'ga yozing — savolingizni shu botda qoldiring. "
            "Hozircha <b>Kontent reja</b> va <b>Hooklar</b> bo'limlari ochiq!",
            _webapp_keyboard(),
        )
        return
    bump_usage(user_id, week_key())
    post = generate_post(profile, topic, fmt)
    score = post["score"]
    tips_text = "\n".join(f"• {t}" for t in score["tips"])
    text = (
        f"✅ <b>{post['topic']} — {post['format']}</b>\n\n"
        f"{post['text']}\n\n"
        f"🎯 <i>Bu post nimani sotadi?</i> {post['sells']}\n\n"
        f"📊 <b>Viral ball: {score['score']}/100</b>\n"
        f"{tips_text}\n\n"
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
        score = score_virality(hook)["score"]
        lines.append(f"{i}. \"{hook}\" — 📊 {score}/100")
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


# ---------------------------------------------------------------------------
# Sinov Reels (trial Reels)
# ---------------------------------------------------------------------------
def _ask_trial(chat_id: int, user_id: int) -> None:
    profile = get_profile(user_id)
    profile["_state"] = "trial_topic"
    save_profile(user_id, profile)
    send_message(
        chat_id,
        "🎬 <b>Sinov Reels</b>\n\n"
        "Reels avval obunachi bo'lmaganlarga ko'rsatiladi — "
        "natija yaxshi bo'lsa, keyin asosiy lentaga chiqarasiz.\n\n"
        "Reels mavzusini yoki kadr tavsifini yozing. Masalan:\n"
        "• Yangi kelgan nonushta mahsulotlari\n"
        "• Shanba aksiyasi — 2 tasini ol, 3-si bepul\n"
        "• Kuryer eltib berish xizmati",
        _back_keyboard(),
    )


def _deliver_trial(chat_id: int, user_id: int, topic_text: str) -> None:
    profile = get_profile(user_id)
    trial = generate_trial_reel(profile, topic_text)
    lines = [f"🎬 <b>Sinov Reels — {trial['topic']}</b>\n"]
    lines.append("<b>3 ta hook varianti:</b>")
    for i, hook in enumerate(trial["hooks"], 1):
        lines.append(
            f"{i}. \"{hook['text']}\" — 📊 {hook['score']}/100 ({hook['reason']})"
        )
    lines.append("\n<b>📹 Ssenariy (15–30 s):</b>")
    for shot in trial["scenario"]:
        lines.append(
            f"<b>{shot['time']}</b> — {shot['shot']}\n"
            f"Ekranda: {shot['onscreen']}\n"
            f"Ovoz: \"{shot['voiceover']}\""
        )
    lines.append(f"\n<b>✍️ Caption:</b>\n{trial['caption']}")
    lines.append("\n<b>✅ Sinov checklisti:</b>")
    for i, item in enumerate(trial["checklist"], 1):
        lines.append(f"{i}. {item}")
    lines.append(
        "\nReelsni joylagach, 24 soatdan keyin statistika (ko'rishlar, like'lar) "
        "ni kiriting — men xulosa beraman."
    )
    buttons = [
        [("📊 Statistika kiritish", "trial_stats")],
        [("⬅️ Asosiy menyu", "menu")],
    ]
    send_message(chat_id, "\n".join(lines), _keyboard(buttons))


def _ask_trial_stats(chat_id: int, user_id: int) -> None:
    profile = get_profile(user_id)
    profile["_state"] = "trial_stats"
    save_profile(user_id, profile)
    send_message(
        chat_id,
        "📊 <b>Sinov statistikasi</b>\n\n"
        "Ko'rishlar va like'lar sonini yozing. Masalan:\n"
        "<code>1200 45</code> — 1200 ta ko'rish, 45 ta like",
        _back_keyboard(),
    )


def _deliver_trial_verdict(chat_id: int, user_id: int, text: str) -> None:
    parts = text.replace(",", " ").split()
    numbers = [int(p) for p in parts if p.isdigit()]
    if len(numbers) < 2:
        profile = get_profile(user_id)
        profile["_state"] = "trial_stats"
        save_profile(user_id, profile)
        send_message(
            chat_id,
            "Iltimos, ikkita son yozing: ko'rishlar va like'lar. Masalan: <code>1200 45</code>",
            _back_keyboard(),
        )
        return
    verdict = trial_verdict(numbers[0], numbers[1])
    send_message(
        chat_id,
        f"{verdict['title']}\n\n{verdict['text']}",
        _webapp_keyboard(),
    )


# ---------------------------------------------------------------------------
# Haftalik tasdiqlash (approval batch) — /hafta
# ---------------------------------------------------------------------------
def _send_week_approval(chat_id: int, user_id: int) -> None:
    profile = get_profile(user_id)
    week = week_key()
    plan = generate_plan(profile)
    approved = get_approved(user_id, week)
    lines = [f"🗓 <b>Hafta rejasi — tasdiqlash ({len(approved)}/5 tasdiqlangan)</b>\n"]
    buttons = []
    for i, day in enumerate(plan["days"]):
        mark = "✅" if i in approved else "⏳"
        override = get_plan_override(user_id, week, i)
        topic = override[:60] + "…" if override else day["topic"]
        lines.append(
            f"{mark} <b>{day['day']}</b> — {day['format']}\n"
            f"{topic}\n"
            f"📊 Viral ball: {day['score']['score']}/100\n"
        )
        buttons.append(
            [
                (f"✅ {day['day']}", f"approve:{i}"),
                (f"✏️ {day['day']}", f"editplan:{i}"),
            ]
        )
    lines.append(
        "✅ — postni tasdiqlash, ✏️ — matnini o'zgartirish. "
        "Tasdiqlangan postlarni haftasiga chiqarasiz."
    )
    buttons.append([("⬅️ Asosiy menyu", "menu")])
    send_message(chat_id, "\n".join(lines), _keyboard(buttons))


def _ask_edit_plan(chat_id: int, user_id: int, idx: int) -> None:
    profile = get_profile(user_id)
    profile["_state"] = f"edit_plan:{idx}"
    save_profile(user_id, profile)
    plan = generate_plan(profile)
    day = plan["days"][idx] if 0 <= idx < len(plan["days"]) else None
    title = day["topic"] if day else f"{idx + 1}-kun"
    send_message(
        chat_id,
        f"✏️ <b>{title}</b> — yangi matnni yozing.\n\n"
        "Yozgan matningiz shu kunning posti sifatida saqlanadi.",
        _back_keyboard(),
    )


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
        # Yangi foydalanuvchi (/start, profili yo'q) -> kutib olish voronkasi;
        # mavjud foydalanuvchi yoki /menu -> to'g'ridan-to'g'ri menyu.
        if text == "/start" and not profile.get("name"):
            _send_welcome(chat_id)
        else:
            _send_menu(chat_id)
        return

    if text == "/hafta":
        _send_week_approval(chat_id, user_id)
        return

    profile = get_profile(user_id)
    state = profile.get("_state")

    if state == "trial_topic":
        profile.pop("_state", None)
        save_profile(user_id, profile)
        _deliver_trial(chat_id, user_id, text)
        return

    if state == "trial_stats":
        profile.pop("_state", None)
        save_profile(user_id, profile)
        _deliver_trial_verdict(chat_id, user_id, text)
        return

    if state and state.startswith("edit_plan:"):
        idx = int(state.split(":", 1)[1])
        profile.pop("_state", None)
        save_profile(user_id, profile)
        set_plan_override(user_id, week_key(), idx, text)
        send_message(
            chat_id,
            f"✏️ {idx + 1}-kun matni yangilandi va saqlandi.",
            _webapp_keyboard(),
        )
        _send_week_approval(chat_id, user_id)
        return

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
    elif data == "welcome_start":
        _start_profile(chat_id, user_id)
    elif data == "welcome_sample":
        _send_sample(chat_id)
    elif data == "welcome_pricing":
        _send_pricing(chat_id)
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
    elif data == "trial":
        _ask_trial(chat_id, user_id)
    elif data == "trial_stats":
        _ask_trial_stats(chat_id, user_id)
    elif data == "week":
        _send_week_approval(chat_id, user_id)
    elif data.startswith("approve:"):
        idx = int(data.split(":", 1)[1])
        approve_day(user_id, week_key(), idx)
        _send_week_approval(chat_id, user_id)
    elif data.startswith("editplan:"):
        idx = int(data.split(":", 1)[1])
        _ask_edit_plan(chat_id, user_id, idx)
    elif data == "hooks":
        _send_hooks(chat_id, user_id)
    elif data == "tips":
        _send_tips(chat_id)
    elif data == "mosi":
        _ask_mosi(chat_id, user_id)
    else:
        _send_menu(chat_id)
