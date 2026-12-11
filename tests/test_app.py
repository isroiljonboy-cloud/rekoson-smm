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
    "name": "Jasur — savdo agenti",
    "role": "agent",
    "region": "Andijon viloyati, Shahrixon tumani",
    "phone": "+99890 123 45 67",
    "product": "oziq-ovqat mahsulotlari",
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
        self.assertIn("DistroHub yordamchisi", r.get_data(as_text=True))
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
        self.assertIn("Jasur", data["post"]["text"])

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
            self.assertIn("Jasur", data["post"]["text"])
            self.assertIn("+99890 123 45 67", data["post"]["text"])
        page = self.client.get("/").get_data(as_text=True)
        self.assertIn("tg_channel", page)
        self.assertIn("tg_group", page)

    def test_api_plan_hooks_tips_muso(self):
        r = self.client.post("/api/plan", json={"profile": PROFILE})
        self.assertEqual(len(r.get_json()["plan"]["days"]), 5)
        r = self.client.get("/api/hooks?role=dealer")
        self.assertGreaterEqual(len(r.get_json()["hooks"]), 5)
        for section in ("dealer", "manufacturer", "ai"):
            r = self.client.get(f"/api/tips?section={section}")
            self.assertGreaterEqual(len(r.get_json()["tips"]), 3, section)
        r = self.client.post(
            "/api/muso", json={"profile": PROFILE, "question": "Hududni qanday tanlayman?"}
        )
        self.assertIn("Hudud", r.get_json()["answer"])

    def test_api_trial_and_verdict_and_score(self):
        r = self.client.post(
            "/api/trial",
            json={"profile": PROFILE, "topic": "Yangi mahsulot omborga keldi"},
        )
        self.assertEqual(r.status_code, 200)
        trial = r.get_json()["trial"]
        self.assertEqual(len(trial["hooks"]), 3)
        self.assertEqual(len(trial["scenario"]), 5)
        self.assertTrue(trial["checklist"])

        r = self.client.post("/api/trial", json={"profile": PROFILE, "topic": "  "})
        self.assertEqual(r.status_code, 400)

        r = self.client.post("/api/trial-verdict", json={"views": 1200, "likes": 45})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["verdict"]["verdict"], "publish")

        r = self.client.post("/api/trial-verdict", json={"views": "ko'p", "likes": 5})
        self.assertEqual(r.status_code, 400)

        r = self.client.post(
            "/api/score", json={"text": "Bugun nima yangi? 15 ta mahsulot — 15000 so'm!"}
        )
        self.assertEqual(r.status_code, 200)
        score = r.get_json()["score"]
        self.assertGreaterEqual(score["score"], 0)
        self.assertLessEqual(score["score"], 100)

        r = self.client.post("/api/score", json={"text": "   "})
        self.assertEqual(r.status_code, 400)

    def test_api_post_scenario_format(self):
        r = self.client.post(
            "/api/post",
            json={"profile": PROFILE, "topic": "new", "format": "scenario"},
        )
        self.assertEqual(r.status_code, 200)
        data = r.get_json()
        self.assertIn("Ovozli matn", data["post"]["text"])
        self.assertIn("score", data["post"])

    def test_mini_app_has_new_tabs(self):
        page = self.client.get("/").get_data(as_text=True)
        self.assertIn("Sinov Reels", page)
        self.assertIn("Hafta", page)
        self.assertIn("scenario", page)
        self.assertIn("trial-topic", page)
        self.assertIn("week-result", page)

    def test_webhook_trial_flow(self):
        user = {"id": 333, "first_name": "Test"}
        chat = {"id": 333, "type": "private"}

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

        send(data="trial", uid=1)
        self.assertIn("Sinov Reels", SENT_MESSAGES[-1]["payload"]["text"])
        send(text="Yangi mahsulot omborga keldi", uid=2)
        last = SENT_MESSAGES[-1]["payload"]["text"]
        self.assertIn("hook", last.lower())
        self.assertIn("Ssenariy", last)
        self.assertIn("checklist", last.lower())
        send(data="trial_stats", uid=3)
        self.assertIn("statistikasi", SENT_MESSAGES[-1]["payload"]["text"])
        send(text="1200 45", uid=4)
        last = SENT_MESSAGES[-1]["payload"]["text"]
        self.assertIn("Obunachilarga chiqaring", last)

    def test_webhook_week_approval(self):
        user = {"id": 444, "first_name": "Test"}
        chat = {"id": 444, "type": "private"}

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

        send(text="/hafta", uid=1)
        last = SENT_MESSAGES[-1]["payload"]["text"]
        self.assertIn("Hafta rejasi", last)
        self.assertIn("Dushanba", last)
        # Bir kunni tasdiqlash
        send(data="approve:0", uid=2)
        last = SENT_MESSAGES[-1]["payload"]["text"]
        self.assertIn("1/5 tasdiqlangan", last)
        # Ikkinchi kun matnini tahrirlash
        send(data="editplan:1", uid=3)
        self.assertIn("yangi matnni", SENT_MESSAGES[-1]["payload"]["text"])
        send(text="Seshanba shartlar — yangi matn", uid=4)
        self.assertIn("yangilandi", SENT_MESSAGES[-2]["payload"]["text"])
        self.assertIn("Seshanba shartlar — yangi matn", SENT_MESSAGES[-1]["payload"]["text"])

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
        self.assertIn("DistroHub yordamchisi", SENT_MESSAGES[0]["payload"]["text"])

    def test_welcome_funnel_new_user(self):
        """Yangi foydalanuvchi /start -> xush kelibsiz voronkasi, namuna va tariflar ishlaydi."""
        user = {"id": 333, "first_name": "Test"}
        chat = {"id": 333, "type": "private"}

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
        self.assertEqual(len(SENT_MESSAGES), 1)
        self.assertIn("Hozir bepul", SENT_MESSAGES[-1]["payload"]["text"])
        self.assertIn("haftasiga 3 ta tayyor post", SENT_MESSAGES[-1]["payload"]["text"])
        send(data="welcome_sample", uid=2)
        self.assertIn("Namuna post", SENT_MESSAGES[-1]["payload"]["text"])
        send(data="welcome_pricing", uid=3)
        self.assertIn("149 000", SENT_MESSAGES[-1]["payload"]["text"])
        self.assertIn("299 000", SENT_MESSAGES[-1]["payload"]["text"])
        send(data="welcome_start", uid=4)
        self.assertIn("Ismingiz yoki kompaniyangiz nomi", SENT_MESSAGES[-1]["payload"]["text"])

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
        send(text="Jasur — savdo agenti", uid=3)
        send(data="role:agent", uid=4)
        send(text="Andijon viloyati, Shahrixon tumani", uid=5)
        send(text="+99890 123 45 67", uid=6)
        send(text="oziq-ovqat mahsulotlari", uid=7)
        last = SENT_MESSAGES[-1]["payload"]["text"]
        self.assertIn("Profil tayyor", last)
        self.assertIn("Jasur", last)
        self.assertIn("Savdo agenti", last)

        # Post generatori: mavzu + format
        send(data="post", uid=8)
        send(data="topic:delivery", uid=9)
        send(data="format:post", uid=10)
        last = SENT_MESSAGES[-1]["payload"]["text"]
        self.assertIn("yetkazamiz", last)
        self.assertIn("Jasur", last)

        # Musodan so'rash
        send(data="muso", uid=11)
        self.assertIn("Musodan so'rash", SENT_MESSAGES[-1]["payload"]["text"])
        send(text="Hududni qanday tanlayman?", uid=12)
        self.assertIn("Hudud", SENT_MESSAGES[-1]["payload"]["text"])

        # Maslahatlar bo'limlari
        send(data="tips:dealer", uid=22)
        self.assertIn("Dilerlik maslahatlari", SENT_MESSAGES[-1]["payload"]["text"])
        send(data="tips:manufacturer", uid=23)
        self.assertIn("Ishlab chiqaruvchilar uchun", SENT_MESSAGES[-1]["payload"]["text"])
        send(data="tips:ai", uid=24)
        self.assertIn("AI va dasturlar", SENT_MESSAGES[-1]["payload"]["text"])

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
