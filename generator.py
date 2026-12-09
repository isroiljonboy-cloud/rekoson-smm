"""Rekoson SMM — kontent generatori (shablon + qoida asosida).

MVP da tashqi LLM kaliti yo'q: barcha matnlar shu fayldagi shablonlar va
qoidalar asosida yasaladi. Keyin LLM ulanadigan bo'lsa, faqat shu fayldagi
`generate_post`, `generate_plan` va `mosi_answer` funksiyalari ichi
almashtiriladi — bot ham, Mini App ham shu funksiyalarni chaqiradi.

Har bir kontent bitta savolga javob berishi kerak: "Bu post nimani sotadi?"
"""

from __future__ import annotations

import random
from datetime import date

FREE_POSTS_PER_WEEK = 3

NICHES = {
    "grocery": "Oziq-ovqat savdo do'koni",
    "food": "Umumiy ovqatlanish maskani (kafe, oshxona, fast-fud)",
    "other": "Boshqa biznes",
}

# ---------------------------------------------------------------------------
# Hooklar kutubxonasi — Reelsning birinchi 3 soniyasi uchun
# ---------------------------------------------------------------------------
HOOKS = {
    "grocery": [
        "Bozorga borishga vaqt yo'qmi? Biz o'zimiz olib kelamiz!",
        "Bu narxni ko'rib, ishonmaysiz!",
        "Bugun do'konda nima yangi — 30 soniyada ko'rsataman",
        "Mahallamizning eng arzon do'koni qaysi? Javob — shu yerda",
        "Har kuni yangi mahsulot — bugun nimalar keldi?",
        "Bitta xaridda hammasini topadigan do'kon bormi?",
        "Ona, bolangizga nima kerak bo'lsa — hammasi shu yerda",
        "Narxlar oshgan paytda hamyonbop qolgan do'kon",
    ],
    "food": [
        "Och qoldingizmi? 15 daqiqada tayyor bo'ladi!",
        "Bu taomni bir marta yesangiz, qayta kelasiz",
        "Bugungi menyuda nima bor — oshpazning o'zi aytadi",
        "Tushlikka nima yeyishni bilmayapsizmi? Mana javob",
        "Oilaviy kechki ovqat uchun eng yaxshi joy",
        "Narxi hamyonbop, ta'mi — restoran darajasida",
        "Bu sousning sirini hech kim bilmaydi... hozircha",
        "Tez, mazali va issiq — buyurtma bering!",
    ],
    "other": [
        "Bu xizmat haqida bilmaganlar ko'p — siz bilib oling",
        "3 daqiqada tushuntirib beraman — nima uchun biz?",
        "Mijozlarimiz nima uchun qayta keladi? Javob oddiy",
        "Narxni eshitib, hayron qolasiz",
    ],
}

# ---------------------------------------------------------------------------
# Post shablonlari: (mavzu, format) -> shablon
# ---------------------------------------------------------------------------
POST_TEMPLATES = {
    ("new", "post"): (
        "🛒 Bugun {name}da yangiliklar bor!\n\n"
        "{product} endi javonda — sifatli, arzon va hamyonbob. "
        "{address_line}"
        "Kelishdan oldin telefon qiling yoki Telegram orqali buyurtma bering — {delivery_line}\n\n"
        "📲 {phone}\n\n{hashtags}"
    ),
    ("price", "post"): (
        "💲 Hafta narxlari — {name}\n\n"
        "Narxlar ochiq, sifat kafolatlangan. Bugungi narxlarimiz:\n"
        "• {product} — so'rang, aytamiz\n"
        "• Kundalik zarur mahsulotlar — hamyonbop narxda\n\n"
        "Narxlar har hafta yangilanadi. Savolingiz bo'lsa — yozing, javob beramiz!\n\n"
        "📲 {phone}\n\n{hashtags}"
    ),
    ("promo", "post"): (
        "🎉 AKSIYA — {name}!\n\n"
        "{product} xarid qilsangiz, keyingi xaridingizga chegirma!\n"
        "Aksiya faqat shu hafta amal qiladi — ulgurib qoling.\n\n"
        "{address_line}"
        "📲 Buyurtma: {phone}\n\n{hashtags}"
    ),
    ("delivery", "post"): (
        "🛵 {name} — endi uyga eltib beramiz!\n\n"
        "Buyurtmangizni Telegram orqali qoldiring, biz tezda yetkazib beramiz. "
        "Yangi mahsulotlar, arzon narxlar, sifat kafolati.\n\n"
        "📲 {phone}\n\n{hashtags}"
    ),
    ("story", "post"): (
        "❤️ Mijozlarimiz nima deydi?\n\n"
        "\"{name} — mahallamizning sevimli do'koni. Har doim yangi mahsulot, "
        "arzon narx va samimiy xizmat.\"\n\n"
        "Siz ham keling — o'zingiz baho bering! 🛒\n\n"
        "📲 {phone}\n\n{hashtags}"
    ),
    ("new", "reels"): (
        "🎬 Reels ssenariysi — \"Bugun do'konda nima yangi?\" (30–40 s)\n\n"
        "0–3 s (HOOK): \"Bugun do'konda nima yangi — 30 soniyada ko'rsataman!\"\n"
        "3–15 s: {product} va yangi kelgan mahsulotlarni javonda ko'rsatish\n"
        "15–30 s: Narx va sifatni yaqindan ko'rsatish, sotuvchi tabassumi\n"
        "30–40 s (CTA): \"Keling yoki Telegram'da buyurtma bering! 📲 {phone}\"\n\n"
        "Ekrandagi yozuv: \"YANGI MAHSULOTLAR ✨\"\n"
        "Tavsif: Bugun {name}da yangiliklar! {hashtags}"
    ),
    ("delivery", "reels"): (
        "🎬 Reels ssenariysi — \"Eltib berish xizmati\" (30 s)\n\n"
        "0–3 s (HOOK): \"Bozorga borishga vaqt yo'qmi? Biz o'zimiz olib kelamiz! 🛵\"\n"
        "3–15 s: Buyurtma qanday beriladi — Telegram yoki telefon, {phone}\n"
        "15–25 s: Mahsulotlar yig'iladi, sumkaga solinadi, kuryer yo'lga chiqadi\n"
        "25–30 s (CTA): \"Bugun buyurtma bering — ertaga eshik oldida!\"\n\n"
        "Ekrandagi yozuv: \"TEZKOR ELTIB BERISH 🛵\"\n"
        "Tavsif: {name} — uyga eltib berish xizmati. {hashtags}"
    ),
    ("promo", "reels"): (
        "🎬 Reels ssenariysi — \"Dam olish kuni aksiyasi\" (30 s)\n\n"
        "0–3 s (HOOK): \"Shanba kuni {name}ga kelganlar yutadi!\"\n"
        "3–15 s: Aksiyadagi mahsulotlarni ko'rsatish — {product}\n"
        "15–25 s: Narxlarni solishtirish — avval/keyin\n"
        "25–30 s (CTA): \"Aksiya faqat shu shanba! 📲 {phone}\"\n\n"
        "Ekrandagi yozuv: \"AKSIYA — FAQAT SHANBA 🎉\"\n"
        "Tavsif: {name}da dam olish kuni aksiyasi! {hashtags}"
    ),
    ("price", "carousel"): (
        "🖼 Karusel — \"Hafta narxlari\" (5 slayd)\n\n"
        "1-slayd (muqova): \"Hafta narxlari 💲 — {name}\"\n"
        "2-slayd: {product} — narx va sifat haqida\n"
        "3-slayd: Kundalik zarur mahsulotlar — 3 ta eng arzon taklif\n"
        "4-slayd: Nima uchun bizda arzon? — to'g'ridan-to'g'ri yetkazib berish\n"
        "5-slayd (CTA): \"Narxlar ro'yxatini Telegram'da oling 📲 {phone}\"\n\n"
        "{hashtags}"
    ),
    # --- Reels ssenariy (15–30 s, kadrma-kadr): ekrandagi + ovozli matn ---
    ("new", "scenario"): (
        "🎬 Reels ssenariy — \"Yangi mahsulot\" (25 s)\n\n"
        "0–3 s (HOOK): \"{name}da bugun yangi mahsulot keldi — ko'rib chiqing!\"\n"
        "3–8 s: {product}ni javonda yaqindan ko'rsatish\n"
        "8–15 s: Mahsulotning foydasi — nima uchun aynan shu?\n"
        "15–20 s: Narx va sifatni taqqoslash, sotuvchi tabassumi\n"
        "20–25 s (CTA): \"Bugun keling yoki Telegram'da buyurtma bering! 📲 {phone}\"\n\n"
        "Ekrandagi matn: \"YANGI ✨ {product}\"\n"
        "Ovozli matn: \"Bugun {name}da yangilik — {product} endi javonda. "
        "Sifatli, arzon, hamyonbob. Keling, ko'ring!\"\n"
        "Tavsif: {name}da yangiliklar! {hashtags}"
    ),
    ("price", "scenario"): (
        "🎬 Reels ssenariy — \"Hafta narxlari\" (20 s)\n\n"
        "0–3 s (HOOK): \"Bu narxlarni ko'rib, ishonmaysiz!\"\n"
        "3–8 s: {product} va narx yorlig'ini yaqindan ko'rsatish\n"
        "8–14 s: 3 ta eng arzon mahsulotni sanab o'tish\n"
        "14–20 s (CTA): \"Narxlar ro'yxatini Telegram'da oling 📲 {phone}\"\n\n"
        "Ekrandagi matn: \"HAFTA NARXLARI 💲\"\n"
        "Ovozli matn: \"{name}da hafta narxlari: {product} — hamyonbop narxda. "
        "Narxlar har hafta yangilanadi, kuzatib boring!\"\n"
        "Tavsif: Hafta narxlari — {name}. {hashtags}"
    ),
    ("promo", "scenario"): (
        "🎬 Reels ssenariy — \"Aksiya\" (20 s)\n\n"
        "0–3 s (HOOK): \"Faqat shu hafta — {name}da aksiya!\"\n"
        "3–8 s: {product}ni aksiya narxida ko'rsatish\n"
        "8–14 s: Avval/keyin narxni solishtirish\n"
        "14–20 s (CTA): \"Ulgurib qoling! 📲 {phone}\"\n\n"
        "Ekrandagi matn: \"AKSIYA 🎉 FAQAT SHU HAFTA\"\n"
        "Ovozli matn: \"{name}da aksiya: {product} xarid qilsangiz, keyingi "
        "xaridingizga chegirma! Faqat shu hafta — ulgurib qoling!\"\n"
        "Tavsif: {name}da aksiya! {hashtags}"
    ),
    ("delivery", "scenario"): (
        "🎬 Reels ssenariy — \"Eltib berish\" (25 s)\n\n"
        "0–3 s (HOOK): \"Bozorga borishga vaqt yo'qmi? Biz o'zimiz olib kelamiz! 🛵\"\n"
        "3–8 s: Telegram'da buyurtma qanday beriladi — telefon ekrani\n"
        "8–15 s: Mahsulotlar yig'iladi, sumkaga solinadi\n"
        "15–20 s: Kuryer yo'lga chiqadi, eshik oldida yetkazish\n"
        "20–25 s (CTA): \"Bugun buyurtma bering — 1 soatda yetkazamiz! 📲 {phone}\"\n\n"
        "Ekrandagi matn: \"TEZKOR ELTIB BERISH 🛵\"\n"
        "Ovozli matn: \"{name} endi uyga eltib beradi! Telegram'da buyurtma "
        "qoldiring — 1 soatda yetkazib beramiz.\"\n"
        "Tavsif: {name} — uyga eltib berish xizmati. {hashtags}"
    ),
    ("story", "scenario"): (
        "🎬 Reels ssenariy — \"Mijoz hikoyasi\" (20 s)\n\n"
        "0–3 s (HOOK): \"Mijozlarimiz nima uchun qayta keladi?\"\n"
        "3–10 s: Do'kon ichini ko'rsatish — yangi mahsulotlar, toza javonlar\n"
        "10–16 s: Mijoz fikri: \"{name} — mahallamizning sevimli do'koni\"\n"
        "16–20 s (CTA): \"Siz ham keling — o'zingiz baho bering! 📲 {phone}\"\n\n"
        "Ekrandagi matn: \"MIJOZLARIMIZ NIMA DEYDI? ❤️\"\n"
        "Ovozli matn: \"{name} — mahallamizning sevimli do'koni. Har doim yangi "
        "mahsulot, arzon narx va samimiy xizmat. Siz ham keling!\"\n"
        "Tavsif: Mijozlarimiz fikri — {name}. {hashtags}"
    ),
    ("new", "carousel"): (
        "🖼 Karusel — \"Yangi kolleksiya\" (5 slayd)\n\n"
        "1-slayd (muqova): \"Yangi kelgan mahsulotlar ✨ — {name}\"\n"
        "2-slayd: {product} — birinchi tanishuv\n"
        "3-slayd: Sifat va narx — nima uchun aynan biz?\n"
        "4-slayd: Mijozlarimiz nima deydi?\n"
        "5-slayd (CTA): \"Do'konda ko'ring yoki Telegram'da buyurtma bering 📲 {phone}\"\n\n"
        "{hashtags}"
    ),
    # --- Telegram kanal posti: e'lon uslubida, qisqa, pin qilishga mos ---
    ("new", "tg_channel"): (
        "📢 YANGILIK — {name}\n\n"
        "{product} endi javonda! Sifatli, arzon va hamyonbob. {address_line}"
        "Bugun kelib ko'ring — yangi mahsulotni birinchi bo'lib siz oling!\n\n"
        "👉 Buyurtma berish: {phone}"
    ),
    ("price", "tg_channel"): (
        "💲 Hafta narxlari — {name}\n\n"
        "Bugungi narxlarimiz ochiq va hamyonbop:\n"
        "• {product} — narxini so'rang, aytamiz\n"
        "• Kundalik zarur mahsulotlar — arzon narxda\n\n"
        "Narxlar har hafta yangilanadi. Savol bo'lsa — shu kanalga yozing!\n\n"
        "📲 {phone}"
    ),
    ("promo", "tg_channel"): (
        "🎉 AKSIYA — {name}!\n\n"
        "{product} xarid qilsangiz, keyingi xaridingizga chegirma!\n"
        "Aksiya faqat shu hafta amal qiladi — ulgurib qoling.\n\n"
        "{address_line}"
        "📲 Buyurtma: {phone}\n\n"
        "📌 Aksiya xabarlari shu kanalda — obuna bo'lib qoling!"
    ),
    ("delivery", "tg_channel"): (
        "🛵 {name} — uyga eltib berish!\n\n"
        "Telegram orqali buyurtma bering — 1 soatda yetkazib beramiz.\n"
        "Yangi mahsulotlar, arzon narxlar, sifat kafolati.\n\n"
        "👉 Buyurtma: {phone}"
    ),
    ("story", "tg_channel"): (
        "❤️ Mijozlarimiz nima deydi?\n\n"
        "\"{name} — mahallamizning sevimli do'koni. Har doim yangi mahsulot, "
        "arzon narx va samimiy xizmat.\"\n\n"
        "Siz ham keling — o'zingiz baho bering! 🛒\n\n"
        "📲 {phone}"
    ),
    # --- Telegram guruh posti: samimiy, muloqotga chaqiruvchi, savol bilan ---
    ("new", "tg_group"): (
        "Salom, do'stlar! 👋\n\n"
        "{name}da yangilik bor — {product} endi javonda! "
        "Kim allaqachon ko'rib ulgurdi? 😊\n\n"
        "Bugun kelib ko'ring — fikringizni shu yerda yozing, hammamiz o'qiyamiz!\n\n"
        "📲 {phone}\n\n"
        "💬 Savol: yangi mahsulotlardan qaysi birini birinchi sinab ko'rmoqchisiz? Izohda yozing!"
    ),
    ("price", "tg_group"): (
        "Do'stlar, hafta narxlarini e'lon qilamiz 💲\n\n"
        "{name}da bugun:\n"
        "• {product} — narxini so'rang, aytamiz\n"
        "• Kundalik zarur mahsulotlar — hamyonbop narxda\n\n"
        "Narxlar sizga ma'qulmi? Qaysi mahsulot narxini bilmoqchisiz — yozing, javob beramiz! 👇\n\n"
        "📲 {phone}"
    ),
    ("promo", "tg_group"): (
        "🎉 Do'stlar, aksiya boshlanadi!\n\n"
        "{name}da {product} xarid qilsangiz, keyingi xaridingizga chegirma! Faqat shu hafta.\n\n"
        "Kim aksiyadan foydalanmoqchi? 👍 bosib qo'ying — qancha odam qiziqayotganini bilaylik!\n\n"
        "{address_line}"
        "📲 {phone}\n\n"
        "📊 So'rovnoma g'oyasi: \"Qaysi aksiya sizga yoqadi? — 1) Chegirma 2) Sovg'a 3) 2 tasini ol, 3-si bepul\""
    ),
    ("delivery", "tg_group"): (
        "Do'stlar, bir savol: bozorga borishga vaqtingiz yetadimi? 🙂\n\n"
        "{name} endi uyga eltib beradi! Telegram'da buyurtma qoldiring — 1 soatda yetkazamiz 🛵\n\n"
        "Siz eltib berish xizmatidan foydalanganmisiz? Tajribangizni yozing — nima yoqdi, nimani yaxshilash kerak? 👇\n\n"
        "📲 Buyurtma: {phone}"
    ),
    ("story", "tg_group"): (
        "Do'stlar, bugun sizning fikringiz kerak ❤️\n\n"
        "\"{name} — mahallamizning sevimli do'koni\" — bu so'zlarni mijozlarimizdan eshitdik. "
        "Siz ham biz haqimizda nima deysiz?\n\n"
        "Izohda yozing: bizda sizga eng ko'p nima yoqadi — narxmi, sifatmi, xizmatmi? 👇\n\n"
        "📲 {phone}\n\n"
        "📊 So'rovnoma g'oyasi: \"Bizda sizga nima yoqadi? — 1) Arzon narx 2) Yangi mahsulotlar 3) Tezkor eltib berish\""
    ),
}

TOPIC_NAMES = {
    "new": "Yangi mahsulot / yangilik",
    "price": "Narxlar",
    "promo": "Aksiya / chegirma",
    "delivery": "Eltib berish xizmati",
    "story": "Mijoz hikoyasi / ishonch",
}

FORMAT_NAMES = {
    "post": "Instagram post (rasm + caption)",
    "reels": "Reels (video ssenariy)",
    "scenario": "Reels ssenariy (15–30 s, kadrma-kadr)",
    "carousel": "Karusel (bir necha slayd)",
    "tg_channel": "Telegram kanal posti (e'lon)",
    "tg_group": "Telegram guruh posti (muhokama)",
}

HASHTAGS = {
    "grocery": "#market #oziqovqat #mahallado'koni #arzon #sifatli #yetkazibberish",
    "food": "#kafe #taom #mazali #tushlik #oshxona #yetkazibberish",
    "other": "#biznes #xizmat #sifat #arzon",
}


def _fill(profile: dict, template: str) -> str:
    name = profile.get("name") or "Biznesingiz"
    phone = profile.get("phone") or "telefon raqamingizni yozing"
    product = profile.get("product") or "yangi mahsulotlarimiz"
    address = profile.get("address") or ""
    address_line = f"📍 {address}\n" if address else ""
    niche = profile.get("niche") or "other"
    delivery_line = (
        "eltib beramiz!" if niche == "grocery" else "buyurtma berishingiz mumkin!"
    )
    return template.format(
        name=name,
        phone=phone,
        product=product,
        address_line=address_line,
        delivery_line=delivery_line,
        hashtags=HASHTAGS.get(niche, HASHTAGS["other"]),
    )


def generate_post(profile: dict, topic: str, fmt: str) -> dict:
    """Tayyor post matni + u nimani sotishi haqida izoh."""
    template = POST_TEMPLATES.get((topic, fmt))
    if template is None:
        template = POST_TEMPLATES.get((topic, "post")) or POST_TEMPLATES[("new", "post")]
        fmt = "post" if (topic, "post") in POST_TEMPLATES else fmt
    sells = {
        "new": "Yangi mahsulotni sotadi — do'konga kelish sababi beradi.",
        "price": "Narx shaffofligini sotadi — ishonch uyg'otadi.",
        "promo": "Aksiyani sotadi — shu hafta buyurtma olishga undaydi.",
        "delivery": "Qulaylikni sotadi — uyda o'tirib buyurtma berish.",
        "story": "Ishonchni sotadi — mijoz fikri yangi mijoz olib keladi.",
    }.get(topic, "")
    text = _fill(profile, template)
    return {
        "topic": TOPIC_NAMES.get(topic, topic),
        "format": FORMAT_NAMES.get(fmt, fmt),
        "text": text,
        "sells": sells,
        "score": score_virality(text),
    }


# ---------------------------------------------------------------------------
# Viral ball (0–100) — qoida asosidagi baholash
# ---------------------------------------------------------------------------
CTA_WORDS = (
    "buyurtma", "keling", "yozing", "qo'ng'iroq", "telefon",
    "bugun", "hozir", "oling", "bosib",
)
BENEFIT_WORDS = (
    "arzon", "yangi", "bepul", "chegirma", "tez", "sifat", "sovg'a", "aksiya",
)


def score_virality(text: str) -> dict:
    """Matnni 0–100 ball bilan baholaydi + 2–3 ta yaxshilash maslahati.

    Omillar: hook kuchi (savol/undov birinchi jumlada), raqamlar,
    harakatga chaqiruv (CTA), foyda so'zlari, optimal uzunlik, hashtag.
    """
    t = (text or "").strip()
    low = t.lower()
    first = t.split("\n")[0].strip() if t else ""
    score = 40
    factors: list[str] = []
    if "?" in first:
        score += 12
        factors.append("Savol bilan boshlangan hook")
    if "!" in first:
        score += 8
        factors.append("Hissiyotli hook (!)")
    if any(ch.isdigit() for ch in t):
        score += 10
        factors.append("Raqam bor — aniq ma'lumot")
    if any(w in low for w in CTA_WORDS):
        score += 10
        factors.append("Aniq harakatga chaqiruv (CTA) bor")
    benefit_hits = sum(1 for w in BENEFIT_WORDS if w in low)
    if benefit_hits:
        score += min(10, benefit_hits * 5)
        factors.append("Foyda so'zlari bor")
    n = len(t)
    if 80 <= n <= 400:
        score += 10
        factors.append("Uzunlik optimal")
    elif n < 40:
        score -= 10
    elif n > 800:
        score -= 10
    if "#" in t:
        score += 3
    score = max(5, min(98, score))

    tips: list[str] = []
    if "?" not in first:
        tips.append("Hookni savol bilan boshlang: \"Bilarmidingiz...?\"")
    if not any(ch.isdigit() for ch in t):
        tips.append("Raqam qo'shing — narx, muddat yoki son (masalan, \"15 daqiqada\").")
    if not any(w in low for w in CTA_WORDS):
        tips.append("Oxirida aniq CTA qo'shing: \"Bugun buyurtma bering\".")
    if n > 400:
        tips.append("Matnni qisqartiring — Reels'da qisqa matn ko'proq o'qiladi.")
    if n < 40:
        tips.append("Matn juda qisqa — mahsulot foydasi yoki narx haqida bitta jumla qo'shing.")
    if not tips:
        tips.append("Yaxshi! Hook kuchli — shu variantni sinov Reels'da tekshiring.")
    return {"score": score, "factors": factors[:3], "tips": tips[:3]}


# ---------------------------------------------------------------------------
# Sinov Reels (trial Reels) — obunachilarga chiqmasdan avval sinash
# ---------------------------------------------------------------------------
TRIAL_CHECKLIST = [
    "Instagram'da \"Trial Reel\" (sinov Reels) rejimini tanlang — u faqat obunachi bo'lmaganlarga ko'rinadi",
    "Reelsni obunachilaringizga ko'rinmaydigan qilib joylang",
    "24 soat kuting — statistika yig'ilsin",
    "Ko'rishlar va like'lar sonini shu botga kiriting",
    "Natija yaxshi bo'lsa — obunachilarga chiqaring, yomon bo'lsa — hookni almashtirib qayta sinang",
]


def generate_trial_reel(profile: dict, topic_text: str) -> dict:
    """Sinov Reels to'plami: 3 ta hook (ball bilan), 15–30 s ssenariy,
    caption va sinov checklisti."""
    name = profile.get("name") or "Biznesingiz"
    phone = profile.get("phone") or "telefon raqamingizni yozing"
    product = profile.get("product") or "yangi mahsulotlarimiz"
    niche = profile.get("niche") or "other"
    topic = (topic_text or "").strip() or product
    hashtags = HASHTAGS.get(niche, HASHTAGS["other"])

    hook_texts = [
        f"{topic} — 30 soniyada ko'rsataman!",
        *get_hooks(niche)[:2],
    ]
    hooks = []
    for h in hook_texts:
        s = score_virality(h)
        hooks.append(
            {
                "text": h,
                "score": s["score"],
                "reason": s["factors"][0] if s["factors"] else "Oddiy hook",
                "tips": s["tips"][:1],
            }
        )

    scenario = [
        {
            "time": "0–3 s",
            "shot": f"HOOK: {hooks[0]['text']}",
            "onscreen": "HOOK — TO'XTATADIGAN JUMLA",
            "voiceover": hooks[0]["text"],
        },
        {
            "time": "3–8 s",
            "shot": f"{product}ni yaqindan ko'rsatish — sifat va narx",
            "onscreen": topic.upper(),
            "voiceover": f"Bugun {name}da — {topic}. Sifatli, arzon, hamyonbob.",
        },
        {
            "time": "8–15 s",
            "shot": "Foyda: nima uchun aynan shu mahsulot/xizmat?",
            "onscreen": "NIMA UCHUN BIZ?",
            "voiceover": "Nima uchun aynan biz? Yangi mahsulot, ochiq narx, samimiy xizmat.",
        },
        {
            "time": "15–25 s",
            "shot": "Mijoz fikri yoki do'kon ichidan kadrlar",
            "onscreen": "MIJOZLARIMIZ NIMA DEYDI? ❤️",
            "voiceover": "Mijozlarimiz qayta keladi — chunki narx ham, sifat ham joyida.",
        },
        {
            "time": "25–30 s",
            "shot": f"CTA: telefon va Telegram — {phone}",
            "onscreen": "BUGUN BUYURTMA BERING 📲",
            "voiceover": f"Bugun buyurtma bering — {phone}. Keling, kutamiz!",
        },
    ]
    caption = (
        f"{topic} ✨\n\n"
        f"{name} — sifat, arzon narx va samimiy xizmat. "
        f"Buyurtma: {phone}\n\n{hashtags}"
    )
    return {
        "topic": topic,
        "hooks": hooks,
        "scenario": scenario,
        "caption": caption,
        "checklist": TRIAL_CHECKLIST,
    }


def trial_verdict(views: int, likes: int) -> dict:
    """Sinov statistikasiga xulosa: obunachilarga chiqarish, kutish yoki
    qayta ishlash."""
    if views <= 0:
        return {
            "verdict": "wait",
            "title": "⏳ Hali erta",
            "text": "Ko'rishlar soni 0 — 24 soat kuting, statistika yig'ilsin.",
            "views": views,
            "likes": likes,
            "rate": 0.0,
        }
    rate = likes / views * 100
    if views >= 500 and rate >= 3:
        verdict, title = "publish", "✅ Obunachilarga chiqaring!"
        text = (
            f"{views} ko'rish, {likes} like ({rate:.1f}%) — a'lo natija! "
            "Bu Reels obunachilaringizga ham yoqadi — asosiy lentaga chiqaring."
        )
    elif views >= 200 and rate >= 1.5:
        verdict, title = "wait", "🟡 Yana 24 soat kuzating"
        text = (
            f"{views} ko'rish, {likes} like ({rate:.1f}%) — o'rtacha natija. "
            "Yana bir kun kuting: ko'rishlar o'ssa — chiqaring, o'smasa — hookni almashtiring."
        )
    else:
        verdict, title = "rework", "🔄 Qayta ishlash kerak"
        text = (
            f"{views} ko'rish, {likes} like ({rate:.1f}%) — hook kuchsiz chiqdi. "
            "Boshqa hook bilan qayta sinang: savol bering yoki narxni ayting. "
            "Sinov Reels'da yangi variant yarating."
        )
    return {
        "verdict": verdict,
        "title": title,
        "text": text,
        "views": views,
        "likes": likes,
        "rate": round(rate, 1),
    }


# ---------------------------------------------------------------------------
# Haftalik kontent reja
# ---------------------------------------------------------------------------
WEEK_PLAN = [
    ("Dushanba", "reels", "new", "Yangilik — do'konda nima yangi?"),
    ("Seshanba", "carousel", "price", "Hafta narxlari — 5 ta asosiy mahsulot"),
    ("Chorshanba", "reels", "delivery", "Eltib berish xizmati — buyurtmadan eshikgacha"),
    ("Payshanba", "post", "new", "Yangi kolleksiya / mahsulot tanishtiruvi"),
    ("Shanba", "reels", "promo", "Dam olish kuni aksiyasi — oilaviy xarid"),
]


def generate_plan(profile: dict) -> dict:
    name = profile.get("name") or "Biznesingiz"
    days = []
    for day, fmt, topic, title in WEEK_PLAN:
        post = generate_post(profile, topic, fmt)
        days.append(
            {
                "day": day,
                "format": post["format"],
                "topic": title,
                "sells": post["sells"],
                "text": post["text"],
                "score": post["score"],
            }
        )
    return {"business": name, "days": days}


def get_hooks(niche: str) -> list:
    return HOOKS.get(niche) or HOOKS["other"]


# ---------------------------------------------------------------------------
# Sotuv maslahatlari
# ---------------------------------------------------------------------------
SALES_TIPS = [
    {
        "title": "Aksiya mexanikasi",
        "text": "Har hafta bitta mahsulotga chegirma e'lon qiling — odamlar aynan "
        "shu mahsulot uchun kelib, yonidan yana 2–3 ta narsa oladi. "
        "Aksiya muddatini aniq yozing: \"faqat shanba\" degan so'z shoshiltiradi.",
    },
    {
        "title": "Direct javob shablonlari",
        "text": "\"Narxi qancha?\" — \"Salom! Bugungi narx __ so'm. Buyurtma bersangiz, "
        "bugun yetkazib beramiz. Manzilingizni yozing 😊\"\n"
        "\"Yetkazib berasizmi?\" — \"Ha, mahallamizda bepul! Telegram'da buyurtmangizni "
        "qoldiring, 1 soatda yetkazamiz 🛵\"",
    },
    {
        "title": "Eski mijozni qaytarish",
        "text": "2 haftadan beri kelmagan mijozga yozing: \"Sizni sog'indik! Shu hafta "
        "sizga maxsus chegirma — keling, kutamiz ❤️\" Eski mijozni qaytarish "
        "yangisini topishdan 5 baravar arzon.",
    },
    {
        "title": "Postda narx yozish",
        "text": "Narxni yashirmang — narx yozilgan postga 2 baravar ko'p yozishadi. "
        "Narxdan qo'rqqan mijoz baribir xarid qilmaydi, narxni ko'rgan mijoz esa "
        "tayyor keladi.",
    },
    {
        "title": "Maktab yonidagi do'kon",
        "text": "Maktab ro'parasida bo'lsangiz, onalar — asosiy mijozingiz. "
        "Bolalar uchun mahsulot, tushlikka tayyor ovqat va arzon narx — "
        "shu uchlikni har hafta ko'rsating.",
    },
]


# ---------------------------------------------------------------------------
# Mosi maslahati — qoida asosida savol-javob (MVP)
# ---------------------------------------------------------------------------
MOSI_RULES = [
    (
        ("narx", "qancha", "narxi"),
        "Narxni postda ochiq yozing — narx yozilgan postga 2 baravar ko'p yozishadi. "
        "Narxni yashirish mijozni emas, sizni yo'qotadi. Hafta narxlari karuselini "
        "har seshanba chiqaring.",
    ),
    (
        ("reels", "video", "rolik"),
        "Reels — sizning eng kuchli format. Birinchi 3 soniyada hook bo'lishi shart: "
        "savol bering yoki kutilmagan narxni ayting. Haftasiga kamida 3 ta Reels "
        "chiqaring, har biri bitta mahsulot yoki bitta g'oya haqida.",
    ),
    (
        ("aksiya", "chegirma", "skidka"),
        "Aksiya har doim muddatli bo'lsin: \"faqat shu hafta\" yoki \"faqat shanba\". "
        "Muddat bo'lmasa, odam ertaga deb o'ylaydi — ertaga esa unutadi. "
        "Bitta mahsulotga chegirma qiling, qolganini to'liq narxda sotib oladi.",
    ),
    (
        ("obunachi", "follower", "auditoriya"),
        "Obunachi soni emas, mahalla muhim. 100 ta mahalla obunachisi 10 000 ta "
        "begona obunachidan qimmat — chunki ular haqiqatan xarid qiladi. "
        "Har postda manzil va telefonni yozing.",
    ),
    (
        ("direct", "javob", "mijoz yozsa"),
        "Direct'ga 1 soat ichida javob bering — kech javob buyurtmani yo'qotadi. "
        "Tayyor shablonlar: narx, yetkazib berish, manzil. Shablonlar \"Sotuv "
        "maslahatlari\" bo'limida.",
    ),
    (
        ("eltib", "yetkazib", "dostavka"),
        "Eltib berish — sizning ustunligingiz. Har postda eslatib turing: "
        "\"Telegram'da buyurtma bering — 1 soatda yetkazamiz 🛵\" "
        "Buyurtma boti yoki telefon raqamingiz har doim ko'rinib tursin.",
    ),
    (
        ("post", "kontent", "nima yozsam"),
        "Haftada 5 ta post yetarli: dushanba — yangilik, seshanba — narxlar, "
        "chorshanba — eltib berish, payshanba — yangi mahsulot, shanba — aksiya. "
        "Kontent reja bo'limida tayyor rejangiz bor — shundan boshlang.",
    ),
]


def mosi_answer(question: str, profile: dict) -> str:
    """Qoida asosida javob; mos qoida topilmasa — umumiy yo'nalish."""
    q = (question or "").lower()
    for keywords, answer in MOSI_RULES:
        if any(k in q for k in keywords):
            return answer
    name = profile.get("name") or "biznesingiz"
    return (
        f"Yaxshi savol! {name} uchun asosiy qoida: har bir post bitta narsani "
        "sotishi kerak — mahsulot, aksiya yoki qulaylik. Savolingizni aniqroq yozing: "
        "masalan, \"narxni qanday e'lon qilaman?\" yoki \"Reels uchun g'oya bering\". "
        "Yoki \"Post generatori\" bo'limida tayyor post oling — u profilingizga mos yoziladi."
    )


def week_key(today: date | None = None) -> str:
    """Hafta kaliti (dushanba sanasi) — bepul limit hisoblash uchun."""
    today = today or date.today()
    monday = today.fromordinal(today.toordinal() - today.weekday())
    return monday.isoformat()
