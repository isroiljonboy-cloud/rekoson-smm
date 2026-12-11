"""Rekoson — DistroHub yordamchisi: kontent generatori (shablon + qoida asosida).

Auditoriya: distributsiya, dilerlik, ombor va savdo agentligi sohasidagi
odamlar, shuningdek ishlab chiqaruvchilar va katta omborlar.

Tashqi LLM kaliti yo'q: barcha matnlar shu fayldagi shablonlar va qoidalar
asosida yasaladi. Keyin LLM ulanadigan bo'lsa, faqat shu fayldagi
`generate_post`, `generate_plan` va `muso_answer` funksiyalari ichi
almashtiriladi — bot ham, Mini App ham shu funksiyalarni chaqiradi.

Har bir kontent bitta savolga javob berishi kerak: "Bu post nimani sotadi?"
"""

from __future__ import annotations

from datetime import date

FREE_POSTS_PER_WEEK = 3

# Profil rollari (eski "nisha" maydoni o'rniga; eski profillar ham o'qiladi)
ROLES = {
    "manufacturer": "Ishlab chiqaruvchi",
    "dealer": "Diler / distributsiya",
    "agent": "Savdo agenti",
    "warehouse": "Omborchi / katta ombor",
}

# Eski profil qiymatlari yangi rollarga moslanadi (storage buzilmasligi uchun)
_LEGACY_ROLE_MAP = {
    "grocery": "dealer",
    "food": "agent",
    "other": "dealer",
}

# Orqaga moslik: eski importlar buzilmasin
NICHES = ROLES


def profile_role(profile: dict) -> str:
    """Profil rolini qaytaradi; eski 'niche' maydoni ham qabul qilinadi."""
    role = profile.get("role") or profile.get("niche") or "dealer"
    role = _LEGACY_ROLE_MAP.get(role, role)
    return role if role in ROLES else "dealer"


def profile_region(profile: dict) -> str:
    """Hudud; eski 'address' maydoni ham qabul qilinadi."""
    return profile.get("region") or profile.get("address") or ""


# ---------------------------------------------------------------------------
# Hooklar kutubxonasi — Reelsning birinchi 3 soniyasi (rol bo'yicha)
# ---------------------------------------------------------------------------
HOOKS = {
    "manufacturer": [
        "Mahsulotingiz do'konlarga yetmayaptimi? Sabab shu yerda",
        "Diler tanlashda 3 ta xato — uchinchisini ko'pchilik qiladi",
        "Hududingizda sotuv yo'qmi? Avval shu savolga javob bering",
        "Agentingiz ishlayaptimi yoki faqat hisobot yozadimi?",
        "Narxni tushirishdan oldin shu narsani tekshiring",
        "Bir hudud — nechta diler bo'lishi kerak?",
        "Omborda mahsulot turibdi, sotuv yo'q. Nima qilish kerak?",
        "Yangi mahsulotni bozorga chiqarishning birinchi qadami",
    ],
    "dealer": [
        "Do'kon egasi sizni eshitmayaptimi? Birinchi jumlangiz xato",
        "Hududingizda qaysi mahsulot tez ketadi — 30 soniyada aytaman",
        "Narx emas, ishonch sotadi. Mana isboti",
        "Bu hafta omborimizga nima keldi — ko'rsataman",
        "Do'koningizga yetkazib berish necha kunda? Bizda — ertaga",
        "Agent bilan dilerning farqi nimada? Ko'pchilik adashadi",
        "Qarzga berishdan oldin shu 3 narsani tekshiring",
        "Bir do'kondan ikkinchi buyurtmani qanday olish mumkin?",
    ],
    "agent": [
        "Bir kunda nechta do'konga kirish kerak? Hisoblab beraman",
        "Do'kon egasi «kerak emas» desa, nima deysiz?",
        "Marshrutni to'g'ri tuzsangiz, sotuv o'zi o'sadi",
        "Yangi mahsulotni birinchi marta qanday tanishtirish kerak?",
        "Hisobot yozishdan charchadingizmi? Oddiy usul bor",
        "Narx e'tiroziga javob — bitta jumla bilan",
        "Shaxsiy sahifangiz sotuvga yordam beradimi? Tekshirib ko'ring",
        "Hududingizdagi do'konlarni bilasizmi? Mana xarita usuli",
    ],
    "warehouse": [
        "Omborda tartib bo'lmasa, sotuv ham bo'lmaydi",
        "Mahsulot qayerda turganini 1 daqiqada topa olasizmi?",
        "Qoldiq hisobida eng ko'p uchraydigan xato",
        "Yuklashda vaqt yo'qotmaslikning oddiy tartibi",
        "Muddati o'tayotgan mahsulotni qanday nazorat qilish kerak?",
        "Omborchi ishi — faqat yuk tashish emas",
        "Inventarizatsiyani og'riqsiz o'tkazish mumkinmi?",
        "Dilerlar sizdan nima kutadi? 3 ta asosiy talab",
    ],
}


def get_hooks(role: str) -> list:
    role = _LEGACY_ROLE_MAP.get(role, role)
    return HOOKS.get(role) or HOOKS["dealer"]


# ---------------------------------------------------------------------------
# Post shablonlari: (mavzu, format) -> shablon
# Mavzular shaxsiy brend uchun: ishonch + savdo.
# ---------------------------------------------------------------------------
POST_TEMPLATES = {
    ("new", "post"): (
        "📦 Yangi mahsulot — {name}\n\n"
        "{product} endi bizda mavjud. Hududimizdagi do'konlar uchun "
        "barqaror yetkazib berish va aniq shartlar bilan ishlaymiz.\n"
        "{address_line}"
        "Narx va shartlarni bilish uchun yozing yoki qo'ng'iroq qiling.\n\n"
        "📲 {phone}\n\n{hashtags}"
    ),
    ("price", "post"): (
        "💲 Narx va shartlar — {name}\n\n"
        "Hamkorlikda eng muhimi — aniqlik. {product} bo'yicha "
        "ulgurji narx, minimal buyurtma va to'lov shartlarini ochiq aytamiz.\n\n"
        "Narxlar ro'yxatini olish uchun yozing — yuboramiz.\n\n"
        "📲 {phone}\n\n{hashtags}"
    ),
    ("promo", "post"): (
        "🤝 Hamkorlik taklifi — {name}\n\n"
        "{product} bo'yicha yangi hamkorlar qidiryapmiz. "
        "Do'koningizga barqaror yetkazib berish, aniq narx va "
        "o'z vaqtida hisob-kitob — shartlarimiz shu.\n\n"
        "{address_line}"
        "Qiziqsangiz, yozing — batafsil gaplashamiz.\n\n"
        "📲 {phone}\n\n{hashtags}"
    ),
    ("delivery", "post"): (
        "🚚 Yetkazib berish — {name}\n\n"
        "Buyurtmangizni kelishilgan kunda yetkazamiz. "
        "{product} omborda mavjud, marshrut bo'yicha ishlaymiz.\n"
        "{address_line}"
        "Buyurtma uchun yozing yoki qo'ng'iroq qiling.\n\n"
        "📲 {phone}\n\n{hashtags}"
    ),
    ("story", "post"): (
        "📌 Ish tajribamdan\n\n"
        "Men {name}da ishlayman — {product} yo'nalishida. "
        "Bu ishda eng muhimi: va'da bergan kunda yetkazish va "
        "narxni yashirmaslik. Hamkorlar aynan shunga qarab tanlaydi.\n\n"
        "Savolingiz bo'lsa, yozing — javob beraman.\n\n"
        "📲 {phone}\n\n{hashtags}"
    ),
    ("new", "reels"): (
        "🎬 Reels ssenariysi — \"Yangi mahsulot omborda\" (30–40 s)\n\n"
        "0–3 s (HOOK): \"Bu mahsulot hududimizga endi keldi — ko'rsataman!\"\n"
        "3–15 s: {product}ni omborda yaqindan ko'rsatish\n"
        "15–30 s: Kimlar uchun mos, narx va shartlar haqida qisqa\n"
        "30–40 s (CTA): \"Narxlar ro'yxati kerak bo'lsa, yozing! 📲 {phone}\"\n\n"
        "Ekrandagi yozuv: \"YANGI MAHSULOT 📦\"\n"
        "Tavsif: {name}da yangilik — {product}. {hashtags}"
    ),
    ("delivery", "reels"): (
        "🎬 Reels ssenariysi — \"Marshrut kuni\" (30 s)\n\n"
        "0–3 s (HOOK): \"Bugun nechta do'konga yetkazamiz? Birga ko'ramiz!\"\n"
        "3–15 s: Ombor, yuklash va marshrut boshlanishi\n"
        "15–25 s: Do'konga yetkazish, mahsulot javonda\n"
        "25–30 s (CTA): \"Sizning do'koningiz ham marshrutda bo'lsinmi? Yozing! 📲 {phone}\"\n\n"
        "Ekrandagi yozuv: \"YETKAZIB BERISH 🚚\"\n"
        "Tavsif: {name} — barqaror yetkazib berish. {hashtags}"
    ),
    ("promo", "reels"): (
        "🎬 Reels ssenariysi — \"Hamkor qidiryapmiz\" (30 s)\n\n"
        "0–3 s (HOOK): \"Hududingizda diler qidiryapsizmi? To'xtang!\"\n"
        "3–15 s: {product} va ish shartlari haqida\n"
        "15–25 s: Nima beramiz — yetkazib berish, aniq narx, hisob-kitob\n"
        "25–30 s (CTA): \"Batafsil ma'lumot uchun yozing! 📲 {phone}\"\n\n"
        "Ekrandagi yozuv: \"HAMKORLIK 🤝\"\n"
        "Tavsif: {name} hamkorlar qidiryapti. {hashtags}"
    ),
    ("price", "carousel"): (
        "🖼 Karusel — \"Narx va shartlar\" (5 slayd)\n\n"
        "1-slayd (muqova): \"Narx va shartlar 💲 — {name}\"\n"
        "2-slayd: {product} — ulgurji narx qanday shakllanadi\n"
        "3-slayd: Minimal buyurtma va yetkazib berish kunlari\n"
        "4-slayd: To'lov shartlari — aniq va ochiq\n"
        "5-slayd (CTA): \"Narxlar ro'yxatini olish uchun yozing 📲 {phone}\"\n\n"
        "{hashtags}"
    ),
    # --- Reels ssenariy (15–30 s, kadrma-kadr): ekrandagi + ovozli matn ---
    ("new", "scenario"): (
        "🎬 Reels ssenariy — \"Yangi mahsulot\" (25 s)\n\n"
        "0–3 s (HOOK): \"{name}ga yangi mahsulot keldi — ko'rib chiqing!\"\n"
        "3–8 s: {product}ni omborda yaqindan ko'rsatish\n"
        "8–15 s: Kimlar uchun mos — qaysi do'konlarga ketadi\n"
        "15–20 s: Narx va shartlar haqida qisqa\n"
        "20–25 s (CTA): \"Narxlar ro'yxati kerak bo'lsa, yozing! 📲 {phone}\"\n\n"
        "Ekrandagi matn: \"YANGI 📦 {product}\"\n"
        "Ovozli matn: \"Bugun {name}da yangilik — {product} omborda. "
        "Hududdagi do'konlar uchun barqaror yetkazib beramiz.\"\n"
        "Tavsif: {name}da yangilik! {hashtags}"
    ),
    ("price", "scenario"): (
        "🎬 Reels ssenariy — \"Narx va shartlar\" (20 s)\n\n"
        "0–3 s (HOOK): \"Narxni yashiradiganlar bilan ishlamang!\"\n"
        "3–8 s: {product} va narxlar ro'yxatini ko'rsatish\n"
        "8–14 s: Minimal buyurtma va to'lov shartlari\n"
        "14–20 s (CTA): \"Narxlar ro'yxatini yozib oling 📲 {phone}\"\n\n"
        "Ekrandagi matn: \"NARX VA SHARTLAR 💲\"\n"
        "Ovozli matn: \"{name}da shartlar ochiq: {product} bo'yicha narx, "
        "minimal buyurtma va to'lov — hammasi aniq yozilgan.\"\n"
        "Tavsif: Narx va shartlar — {name}. {hashtags}"
    ),
    ("promo", "scenario"): (
        "🎬 Reels ssenariy — \"Hamkorlik taklifi\" (20 s)\n\n"
        "0–3 s (HOOK): \"Yangi hamkorlar qidiryapmiz!\"\n"
        "3–8 s: {product}ni ko'rsatish\n"
        "8–14 s: Nima beramiz — yetkazib berish, aniq narx, hisob-kitob\n"
        "14–20 s (CTA): \"Qiziqsangiz, yozing! 📲 {phone}\"\n\n"
        "Ekrandagi matn: \"HAMKORLIK 🤝\"\n"
        "Ovozli matn: \"{name} {product} bo'yicha yangi hamkorlar qidiryapti. "
        "Shartlar aniq, yetkazib berish barqaror. Yozing, gaplashamiz.\"\n"
        "Tavsif: Hamkorlik taklifi — {name}. {hashtags}"
    ),
    ("delivery", "scenario"): (
        "🎬 Reels ssenariy — \"Yetkazib berish kuni\" (25 s)\n\n"
        "0–3 s (HOOK): \"Buyurtma kelishilgan kunda yetadimi? Bizda — ha!\"\n"
        "3–8 s: Omborda buyurtma yig'ilishi\n"
        "8–15 s: Yuklash va marshrut\n"
        "15–20 s: Do'konga yetkazish, qabul qilish\n"
        "20–25 s (CTA): \"Buyurtma uchun yozing! 📲 {phone}\"\n\n"
        "Ekrandagi matn: \"YETKAZIB BERISH 🚚\"\n"
        "Ovozli matn: \"{name} buyurtmani kelishilgan kunda yetkazadi. "
        "{product} omborda mavjud, marshrut aniq.\"\n"
        "Tavsif: {name} — yetkazib berish. {hashtags}"
    ),
    ("story", "scenario"): (
        "🎬 Reels ssenariy — \"Tajriba va ishonch\" (20 s)\n\n"
        "0–3 s (HOOK): \"Bu ishda ishonch qanday quriladi?\"\n"
        "3–10 s: Ish jarayoni — ombor, marshrut, do'konlar\n"
        "10–16 s: Asosiy qoida: va'da bergan kunda yetkazish\n"
        "16–20 s (CTA): \"Savolingiz bo'lsa, yozing! 📲 {phone}\"\n\n"
        "Ekrandagi matn: \"ISHONCH 📌\"\n"
        "Ovozli matn: \"Men {name}da {product} yo'nalishida ishlayman. "
        "Eng muhimi — aniq narx va o'z vaqtida yetkazish.\"\n"
        "Tavsif: Ish tajribamdan — {name}. {hashtags}"
    ),
    ("new", "carousel"): (
        "🖼 Karusel — \"Yangi mahsulot\" (5 slayd)\n\n"
        "1-slayd (muqova): \"Yangi mahsulot 📦 — {name}\"\n"
        "2-slayd: {product} — birinchi tanishuv\n"
        "3-slayd: Qaysi do'konlar uchun mos\n"
        "4-slayd: Narx va yetkazib berish shartlari\n"
        "5-slayd (CTA): \"Narxlar ro'yxati uchun yozing 📲 {phone}\"\n\n"
        "{hashtags}"
    ),
    # --- Telegram kanal posti: e'lon uslubida, qisqa, pin qilishga mos ---
    ("new", "tg_channel"): (
        "📢 YANGI MAHSULOT — {name}\n\n"
        "{product} omborda mavjud. Hududdagi do'konlar uchun "
        "barqaror yetkazib berish bilan ishlaymiz.\n"
        "{address_line}"
        "Narx va shartlar uchun yozing.\n\n"
        "👉 Aloqa: {phone}"
    ),
    ("price", "tg_channel"): (
        "💲 Narx va shartlar — {name}\n\n"
        "{product} bo'yicha ulgurji narx, minimal buyurtma va "
        "to'lov shartlari aniq yozilgan.\n\n"
        "Narxlar ro'yxatini olish uchun yozing — yuboramiz.\n\n"
        "📲 {phone}"
    ),
    ("promo", "tg_channel"): (
        "🤝 HAMKORLIK TAKLIFI — {name}\n\n"
        "{product} bo'yicha yangi hamkorlar qidiryapmiz.\n"
        "Barqaror yetkazib berish, aniq narx, o'z vaqtida hisob-kitob.\n\n"
        "{address_line}"
        "📲 Aloqa: {phone}\n\n"
        "📌 Yangiliklar shu kanalda — obuna bo'lib qoling!"
    ),
    ("delivery", "tg_channel"): (
        "🚚 Yetkazib berish — {name}\n\n"
        "Buyurtmangizni kelishilgan kunda yetkazamiz.\n"
        "{product} omborda mavjud.\n\n"
        "👉 Buyurtma: {phone}"
    ),
    ("story", "tg_channel"): (
        "📌 Ish tajribamdan — {name}\n\n"
        "{product} yo'nalishida ishlayman. Bu ishda eng muhimi: "
        "va'da bergan kunda yetkazish va narxni yashirmaslik.\n\n"
        "Savolingiz bo'lsa, yozing.\n\n"
        "📲 {phone}"
    ),
    # --- Telegram guruh posti: samimiy, muloqotga chaqiruvchi, savol bilan ---
    ("new", "tg_group"): (
        "Salom, hamkasblar! 👋\n\n"
        "{name}ga yangi mahsulot keldi — {product}. "
        "Hududingizda bu mahsulotga talab qanday? 😊\n\n"
        "Narx va shartlarni bilmoqchi bo'lsangiz, yozing.\n\n"
        "📲 {phone}\n\n"
        "💬 Savol: sizning hududingizda qaysi mahsulot eng tez ketadi? Izohda yozing!"
    ),
    ("price", "tg_group"): (
        "Hamkasblar, narx masalasida bir savol 💲\n\n"
        "{name}da {product} bo'yicha shartlar ochiq: ulgurji narx, "
        "minimal buyurtma va to'lov aniq yozilgan.\n\n"
        "Siz hamkor tanlashda avval nimaga qaraysiz — narxgami yoki yetkazib berish barqarorligigami? 👇\n\n"
        "📲 {phone}"
    ),
    ("promo", "tg_group"): (
        "🤝 Hamkasblar, hamkorlik taklifimiz bor!\n\n"
        "{name} {product} bo'yicha yangi hamkorlar qidiryapti. "
        "Barqaror yetkazib berish va aniq shartlar bilan ishlaymiz.\n\n"
        "Qiziqayotganlar 👍 bosib qo'ying — batafsil yozib yuboramiz!\n\n"
        "{address_line}"
        "📲 {phone}\n\n"
        "📊 So'rovnoma g'oyasi: \"Hamkorlikda sizga nima muhim? — 1) Narx 2) Yetkazib berish 3) To'lov sharti\""
    ),
    ("delivery", "tg_group"): (
        "Hamkasblar, bir savol: yetkazib berishda eng ko'p nima muammo bo'ladi? 🙂\n\n"
        "{name} buyurtmani kelishilgan kunda yetkazadi — {product} omborda mavjud 🚚\n\n"
        "Sizning tajribangizda kechikish sababi ko'pincha nima bo'ladi? Yozing, muhokama qilamiz 👇\n\n"
        "📲 Buyurtma: {phone}"
    ),
    ("story", "tg_group"): (
        "Hamkasblar, bugun tajriba almashamiz 📌\n\n"
        "Men {name}da {product} yo'nalishida ishlayman. "
        "Xulosam oddiy: va'da bergan kunda yetkazish — ishonchning asosi.\n\n"
        "Sizning ishda eng muhim qoida qaysi? Izohda yozing 👇\n\n"
        "📲 {phone}\n\n"
        "📊 So'rovnoma g'oyasi: \"Ishonch nimadan quriladi? — 1) Aniqlik 2) Narx 3) Tezlik\""
    ),
}

TOPIC_NAMES = {
    "new": "Yangi mahsulot",
    "price": "Narx va shartlar",
    "promo": "Hamkorlik taklifi",
    "delivery": "Yetkazib berish / ombor",
    "story": "Tajriba va ishonch",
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
    "manufacturer": "#ishlabchiqarish #distributsiya #dilerlik #ulgurji #hamkorlik",
    "dealer": "#dilerlik #distributsiya #ulgurji #yetkazibberish #hamkorlik",
    "agent": "#savdoagenti #distributsiya #shaxsiybrend #sotuv #hamkorlik",
    "warehouse": "#ombor #logistika #distributsiya #yetkazibberish #hamkorlik",
}


def _fill(profile: dict, template: str) -> str:
    name = profile.get("name") or "Kompaniyangiz"
    phone = profile.get("phone") or "telefon raqamingizni yozing"
    product = profile.get("product") or "mahsulotlarimiz"
    region = profile_region(profile)
    address_line = f"📍 {region}\n" if region else ""
    role = profile_role(profile)
    return template.format(
        name=name,
        phone=phone,
        product=product,
        address_line=address_line,
        hashtags=HASHTAGS.get(role, HASHTAGS["dealer"]),
    )


def generate_post(profile: dict, topic: str, fmt: str) -> dict:
    """Tayyor post matni + u nimani sotishi haqida izoh."""
    template = POST_TEMPLATES.get((topic, fmt))
    if template is None:
        template = POST_TEMPLATES.get((topic, "post")) or POST_TEMPLATES[("new", "post")]
        fmt = "post" if (topic, "post") in POST_TEMPLATES else fmt
    sells = {
        "new": "Yangi mahsulotni sotadi — hamkorga yozish sababi beradi.",
        "price": "Narx shaffofligini sotadi — ishonch uyg'otadi.",
        "promo": "Hamkorlikni sotadi — yangi diler/do'kon jalb qiladi.",
        "delivery": "Barqarorlikni sotadi — kelishilgan kunda yetkazish.",
        "story": "Ishonchni sotadi — tajriba shaxsiy brendni kuchaytiradi.",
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
    "buyurtma", "yozing", "qo'ng'iroq", "telefon", "bog'laning",
    "bugun", "hozir", "oling", "bosib",
)
BENEFIT_WORDS = (
    "arzon", "yangi", "bepul", "chegirma", "tez", "sifat", "hamkorlik",
    "barqaror", "aniq", "yetkazib",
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
        tips.append("Raqam qo'shing — narx, muddat yoki son (masalan, \"2 kunda yetkazamiz\").")
    if not any(w in low for w in CTA_WORDS):
        tips.append("Oxirida aniq CTA qo'shing: \"Narxlar ro'yxati uchun yozing\".")
    if n > 400:
        tips.append("Matnni qisqartiring — Reels'da qisqa matn ko'proq o'qiladi.")
    if n < 40:
        tips.append("Matn juda qisqa — mahsulot yoki shartlar haqida bitta jumla qo'shing.")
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
    name = profile.get("name") or "Kompaniyangiz"
    phone = profile.get("phone") or "telefon raqamingizni yozing"
    product = profile.get("product") or "mahsulotlarimiz"
    role = profile_role(profile)
    topic = (topic_text or "").strip() or product
    hashtags = HASHTAGS.get(role, HASHTAGS["dealer"])

    hook_texts = [
        f"{topic} — 30 soniyada ko'rsataman!",
        *get_hooks(role)[:2],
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
            "shot": f"{product}ni omborda yaqindan ko'rsatish",
            "onscreen": topic.upper(),
            "voiceover": f"Bugun {name}da — {topic}. Shartlar aniq, yetkazib berish barqaror.",
        },
        {
            "time": "8–15 s",
            "shot": "Foyda: hamkorga nima beradi?",
            "onscreen": "NIMA UCHUN BIZ?",
            "voiceover": "Nima uchun aynan biz? Aniq narx, kelishilgan kunda yetkazish, ochiq hisob-kitob.",
        },
        {
            "time": "15–25 s",
            "shot": "Ish jarayoni — ombor, marshrut, do'konlar",
            "onscreen": "ISH JARAYONI 📌",
            "voiceover": "Hamkorlar qayta buyurtma beradi — chunki va'da bajariladi.",
        },
        {
            "time": "25–30 s",
            "shot": f"CTA: telefon va Telegram — {phone}",
            "onscreen": "YOZING — NARXLAR RO'YXATI 📲",
            "voiceover": f"Narxlar ro'yxati kerak bo'lsa, yozing — {phone}.",
        },
    ]
    caption = (
        f"{topic} 📦\n\n"
        f"{name} — aniq shartlar va barqaror yetkazib berish. "
        f"Aloqa: {phone}\n\n{hashtags}"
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
            "Boshqa hook bilan qayta sinang: savol bering yoki aniq shartni ayting. "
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
# Haftalik kontent reja — shaxsiy brend uchun (ishonch + savdo)
# ---------------------------------------------------------------------------
WEEK_PLAN = [
    ("Dushanba", "reels", "new", "Yangi mahsulot — omborda nima bor?"),
    ("Seshanba", "carousel", "price", "Narx va shartlar — ochiq ma'lumot"),
    ("Chorshanba", "reels", "delivery", "Marshrut kuni — yetkazib berish jarayoni"),
    ("Payshanba", "post", "story", "Tajriba va ishonch — ish qoidam"),
    ("Shanba", "reels", "promo", "Hamkorlik taklifi — yangi hamkorlar uchun"),
]


def generate_plan(profile: dict) -> dict:
    name = profile.get("name") or "Kompaniyangiz"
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


# ---------------------------------------------------------------------------
# Maslahatlar bo'limlari
# ---------------------------------------------------------------------------
DEALER_TIPS = [
    {
        "title": "Hudud tanlash",
        "text": "Hududda do'konlar sonini va raqobatchilarni sanab chiqing. "
        "Kichik hududda tartibli ishlash katta hududda tartibsiz ishlashdan "
        "yaxshi: har do'konga o'z kunida yetib borasiz.",
    },
    {
        "title": "Shartlarni yozma kelishish",
        "text": "Narx, minimal buyurtma, to'lov muddati va qaytarish tartibini "
        "ish boshlashdan oldin yozma kelishing. Og'zaki kelishuv nizoda "
        "hech kimni qutqarmaydi.",
    },
    {
        "title": "Ombor bilan ishlash",
        "text": "Buyurtmani oldindan, aniq ro'yxat bilan bering va qoldiqni "
        "haftada bir marta tekshiring. Omborda yo'q mahsulotni do'konga "
        "va'da qilmang — ishonch shundan buziladi.",
    },
    {
        "title": "Agentlik tartibi",
        "text": "Marshrut kunlarini belgilang: qaysi kun qaysi hudud. "
        "Har tashrifda 3 narsa: qoldiq tekshirish, yangi buyurtma, "
        "to'lov masalasi. Tartib bo'lsa, sotuv ham o'sadi.",
    },
    {
        "title": "Qarzga berish",
        "text": "Yangi hamkorga birinchi buyurtmalarni kichik hajmda va "
        "qisqa muddat bilan bering. To'lov tartibini ko'rgandan keyingina "
        "limitni oshiring.",
    },
]

MANUFACTURER_TIPS = [
    {
        "title": "Diler tanlash",
        "text": "Avval 3 narsani tekshiring: ombori va transporti bormi, "
        "hududda do'konlar bilan aloqasi qanday, avval kimlar bilan "
        "ishlagan. Katta va'da emas, aniq reja so'rang.",
    },
    {
        "title": "Hudud taqsimoti",
        "text": "Bir hududga bitta mas'ul diler belgilang — ikki diler "
        "bir hududda narx urushi boshlaydi. Hudud chegarasini yozma "
        "kelishing.",
    },
    {
        "title": "Agentlarni boshqarish",
        "text": "Agentga aniq vazifa bering: kuniga nechta do'kon, qaysi "
        "mahsulotga urg'u, hisobot qachon. Vazifa aniq bo'lmasa, "
        "hisobot ham aniq bo'lmaydi.",
    },
    {
        "title": "Motivatsiya",
        "text": "Bonusni faqat sotuv hajmiga emas, to'lov yig'ilishiga ham "
        "bog'lang. Aks holda ombor bo'shaydi, pul esa kelmaydi. "
        "Shartlarni oy boshida e'lon qiling, o'rtada o'zgartirmang.",
    },
    {
        "title": "Hisobot tizimi",
        "text": "Haftalik qisqa hisobot yetarli: sotuv, qoldiq, qarzlar, "
        "yangi do'konlar. Raqamlar bitta jadvalda bo'lsa, muammoni "
        "erta ko'rasiz.",
    },
]

AI_TIPS = [
    {
        "title": "CRM — mijozlar bazasi",
        "text": "Do'konlar ro'yxati, aloqa va buyurtma tarixini bitta "
        "joyda saqlang. Boshida oddiy jadval ham yetadi; muhimi — "
        "ma'lumot bitta odamning xotirasida qolmasligi.",
    },
    {
        "title": "Ombor hisobi",
        "text": "Kirim-chiqim va qoldiqni elektron hisobda yuriting. "
        "Har hafta qoldiqni amalda sanab, hisob bilan solishtiring — "
        "farq chiqsa, sababini o'sha kuni toping.",
    },
    {
        "title": "Telegram orqali savdo",
        "text": "Narxlar ro'yxati va yangiliklarni kanal yoki guruhda "
        "e'lon qiling, buyurtmani bot yoki yozishma orqali qabul qiling. "
        "Har e'londa aloqa raqami bo'lsin.",
    },
    {
        "title": "Instagram — shaxsiy brend",
        "text": "Haftada 3–5 post: mahsulot, ish jarayoni, tajriba. "
        "Maqsad — obunachi soni emas, hududdagi do'kon egalarining "
        "sizni tanishi va ishonishi.",
    },
    {
        "title": "AI yordamchilar",
        "text": "Post matni, e'lon va hisobot shablonlarini AI bilan "
        "tayyorlang, lekin narx va shartlarni o'zingiz tekshiring. "
        "AI yozadi, qarorni siz qabul qilasiz.",
    },
]

TIPS_SECTIONS = {
    "dealer": DEALER_TIPS,
    "manufacturer": MANUFACTURER_TIPS,
    "ai": AI_TIPS,
}

# Orqaga moslik: eski nom
SALES_TIPS = DEALER_TIPS


def get_tips(section: str = "dealer") -> list:
    return TIPS_SECTIONS.get(section) or DEALER_TIPS


# ---------------------------------------------------------------------------
# Musodan so'rash — qoida asosida savol-javob
# ---------------------------------------------------------------------------
MUSO_RULES = [
    (
        ("hudud", "territoriya", "rayon"),
        "Hududni tanlashda 3 narsaga qarang: do'konlar soni, raqobatchilar "
        "va yetkazib berish masofasi. Kichik hududda tartibli ishlash "
        "katta hududda tartibsiz ishlashdan yaxshi. Batafsil — "
        "\"Dilerlik maslahatlari\" bo'limida.",
    ),
    (
        ("diler bo'l", "dilerlikni boshla", "distributsiya boshla", "agent bo'l"),
        "Boshlash tartibi: 1) mahsulot va hududni tanlang; 2) shartlarni "
        "yozma kelishing (narx, minimal buyurtma, to'lov); 3) kichik "
        "hajmdan boshlab, to'lov tartibini ko'ring; 4) marshrut kunlarini "
        "belgilang. Birinchi oy maqsad — tartib, katta hajm emas.",
    ),
    (
        ("dilerni qanday", "diler tanla", "agentni qanday", "agent tanla", "hamkorni qanday", "hamkor tanla"),
        "Diler tanlashda tekshiring: ombor va transport bormi, hududda "
        "do'konlar bilan aloqasi qanday, avval kimlar bilan ishlagan. "
        "Katta va'da emas, aniq reja so'rang. Batafsil — "
        "\"Ishlab chiqaruvchilar uchun\" bo'limida.",
    ),
    (
        ("motivatsiya", "bonus", "rag'bat"),
        "Bonusni faqat sotuv hajmiga emas, to'lov yig'ilishiga ham "
        "bog'lang. Shartlarni oy boshida e'lon qiling va o'rtada "
        "o'zgartirmang — ishonch shundan quriladi.",
    ),
    (
        ("hisobot", "otchyot", "nazorat"),
        "Haftalik qisqa hisobot yetarli: sotuv, qoldiq, qarzlar, yangi "
        "do'konlar. Raqamlar bitta jadvalda bo'lsa, muammoni erta "
        "ko'rasiz. Agentga vazifani aniq bering: kuniga nechta do'kon, "
        "hisobot qachon.",
    ),
    (
        ("ombor", "qoldiq", "inventar"),
        "Ombor tartibi: har mahsulotning o'z joyi, kirim-chiqim elektron "
        "hisobda, haftada bir marta qoldiq tekshiruvi. Omborda yo'q "
        "mahsulotni hamkorga va'da qilmang. Batafsil — \"AI va dasturlar\" "
        "bo'limida.",
    ),
    (
        ("crm", "dastur", "elektron", "hisob kitob", "hisob-kitob"),
        "Boshida oddiy jadval ham yetadi: do'konlar ro'yxati, aloqa, "
        "buyurtma va to'lov tarixi bitta joyda bo'lsin. Hajm o'sganda "
        "CRM va ombor dasturiga o'tasiz. Batafsil — \"AI va dasturlar\" "
        "bo'limida.",
    ),
    (
        ("ai", "sun'iy intellekt", "chatgpt", "neyrotarmoq"),
        "AI dan post matni, e'lon va hisobot shablonlari tayyorlashda "
        "foydalaning. Lekin narx va shartlarni o'zingiz tekshiring: "
        "AI yozadi, qarorni siz qabul qilasiz.",
    ),
    (
        ("shaxsiy brend", "instagram", "sahifa", "obunachi"),
        "Shaxsiy brend maqsadi — obunachi soni emas, hududdagi do'kon "
        "egalarining sizni tanishi. Haftada 3–5 post: mahsulot, ish "
        "jarayoni, tajriba. \"Shaxsiy brend\" bo'limida tayyor post va "
        "haftalik reja bor.",
    ),
    (
        ("reels", "video", "rolik", "hook"),
        "Reelsning birinchi 3 soniyasi hal qiladi: savol bering yoki "
        "aniq shartni ayting. Ombordagi mahsulot, marshrut va ish "
        "jarayoni — tayyor mavzular. \"Hooklar\" bo'limida rolga mos "
        "hooklar bor.",
    ),
    (
        ("narx", "qancha", "narxi", "chegirma"),
        "Narx va shartlarni ochiq ayting — yashirilgan narx ishonchni "
        "yo'qotadi. Ulgurji narx, minimal buyurtma va to'lov muddatini "
        "yozma kelishing. Narxlar ro'yxatini so'ragan hamkorga o'sha "
        "kuni yuboring.",
    ),
    (
        ("qarz", "nasiya", "to'lov kechik"),
        "Yangi hamkorga kichik hajm va qisqa muddat bilan boshlang. "
        "To'lov kechiksa, yangi buyurtmadan oldin eski qarz masalasini "
        "hal qiling. Limitni faqat tartibli to'lovdan keyin oshiring.",
    ),
    (
        ("do'kon top", "mijoz top", "yangi do'kon", "sotuv oshir", "sotuvni oshir"),
        "Yangi do'kon topishda marshrut tartibi yordam beradi: hududni "
        "kunlarga bo'ling, har tashrifda qoldiq, buyurtma va to'lov "
        "masalasini ko'ring. Shaxsiy sahifangiz ham do'kon egalariga "
        "sizni tanitadi.",
    ),
    (
        ("telegram", "kanal", "guruh"),
        "Telegramda narxlar ro'yxati va yangiliklarni e'lon qiling, "
        "buyurtmani yozishma orqali qabul qiling. Har e'londa aloqa "
        "raqami bo'lsin. DistroHub kanalida e'lon berish ham yangi "
        "hamkor topishga yordam beradi.",
    ),
    (
        ("post", "kontent", "nima yozsam"),
        "Haftada 5 ta post yetarli: dushanba — yangi mahsulot, seshanba — "
        "narx va shartlar, chorshanba — yetkazib berish, payshanba — "
        "tajriba, shanba — hamkorlik taklifi. \"Kontent reja\" bo'limida "
        "tayyor rejangiz bor.",
    ),
]


def muso_answer(question: str, profile: dict) -> str:
    """Qoida asosida javob; mos qoida topilmasa — umumiy yo'nalish."""
    q = (question or "").lower()
    for keywords, answer in MUSO_RULES:
        if any(k in q for k in keywords):
            return answer
    name = profile.get("name") or "ishingiz"
    return (
        f"Yaxshi savol! {name} uchun asosiy qoida: shartlar aniq, "
        "yetkazib berish barqaror, hisob-kitob ochiq bo'lsin. "
        "Savolingizni aniqroq yozing: masalan, \"hududni qanday tanlayman?\", "
        "\"dilerni qanday tanlayman?\" yoki \"shaxsiy brendni qanday quraman?\". "
        "Yoki menyudagi bo'limlardan birini oching — u yerda tayyor "
        "maslahatlar bor."
    )


# Orqaga moslik: eski funksiya nomi
mosi_answer = muso_answer


def week_key(today: date | None = None) -> str:
    """Hafta kaliti (dushanba sanasi) — bepul limit hisoblash uchun."""
    today = today or date.today()
    monday = today.fromordinal(today.toordinal() - today.weekday())
    return monday.isoformat()
