"""Rekoson — DistroHub yordamchisi: Flask servis: Telegram webhook + Mini App + API.

  GET  /            -> Mini App (webapp/index.html)
  GET  /health     -> holat tekshiruvi
  POST /webhook    -> Telegram webhook (Bot API dan keladi)
  POST /api/post   -> {"profile": {...}, "topic": ..., "format": ...}
  POST /api/plan   -> {"profile": {...}}
  GET  /api/hooks?role=dealer
  GET  /api/tips?section=dealer|manufacturer|ai
  POST /api/muso   -> {"profile": {...}, "question": ...}

Ishga tushirish (lokal):
  BOT_TOKEN=... flask --app app run --port 5000
  yoki: python app.py  (polling rejimi — faqat lokal test uchun)

Render'da webhook rejimi ishlaydi: WEBHOOK_URL env o'rnatilganda,
servis ishga tushganda setWebhook chaqiriladi.
"""

from __future__ import annotations

import os
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

from bot import handle_update
from generator import (
    FORMAT_NAMES,
    ROLES,
    TOPIC_NAMES,
    generate_plan,
    generate_post,
    generate_trial_reel,
    get_hooks,
    get_tips,
    muso_answer,
    profile_role,
    score_virality,
    trial_verdict,
)
from telegram_api import call_api

BASE_DIR = Path(__file__).parent
WEBAPP_DIR = BASE_DIR / "webapp"

app = Flask(__name__)


@app.route("/")
def index():
    return send_from_directory(WEBAPP_DIR, "index.html")


@app.route("/webapp/<path:filename>")
def webapp_files(filename: str):
    return send_from_directory(WEBAPP_DIR, filename)


@app.route("/health")
def health():
    return jsonify({"ok": True, "service": "rekoson-distrohub"})


@app.route("/webhook", methods=["POST"])
def webhook():
    update = request.get_json(force=True, silent=True) or {}
    try:
        handle_update(update)
    except Exception as exc:  # noqa: BLE001 - webhook hech qachon 500 qaytarmasin
        app.logger.exception("webhook xatosi: %s", exc)
    return jsonify({"ok": True})


# ---------------------------------------------------------------------------
# Mini App API — bot bilan bir xil generator ishlatiladi
# ---------------------------------------------------------------------------
def _profile_from_request(data: dict) -> dict:
    profile = data.get("profile") or {}
    # Yangi maydonlar (role/region) va eski maydonlar (niche/address)
    # ikkalasi ham qabul qilinadi — eski Mini App profillari buzilmaydi.
    role = profile.get("role") or profile.get("niche") or "dealer"
    region = profile.get("region") or profile.get("address") or ""
    return {
        "name": profile.get("name", ""),
        "role": role,
        "niche": role,
        "region": region,
        "address": region,
        "phone": profile.get("phone", ""),
        "product": profile.get("product", ""),
    }


@app.route("/api/post", methods=["POST"])
def api_post():
    data = request.get_json(force=True, silent=True) or {}
    profile = _profile_from_request(data)
    topic = data.get("topic", "new")
    fmt = data.get("format", "post")
    if topic not in TOPIC_NAMES or fmt not in FORMAT_NAMES:
        return jsonify({"ok": False, "error": "Noto'g'ri mavzu yoki format"}), 400
    return jsonify({"ok": True, "post": generate_post(profile, topic, fmt)})


@app.route("/api/plan", methods=["POST"])
def api_plan():
    data = request.get_json(force=True, silent=True) or {}
    return jsonify({"ok": True, "plan": generate_plan(_profile_from_request(data))})


@app.route("/api/hooks")
def api_hooks():
    role = request.args.get("role") or request.args.get("niche") or "dealer"
    role = profile_role({"role": role})
    return jsonify({"ok": True, "role": ROLES.get(role, role), "hooks": get_hooks(role)})


@app.route("/api/tips")
def api_tips():
    section = request.args.get("section", "dealer")
    return jsonify({"ok": True, "section": section, "tips": get_tips(section)})


@app.route("/api/muso", methods=["POST"])
@app.route("/api/mosi", methods=["POST"])  # eski Mini App uchun
def api_muso():
    data = request.get_json(force=True, silent=True) or {}
    question = data.get("question", "")
    if not question.strip():
        return jsonify({"ok": False, "error": "Savol bo'sh"}), 400
    return jsonify({"ok": True, "answer": muso_answer(question, _profile_from_request(data))})


@app.route("/api/trial", methods=["POST"])
def api_trial():
    data = request.get_json(force=True, silent=True) or {}
    topic = (data.get("topic") or "").strip()
    if not topic:
        return jsonify({"ok": False, "error": "Mavzu bo'sh"}), 400
    return jsonify(
        {"ok": True, "trial": generate_trial_reel(_profile_from_request(data), topic)}
    )


@app.route("/api/trial-verdict", methods=["POST"])
def api_trial_verdict():
    data = request.get_json(force=True, silent=True) or {}
    try:
        views = int(data.get("views", 0))
        likes = int(data.get("likes", 0))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Ko'rishlar va like'lar son bo'lishi kerak"}), 400
    if views < 0 or likes < 0:
        return jsonify({"ok": False, "error": "Sonlar manfiy bo'lmaydi"}), 400
    return jsonify({"ok": True, "verdict": trial_verdict(views, likes)})


@app.route("/api/score", methods=["POST"])
def api_score():
    data = request.get_json(force=True, silent=True) or {}
    text = data.get("text", "")
    if not str(text).strip():
        return jsonify({"ok": False, "error": "Matn bo'sh"}), 400
    return jsonify({"ok": True, "score": score_virality(str(text))})


# ---------------------------------------------------------------------------
# Lokal polling rejimi (faqat test uchun)
# ---------------------------------------------------------------------------
def run_polling() -> None:
    offset = None
    print("Polling rejimi ishga tushdi (lokal test)...")
    while True:
        params: dict = {"timeout": 30}
        if offset:
            params["offset"] = offset
        try:
            result = call_api("getUpdates", params)
        except Exception as exc:  # noqa: BLE001
            print("getUpdates xatosi:", exc)
            import time

            time.sleep(5)
            continue
        for update in result.get("result", []):
            offset = update["update_id"] + 1
            try:
                handle_update(update)
            except Exception as exc:  # noqa: BLE001
                print("update xatosi:", exc)


def setup_webhook() -> None:
    webhook_url = os.environ.get("WEBHOOK_URL")
    if webhook_url:
        try:
            call_api("setWebhook", {"url": webhook_url.rstrip("/") + "/webhook"})
            print("Webhook o'rnatildi:", webhook_url)
        except Exception as exc:  # noqa: BLE001
            print("setWebhook xatosi:", exc)


# Gunicorn (Render) import paytida ham webhook o'rnatiladi — __main__ ishga
# tushmasa ham. setWebhook idempotent, takroriy chaqiruv zararsiz.
if os.environ.get("WEBHOOK_URL") and not os.environ.get("REKOSON_TEST_MODE"):
    setup_webhook()


if __name__ == "__main__":
    if os.environ.get("POLLING") == "1":
        run_polling()
    else:
        app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
