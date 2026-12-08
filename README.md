# Modli O'yinlar — Telegram Bot va Web App

Ushbu repository Telegram bot (`bot.py`) va uning Web App sayti (`index.html` + `config.js`) ni **GitHub Pages** hamda **Render** orqali ishlatish uchun tayyorlangan.

## Tuzilishi

- `index.html` va `config.js` — foydalanuvchi katalogi (`/?m=user`) va admin paneli (`/?m=admin`), GitHub Pages uchun tayyor.
- `bot.py` — `aiogram` Telegram bot + `aiohttp` API server (CORS, `/health`, `PORT` va `0.0.0.0` Render qo'llab-quvvatlashi bilan).
- `requirements.txt`, `render.yaml`, `.python-version` — Render'ga deploy qilish uchun.
- `.env.example` — muhit o'zgaruvchilari namunasi (haqiqiy `.env` fayli `.gitignore` orqali yashirilgan va GitHub'ga yuklanmaydi).

---

## 1. Render'ga botni deploy qilish

1. [Render Dashboard](https://dashboard.render.com/) ga kiring.
2. **New +** -> **Web Service** (yoki **Blueprint**) ni tanlang va ushbu GitHub repozitoriyni ulang.
3. Sozlamalar (`render.yaml` avtomatik o'qiladi, qo'lda kiritsangiz):
   - **Runtime**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `python bot.py`
   - **Health Check Path**: `/health`
4. **Environment Variables** bo'limida o'zingizdagi `.env` dan quyidagilarni kiriting:
   - `BOT_TOKEN` — BotFather bergan bot tokeni
   - `ADMIN_ID` — Telegram ID raqamingiz
   - `WEBAPP_URL` — GitHub Pages sayt manzili (oxirida `/` belgisisiz), masalan:
     `https://modlioyinlar-bot.github.io/modlioyinlar`
5. **Deploy Web Service** tugmasini bosing va Render bergan URL ni oling (masalan: `https://modlioyinlar-bot.onrender.com`).

---

## 2. GitHub Pages saytini Render botiga ulash

1. Render servisingiz tayyor bo'lgach, repodagi [`config.js`](config.js) faylini oching.
2. Render bergan manzilni yozing (oxirida `/` siz):
   ```js
   window.MODLI_API_BASE = "https://modlioyinlar-bot.onrender.com";
   ```
3. O'zgarishni commit qilib push qiling — GitHub Pages bir necha soniyada yangilanadi.

---

## Muhim eslatmalar

- **Xavfsizlik**: Hech qachon `.env` faylini yoki `BOT_TOKEN` ni GitHub'ga yuklamang.
- **Render Free tarif**: Bepul tarifda 15 daqiqa HTTP so'rov bo'lmasa servis uxlab qoladi va disk qayta tiklanganda `games.db` yangilanishi mumkin. Bot ichidagi **Avto zaxira** (`games.db` ni Telegram'ga yuborish) funksiyasidan foydalaning yoki doimiy disk (Persistent Disk + `DB_PATH=/var/data/games.db`) ulang.
- **Tekshirish**: Botda `/webapp` buyrug'ini yuborib Web App holatini tekshirishingiz mumkin.
