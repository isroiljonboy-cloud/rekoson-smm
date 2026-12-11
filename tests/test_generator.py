"""Generator testlari (unittest, tashqi servis kerak emas)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from generator import (  # noqa: E402
    FREE_POSTS_PER_WEEK,
    generate_plan,
    generate_post,
    get_hooks,
    get_tips,
    muso_answer,
    week_key,
)

PROFILE = {
    "name": "Jasur — savdo agenti",
    "role": "agent",
    "region": "Andijon viloyati, Shahrixon tumani",
    "phone": "+99890 123 45 67",
    "product": "oziq-ovqat mahsulotlari",
}

# Eski tuzilma profili ham ishlashi kerak (storage buzilmasligi)
LEGACY_PROFILE = {
    "name": "Eski Biznes",
    "niche": "grocery",
    "address": "Shahrixon",
    "phone": "+99890 000 00 00",
    "product": "mahsulotlar",
}


class TestGenerator(unittest.TestCase):
    def test_post_contains_profile(self):
        post = generate_post(PROFILE, "delivery", "post")
        self.assertIn("Jasur", post["text"])
        self.assertIn("+99890 123 45 67", post["text"])
        self.assertTrue(post["sells"])

    def test_all_topic_format_combinations(self):
        for topic in ("new", "price", "promo", "delivery", "story"):
            for fmt in ("post", "reels", "carousel"):
                post = generate_post(PROFILE, topic, fmt)
                self.assertTrue(post["text"].strip(), f"{topic}/{fmt} bo'sh")

    def test_telegram_formats_all_topics(self):
        for topic in ("new", "price", "promo", "delivery", "story"):
            for fmt in ("tg_channel", "tg_group"):
                post = generate_post(PROFILE, topic, fmt)
                self.assertTrue(post["text"].strip(), f"{topic}/{fmt} bo'sh")
                # Placeholderlar to'ldirilgan bo'lishi kerak
                self.assertIn("Jasur", post["text"], f"{topic}/{fmt} nom")
                self.assertIn("+99890 123 45 67", post["text"], f"{topic}/{fmt} telefon")
                self.assertNotIn("{name}", post["text"])
                self.assertNotIn("{phone}", post["text"])
                self.assertNotIn("{product}", post["text"])
                self.assertTrue(post["sells"], f"{topic}/{fmt} sells bo'sh")

    def test_telegram_channel_is_announcement_style(self):
        post = generate_post(PROFILE, "new", "tg_channel")
        self.assertIn("Aloqa", post["text"])
        self.assertEqual(post["format"], "Telegram kanal posti (e'lon)")

    def test_telegram_group_ends_with_question(self):
        for topic in ("new", "price", "promo", "delivery", "story"):
            post = generate_post(PROFILE, topic, "tg_group")
            self.assertIn("?", post["text"], f"{topic}/tg_group savol yo'q")
        self.assertEqual(
            generate_post(PROFILE, "new", "tg_group")["format"],
            "Telegram guruh posti (muhokama)",
        )

    def test_post_without_profile_does_not_crash(self):
        post = generate_post({}, "new", "post")
        self.assertTrue(post["text"].strip())

    def test_plan_has_five_days(self):
        plan = generate_plan(PROFILE)
        self.assertEqual(plan["business"], "Jasur — savdo agenti")
        self.assertEqual(len(plan["days"]), 5)
        for day in plan["days"]:
            self.assertTrue(day["text"].strip())

    def test_hooks_by_role(self):
        for role in ("manufacturer", "dealer", "agent", "warehouse"):
            self.assertGreaterEqual(len(get_hooks(role)), 5, role)
        # Eski nisha qiymatlari ham hook qaytaradi
        self.assertGreaterEqual(len(get_hooks("grocery")), 5)

    def test_tips_sections(self):
        for section in ("dealer", "manufacturer", "ai"):
            tips = get_tips(section)
            self.assertGreaterEqual(len(tips), 3, section)
            for tip in tips:
                self.assertTrue(tip["title"] and tip["text"])
        self.assertEqual(get_tips("yoq"), get_tips("dealer"))

    def test_legacy_profile_still_works(self):
        post = generate_post(LEGACY_PROFILE, "new", "post")
        self.assertIn("Eski Biznes", post["text"])
        self.assertIn("Shahrixon", post["text"])

    def test_muso_answers_keywords(self):
        self.assertIn("Hudud", muso_answer("Hududni qanday tanlayman?", PROFILE))
        self.assertIn("Diler", muso_answer("Dilerni qanday tanlayman?", PROFILE))
        self.assertIn("brend", muso_answer("Shaxsiy brendni qanday quraman?", PROFILE))
        self.assertIn("Ombor", muso_answer("Ombor hisobini qaysi dasturda yuritaman?", PROFILE))
        fallback = muso_answer("salom", PROFILE)
        self.assertIn("Jasur", fallback)

    def test_viral_score_range_and_tips(self):
        from generator import score_virality

        for text in ("Salom", "Bugun aksiya!", "Narxlar — 15000 so'm. Bugun buyurtma bering!"):
            result = score_virality(text)
            self.assertGreaterEqual(result["score"], 0)
            self.assertLessEqual(result["score"], 100)
            self.assertTrue(result["tips"])

    def test_viral_score_rewards_question_and_numbers(self):
        from generator import score_virality

        weak = score_virality("Bugun omborda yangiliklar bor.")
        strong = score_virality(
            "Hududingizda qaysi mahsulot tez ketadi? 15 ta do'konga 2 kunda yetkazamiz! Bugun yozing!"
        )
        self.assertGreater(strong["score"], weak["score"])

    def test_generate_post_includes_score(self):
        post = generate_post(PROFILE, "promo", "post")
        self.assertIn("score", post)
        self.assertGreaterEqual(post["score"]["score"], 0)
        self.assertLessEqual(post["score"]["score"], 100)

    def test_scenario_format_all_topics(self):
        from generator import FORMAT_NAMES

        self.assertIn("scenario", FORMAT_NAMES)
        for topic in ("new", "price", "promo", "delivery", "story"):
            post = generate_post(PROFILE, topic, "scenario")
            self.assertIn("0–3 s", post["text"], f"{topic}/scenario hook yo'q")
            self.assertIn("Ovozli matn", post["text"], f"{topic}/scenario ovoz yo'q")
            self.assertIn("Ekrandagi matn", post["text"], f"{topic}/scenario ekran yo'q")

    def test_trial_reel_structure(self):
        from generator import generate_trial_reel

        trial = generate_trial_reel(PROFILE, "Yangi mahsulot omborga keldi")
        self.assertEqual(len(trial["hooks"]), 3)
        for hook in trial["hooks"]:
            self.assertGreaterEqual(hook["score"], 0)
            self.assertLessEqual(hook["score"], 100)
            self.assertTrue(hook["text"])
        self.assertEqual(len(trial["scenario"]), 5)
        for shot in trial["scenario"]:
            self.assertIn("time", shot)
            self.assertIn("voiceover", shot)
            self.assertIn("onscreen", shot)
        self.assertIn("Jasur", trial["caption"])
        self.assertGreaterEqual(len(trial["checklist"]), 3)

    def test_trial_verdict_branches(self):
        from generator import trial_verdict

        good = trial_verdict(1200, 45)
        self.assertEqual(good["verdict"], "publish")
        self.assertEqual(good["views"], 1200)
        wait = trial_verdict(300, 6)
        self.assertEqual(wait["verdict"], "wait")
        rework = trial_verdict(150, 1)
        self.assertEqual(rework["verdict"], "rework")
        empty = trial_verdict(0, 0)
        self.assertEqual(empty["verdict"], "wait")

    def test_plan_days_include_score(self):
        plan = generate_plan(PROFILE)
        for day in plan["days"]:
            self.assertIn("score", day)
            self.assertGreaterEqual(day["score"]["score"], 0)

    def test_free_limit_constant(self):
        self.assertEqual(FREE_POSTS_PER_WEEK, 3)

    def test_week_key_is_monday(self):
        from datetime import date

        monday = date.fromisoformat(week_key(date(2026, 12, 7)))  # dushanba
        self.assertEqual(monday.weekday(), 0)


if __name__ == "__main__":
    unittest.main()
