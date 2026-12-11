# Rekoson — DistroHub yordamchisi (Telegram bot + Mini App)

**Rekoson** — DistroHub yordamchisi: distributsiya, dilerlik, ombor va
savdo agentligi sohasidagi odamlar, shuningdek ishlab chiqaruvchilar va
katta omborlar uchun Telegram boti (@rekoson_bot) va Mini App.

**Nima bor:**
- 👤 **Profil** — suhbat: ism/kompaniya, rol (ishlab chiqaruvchi / diler /
  savdo agenti / omborchi), hudud, telefon, mahsulot yo'nalishi
- ✍️ **Shaxsiy brend** — post generatori va 1 haftalik kontent reja
  (ishonch + savdo; mavzu + format tanlab tayyor post)
- 🎬 **Hooklar** — Reels uchun birinchi 3 soniya jumlalari (rol bo'yicha)
- 🤝 **Dilerlik maslahatlari** — hudud, shartlar, ombor bilan ishlash, agentlik tartibi
- 🏭 **Ishlab chiqaruvchilar uchun** — diler/agent tanlash, boshqarish, motivatsiya, hisobot
- 🤖 **AI va dasturlar** — CRM, ombor hisobi, Telegram/Instagram savdo, AI tavsiyalari
- 💬 **Musodan so'rash** — savol-javob: profilga mos maslahat
- 📱 **Mini App** — botdagi funksiyalar Telegram ichida ochiladigan veb-ilovada
- 🆓 **Bepul tarif** — haftasiga 3 ta post (limit tugasa, obuna haqida xabar beriladi)

**Muhim qoida:** har bir post bitta savolga javob beradi — «Bu post nimani sotadi?»

## Texnologiya

- Python 3.12, Flask + Gunicorn (bitta web-servis)
- Bot API ga to'g'ridan-to'g'ri ulanish (webhook rejimi)
- Kontent — shablon + qoida asosida (`generator.py`), tashqi LLM kaliti kerak emas
- Ma'lumot — JSON fayl (`data/profiles.json`); Render bepul tarifida fayl ephemer,
  keyingi bosqichda PostgreSQL ga o'tkaziladi
- LLM ulanadigan bo'lsa, faqat `generator.py` dagi `generate_post`, `generate_plan`,
  `muso_answer` funksiyalari ichi almashadi — bot va Mini App o'zgarmaydi

## Fayllar

```
rekoson-smm/
├── app.py              # Flask: webhook + Mini App + API
├── bot.py              # Bot oqimi (menyu, profil: rol/hudud, generator)
├── generator.py        # Kontent dvigateli (shablonlar, hooklar, maslahatlar)
├── storage.py          # JSON saqlash (profil + bepul limit hisobi)
├── telegram_api.py     # Bot API chaqiruvlari (token faqat env dan)
├── requirements.txt
├── render.yaml         # Render deploy sozlamasi
├── webapp/             # Mini App (Telegram WebApp)
│   ├── index.html
│   ├── style.css
│   └── app.js
└── tests/              # 34 ta test (generator + webhook oqimi + API)
    ├── test_generator.py
    └── test_app.py
```

## Lokal ishga tushirish

```bash
cd rekoson-smm
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# Testlar (Telegram'ga hech narsa yuborilmaydi):
REKOSON_TEST_MODE=1 .venv/bin/python -m unittest discover -s tests

# Server (API + Mini App, bot test rejimida):
REKOSON_TEST_MODE=1 .venv/bin/python app.py
# http://127.0.0.1:5000/ — Mini App, /health, /api/post, /api/plan ...

# Botni haqiqiy token bilan lokal sinash (polling):
BOT_TOKEN=<tokenni Render panelidan emas, test uchun> POLLING=1 .venv/bin/python app.py
```

⚠️ **Tokenni hech qayerda yozmang** — na kodda, na faylda, na chatda.
Token faqat muhit o'zgaruvchisi (`BOT_TOKEN`) orqali beriladi.

## Deploy (Render, bepul)

### 1-qadam — GitHub'ga push qilish

```bash
cd rekoson-smm
git init
git add .
git commit -m "Rekoson — DistroHub yordamchisi: bot + Mini App"
git branch -M main
git remote add origin https://github.com/<github-username>/rekoson-smm.git
git push -u origin main
```

### 2-qadam — Render'da servis yaratish

1. https://dashboard.render.com → **New +** → **Web Service**
2. **Build and deploy from a Git repository** → `rekoson-smm` reposini tanlang
3. Render `render.yaml` ni avtomatik topadi — nom `rekoson-smm`, plan **Free**
4. **Environment** bo'limida qo'shing:
   - `BOT_TOKEN` — @BotFather dan olingan bot tokeni (faqat shu yerda!)
   - `WEBHOOK_URL` va `WEBAPP_URL` — allaqachon `render.yaml` da:
     `https://rekoson-smm.onrender.com` (servis nomi boshqacha bo'lsa, moslang)
5. **Create Web Service** — deploy 2–3 daqiqa davom etadi

### 3-qadam — Tekshirish

- `https://rekoson-smm.onrender.com/health` → `{"ok": true, ...}`
- `https://rekoson-smm.onrender.com/` → Mini App sahifasi ochiladi
- Telegram'da @rekoson_bot ga `/start` yozing — menyu chiqishi kerak

### 4-qadam — Mini App ni botga ulash (BotFather)

1. @BotFather → `/mybots` → @rekoson_bot → **Bot Settings** → **Menu Button**
2. **Configure Menu Button** → URL: `https://rekoson-smm.onrender.com/`
3. Endi bot chatida pastdagi menyu tugmasi Mini App ni ochadi

## Eslatmalar va cheklovlar (MVP)

- **Bepul tarif:** Render bepul servisi 15 daqiqa harakatsizlikdan keyin «uxlaydi»,
  birinchi so'rov 30–60 soniya kechikishi mumkin. Bu MVP uchun qabul qilinadi.
- **Ma'lumot saqlash:** profillar JSON faylda; servis qayta ishga tushsa yo'qolishi
  mumkin. Keyingi bosqichda PostgreSQL ulanadi.
- **To'lov (Click/Payme)** va **mutaxassislar marketpleysi** MVP ga kirmaydi —
  pilot natijasidan keyin qo'shiladi.
- **Avtomatik nashr qilish** yo'q — bot tayyor matnni beradi, foydalanuvchi o'zi joylaydi.
- **Musodan so'rash** hozir qoida asosida ishlaydi (kalit so'zlar bo'yicha);
  to'liq LLM javoblari keyingi bosqichda ulanadi.
