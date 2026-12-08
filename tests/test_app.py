"""Flask servis testlari: webhook, API, Mini App sahifasi.

Test rejimida Telegram'ga hech qanday so'rov yuborilmaydi
(REKOSON_TEST_MODE=1) — yuborilgan xabarlar xotirada saqlanadi.
"""
import json
import os
import sys
import tempfile
import unittest

os.environ["REKOSON_TEST_MODE"] = "1"
os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="rekoson-test-")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app as app_module  # noqa: E402
from telegram_api import SENT_MESSAGES  # noqa: E402

PROFILE = {
    "name": "Nodir Market",
    "niche": "grocery",
    "address": "Shahrixon, maktab ro'parasida",
    "phone": "+99893 577 32 72",
    "product": "yangi sabzavotlar",
}


class TestApp(unittest.TestCase):
    def setUp(self):
        self.client = app_module.app.test_client()
        SENT_MESSAGES.clear()

    def test_health(self):
        r = self.client.get("/health")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.get_json()["ok"])

    def test_mini_app_page(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("Rekoson", r.get_data(as_text=True))
        r = self.client.get("/webapp/app.js")
        self.assertEqual(r.status_code, 200)
        r = self.client.get("/webapp/style.css")
        self.assertEqual(r.status_code, 200)

    def test_api_post(self):
        r = self.client.post(
            "/api/post",
            json={"profile": PROFILE, "topic": "delivery", "format": "post"},
        )
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertTrue(data["ok"])
        self.assertIn("Nodir Market", data["post"]["text"])

    def test_api_post_bad_input(self):
        r = self.client.post(
            "/api/post", json={"profile": PROFILE, "topic": "yoq", "format": "post"}
        )
        self.assertEqual(r.status_code, 400)

    def test_api_post_telegram_formats(self):
        for fmt in ("tg_channel", "tg_group"):
            r = self.client.post(
                "/api/post",
                json={"profile": PROFILE, "topic": "promo", "format": fmt},
            )
            self.assertEqual(r.status_code, 200)
            data = r.get_json()
            self.assertTrue(data["ok"])
            self.assertIn("Nodir Market", data["post"]["text"])
            self.assertIn("+99893 577 32 72", data["post"]["text"])
        page = self.client.get("/").get_data(as_text=True)
        self.assertIn("tg_channel", page)
        self.assertIn("tg_group", page)

    def test_api_plan_hooks_tips_mosi(self):
        r = self.client.post("/api/plan", json={"profile": PROFILE})
        self.assertEqual(len(r.get_json()["plan"]["days"]), 5)
        r = self.client.get("/api/hooks?niche=food")
        self.assertGreaterEqual(len(r.get_json()["hooks"]), 5)
        r = self.client.get("/api/tips")
        self.assertGreaterEqual(len(r.get_json()["tips"]), 3)
        r = self.client.post(
            "/api/mosi", json={"profile": PROFILE, "question": "Narxni qanday e'lon qilaman?"}
        )
        self.assertIn("Narx", r.get_json()["answer"])

    def test_webhook_start_sends_menu(self):
        update = {
            "update_id": 1,
            "message": {
                "message_id": 1,
                "chat": {"id": 111, "type": "private"},
                "from": {"id": 111, "first_name": "Test"},
                "text": "/start",
            },
        }
        r = self.client.post("/webhook", json=update)
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.get_json()["ok"])
        self.assertEqual(len(SENT_MESSAGES), 1)
        self.assertIn("Rekoson SMM", SENT_MESSAGES[0]["payload"]["text"])

    def test_webhook_full_profile_flow(self):
        user = {"id": 222, "first_name": "Test"}
        chat = {"id": 222, "type": "private"}

        def send(text=None, data=None, uid=1):
            update = {"update_id": uid, "message": {"message_id": uid, "chat": chat, "from": user}}
            if data:
                update = {
                    "update_id": uid,
                    "callback_query": {
                        "id": str(uid),
                        "from": user,
                        "message": {"chat": chat},
                        "data": data,
                    },
                }
            else:
                update["message"]["text"] = text
            return self.client.post("/webhook", json=update)

        send(text="/start", uid=1)
        send(data="profile", uid=2)
        send(text="Nodir Market", uid=3)
        send(data="niche:grocery", uid=4)
        send(text="Shahrixon", uid=5)
        send(text="+99893 577 32 72", uid=6)
        send(text="yangi sabzavotlar", uid=7)
        last = SENT_MESSAGES[-1]["payload"]["text"]
        self.assertIn("Profil tayyor", last)
        self.assertIn("Nodir Market", last)

        # Post generatori: mavzu + format
        send(data="post", uid=8)
        send(data="topic:delivery", uid=9)
        send(data="format:post", uid=10)
        last = SENT_MESSAGES[-1]["payload"]["text"]
        self.assertIn("eltib beramiz", last)
        self.assertIn("Nodir Market", last)

        # Mosi maslahati
        send(data="mosi", uid=11)
        send(text="Narxni qanday e'lon qilaman?", uid=12)
        self.assertIn("Narx", SENT_MESSAGES[-1]["payload"]["text"])

        # Bepul limit: jami 3 ta postdan keyin 4-chisi rad etiladi
        # (1 ta delivery + 1 ta new + 1 ta promo = 3 ta)
        send(data="post", uid=13)
        send(data="topic:new", uid=14)
        send(data="format:post", uid=15)
        send(data="post", uid=16)
        send(data="topic:promo", uid=17)
        send(data="format:post", uid=18)
        send(data="post", uid=19)
        send(data="topic:price", uid=20)
        send(data="format:post", uid=21)
        self.assertIn("Bepul limit", SENT_MESSAGES[-1]["payload"]["text"])


if __name__ == "__main__":
    unittest.main()
