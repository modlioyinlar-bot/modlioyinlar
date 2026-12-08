import asyncio
import sqlite3
import time
import os
import re
import random
import json
import importlib.util
import html as html_lib
from urllib.parse import quote
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, F, BaseMiddleware
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup,
    InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove,
    LabeledPrice, PreCheckoutQuery, FSInputFile, InputMediaPhoto, WebAppInfo, BufferedInputFile
)
from aiogram.filters import Command, StateFilter
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

# ============================================
# ⚙️ SOZLAMALAR
# ============================================
def _load_env():
    """.env faylini (bot fayli yonidagi yoki joriy papkadagi) o'qiydi. Tizim o'zgaruvchilari ustun turadi."""
    for d in (os.path.dirname(os.path.abspath(__file__)), os.getcwd()):
        path = os.path.join(d, ".env")
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k, v = k.strip(), v.strip()
                if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                    v = v[1:-1]
                os.environ.setdefault(k, v)

_load_env()
BOT_TOKEN = (os.getenv("BOT_TOKEN") or "").strip()
WEBAPP_URL = (os.getenv("WEBAPP_URL") or "").strip().strip('"').strip("'").rstrip("/")   # https://admin.domen.uz — bo'sh bo'lsa Web App o'chiq
def web_ok() -> bool:
    """Telegram faqat https:// manzilli Web App tugmasini qabul qiladi (aks holda butun menyu xato beradi)."""
    return WEBAPP_URL.startswith("https://") and len(WEBAPP_URL) > 12
try:
    ADMIN_ID = int((os.getenv("ADMIN_ID") or "").strip())   # 👑 EGA ID
except ValueError:
    ADMIN_ID = 0
if not BOT_TOKEN or ":" not in BOT_TOKEN:
    raise SystemExit("❌ BOT_TOKEN topilmadi. Bot yonidagi .env fayliga BOT_TOKEN=... yozing.")
if not ADMIN_ID:
    raise SystemExit("❌ ADMIN_ID topilmadi yoki noto'g'ri. .env fayliga ADMIN_ID=raqam yozing.")

# ============================================
# 😀 PREMIUM EMOJI ID LAR
# ============================================
EMOJI_SALOM = "5312345830382910731"
EMOJI_APK = "5271604874419647061"
EMOJI_ADMIN = "5278664220106335112"
EMOJI_ADMIN_BTN = "5278664220106335112"
EMOJI_GAME = "6240210026477130678"
EMOJI_BROADCAST = "5220046725493828505"
EMOJI_STATS = "5276314331829546178"
EMOJI_ADD_GAME = "5460704794039566340"
EMOJI_DEL_GAME = "5472027384393776037"
EMOJI_CHANNEL = "5235588635885054955"
EMOJI_USERS = "5282843764451195532"
EMOJI_BACK = "5983279327574233274"

EMOJI_USER_ITEM = "5316881354502192070"
EMOJI_NEXT = "5355201052717107202"
EMOJI_PREV = "5357157783982588106"

EMOJI_USER_INFO = "5271604874419647061"
EMOJI_USER_ID = "5393380168062485238"
EMOJI_USER_NAME = "6032994772321309200"
EMOJI_USER_USERNAME = "5276314331829546178"
EMOJI_USER_JOINED = "5891100675042974129"
EMOJI_USER_MSG = "5217890643321300022"

EMOJI_CHANNEL_ADD = "6044356915029348425"
EMOJI_CHANNEL_HINT1 = "5382322671679708881"
EMOJI_CHANNEL_HINT2 = "5381990043642502553"
EMOJI_CHANNEL_LIST = "5978931132748536666"
EMOJI_CHECK_SUB = "5251203410396458957"

EMOJI_BOT_STATS = "5978647338489485834"
EMOJI_STAT_USERS = "6032594876506312598"
EMOJI_STAT_BLOCKED = "5472027384393776037"
EMOJI_STAT_APKS = "5884479287171485878"
EMOJI_STAT_CHANNELS = "6021418126061605425"
EMOJI_STAT_PING = "5456140674028019486"
EMOJI_STAT_TIME = "5213296235200415458"

EMOJI_GAME_NAME = "5316961545836574419"
EMOJI_GAME_DESC = "5316881354502192070"
EMOJI_GAME_FILE = "5319090522470495400"
EMOJI_GAME_INFO = "5318974936310627698"
EMOJI_GAME_ITEM_NAME = "5456140674028019486"
EMOJI_GAME_ITEM_DESC = "5316881354502192070"
EMOJI_GAME_ITEM_FILE = "5319090522470495400"
EMOJI_CONFIRM = "5213252795901177356"
EMOJI_CANCEL = "5210949748537717327"

EMOJI_BROADCAST_TITLE = "5458748930357478647"
EMOJI_BROADCAST_USERS = "6032594876506312598"
EMOJI_BROADCAST_PROMPT = "5456140674028019486"
EMOJI_BROADCAST_SENT = "5213252795901177356"

EMOJI_DOWNLOAD = "5282843764451195532"

EMOJI_NEW_USER = "5985369146991317309"
EMOJI_NEW_USER_USER = "5938252440926163756"
EMOJI_NEW_USER_ID = "5282843764451195532"
EMOJI_NEW_USER_MSG = "5253742260054409879"
EMOJI_NEW_USER_TOTAL = "6032594876506312598"

# Adminlar
EMOJI_ADMINS = "5460704794039566340"

# Reklama
EMOJI_AD = EMOJI_BROADCAST

# ============================================
BOT_START_TIME = time.time()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# ============================================
# ✨ AVTOMATIK PREMIUM EMOJI
# Botdan chiqadigan hamma matn, izoh (caption) va inline tugmalardagi oddiy emoji
# shu jadvaldagi premium emojiga almashtiriladi. Jadvalda yo'q emoji oddiy holda qoladi.
# Yangi emoji qo'shish: admin botga  /setemoji  yozib, yoniga premium emojilarni qo'yib yuboradi.
# ============================================
_EMOJI_DEFAULT = {
    "🛠": EMOJI_ADMIN, "⚠": EMOJI_CHECK_SUB, "👋": EMOJI_SALOM, "🎮": EMOJI_GAME,
    "🎉": EMOJI_NEW_USER, "👤": EMOJI_USER_INFO, "🆔": EMOJI_USER_ID, "💬": EMOJI_NEW_USER_MSG,
    "👥": EMOJI_USERS, "📊": EMOJI_BOT_STATS, "🚫": EMOJI_STAT_BLOCKED, "📺": EMOJI_CHANNEL_LIST,
    "🛡": EMOJI_ADMINS, "🏓": EMOJI_STAT_PING, "🕐": EMOJI_STAT_TIME, "⏱": EMOJI_STAT_TIME,
    "🔗": EMOJI_USER_USERNAME, "📅": EMOJI_USER_JOINED, "1⃣": EMOJI_CHANNEL_HINT1,
    "2⃣": EMOJI_CHANNEL_HINT2, "📢": EMOJI_BROADCAST_TITLE, "✍": EMOJI_BROADCAST_PROMPT,
    "✅": EMOJI_CONFIRM, "❌": EMOJI_CANCEL, "📝": EMOJI_GAME_NAME, "🖼": EMOJI_GAME_FILE,
    "📄": EMOJI_GAME_DESC, "📎": EMOJI_GAME_FILE, "📌": EMOJI_GAME_ITEM_NAME,
    "📣": EMOJI_AD, "🤖": EMOJI_APK, "🎁": EMOJI_AD,
}
_EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF☀-➿⬀-⯿⌀-⏿]️?|[0-9#*]️?⃣")
_TAG_RE = re.compile(r"(<tg-emoji[^>]*>.*?</tg-emoji>|<[^>]+>)", re.S)
_emoji_cache = {"raw": None, "map": dict(_EMOJI_DEFAULT)}

def _ekey(e: str) -> str:
    return e.replace("️", "")

def emoji_map() -> dict:
    try:
        raw = get_setting("emoji_map") or ""
    except Exception:
        raw = ""
    if raw != _emoji_cache["raw"]:
        m = dict(_EMOJI_DEFAULT)
        try:
            m.update({_ekey(k): str(v) for k, v in json.loads(raw or "{}").items()})
        except Exception:
            pass
        _emoji_cache.update(raw=raw, map=m)
    return _emoji_cache["map"]

def premiumize_html(text: str) -> str:
    """HTML matndagi oddiy emojilarni <tg-emoji> ga o'raydi (tegлar, code/pre va tayyor tg-emoji ichiga tegmaydi)."""
    mp = emoji_map()
    if not text or not mp:
        return text
    out, skip = [], 0
    for part in _TAG_RE.split(text):
        if not part:
            continue
        if part.startswith("<"):
            low = part.lower()
            if low.startswith(("<code", "<pre")):
                skip += 1
            elif low.startswith(("</code", "</pre")):
                skip = max(0, skip - 1)
            out.append(part)
        elif skip:
            out.append(part)
        else:
            out.append(_EMOJI_RE.sub(
                lambda m: f'<tg-emoji emoji-id="{mp[_ekey(m.group(0))]}">{m.group(0)}</tg-emoji>'
                if _ekey(m.group(0)) in mp else m.group(0), part))
    return "".join(out)

def _has_mapped(text: str) -> bool:
    mp = emoji_map()
    return bool(text) and any(_ekey(m.group(0)) in mp for m in _EMOJI_RE.finditer(text))

def premiumize_markup(markup):
    """Inline tugma matnidagi bosh emojini icon_custom_emoji_id ga o'tkazadi (reply tugmalarga tegmaydi)."""
    if not isinstance(markup, InlineKeyboardMarkup):
        return markup
    mp = emoji_map()
    rows, changed = [], False
    for row in markup.inline_keyboard:
        nrow = []
        for b in row:
            m = _EMOJI_RE.match(b.text or "")
            if m and not getattr(b, "icon_custom_emoji_id", None) and _ekey(m.group(0)) in mp:
                rest = b.text[m.end():].lstrip()
                if rest:
                    b = b.model_copy(update={"text": rest, "icon_custom_emoji_id": mp[_ekey(m.group(0))]})
                    changed = True
            nrow.append(b)
        rows.append(nrow)
    return InlineKeyboardMarkup(inline_keyboard=rows) if changed else markup

_TEXT_METHODS = {"SendMessage", "EditMessageText"}
_CAPTION_METHODS = {"SendPhoto", "SendDocument", "SendVideo", "SendAnimation", "SendAudio",
                    "SendVoice", "EditMessageCaption", "CopyMessage"}

async def premium_emoji_middleware(make_request, bot_, method):
    orig = method
    try:
        name = type(method).__name__
        upd = {}
        for field in (("text",) if name in _TEXT_METHODS else ("caption",) if name in _CAPTION_METHODS else ()):
            val = getattr(method, field, None)
            if not val or not _has_mapped(val) or getattr(method, "entities" if field == "text" else "caption_entities", None):
                continue
            pm = getattr(method, "parse_mode", None)
            if pm is not None and not isinstance(pm, str):
                pm = getattr(getattr(bot_, "default", None), "parse_mode", None)
            if pm is None:                       # oddiy matn: HTML ga o'tkazamiz (belgilarni escape qilib)
                upd[field] = premiumize_html(html_lib.escape(val, quote=False))
                upd["parse_mode"] = "HTML"
            elif str(pm).upper() == "HTML":
                upd[field] = premiumize_html(val)
        rm = getattr(method, "reply_markup", None)
        if rm is not None:
            new_rm = premiumize_markup(rm)
            if new_rm is not rm:
                upd["reply_markup"] = new_rm
        if upd:
            orig = method
            method = method.model_copy(update=upd)
    except Exception as e:
        print("premium emoji xato:", e)
    try:
        return await make_request(bot_, method)
    except TelegramBadRequest as e:
        if orig is not method:              # premium emoji tufayli rad etilgan bo'lishi mumkin — oddiy holda qayta yuboramiz
            print(f"⚠️ Premium emoji bilan yuborilmadi ({e}); oddiy emoji bilan qayta urinaman. "
                  f"Noto'g'ri emoji ID bo'lsa /setemoji bilan qayta saqlang.")
            return await make_request(bot_, orig)
        raise

bot.session.middleware(premium_emoji_middleware)

@dp.message(Command("setemoji"))
async def set_emoji_cmd(message: Message):
    if not is_owner(message.from_user.id):
        return
    ents = [e for e in (message.entities or []) if e.type == "custom_emoji"]
    if not ents:
        cur = len(emoji_map())
        return await message.answer(
            "Premium emoji qo'shish: <code>/setemoji</code> deb yozib, yoniga premium emojilarni qo'yib yuboring "
            f"(bir nechta bo'lsa ham bo'ladi).\nHozir jadvalda: <b>{cur}</b> ta emoji.", parse_mode="HTML")
    try:
        saved = json.loads(get_setting("emoji_map") or "{}")
    except Exception:
        saved = {}
    added = []
    for e in ents:
        plain = e.extract_from(message.text or "")
        saved[_ekey(plain)] = e.custom_emoji_id
        added.append(plain)
    set_setting("emoji_map", json.dumps(saved, ensure_ascii=False))
    await message.answer("✅ Saqlandi: " + " ".join(added) + f"\nJami: {len(emoji_map())} ta", parse_mode="HTML")

# ============================================
# 💾 DATABASE
# ============================================
conn = sqlite3.connect("games.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS games (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT,
    photo_id TEXT,
    apk_id TEXT,
    added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    full_name TEXT,
    joined_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS channels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    channel_id TEXT NOT NULL UNIQUE,
    channel_link TEXT,
    title TEXT,
    added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS blocked_users (
    user_id INTEGER PRIMARY KEY,
    blocked_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS admins (
    user_id INTEGER PRIMARY KEY,
    added_by INTEGER,
    added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")
conn.commit()

cursor.execute("""
CREATE TABLE IF NOT EXISTS ad (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    text TEXT,
    media_type TEXT,
    media_id TEXT,
    btn_text TEXT,
    btn_url TEXT,
    active INTEGER DEFAULT 1,
    updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS mandatory_bots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    bot_username TEXT UNIQUE,
    bot_token TEXT,
    title TEXT,
    link TEXT,
    added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")
cursor.execute("""
CREATE TABLE IF NOT EXISTS bot_confirm (
    user_id INTEGER,
    bot_id INTEGER,
    PRIMARY KEY (user_id, bot_id)
)
""")

cursor.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
cursor.execute("""
CREATE TABLE IF NOT EXISTS downloads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id INTEGER,
    user_id INTEGER,
    date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_dl_game ON downloads(game_id)")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_dl_user ON downloads(user_id, date)")
cursor.execute("CREATE TABLE IF NOT EXISTS vip (user_id INTEGER PRIMARY KEY, until TEXT)")
cursor.execute("CREATE TABLE IF NOT EXISTS vip_plans (id INTEGER PRIMARY KEY AUTOINCREMENT, days INTEGER, stars INTEGER)")
cursor.execute("""
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    stars INTEGER,
    days INTEGER,
    charge_id TEXT,
    date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")
cursor.execute("""
CREATE TABLE IF NOT EXISTS ad_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    kind TEXT,
    date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

# Eski bazada file_type ustuni bo'lmasa qo'shamiz
try:
    cursor.execute("ALTER TABLE games ADD COLUMN file_type TEXT DEFAULT 'document'")
except sqlite3.OperationalError:
    pass
try:
    cursor.execute("ALTER TABLE games ADD COLUMN vip INTEGER DEFAULT 0")
except sqlite3.OperationalError:
    pass
for _sql in ("ALTER TABLE games ADD COLUMN pos INTEGER",
             "ALTER TABLE games ADD COLUMN price INTEGER",
             "ALTER TABLE games ADD COLUMN kind TEXT DEFAULT 'game'",
             "ALTER TABLE admins ADD COLUMN perms TEXT",
             "ALTER TABLE users ADD COLUMN is_premium INTEGER",
             "ALTER TABLE vip_plans ADD COLUMN uzs INTEGER DEFAULT 0",
             "ALTER TABLE payments ADD COLUMN uzs INTEGER DEFAULT 0",
             "ALTER TABLE payments ADD COLUMN method TEXT DEFAULT 'stars'"):
    try:
        cursor.execute(_sql)
    except sqlite3.OperationalError:
        pass
cursor.execute("CREATE TABLE IF NOT EXISTS news (id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT, photo_id TEXT, date TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
cursor.execute("CREATE TABLE IF NOT EXISTS admin_log (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TIMESTAMP DEFAULT CURRENT_TIMESTAMP, admin_id INTEGER, action TEXT, detail TEXT)")
cursor.execute("CREATE TABLE IF NOT EXISTS winback (user_id INTEGER PRIMARY KEY, pct INTEGER, until INTEGER)")
cursor.execute("""
CREATE TABLE IF NOT EXISTS pay_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER, days INTEGER, base INTEGER, amount INTEGER,
    status TEXT DEFAULT 'pending', expires INTEGER,
    date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")
cursor.execute("""
CREATE TABLE IF NOT EXISTS pay_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER, days INTEGER, uzs INTEGER, file_id TEXT, is_photo INTEGER DEFAULT 1,
    status TEXT DEFAULT 'pending',
    date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")
cursor.execute("CREATE TABLE IF NOT EXISTS pay_seen (key TEXT PRIMARY KEY)")
cursor.execute("CREATE TABLE IF NOT EXISTS sub_gate (user_id INTEGER PRIMARY KEY, first_blocked TIMESTAMP, passed_at TIMESTAMP)")
cursor.execute("CREATE TABLE IF NOT EXISTS game_buys (user_id INTEGER, game_id INTEGER, date TIMESTAMP DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY (user_id, game_id))")
for _sql in ("ALTER TABLE pay_requests ADD COLUMN fhash TEXT", "ALTER TABLE pay_requests ADD COLUMN ahash TEXT"):
    try:
        cursor.execute(_sql)
    except sqlite3.OperationalError:
        pass
cursor.execute("CREATE TABLE IF NOT EXISTS bcast (id INTEGER PRIMARY KEY AUTOINCREMENT, from_chat INTEGER, msg_id INTEGER, owner INTEGER, status_msg INTEGER, "
               "total INTEGER, sent INTEGER DEFAULT 0, blocked INTEGER DEFAULT 0, failed INTEGER DEFAULT 0, status TEXT DEFAULT 'running')")
cursor.execute("CREATE TABLE IF NOT EXISTS bcast_users (bid INTEGER, user_id INTEGER, done INTEGER DEFAULT 0)")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_bcu ON bcast_users (bid, done)")
cursor.execute("CREATE TABLE IF NOT EXISTS bcast_sched (id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT, audience TEXT, btn_text TEXT, btn_url TEXT, "
               "run_at TEXT, status TEXT DEFAULT 'pending', total INTEGER DEFAULT 0, sent INTEGER DEFAULT 0, blocked INTEGER DEFAULT 0, "
               "failed INTEGER DEFAULT 0, created_by INTEGER, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, finished_at TEXT)")
conn.commit()
cursor.execute("""
CREATE TABLE IF NOT EXISTS giveaways (
    id INTEGER PRIMARY KEY AUTOINCREMENT, days INTEGER, winners INTEGER, ends TEXT,
    status TEXT DEFAULT 'active', result TEXT,
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")
cursor.execute("CREATE TABLE IF NOT EXISTS giveaway_entries (gw_id INTEGER, user_id INTEGER, PRIMARY KEY (gw_id, user_id))")
cursor.execute("CREATE TABLE IF NOT EXISTS gift_orders (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, days INTEGER, stars INTEGER, status TEXT DEFAULT 'pending', expires INTEGER)")
cursor.execute("CREATE TABLE IF NOT EXISTS banned (user_id INTEGER PRIMARY KEY, date TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
cursor.execute("CREATE TABLE IF NOT EXISTS vip_reminded (user_id INTEGER, until TEXT, kind TEXT, PRIMARY KEY (user_id, until, kind))")
# Olib tashlangan bo'limlarning eski jadvallari va sozlamalari
for _t in ("referrals", "promo_codes", "promo_uses", "donations"):
    cursor.execute(f"DROP TABLE IF EXISTS {_t}")
cursor.execute("DELETE FROM settings WHERE key IN ('f_ref','ref_need','ref_days','f_adtrack','f_promo','f_promo_post','f_donate')")
conn.commit()

# ============================================
# 📝 FSM STATES
# ============================================
class AddGame(StatesGroup):
    name = State()
    photo = State()
    description = State()
    apk = State()

class Broadcast(StatesGroup):
    message = State()

class SetChannel(StatesGroup):
    channel_input = State()

class AddBot(StatesGroup):
    value = State()

class AddGw(StatesGroup):
    value = State()

class SetPromoCh(StatesGroup):
    value = State()

class FindUser(StatesGroup):
    value = State()

class AddNews(StatesGroup):
    content = State()

class SetBanner(StatesGroup):
    content = State()

class Disc(StatesGroup):
    pct = State()
    hours = State()

class SetText(StatesGroup):
    value = State()

class PayCheck(StatesGroup):
    photo = State()

class TgLogin(StatesGroup):
    api_id = State()
    api_hash = State()
    phone = State()
    code = State()
    password = State()

class SetVal(StatesGroup):
    value = State()

class GamePrice(StatesGroup):
    value = State()

class BtnName(StatesGroup):
    value = State()

class AddPlan(StatesGroup):
    value = State()

class GrantVip(StatesGroup):
    value = State()

class SetAd(StatesGroup):
    content = State()
    button = State()

class AddAdmin(StatesGroup):
    user_id = State()

# ============================================
# 🛡️ ADMINLAR - YORDAMCHI FUNKSIYALAR
# ============================================
def is_owner(user_id: int) -> bool:
    return user_id == ADMIN_ID

def is_admin(user_id: int) -> bool:
    if user_id == ADMIN_ID:
        return True
    cursor.execute("SELECT user_id FROM admins WHERE user_id = ?", (user_id,))
    return cursor.fetchone() is not None

PERMS = {  # kalit: nomi (yordamchi adminga ega beradigan huquqlar)
    "add": "O'yin qo'shish",
    "del": "O'yin o'chirish",
    "ad": "Reklama",
    "channel": "Majburiy kanal",
    "bots": "Majburiy bot",
}
DEFAULT_PERMS = ["add", "ad", "channel", "bots"]    # avvalgi holat — mavjud adminlar o'zgarishsiz qoladi

def get_perms(user_id: int) -> list:
    if user_id == ADMIN_ID:
        return list(PERMS)
    cursor.execute("SELECT perms FROM admins WHERE user_id = ?", (user_id,))
    r = cursor.fetchone()
    if not r:
        return []
    if r[0] is None:
        return list(DEFAULT_PERMS)
    return [p for p in r[0].split(",") if p in PERMS]

def has_perm(user_id: int, perm: str) -> bool:
    return perm in get_perms(user_id)

def get_all_admins():
    cursor.execute("SELECT user_id FROM admins ORDER BY added_date DESC")
    return [row[0] for row in cursor.fetchall()]

# ============================================
# 🎛️ KEYBOARDS
# ============================================
def short_desc(desc, limit=700):
    """Tavsifni HTML tegni buzmasdan qisqartiradi."""
    if not desc or len(desc) <= limit:
        return desc or ""
    t = clean_html(desc)[:limit]
    t = re.sub(r"&[#A-Za-z0-9]*$", "", t)
    return t + "..."

def clean_html(text):
    if not text:
        return ""
    text = re.sub(r'<tg-emoji[^>]*>(.*?)</tg-emoji>', r'\1', text)
    text = re.sub(r'<[^>]+>', '', text)
    return text.strip()

GAME_ORDER = "ORDER BY COALESCE(pos, id) DESC, id DESC"

def main_reply(user_id=0):
    """Pastki tugmalar olib tashlangan: eski klaviatura foydalanuvchida yopiladi."""
    return ReplyKeyboardRemove()

# ---------- /start xabari tagidagi tugmalar (nomi va rangini ega o'zgartiradi) ----------
START_BTNS = {  # kalit: (nomi, rangi, emoji, Web App bo'limi)
    "games": ("Oʻyinlar oʻrnatish", "primary", EMOJI_GAME, "cat"),
    "apps": ("Ilovalar Oʻrnatish", "success", EMOJI_APK, "apps"),
    "online": ("Online O'ynash", "primary", EMOJI_STATS, "play"),
    "vipget": ("VIP olish", "danger", EMOJI_ADMINS, None),
}
BTN_COLORS = {"primary": "🔵 Ko'k", "success": "🟢 Yashil", "danger": "🔴 Qizil", "none": "⚪ Oddiy"}

def start_name(k):
    return (get_setting("btn_" + k) or "").strip() or START_BTNS[k][0]

def start_color(k):
    v = get_setting("clr_" + k)
    return v if v in BTN_COLORS else START_BTNS[k][1]

def start_markup(user_id):
    def make(k):
        _, _, emo, tab = START_BTNS[k]
        kw = {"text": start_name(k), "icon_custom_emoji_id": emo}
        if start_color(k) != "none":
            kw["style"] = start_color(k)
        if tab is None:
            kw["callback_data"] = "start_vip"
        elif web_ok() and flag("f_userapp"):
            kw["web_app"] = WebAppInfo(url=f"{WEBAPP_URL}/?m=user&tab={tab}")
        else:
            kw["callback_data"] = "start_noweb"
        return InlineKeyboardButton(**kw)

    rows = [[make("games")], [make("apps")], [make("online")], [make("vipget")]]
    if flag("f_giveaway") and flag("f_vip") and active_giveaway():
        rows.append([InlineKeyboardButton(text=btn("gw"), callback_data="start_gw",
                                          icon_custom_emoji_id=EMOJI_AD, style="success")])
    if is_admin(user_id):
        rows.append([InlineKeyboardButton(text="Admin Panel", callback_data="admin_panel",
                                          icon_custom_emoji_id=EMOJI_ADMIN_BTN, style="danger")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def admin_inline(is_owner_user=False, uid=None):
    def b(text, cb, emo=None, st="primary"):
        kw = {"text": text, "callback_data": cb, "style": st}
        if emo:
            kw["icon_custom_emoji_id"] = emo
        return InlineKeyboardButton(**kw)

    if is_owner_user:
        rows = [
            [b("Xabar yuborish", "admin_broadcast", EMOJI_BROADCAST), b("Statistika", "admin_stats", EMOJI_STATS, "success")],
            [b("O'yin qo'shish", "admin_add", EMOJI_ADD_GAME, "success"), b("O'yin o'chirish", "admin_del", EMOJI_DEL_GAME, "danger")],
            [b("Ilova qo'shish", "admin_add_app", EMOJI_APK, "success"), b("Ilova o'chirish", "admin_del_app", EMOJI_DEL_GAME, "danger")],
            [b("Reklama", "admin_ad", EMOJI_AD), b("Foydalanuvchilar", "admin_users", EMOJI_USERS)],
            [b("Majburiy kanal", "admin_channel", EMOJI_CHANNEL_ADD), b("Majburiy bot", "admin_bots", EMOJI_APK)],
            [b("Adminlar", "admin_admins", EMOJI_ADMINS), b("Imkoniyatlar", "admin_feat", EMOJI_ADMIN, "success")],
            [b("Foydalanuvchi qidirish", "adm_find", EMOJI_USER_INFO), b("Banlanganlar", "adm_bans", EMOJI_STAT_BLOCKED, "danger")],
            [b("To'lovlar statistikasi", "adm_paystat", EMOJI_STATS, "success"), b("VIP ro'yxati", "adm_viplist", EMOJI_ADMINS)],
            [b("Amallar jurnali", "adm_log", EMOJI_STATS), b("O'yinlar tartibi", "adm_order", EMOJI_ADD_GAME)],
            [b("Start tugmalari", "adm_btns", EMOJI_ADMIN), b("Zaxira kanal", "adm_bkch", EMOJI_CHANNEL)],
            [b("E'lon (start)", "adm_banner", EMOJI_AD),
             b("Texnik ishlar: " + ("YOQIQ" if flag("f_maint") else "o'chiq"), "adm_maint", EMOJI_ADMIN,
               "danger" if flag("f_maint") else "success")],
        ]
        if web_ok():
            rows.append([InlineKeyboardButton(text="Web App", web_app=WebAppInfo(url=WEBAPP_URL + "/?m=admin"), style="success")])
        rows.append([b("Yopish", "admin_close", None, "danger")])
    else:
        perms = get_perms(uid) if uid else list(DEFAULT_PERMS)
        items = []
        if "add" in perms:
            items.append(b("O'yin qo'shish", "admin_add", EMOJI_ADD_GAME, "success"))
            items.append(b("Ilova qo'shish", "admin_add_app", EMOJI_APK, "success"))
        if "del" in perms:
            items.append(b("O'yin o'chirish", "admin_del", EMOJI_DEL_GAME, "danger"))
            items.append(b("Ilova o'chirish", "admin_del_app", EMOJI_DEL_GAME, "danger"))
        if "ad" in perms:
            items.append(b("Reklama", "admin_ad", EMOJI_AD))
        if "channel" in perms:
            items.append(b("Majburiy kanal", "admin_channel", EMOJI_CHANNEL_ADD))
        if "bots" in perms:
            items.append(b("Majburiy bot", "admin_bots", EMOJI_APK))
        rows = [items[i:i + 2] for i in range(0, len(items), 2)]
        if web_ok():
            rows.append([InlineKeyboardButton(text="Web App", web_app=WebAppInfo(url=WEBAPP_URL + "/?m=admin"), style="success")])
        rows.append([b("Yopish", "admin_close", None, "danger")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

def admin_panel_text(owner: bool) -> str:
    def cnt(sql):
        cursor.execute(sql)
        return cursor.fetchone()[0]
    title = "ADMIN PANEL · EGA" if owner else "ADMIN PANEL"
    users = cnt("SELECT COUNT(*) FROM users")
    games = cnt("SELECT COUNT(*) FROM games WHERE COALESCE(kind, 'game') != 'app'")
    apps = cnt("SELECT COUNT(*) FROM games WHERE kind = 'app'")
    stats = f"👤 <b>{users}</b>   🎮 <b>{games}</b>   📱 <b>{apps}</b>"
    if owner:
        vip = cnt("SELECT COUNT(*) FROM vip WHERE until > datetime('now')")
        stats += f"   👑 <b>{vip}</b>"
    return (f'<tg-emoji emoji-id="{EMOJI_ADMIN}">🛠</tg-emoji> <b>{title}</b>\n'
            f'━━━━━━━━━━━━━━━\n{stats}\n━━━━━━━━━━━━━━━\n<i>Kerakli bo‘limni tanlang</i>')

def back_button():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Orqaga", callback_data="admin_back",
                              icon_custom_emoji_id=EMOJI_BACK, style="primary")]
    ])

# ============================================
# 👥 FOYDALANUVCHILAR - SAHIFALASH
# ============================================
USERS_PER_PAGE = 10

def users_page_keyboard(page: int):
    offset = page * USERS_PER_PAGE

    cursor.execute("SELECT COUNT(*) FROM users")
    total = cursor.fetchone()[0]
    total_pages = (total + USERS_PER_PAGE - 1) // USERS_PER_PAGE

    cursor.execute(
        "SELECT user_id, username, full_name FROM users ORDER BY joined_date DESC LIMIT ? OFFSET ?",
        (USERS_PER_PAGE, offset)
    )
    users = cursor.fetchall()

    buttons = []

    for uid, uname, fname in users:
        display = f"@{uname}" if uname else (fname if fname else "Noma'lum")
        btn_text = f"{uid} | {display}"
        if len(btn_text) > 60:
            btn_text = btn_text[:57] + "..."

        buttons.append([InlineKeyboardButton(
            text=btn_text,
            callback_data=f"user_info_{uid}",
            icon_custom_emoji_id=EMOJI_USER_ITEM,
            style="primary"
        )])

    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(
            text="Oldingi sahifa",
            callback_data=f"users_page_{page - 1}",
            icon_custom_emoji_id=EMOJI_PREV,
            style="primary"
        ))
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(
            text="Keyingi sahifa",
            callback_data=f"users_page_{page + 1}",
            icon_custom_emoji_id=EMOJI_NEXT,
            style="primary"
        ))
    if nav_row:
        buttons.append(nav_row)

    buttons.append([InlineKeyboardButton(
        text="Orqaga",
        callback_data="admin_back",
        icon_custom_emoji_id=EMOJI_BACK,
        style="primary"
    )])

    return InlineKeyboardMarkup(inline_keyboard=buttons), total, total_pages

# ============================================
# 📺 MAJBURIY KANAL
# ============================================
def get_all_channels():
    cursor.execute("SELECT id, channel_id, channel_link, title FROM channels ORDER BY id DESC")
    return cursor.fetchall()

async def safe_edit(call: CallbackQuery, text: str, reply_markup=None):
    """Xabar matn bo'lsa tahrirlaydi, rasm/caption bo'lsa o'chirib yangisini yuboradi."""
    try:
        await call.message.edit_text(text, parse_mode="HTML", reply_markup=reply_markup)
    except Exception as e:
        if "not modified" in str(e).lower():
            return
        try:
            await call.message.delete()
        except Exception:
            pass
        await call.message.answer(text, parse_mode="HTML", reply_markup=reply_markup)

SUB_TEXT = (
    f'<tg-emoji emoji-id="{EMOJI_CHECK_SUB}">⚠️</tg-emoji> '
    f'<b>Botdan foydalanish uchun quyidagilarga a\'zo bo\'ling / botlarni ishga tushiring!</b>'
)

async def get_unsubscribed_channels(user_id: int):
    """A'zo bo'lmagan kanallar/botlar ro'yxati. Majburiy obuna samaradorligi statistikasi uchun natijani ham yozib boradi."""
    result = await _get_unsub_raw(user_id)
    try:
        if not is_admin(user_id):
            if result:
                cursor.execute("INSERT OR IGNORE INTO sub_gate (user_id, first_blocked) VALUES (?, CURRENT_TIMESTAMP)", (user_id,))
                conn.commit()
            else:
                cursor.execute("UPDATE sub_gate SET passed_at = CURRENT_TIMESTAMP WHERE user_id = ? AND passed_at IS NULL", (user_id,))
                if cursor.rowcount:
                    conn.commit()
    except Exception as e:
        print(f"❌ Obuna statistikasi xatosi: {e}")
    return result

async def _get_unsub_raw(user_id: int):
    """Foydalanuvchi a'zo bo'lmagan kanallar ro'yxatini qaytaradi."""
    result = []
    for ch in get_all_channels():
        ch_db_id, ch_id, ch_link, ch_title = ch
        try:
            member = await bot.get_chat_member(chat_id=ch_id, user_id=user_id)
            status = str(getattr(member.status, "value", member.status))
            left = status in ("left", "kicked")
            if status == "restricted" and not getattr(member, "is_member", True):
                left = True
            if left:
                result.append(ch)
        except Exception as e:
            # Bot kanalda admin emas / kanal topilmadi — hammani bloklab qo'ymaslik uchun o'tkazib yuboramiz
            print(f"❌ Kanal xato ({ch_id}): {e}")

    # Majburiy botlar
    for bid, uname, token, title, link in get_all_bots():
        entry = (f"bot{bid}", uname, link, f"🤖 {title or uname}")
        if token:
            started = await bot_started(token, user_id)
            if started is False:
                result.append(entry)
        else:
            cursor.execute("SELECT 1 FROM bot_confirm WHERE user_id = ? AND bot_id = ?", (user_id, bid))
            if not cursor.fetchone():
                result.append(entry)
    return result

async def check_subscription(user_id: int) -> bool:
    return not await get_unsubscribed_channels(user_id)

def sub_keyboard(channels):
    buttons = []
    for ch_db_id, ch_id, ch_link, ch_title in channels:
        buttons.append([InlineKeyboardButton(
            text=f"{ch_title or 'Kanal'}",
            url=ch_link,
            icon_custom_emoji_id=EMOJI_CHANNEL_LIST,
            style="primary"
        )])
    buttons.append([InlineKeyboardButton(
        text="Tekshirish",
        callback_data="check_sub",
        icon_custom_emoji_id=EMOJI_CHECK_SUB,
        style="success"
    )])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

async def send_welcome(target: Message, user):
    await send_banner(target.chat.id)
    try:                                   # eski pastki tugmalarni yopamiz
        tmp = await target.answer("⏳", reply_markup=ReplyKeyboardRemove())
        await tmp.delete()
    except Exception:
        pass
    user_display = f"@{user.username}" if user.username else html_lib.escape(user.full_name)
    await target.answer(
        f'<tg-emoji emoji-id="{EMOJI_SALOM}">👋</tg-emoji> '
        f'<b>Assalomu alaykum, {user_display}!</b>\n\n'
        f'<tg-emoji emoji-id="{EMOJI_APK}">🎮</tg-emoji> '
        f'<b>APK botga xush kelibsiz !</b>',
        reply_markup=start_markup(user.id),
        parse_mode="HTML"
    )
    await apply_pending_gw(target, user.id)
    gid_ = _pending_game.pop(user.id, None)
    if gid_:
        await send_game_card(target.chat.id, gid_)

# ============================================
# 🔔 YANGI FOYDALANUVCHI
# ============================================
async def notify_admin_new_user(message: Message):
    user = message.from_user

    if user.username:
        lichka_link = f'<a href="https://t.me/{user.username}">Yozish</a>'
    else:
        lichka_link = f'<a href="tg://user?id={user.id}">Yozish</a>'

    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]

    text = (
        f'<tg-emoji emoji-id="{EMOJI_NEW_USER}">🎉</tg-emoji> '
        f'<b>Botga yangi a\'zo qo\'shildi</b>\n\n'
        f'━━━━━━━━━━━━━━━━━━\n'
        f'<tg-emoji emoji-id="{EMOJI_NEW_USER_USER}">👤</tg-emoji> '
        f'<b>User:</b> {html_lib.escape(user.full_name)}\n'
        f'<tg-emoji emoji-id="{EMOJI_NEW_USER_ID}">🆔</tg-emoji> '
        f'<b>ID:</b> <code>{user.id}</code>\n'
        f'<tg-emoji emoji-id="{EMOJI_NEW_USER_MSG}">💬</tg-emoji> '
        f'<b>Lichka:</b> {lichka_link}\n'
        f'━━━━━━━━━━━━━━━━━━\n'
        f'<tg-emoji emoji-id="{EMOJI_NEW_USER_TOTAL}">👥</tg-emoji> '
        f'<b>Jami azolar:</b> <b>{total_users}</b>'
    )

    try:
        await bot.send_message(
            chat_id=ADMIN_ID,
            text=text,
            parse_mode="HTML",
            disable_web_page_preview=True
        )
    except Exception as e:
        print(f"❌ Adminga xabar xato: {e}")

# ============================================
# 🚀 /start
# ============================================
@dp.message(Command("start"))
async def start_cmd(message: Message, state: FSMContext):
    await state.clear()
    user = message.from_user

    cursor.execute("SELECT user_id FROM users WHERE user_id = ?", (user.id,))
    is_new = cursor.fetchone() is None

    # Avval bazaga yozamiz — shunda "Jami azolar" yangi foydalanuvchini ham hisobga oladi
    cursor.execute(
        "INSERT OR IGNORE INTO users (user_id, username, full_name) VALUES (?, ?, ?)",
        (user.id, user.username or "", user.full_name)
    )
    cursor.execute(
        "UPDATE users SET username = ?, full_name = ? WHERE user_id = ?",
        (user.username or "", user.full_name, user.id)
    )
    # Botni qayta ishga tushirgan bo'lsa — bloklanganlar ro'yxatidan chiqaramiz
    cursor.execute("DELETE FROM blocked_users WHERE user_id = ?", (user.id,))
    conn.commit()

    mgm = re.match(r"/start\s+game_(\d+)", message.text or "")
    if mgm:
        _pending_game[user.id] = int(mgm.group(1))
    mg = re.match(r"/start\s+gw_(\d+)", message.text or "")
    if mg:
        _pending_gw[user.id] = int(mg.group(1))
    if is_new and user.id != ADMIN_ID:
        await notify_admin_new_user(message)

    unsub = await get_unsubscribed_channels(user.id)
    if unsub:
        await message.answer(
            SUB_TEXT,
            reply_markup=sub_keyboard(unsub),
            parse_mode="HTML"
        )
        return

    await send_welcome(message, user)

@dp.callback_query(F.data == "check_sub")
async def check_sub_cb(call: CallbackQuery):
    for bid, uname, token, title, link in get_all_bots():
        if not token:
            cursor.execute("INSERT OR IGNORE INTO bot_confirm (user_id, bot_id) VALUES (?, ?)",
                           (call.from_user.id, bid))
    conn.commit()
    unsub = await get_unsubscribed_channels(call.from_user.id)
    if unsub:
        await call.answer("❌ Siz hali hamma kanalga a'zo emassiz!", show_alert=True)
        try:
            await call.message.edit_reply_markup(reply_markup=sub_keyboard(unsub))
        except Exception:
            pass
        return

    try:
        await call.message.delete()
    except Exception:
        pass
    await send_welcome(call.message, call.from_user)

# ============================================
# 🔧 ADMIN PANEL
# ============================================
@dp.message(Command("admin"))
async def admin_cmd(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("❌ Siz admin emassiz!")
        return
    owner = is_owner(message.from_user.id)
    title = "Admin Panel (Ega)" if owner else "Admin Panel"
    await message.answer(
        admin_panel_text(owner),
        reply_markup=admin_inline(owner, message.from_user.id),
        parse_mode="HTML"
    )

@dp.message(F.text == "Admin Panel")
async def admin_panel_btn(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    await state.clear()
    owner = is_owner(message.from_user.id)
    title = "Admin Panel (Ega)" if owner else "Admin Panel"
    await message.answer(
        admin_panel_text(owner),
        reply_markup=admin_inline(owner, message.from_user.id),
        parse_mode="HTML"
    )

@dp.callback_query(F.data == "admin_panel")
async def admin_panel_cb(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        await call.answer("❌ Siz admin emassiz!", show_alert=True)
        return
    await state.clear()
    owner = is_owner(call.from_user.id)
    title = "Admin Panel (Ega)" if owner else "Admin Panel"
    await safe_edit(
        call,
        admin_panel_text(owner),
        admin_inline(owner, call.from_user.id)
    )

@dp.callback_query(F.data == "admin_close")
async def admin_close(call: CallbackQuery, state: FSMContext):
    await state.clear()
    try:
        await call.message.delete()
    except Exception:
        pass

@dp.callback_query(F.data == "admin_back")
async def admin_back(call: CallbackQuery, state: FSMContext):
    if not is_admin(call.from_user.id):
        return
    # Holat qolib ketsa o'yin tugmalari ishlamay qoladi — shuning uchun tozalaymiz
    await state.clear()
    owner = is_owner(call.from_user.id)
    title = "Admin Panel (Ega)" if owner else "Admin Panel"
    await safe_edit(
        call,
        admin_panel_text(owner),
        admin_inline(owner, call.from_user.id)
    )

# ============================================
# 📊 STATISTIKA (FAQAT EGA)
# ============================================
@dp.callback_query(F.data == "admin_stats")
async def stats(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return

    cursor.execute("SELECT COUNT(*) FROM users")
    users_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM blocked_users")
    blocked_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM games")
    games_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM channels")
    channels_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM admins")
    admins_count = cursor.fetchone()[0]

    cursor.execute("SELECT COALESCE(SUM(is_premium = 1), 0), COUNT(is_premium) FROM users")
    prem_n, prem_known = cursor.fetchone()
    prem_s = (f"<b>{prem_n}</b> ({prem_n * 100 / prem_known:.1f}% · aniqlangan {prem_known} tadan)"
              if prem_known else "hali aniqlanmagan (foydalanuvchi botga yozganda aniqlanadi)")

    cursor.execute("SELECT COUNT(*), COUNT(passed_at), "
                   "AVG(CASE WHEN passed_at IS NOT NULL THEN (julianday(passed_at) - julianday(first_blocked)) * 1440 END) FROM sub_gate")
    sg_n, sg_p, sg_avg = cursor.fetchone()
    if sg_n:
        if sg_avg is None:
            avg_s = ""
        elif sg_avg < 90:
            avg_s = f" · o'rtacha {max(1, round(sg_avg))} daq"
        else:
            avg_s = f" · o'rtacha {sg_avg / 60:.1f} soat"
        sub_s = (f"{sg_n} ta to'siqqa duch keldi\n   ✅ o'tdi: <b>{sg_p}</b> ({sg_p * 100 / sg_n:.0f}%){avg_s}\n"
                 f"   ⏳ to'xtab qoldi: <b>{sg_n - sg_p}</b> ({(sg_n - sg_p) * 100 / sg_n:.0f}%)")
    else:
        sub_s = "hali ma'lumot yo'q (yangilanishdan keyin yig'iladi)"

    ping_start = time.time()
    try:
        await bot.get_me()
    except Exception:
        pass
    ping_ms = int((time.time() - ping_start) * 1000)

    uptime_seconds = int(time.time() - BOT_START_TIME)
    hours = uptime_seconds // 3600
    minutes = (uptime_seconds % 3600) // 60
    seconds = uptime_seconds % 60
    uptime_str = f"{hours}s {minutes}d {seconds}s"

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    text = (
        f'<tg-emoji emoji-id="{EMOJI_BOT_STATS}">📊</tg-emoji> '
        f'<b>Bot statistikasi</b>\n\n'
        f'━━━━━━━━━━━━━━━━━━\n'
        f'<tg-emoji emoji-id="{EMOJI_STAT_USERS}">👥</tg-emoji> '
        f'<b>Foydalanuvchilar:</b> <b>{users_count}</b>\n'
        f'<tg-emoji emoji-id="{EMOJI_STAT_BLOCKED}">🚫</tg-emoji> '
        f'<b>Botni bloklaganlar:</b> <b>{blocked_count}</b>\n'
        f'<tg-emoji emoji-id="{EMOJI_STAT_APKS}">🎮</tg-emoji> '
        f'<b>APK lar:</b> <b>{games_count}</b>\n'
        f'<tg-emoji emoji-id="{EMOJI_STAT_CHANNELS}">📺</tg-emoji> '
        f'<b>Kanallar:</b> <b>{channels_count}</b>\n'
        f'<tg-emoji emoji-id="{EMOJI_ADMINS}">🛡</tg-emoji> '
        f'<b>Adminlar:</b> <b>{admins_count}</b>\n'
        f'⭐ <b>Premium:</b> {prem_s}\n'
        f'🔒 <b>Majburiy obuna:</b> {sub_s}\n'
        f'━━━━━━━━━━━━━━━━━━\n'
        f'<tg-emoji emoji-id="{EMOJI_STAT_PING}">🏓</tg-emoji> '
        f'<b>Ping:</b> <b>{ping_ms} ms</b>\n'
        f'<tg-emoji emoji-id="{EMOJI_STAT_TIME}">🕐</tg-emoji> '
        f'<b>Vaqt:</b> <code>{now}</code>\n'
        f'<tg-emoji emoji-id="{EMOJI_STAT_TIME}">⏱️</tg-emoji> '
        f'<b>Ishlash vaqti:</b> {uptime_str}'
    )

    await call.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=back_button()
    )

# ============================================
# 🛡️ ADMINLAR (FAQAT EGA)
# ============================================
@dp.callback_query(F.data == "admin_admins")
async def admins_menu(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return

    admins = get_all_admins()

    text = f'<tg-emoji emoji-id="{EMOJI_ADMINS}">🛡</tg-emoji> <b>ADMINLAR</b>\n\n'
    text += f"Jami: <b>{len(admins)}</b> ta\n\n"

    if admins:
        for i, uid in enumerate(admins, 1):
            cursor.execute("SELECT username, full_name FROM users WHERE user_id = ?", (uid,))
            u = cursor.fetchone()
            if u:
                uname, fname = u
                display = html_lib.escape(f"@{uname}" if uname else (fname or ""))
                text += f"{i}. {display} — <code>{uid}</code>\n"
            else:
                text += f"{i}. <code>{uid}</code>\n"
    else:
        text += "Hozircha adminlar yo'q"

    buttons = [
        [InlineKeyboardButton(
            text="Admin qo'shish",
            callback_data="admin_add_admin",
            icon_custom_emoji_id=EMOJI_ADD_GAME,
            style="success"
        )],
    ]

    if admins:
        buttons.append([InlineKeyboardButton(
            text="Admin o'chirish",
            callback_data="admin_del_admin",
            icon_custom_emoji_id=EMOJI_DEL_GAME,
            style="danger"
        )])

    for uid in admins:
        cursor.execute("SELECT username, full_name FROM users WHERE user_id = ?", (uid,))
        u = cursor.fetchone()
        nm = (f"@{u[0]}" if u and u[0] else (u[1] if u and u[1] else str(uid)))
        buttons.append([InlineKeyboardButton(text=f"Huquqlar: {nm}"[:40], callback_data=f"admperm_{uid}", style="primary")])

    buttons.append([InlineKeyboardButton(
        text="Orqaga",
        callback_data="admin_back",
        icon_custom_emoji_id=EMOJI_BACK,
        style="primary"
    )])

    await call.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )

def perm_view(uid):
    perms = get_perms(uid)
    cursor.execute("SELECT username, full_name FROM users WHERE user_id = ?", (uid,))
    u = cursor.fetchone()
    nm = html_lib.escape(f"@{u[0]}" if u and u[0] else (u[1] if u and u[1] else ""))
    t = (f"🛡 <b>ADMIN HUQUQLARI</b>\n\n{nm} <code>{uid}</code>\n\n"
         "✅ — ruxsat bor, ❌ — yo'q. Bosib o'zgartiring.\n"
         "<i>Admin /admin yoki «Admin Panel» ni qayta ochganda yangi tugmalar chiqadi.</i>")
    rows = [[InlineKeyboardButton(text=f"{PERMS[k]} {'✅' if k in perms else '❌'}", callback_data=f"admpt_{uid}_{k}",
                                  style="success" if k in perms else "danger")] for k in PERMS]
    rows.append([InlineKeyboardButton(text="Orqaga", callback_data="admin_admins",
                                      icon_custom_emoji_id=EMOJI_BACK, style="primary")])
    return t, InlineKeyboardMarkup(inline_keyboard=rows)

@dp.callback_query(F.data.startswith("admperm_"))
async def admperm_open(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    uid = int(call.data.replace("admperm_", ""))
    if uid not in get_all_admins():
        await call.answer("Admin topilmadi", show_alert=True)
        return
    t, kb = perm_view(uid)
    await call.message.edit_text(t, parse_mode="HTML", reply_markup=kb)

@dp.callback_query(F.data.startswith("admpt_"))
async def admperm_toggle(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    _, uid, key = call.data.split("_", 2)
    uid = int(uid)
    if key not in PERMS or uid not in get_all_admins():
        await call.answer("Topilmadi", show_alert=True)
        return
    perms = get_perms(uid)
    perms = [p for p in perms if p != key] if key in perms else perms + [key]
    cursor.execute("UPDATE admins SET perms = ? WHERE user_id = ?", (",".join(perms), uid))
    conn.commit()
    await call.answer("✅ Saqlandi")
    t, kb = perm_view(uid)
    await call.message.edit_text(t, parse_mode="HTML", reply_markup=kb)

@dp.callback_query(F.data == "admin_add_admin")
async def add_admin_start(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return

    await call.message.edit_text(
        f'<tg-emoji emoji-id="{EMOJI_ADMINS}">🛡</tg-emoji> '
        f'<b>Admin qo\'shish</b>\n\n'
        f'Foydalanuvchi <b>ID</b> sini yuboring:\n\n'
        f'<i>Masalan: 123456789</i>\n\n'
        f'<i>Bekor qilish uchun /cancel</i>',
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="Orqaga",
                callback_data="admin_admins",
                icon_custom_emoji_id=EMOJI_BACK,
                style="primary"
            )]
        ])
    )
    await state.set_state(AddAdmin.user_id)

@dp.message(AddAdmin.user_id)
async def add_admin_process(message: Message, state: FSMContext):
    if message.text == "/cancel":
        await state.clear()
        await message.answer("❌ Bekor qilindi")
        return

    try:
        new_admin_id = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Noto'g'ri ID. Faqat raqam kiriting:")
        return

    if new_admin_id == ADMIN_ID:
        await message.answer("⚠️ Bu siz — ega!")
        return

    cursor.execute("SELECT user_id FROM admins WHERE user_id = ?", (new_admin_id,))
    if cursor.fetchone():
        await message.answer("⚠️ Bu allaqachon admin!")
        return

    cursor.execute(
        "INSERT INTO admins (user_id, added_by) VALUES (?, ?)",
        (new_admin_id, ADMIN_ID)
    )
    conn.commit()

    cursor.execute("SELECT username, full_name FROM users WHERE user_id = ?", (new_admin_id,))
    u = cursor.fetchone()
    display = ""
    if u:
        uname, fname = u
        display = html_lib.escape(f"@{uname}" if uname else (fname or ""))

    await message.answer(
        f"✅ <b>Admin qo'shildi!</b>\n\n"
        f"🆔 ID: <code>{new_admin_id}</code>\n"
        f"👤 {display}",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="Adminlar",
                callback_data="admin_admins",
                icon_custom_emoji_id=EMOJI_ADMINS,
                style="primary"
            )]
        ])
    )
    await state.clear()

@dp.callback_query(F.data == "admin_del_admin")
async def del_admin_list(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return

    admins = get_all_admins()

    if not admins:
        await call.answer("Adminlar yo'q", show_alert=True)
        return

    buttons = []
    for uid in admins:
        cursor.execute("SELECT username, full_name FROM users WHERE user_id = ?", (uid,))
        u = cursor.fetchone()
        if u:
            uname, fname = u
            display = f"@{uname}" if uname else fname
        else:
            display = str(uid)
        btn_text = f"{display}"
        if len(btn_text) > 40:
            btn_text = btn_text[:37] + "..."
        buttons.append([InlineKeyboardButton(
            text=f"❌ {btn_text}",
            callback_data=f"del_admin_{uid}",
            icon_custom_emoji_id=EMOJI_DEL_GAME,
            style="danger"
        )])

    buttons.append([InlineKeyboardButton(
        text="Orqaga",
        callback_data="admin_admins",
        icon_custom_emoji_id=EMOJI_BACK,
        style="primary"
    )])

    await call.message.edit_text(
        f'<tg-emoji emoji-id="{EMOJI_ADMINS}">🛡</tg-emoji> '
        f'<b>Admin o\'chirish</b>\n\n'
        f"O'chirish uchun adminni tanlang:",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )

@dp.callback_query(F.data.startswith("del_admin_"))
async def del_admin_process(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return

    uid = int(call.data.replace("del_admin_", ""))

    cursor.execute("SELECT user_id FROM admins WHERE user_id = ?", (uid,))
    if not cursor.fetchone():
        await call.answer("Admin topilmadi", show_alert=True)
        return

    cursor.execute("DELETE FROM admins WHERE user_id = ?", (uid,))
    conn.commit()

    await call.answer(f"✅ Admin o'chirildi: {uid}", show_alert=True)
    await admins_menu(call)

# ============================================
# 👥 FOYDALANUVCHILAR (FAQAT EGA)
# ============================================
@dp.callback_query(F.data == "admin_users")
async def users_list(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return

    keyboard, total, total_pages = users_page_keyboard(0)

    if total == 0:
        await call.message.edit_text(
            f'<tg-emoji emoji-id="{EMOJI_USERS}">👥</tg-emoji> '
            f'<b>FOYDALANUVCHILAR</b>\n\nHozircha foydalanuvchilar yo\'q',
            parse_mode="HTML",
            reply_markup=back_button()
        )
        return

    await call.message.edit_text(
        f'<tg-emoji emoji-id="{EMOJI_USERS}">👥</tg-emoji> '
        f'<b>FOYDALANUVCHILAR</b>\n\n'
        f"Jami: <b>{total}</b>\n"
        f"Sahifa: <b>1 / {total_pages}</b>\n\n"
        f"Foydalanuvchini tanlang:",
        parse_mode="HTML",
        reply_markup=keyboard
    )

@dp.callback_query(F.data.startswith("users_page_"))
async def users_page(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return

    page = int(call.data.replace("users_page_", ""))
    keyboard, total, total_pages = users_page_keyboard(page)

    await call.message.edit_text(
        f'<tg-emoji emoji-id="{EMOJI_USERS}">👥</tg-emoji> '
        f'<b>FOYDALANUVCHILAR</b>\n\n'
        f"Jami: <b>{total}</b>\n"
        f"Sahifa: <b>{page + 1} / {total_pages}</b>\n\n"
        f"Foydalanuvchini tanlang:",
        parse_mode="HTML",
        reply_markup=keyboard
    )

@dp.callback_query(F.data.startswith("user_info_"))
async def user_info(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return

    uid = int(call.data.replace("user_info_", ""))

    cursor.execute(
        "SELECT user_id, username, full_name, joined_date FROM users WHERE user_id = ?",
        (uid,)
    )
    user = cursor.fetchone()

    if not user:
        await call.answer("Foydalanuvchi topilmadi", show_alert=True)
        return

    user_id, uname, fname, jdate = user
    username_line = f"@{uname}" if uname else "—"

    text = (
        f'<tg-emoji emoji-id="{EMOJI_USER_INFO}">👤</tg-emoji> '
        f'<b>Foydalanuvchi ma\'lumotlari</b>\n\n'
        f'<tg-emoji emoji-id="{EMOJI_USER_ID}">🆔</tg-emoji> '
        f'<b>ID:</b> <code>{user_id}</code>\n'
        f'<tg-emoji emoji-id="{EMOJI_USER_NAME}">👤</tg-emoji> '
        f'<b>Ism:</b> {html_lib.escape(fname or "")}\n'
        f'<tg-emoji emoji-id="{EMOJI_USER_USERNAME}">🔗</tg-emoji> '
        f'<b>Username:</b> {username_line}\n'
        f'<tg-emoji emoji-id="{EMOJI_USER_JOINED}">📅</tg-emoji> '
        f'<b>Qo\'shilgan:</b> {jdate}'
    )

    buttons = []
    if uname:
        buttons.append([InlineKeyboardButton(
            text="Foydalanuvchiga yozish",
            url=f"https://t.me/{uname}",
            icon_custom_emoji_id=EMOJI_USER_MSG,
            style="success"
        )])

    buttons.append([InlineKeyboardButton(text="To'liq ma'lumot / Ban", callback_data=f"adm_card_{user_id}", style="danger")])
    buttons.append([InlineKeyboardButton(
        text="Orqaga",
        callback_data="admin_users",
        icon_custom_emoji_id=EMOJI_BACK,
        style="primary"
    )])

    await call.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )

# ============================================
# 📺 MAJBURIY KANAL (EGA + ADMIN)
# ============================================
@dp.callback_query(F.data == "admin_channel")
async def channel_setup(call: CallbackQuery, state: FSMContext):
    if not has_perm(call.from_user.id, "channel"):
        await call.answer("❌ Siz admin emassiz!", show_alert=True)
        return
    await call.message.edit_text(
        f'<tg-emoji emoji-id="{EMOJI_CHANNEL_ADD}">📺</tg-emoji> '
        f'<b>Majburiy kanal</b>\n\n'
        f'<tg-emoji emoji-id="{EMOJI_CHANNEL_HINT1}">1️⃣</tg-emoji> '
        f'Avval botni kanalga <b>admin</b> qilib qo\'shing\n'
        f'<tg-emoji emoji-id="{EMOJI_CHANNEL_HINT2}">2️⃣</tg-emoji> '
        f'Keyin kanal ID sini yoki @username sini yuboring\n\n'
        f'<i>Masalan: -1001234567890</i>\n'
        f'<i>Masalan: @tolipov_premium</i>\n\n'
        f'<i>Bekor qilish uchun /cancel</i>',
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="Mavjud kanal",
                callback_data="admin_channel_list",
                icon_custom_emoji_id=EMOJI_CHANNEL_LIST,
                style="primary"
            )],
            [InlineKeyboardButton(
                text="Orqaga",
                callback_data="admin_back",
                icon_custom_emoji_id=EMOJI_BACK,
                style="primary"
            )]
        ])
    )
    await state.set_state(SetChannel.channel_input)

@dp.message(SetChannel.channel_input)
async def channel_input_set(message: Message, state: FSMContext):
    if message.text == "/cancel":
        await state.clear()
        await message.answer("❌ Bekor qilindi")
        return

    ch_input = message.text.strip()

    try:
        chat = await bot.get_chat(ch_input)
        ch_id = str(chat.id)
        ch_title = chat.title
        me_ = await bot.get_me()
        mem_ = await bot.get_chat_member(chat.id, me_.id)
        if str(getattr(mem_.status, "value", mem_.status)) not in ("administrator", "creator"):
            await message.answer("❌ Bot bu kanalda <b>admin emas</b>. Avval botni admin qiling, keyin qayta yuboring.",
                                 parse_mode="HTML")
            return
    except Exception as e:
        await message.answer(
            f"❌ <b>Kanal topilmadi!</b>\n\n<code>{e}</code>\n\n"
            f"Botni kanalga <b>admin</b> qilib qo'shganingizni tekshiring.",
            parse_mode="HTML"
        )
        return

    if ch_input.startswith("@"):
        ch_link = f"https://t.me/{ch_input[1:]}"
    elif chat.username:
        ch_link = f"https://t.me/{chat.username}"
    else:
        try:
            invite = await bot.create_chat_invite_link(ch_id)
            ch_link = invite.invite_link
        except Exception:
            ch_link = f"https://t.me/c/{ch_id.replace('-100', '')}"

    try:
        cursor.execute(
            "INSERT OR REPLACE INTO channels (channel_id, channel_link, title) VALUES (?, ?, ?)",
            (ch_id, ch_link, ch_title)
        )
        conn.commit()

        await message.answer(
            f"✅ <b>Kanal muvaffaqiyatli qo'shildi!</b>\n\n"
            f"Nomi: <b>{html_lib.escape(ch_title or '')}</b>\n"
            f"ID: <code>{ch_id}</code>\n"
            f"Link: {ch_link}",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(
                    text="Mavjud kanal",
                    callback_data="admin_channel_list",
                    icon_custom_emoji_id=EMOJI_CHANNEL_LIST,
                    style="primary"
                )],
                [InlineKeyboardButton(
                    text="Orqaga",
                    callback_data="admin_back",
                    icon_custom_emoji_id=EMOJI_BACK,
                    style="primary"
                )]
            ])
        )
    except sqlite3.IntegrityError:
        await message.answer(f"⚠️ Bu kanal allaqachon qo'shilgan!", reply_markup=back_button())
    await state.clear()

@dp.callback_query(F.data == "admin_channel_list")
async def channel_list(call: CallbackQuery):
    if not has_perm(call.from_user.id, "channel"):
        await call.answer("❌ Siz admin emassiz!", show_alert=True)
        return

    channels = get_all_channels()

    if not channels:
        await call.message.edit_text(
            f'<tg-emoji emoji-id="{EMOJI_CHANNEL_LIST}">📺</tg-emoji> '
            f'<b>Mavjud kanallar</b>\n\nHozircha kanallar yo\'q',
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(
                    text="Orqaga",
                    callback_data="admin_channel",
                    icon_custom_emoji_id=EMOJI_BACK,
                    style="primary"
                )]
            ])
        )
        return

    buttons = []
    for ch_db_id, ch_id, ch_link, ch_title in channels:
        buttons.append([InlineKeyboardButton(
            text=f"{ch_title}",
            callback_data=f"channel_view_{ch_db_id}",
            icon_custom_emoji_id=EMOJI_CHANNEL_LIST,
            style="primary"
        )])

    buttons.append([InlineKeyboardButton(
        text="Orqaga",
        callback_data="admin_channel",
        icon_custom_emoji_id=EMOJI_BACK,
        style="primary"
    )])

    await call.message.edit_text(
        f'<tg-emoji emoji-id="{EMOJI_CHANNEL_LIST}">📺</tg-emoji> '
        f'<b>Mavjud kanallar</b>\n\n'
        f"Jami: <b>{len(channels)}</b> ta\n\n"
        f"Kanalni tanlang:",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )

@dp.callback_query(F.data.startswith("channel_view_"))
async def channel_view(call: CallbackQuery):
    if not has_perm(call.from_user.id, "channel"):
        await call.answer("❌ Siz admin emassiz!", show_alert=True)
        return

    ch_db_id = int(call.data.replace("channel_view_", ""))
    cursor.execute(
        "SELECT id, channel_id, channel_link, title FROM channels WHERE id = ?",
        (ch_db_id,)
    )
    ch = cursor.fetchone()

    if not ch:
        await call.answer("Kanal topilmadi", show_alert=True)
        return

    db_id, ch_id, ch_link, ch_title = ch

    text = (
        f'<tg-emoji emoji-id="{EMOJI_CHANNEL_LIST}">📺</tg-emoji> '
        f'<b>{html_lib.escape(ch_title or "")}</b>\n\n'
        f'<tg-emoji emoji-id="{EMOJI_USER_ID}">🆔</tg-emoji> '
        f'<b>ID:</b> <code>{ch_id}</code>\n'
        f'<tg-emoji emoji-id="{EMOJI_USER_USERNAME}">🔗</tg-emoji> '
        f'<b>Link:</b> {ch_link}'
    )

    buttons = [
        [InlineKeyboardButton(
            text="Kanalni o'chirish",
            callback_data=f"channel_del_{db_id}",
            style="danger"
        )],
        [InlineKeyboardButton(
            text="Orqaga",
            callback_data="admin_channel_list",
            icon_custom_emoji_id=EMOJI_BACK,
            style="primary"
        )]
    ]

    await call.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )

@dp.callback_query(F.data.startswith("channel_del_"))
async def channel_delete(call: CallbackQuery):
    if not has_perm(call.from_user.id, "channel"):
        await call.answer("❌ Siz admin emassiz!", show_alert=True)
        return

    ch_db_id = int(call.data.replace("channel_del_", ""))
    cursor.execute("SELECT title FROM channels WHERE id = ?", (ch_db_id,))
    row = cursor.fetchone()

    if not row:
        await call.answer("Kanal topilmadi", show_alert=True)
        return

    title = row[0]
    cursor.execute("DELETE FROM channels WHERE id = ?", (ch_db_id,))
    conn.commit()

    await call.answer(f"✅ '{title}' o'chirildi", show_alert=True)
    await channel_list(call)

# ============================================
# 📢 XABAR YUBORISH (FAQAT EGA)
# ============================================
@dp.callback_query(F.data == "admin_broadcast")
async def broadcast_start(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return

    cursor.execute("SELECT COUNT(*) FROM users")
    users_count = cursor.fetchone()[0]

    await call.message.edit_text(
        f'<tg-emoji emoji-id="{EMOJI_BROADCAST_TITLE}">📢</tg-emoji> '
        f'<b>Xabar yuborish:</b>\n\n'
        f'<tg-emoji emoji-id="{EMOJI_BROADCAST_USERS}">👥</tg-emoji> '
        f'<b>Foydalanuvchilar:</b> <b>{users_count}</b>\n\n'
        f'<tg-emoji emoji-id="{EMOJI_BROADCAST_PROMPT}">✍️</tg-emoji> '
        f'<b>Barcha foydalanuvchilarga yubormoqchi bo\'lgan xabaringizni yozing.</b>\n\n'
        f'<i>Bekor qilish uchun /cancel</i>',
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="Orqaga",
                callback_data="admin_back",
                icon_custom_emoji_id=EMOJI_BACK,
                style="primary"
            )]
        ])
    )
    await state.set_state(Broadcast.message)

@dp.message(Broadcast.message)
async def broadcast_preview(message: Message, state: FSMContext):
    if message.text == "/cancel":
        await state.clear()
        await message.answer("❌ Bekor qilindi")
        return

    cursor.execute("SELECT COUNT(*) FROM users")
    users_count = cursor.fetchone()[0]

    await state.update_data(
        from_chat_id=message.chat.id,
        message_id=message.message_id,
        users_count=users_count
    )

    await message.answer(
        f'<tg-emoji emoji-id="{EMOJI_BROADCAST_SENT}">✅</tg-emoji> '
        f'<b>Tasdiqlaysizmi?</b>\n\n'
        f'<tg-emoji emoji-id="{EMOJI_BROADCAST_USERS}">👥</tg-emoji> '
        f'<b>Foydalanuvchilar:</b> <b>{users_count}</b>\n\n'
        f'Xabar <b>{users_count}</b> ta foydalanuvchiga yuboriladi.',
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="TASDIQLASH",
                callback_data="broadcast_confirm",
                icon_custom_emoji_id="5213252795901177356",
                style="success"
            )],
            [InlineKeyboardButton(
                text="BEKOR QILISH",
                callback_data="broadcast_cancel",
                icon_custom_emoji_id="5210949748537717327",
                style="danger"
            )]
        ])
    )

@dp.callback_query(F.data == "broadcast_cancel")
async def broadcast_cancel(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text(
        f'❌ <b>Bekor qilindi</b>',
        parse_mode="HTML",
        reply_markup=back_button()
    )

@dp.callback_query(F.data == "broadcast_confirm")
async def broadcast_confirm(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return

    data = await state.get_data()
    from_chat_id = data.get("from_chat_id")
    message_id = data.get("message_id")

    if not from_chat_id or not message_id:
        await call.answer("❌ Xato: xabar topilmadi", show_alert=True)
        await state.clear()
        return

    cursor.execute("SELECT COUNT(*) FROM bcast WHERE status = 'running'")
    if cursor.fetchone()[0]:
        await call.answer("⏳ Oldingi xabar hali yuborilmoqda. Tugashini kuting.", show_alert=True)
        return

    cursor.execute("SELECT user_id FROM users")
    users = [r[0] for r in cursor.fetchall()]
    status_msg = await call.message.edit_text(f'⏳ <b>Yuborilmoqda...</b>\n\n0 / {len(users)}', parse_mode="HTML")
    cursor.execute("INSERT INTO bcast (from_chat, msg_id, owner, status_msg, total) VALUES (?, ?, ?, ?, ?)",
                   (from_chat_id, message_id, call.from_user.id, status_msg.message_id, len(users)))
    bid = cursor.lastrowid
    cursor.executemany("INSERT INTO bcast_users (bid, user_id) VALUES (?, ?)", [(bid, u) for u in users])
    conn.commit()
    await state.clear()
    await run_broadcast(bid)

async def run_broadcast(bid, resumed=False):
    """Navbatdagi (done=0) foydalanuvchilarga yuboradi. Bot o'chib qolsa, qayta yoqilganda shu yerdan davom etadi."""
    cursor.execute("SELECT from_chat, msg_id, owner, status_msg, total FROM bcast WHERE id = ?", (bid,))
    r = cursor.fetchone()
    if not r:
        return
    from_chat, msg_id, owner, status_msg, total = r
    cursor.execute("SELECT user_id FROM bcast_users WHERE bid = ? AND done = 0", (bid,))
    todo = [x[0] for x in cursor.fetchall()]
    n = 0
    for uid in todo:
        col = "sent"
        for attempt in range(3):
            try:
                await bot.copy_message(chat_id=uid, from_chat_id=from_chat, message_id=msg_id)
                break
            except Exception as e:
                ra = getattr(e, "retry_after", None)
                if ra and attempt < 2:
                    await asyncio.sleep(min(int(ra) + 1, 60))
                    continue
                et = str(e).lower()
                if "blocked" in et or "kicked" in et or "deactivated" in et:
                    col = "blocked"
                    try:
                        cursor.execute("INSERT OR IGNORE INTO blocked_users (user_id) VALUES (?)", (uid,))
                    except Exception:
                        pass
                else:
                    col = "failed"
                break
        cursor.execute(f"UPDATE bcast SET {col} = {col} + 1 WHERE id = ?", (bid,))
        cursor.execute("UPDATE bcast_users SET done = 1 WHERE bid = ? AND user_id = ?", (bid, uid))
        conn.commit()
        n += 1
        await asyncio.sleep(0.05)
        if n % 20 == 0:
            cursor.execute("SELECT sent + blocked + failed FROM bcast WHERE id = ?", (bid,))
            try:
                await bot.edit_message_text(f'⏳ <b>Yuborilmoqda...</b>\n\n{cursor.fetchone()[0]} / {total}',
                                            chat_id=owner, message_id=status_msg, parse_mode="HTML")
            except Exception:
                pass
    cursor.execute("SELECT sent, blocked, failed FROM bcast WHERE id = ?", (bid,))
    sent, blocked, failed = cursor.fetchone()
    cursor.execute("UPDATE bcast SET status = 'done' WHERE id = ?", (bid,))
    cursor.execute("DELETE FROM bcast_users WHERE bid = ?", (bid,))
    conn.commit()
    txt = (f'<tg-emoji emoji-id="{EMOJI_BROADCAST_SENT}">✅</tg-emoji> '
           f'<b>{sent} ta foydalanuvchiga xabar jo\'natildi</b>\n\n'
           f'✔️ Muvaffaqiyatli: <b>{sent}</b>\n🚫 Bloklagan: <b>{blocked}</b>\n❌ Muvaffaqiyatsiz: <b>{failed}</b>')
    try:
        await bot.edit_message_text(txt, chat_id=owner, message_id=status_msg, parse_mode="HTML", reply_markup=back_button())
    except Exception:
        try:
            await bot.send_message(owner, txt, parse_mode="HTML", reply_markup=back_button())
        except Exception:
            pass

async def resume_broadcasts():
    cursor.execute("SELECT id FROM bcast WHERE status = 'running'")
    for (bid,) in cursor.fetchall():
        try:
            cursor.execute("SELECT owner, sent + blocked + failed, total FROM bcast WHERE id = ?", (bid,))
            o, d, t = cursor.fetchone()
            await bot.send_message(o, f"🔄 Bot qayta ishga tushdi. Xabar yuborish {d}/{t} dan davom etmoqda.")
        except Exception:
            pass
        await run_broadcast(bid, resumed=True)

# ============================================
# ➕ O'YIN QO'SHISH (EGA + ADMIN)
# ============================================
def _word(kind, cap=False):
    w = "ilova" if kind == "app" else "o'yin"
    return w[0].upper() + w[1:] if cap else w

@dp.callback_query(F.data.in_({"admin_add", "admin_add_app"}))
async def add_game_start(call: CallbackQuery, state: FSMContext):
    if not has_perm(call.from_user.id, "add"):
        await call.answer("❌ Siz admin emassiz!", show_alert=True)
        return
    await state.clear()
    kind = "app" if call.data == "admin_add_app" else "game"
    await state.update_data(kind=kind)
    await call.message.edit_text(
        f'<tg-emoji emoji-id="{EMOJI_GAME_NAME}">📝</tg-emoji> '
        f'<b>{_word(kind, True)} nomini kiriting:</b>\n\n'
        f'<i>Bekor qilish uchun /cancel</i>',
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="Orqaga",
                callback_data="admin_back",
                icon_custom_emoji_id=EMOJI_BACK,
                style="primary"
            )]
        ])
    )
    await state.set_state(AddGame.name)

@dp.message(AddGame.name)
async def add_game_name(message: Message, state: FSMContext):
    if message.text == "/cancel":
        await state.clear()
        await message.answer("❌ Bekor qilindi")
        return

    game_name = message.html_text if message.html_text else message.text
    await state.update_data(name=game_name)
    kind = (await state.get_data()).get("kind", "game")

    await message.answer(
        f'<tg-emoji emoji-id="{EMOJI_GAME_FILE}">🖼</tg-emoji> '
        f'<b>Endi {_word(kind)} uchun rasm (poster) yuboring:</b>\n\n'
        f'<i>Bekor qilish uchun /cancel</i>',
        parse_mode="HTML"
    )
    await state.set_state(AddGame.photo)

@dp.message(AddGame.photo)
async def add_game_photo(message: Message, state: FSMContext):
    if message.text == "/cancel":
        await state.clear()
        await message.answer("❌ Bekor qilindi")
        return

    photo_id = None
    if message.photo:
        photo_id = message.photo[-1].file_id
    elif message.document:
        mime = (message.document.mime_type or "").lower()
        if mime.startswith("image/"):
            photo_id = message.document.file_id

    if not photo_id:
        await message.answer("❌ Iltimos, faqat <b>rasm</b> yuboring!", parse_mode="HTML")
        return

    await state.update_data(photo_id=photo_id)
    kind = (await state.get_data()).get("kind", "game")
    await message.answer(
        f'<tg-emoji emoji-id="{EMOJI_GAME_DESC}">📄</tg-emoji> '
        f'<b>Endi {_word(kind)} haqida qisqacha ma\'lumot bering:</b>\n\n'
        f'<i>Bekor qilish uchun /cancel</i>',
        parse_mode="HTML"
    )
    await state.set_state(AddGame.description)

@dp.message(AddGame.description)
async def add_game_description(message: Message, state: FSMContext):
    if message.text == "/cancel":
        await state.clear()
        await message.answer("❌ Bekor qilindi")
        return

    # Premium emoji saqlanadi, oddiy emoji olib tashlanadi
    description = message.html_text if message.html_text else message.text

    # Oddiy emoji olib tashlash (premium saqlanadi)
    temp_placeholders = {}
    def save_premium(match):
        key = f"__PREMIUM_{len(temp_placeholders)}__"
        temp_placeholders[key] = match.group(0)
        return key

    description = re.sub(r'<tg-emoji[^>]*>.*?</tg-emoji>', save_premium, description)

    emoji_pattern = re.compile(
        "["
        "\U0001F600-\U0001F64F"
        "\U0001F300-\U0001F5FF"
        "\U0001F680-\U0001F6FF"
        "\U0001F1E0-\U0001F1FF"
        "\U00002600-\U000026FF"
        "\U00002700-\U000027BF"
        "\U0001F900-\U0001F9FF"
        "\U0001FA00-\U0001FA6F"
        "\U0001FA70-\U0001FAFF"
        "\U00002300-\U000023FF"
        "]+", flags=re.UNICODE
    )
    description = emoji_pattern.sub('', description)

    for key, val in temp_placeholders.items():
        description = description.replace(key, val)

    description = re.sub(r'\s+', ' ', description).strip()

    if not description:
        await message.answer("❌ Tavsif bo'sh bo'lishi mumkin emas!", parse_mode="HTML")
        return

    await state.update_data(description=description)

    await message.answer(
        f'<tg-emoji emoji-id="{EMOJI_GAME_FILE}">📎</tg-emoji> '
        f'<b>Endi APK faylini yuboring:</b>\n\n'
        f'<i>Bekor qilish uchun /cancel</i>',
        parse_mode="HTML"
    )
    await state.set_state(AddGame.apk)

@dp.message(AddGame.apk)
async def add_game_apk(message: Message, state: FSMContext):
    if message.text == "/cancel":
        await state.clear()
        await message.answer("❌ Bekor qilindi")
        return

    apk_id = None
    file_type = "document"
    if message.document:
        apk_id = message.document.file_id
    elif message.video:
        apk_id = message.video.file_id
        file_type = "video"
    elif message.audio:
        apk_id = message.audio.file_id
        file_type = "audio"

    if not apk_id:
        await message.answer("❌ Iltimos, <b>fayl</b> yuboring!", parse_mode="HTML")
        return

    await state.update_data(apk_id=apk_id, file_type=file_type)
    data = await state.get_data()

    confirm_text = (
        f'<tg-emoji emoji-id="{EMOJI_GAME_INFO}">🎮</tg-emoji> '
        f'<b>YANGI {_word(data.get("kind")).upper()} MA\'LUMOTLARI</b>\n\n'
        f'━━━━━━━━━━━━━━━━━━\n'
        f'<tg-emoji emoji-id="{EMOJI_GAME_ITEM_NAME}">📌</tg-emoji> '
        f'<b>Nomi:</b> {data["name"]}\n'
        f'<tg-emoji emoji-id="{EMOJI_GAME_ITEM_DESC}">📄</tg-emoji> '
        f'<b>Tavsif:</b> {data["description"]}\n'
        f'━━━━━━━━━━━━━━━━━━\n\n'
        f'<b>Yuborishni tasdiqlaysizmi?</b>'
    )

    await message.answer_photo(
        photo=data["photo_id"],
        caption=confirm_text,
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="TASDIQLASH",
                callback_data="game_confirm",
                icon_custom_emoji_id=EMOJI_CONFIRM,
                style="success"
            )],
            [InlineKeyboardButton(
                text="BEKOR QILISH",
                callback_data="game_cancel",
                icon_custom_emoji_id=EMOJI_CANCEL,
                style="danger"
            )]
        ])
    )

@dp.callback_query(F.data == "game_confirm")
async def game_confirm(call: CallbackQuery, state: FSMContext):
    if not has_perm(call.from_user.id, "add"):
        await call.answer("❌ Siz admin emassiz!", show_alert=True)
        return

    data = await state.get_data()

    if not data or 'name' not in data:
        await call.answer("❌ Ma'lumot topilmadi.", show_alert=True)
        return

    try:
        cursor.execute(
            "INSERT INTO games (name, description, photo_id, apk_id, file_type, kind) VALUES (?, ?, ?, ?, ?, ?)",
            (
                data.get('name', ''),
                data.get('description', ''),
                data.get('photo_id', ''),
                data.get('apk_id', ''),
                data.get('file_type', 'document'),
                data.get('kind', 'game')
            )
        )
        new_gid = cursor.lastrowid
        conn.commit()

        try:
            await call.message.edit_caption(
                caption=(
                    f'<tg-emoji emoji-id="{EMOJI_CONFIRM}">✅</tg-emoji> '
                    f'<b>{_word(data.get("kind"), True)} muvaffaqiyatli qo\'shildi!</b>'
                ),
                parse_mode="HTML",
                reply_markup=back_button()
            )
        except Exception:
            await call.message.answer(
                f'<tg-emoji emoji-id="{EMOJI_CONFIRM}">✅</tg-emoji> '
                f'<b>{_word(data.get("kind"), True)} muvaffaqiyatli qo\'shildi!</b>',
                parse_mode="HTML",
                reply_markup=back_button()
            )

        await state.clear()
        bk = await backup_item(new_gid)
        if bk == "ok":
            await call.message.answer("💾 Zaxira kanalga saqlandi ✅")
        elif bk.startswith("err:"):
            await call.message.answer("⚠️ Zaxira kanalga saqlanmadi: " + html_lib.escape(bk[4:]), parse_mode="HTML")
        res = await post_new_game(new_gid, title=f"🆕 <b>Yangi {_word(data.get('kind'))}!</b>")
        if res == "ok":
            await call.message.answer("📣 Kanalga yuborildi ✅")
        elif res == "no_channel":
            await call.message.answer("ℹ️ Kanal sozlanmagan, post yuborilmadi (Imkoniyatlar → Giveaway → «Kanalni sozlash»).")
        elif res.startswith("err:"):
            await call.message.answer("⚠️ Kanalga yuborilmadi: " + html_lib.escape(res[4:]), parse_mode="HTML")
    except Exception as e:
        await call.answer(f"❌ Xato: {e}", show_alert=True)

@dp.callback_query(F.data == "game_cancel")
async def game_cancel(call: CallbackQuery, state: FSMContext):
    if not has_perm(call.from_user.id, "add"):
        await call.answer("❌ Siz admin emassiz!", show_alert=True)
        return

    await state.clear()
    try:
        await call.message.edit_caption(
            caption='❌ <b>Bekor qilindi</b>',
            parse_mode="HTML",
            reply_markup=back_button()
        )
    except Exception:
        await call.message.edit_text(
            '❌ <b>Bekor qilindi</b>',
            parse_mode="HTML",
            reply_markup=back_button()
        )

# ============================================
# 🗑️ O'YIN O'CHIRISH (FAQAT EGA)
# ============================================
@dp.callback_query(F.data.in_({"admin_del", "admin_del_app"}))
async def del_game_list(call: CallbackQuery, kind: str = None):
    if not has_perm(call.from_user.id, "del"):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    kind = kind or ("app" if call.data == "admin_del_app" else "game")
    cursor.execute("SELECT id, name FROM games WHERE COALESCE(kind, 'game') = ? ORDER BY id DESC LIMIT 20", (kind,))
    games = cursor.fetchall()

    if not games and call.data in ("admin_del", "admin_del_app"):
        await call.answer("Ilovalar yo'q" if kind == "app" else "O'yinlar yo'q", show_alert=True)
        return

    buttons = []
    for gid, name in games:
        clean_name = clean_html(name)
        buttons.append([InlineKeyboardButton(
            text=f"{clean_name}",
            callback_data=f"del_{gid}",
            icon_custom_emoji_id=EMOJI_DEL_GAME,
            style="danger"
        )])
    buttons.append([InlineKeyboardButton(
        text="Orqaga",
        callback_data="admin_back",
        icon_custom_emoji_id=EMOJI_BACK,
        style="primary"
    )])

    await call.message.edit_text(
        f"🗑️ <b>O'chirish uchun {_word(kind)}ni tanlang:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML"
    )

@dp.callback_query(F.data.startswith("del_"))
async def del_game(call: CallbackQuery):
    if not has_perm(call.from_user.id, "del"):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    gid = int(call.data.replace("del_", ""))
    cursor.execute("SELECT name, COALESCE(kind, 'game') FROM games WHERE id = ?", (gid,))
    row = cursor.fetchone()
    if not row:
        await call.answer("Topilmadi", show_alert=True)
        return
    cursor.execute("DELETE FROM games WHERE id = ?", (gid,))
    conn.commit()
    await call.answer(f"✅ {_word(row[1], True)} o'chirildi", show_alert=True)
    await del_game_list(call, row[1])

# ============================================
# 📣 REKLAMA (EGA + ADMIN) — APK bilan birga 1 ta reklama
# ============================================
def get_ad():
    cursor.execute(
        "SELECT text, media_type, media_id, btn_text, btn_url, active FROM ad WHERE id = 1"
    )
    return cursor.fetchone()

def ad_button_markup(btn_text, btn_url):
    if btn_text and btn_url:
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=btn_text, url=btn_url)]
        ])
    return None

async def send_ad(chat_id: int, force: bool = False) -> bool:
    ad = get_ad()
    if not ad:
        return False
    text, mtype, mid, btn_text, btn_url, active = ad
    if not active and not force:
        return False

    kb = ad_button_markup(btn_text, btn_url)
    try:
        if mtype == "photo" and mid:
            await bot.send_photo(chat_id, mid, caption=text or None,
                                 parse_mode="HTML", reply_markup=kb)
        elif mtype == "video" and mid:
            await bot.send_video(chat_id, mid, caption=text or None,
                                 parse_mode="HTML", reply_markup=kb)
        elif mtype == "animation" and mid:
            await bot.send_animation(chat_id, mid, caption=text or None,
                                     parse_mode="HTML", reply_markup=kb)
        else:
            await bot.send_message(chat_id, text or "📣", parse_mode="HTML",
                                   reply_markup=kb, disable_web_page_preview=True)
        if not force and not is_admin(chat_id):
            cursor.execute("INSERT INTO ad_events (user_id, kind) VALUES (?, 'view')", (chat_id,))
            conn.commit()
        return True
    except Exception as e:
        print(f"❌ Reklama yuborishda xato: {e}")
        return False

def ad_menu_markup(ad):
    buttons = [[InlineKeyboardButton(
        text="Reklamani o'zgartirish" if ad else "Reklama qo'shish",
        callback_data="ad_set",
        icon_custom_emoji_id=EMOJI_ADD_GAME,
        style="success"
    )]]
    if ad:
        active = ad[5]
        buttons.append([InlineKeyboardButton(
            text="Statistika", callback_data="ad_stats",
            icon_custom_emoji_id=EMOJI_STATS, style="success"
        )])
        buttons.append([InlineKeyboardButton(
            text="Ko'rish", callback_data="ad_preview",
            icon_custom_emoji_id=EMOJI_AD, style="primary"
        )])
        buttons.append([InlineKeyboardButton(
            text="To'xtatib turish" if active else "Yoqish",
            callback_data="ad_toggle", style="primary"
        )])
        buttons.append([InlineKeyboardButton(
            text="Reklamani o'chirish", callback_data="ad_delete",
            icon_custom_emoji_id=EMOJI_DEL_GAME, style="danger"
        )])
    buttons.append([InlineKeyboardButton(
        text="Orqaga", callback_data="admin_back",
        icon_custom_emoji_id=EMOJI_BACK, style="primary"
    )])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def ad_menu_text(ad):
    if ad:
        text, mtype, mid, btn_text, btn_url, active = ad
        status = "✅ Yoqilgan" if active else "⏸ To'xtatilgan"
        kind = {"photo": "rasm", "video": "video", "animation": "gif"}.get(mtype, "matn")
        info = f"Holati: <b>{status}</b>\nTuri: <b>{kind}</b>"
        if btn_text:
            info += f"\nTugma: <b>{html_lib.escape(btn_text)}</b>"
    else:
        info = "Hozircha reklama yo'q."
    return (
        f'<tg-emoji emoji-id="{EMOJI_AD}">📣</tg-emoji> <b>REKLAMA</b>\n\n'
        f'{info}\n\n'
        f'<i>Reklama foydalanuvchi APK yuklaganda, fayldan keyin yuboriladi.</i>'
    )

async def show_ad_menu(call: CallbackQuery):
    ad = get_ad()
    await safe_edit(call, ad_menu_text(ad), ad_menu_markup(ad))

@dp.callback_query(F.data == "admin_ad")
async def ad_menu(call: CallbackQuery, state: FSMContext):
    if not has_perm(call.from_user.id, "ad"):
        await call.answer("❌ Siz admin emassiz!", show_alert=True)
        return
    await state.clear()
    await show_ad_menu(call)

@dp.callback_query(F.data == "ad_set")
async def ad_set_start(call: CallbackQuery, state: FSMContext):
    if not has_perm(call.from_user.id, "ad"):
        await call.answer("❌ Siz admin emassiz!", show_alert=True)
        return
    await safe_edit(
        call,
        f'<tg-emoji emoji-id="{EMOJI_AD}">📣</tg-emoji> '
        f'<b>Reklamani yuboring</b>\n\n'
        f'Matn, rasm yoki video yuborishingiz mumkin.\n'
        f'<b>Premium emoji</b> ham ishlaydi.\n\n'
        f'<i>Bekor qilish uchun /cancel</i>',
        InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
            text="Orqaga", callback_data="admin_ad",
            icon_custom_emoji_id=EMOJI_BACK, style="primary"
        )]])
    )
    await state.set_state(SetAd.content)

@dp.message(SetAd.content)
async def ad_content(message: Message, state: FSMContext):
    if message.text == "/cancel":
        await state.clear()
        await message.answer("❌ Bekor qilindi")
        return

    mtype, mid = "text", None
    if message.photo:
        mtype, mid = "photo", message.photo[-1].file_id
    elif message.video:
        mtype, mid = "video", message.video.file_id
    elif message.animation:
        mtype, mid = "animation", message.animation.file_id
    elif not message.text:
        await message.answer("❌ Matn, rasm yoki video yuboring!")
        return

    # html_text premium emoji ni <tg-emoji> ko'rinishida saqlaydi
    ad_text = message.html_text if message.html_text else (message.text or message.caption or "")

    if mtype != "text" and len(message.caption or "") > 1024:
        await message.answer("❌ Rasm/video izohi 1024 belgidan oshmasin!")
        return
    if mtype == "text" and len(message.text or "") > 4096:
        await message.answer("❌ Matn juda uzun!")
        return

    await state.update_data(ad_text=ad_text, ad_mtype=mtype, ad_mid=mid)
    await message.answer(
        f'<tg-emoji emoji-id="{EMOJI_CHANNEL_ADD}">🔗</tg-emoji> '
        f'<b>Reklamaga tugma kerakmi?</b>\n\n'
        f'Format: <code>Tugma nomi | https://t.me/kanal</code>\n\n'
        f'Tugma kerak bo\'lmasa /skip yuboring.\n'
        f'<i>Bekor qilish uchun /cancel</i>',
        parse_mode="HTML"
    )
    await state.set_state(SetAd.button)

@dp.message(SetAd.button)
async def ad_button(message: Message, state: FSMContext):
    if message.text == "/cancel":
        await state.clear()
        await message.answer("❌ Bekor qilindi")
        return

    raw = (message.text or "").strip()
    btn_text, btn_url = None, None

    if raw.lower() != "/skip":
        if "|" not in raw:
            await message.answer(
                "❌ Format noto'g'ri. Misol:\n<code>Kanalga o'tish | https://t.me/kanal</code>\n\n"
                "Yoki /skip yuboring.",
                parse_mode="HTML"
            )
            return
        btn_text, btn_url = [p.strip() for p in raw.split("|", 1)]
        if not btn_text or not re.match(r"^(https?://|tg://)\S+$", btn_url):
            await message.answer(
                "❌ Havola <code>https://</code> bilan boshlanishi kerak.",
                parse_mode="HTML"
            )
            return

    data = await state.get_data()
    cursor.execute(
        "INSERT OR REPLACE INTO ad (id, text, media_type, media_id, btn_text, btn_url, active) "
        "VALUES (1, ?, ?, ?, ?, ?, 1)",
        (data.get("ad_text", ""), data.get("ad_mtype", "text"), data.get("ad_mid"),
         btn_text, btn_url)
    )
    cursor.execute("DELETE FROM ad_events")   # yangi reklama — yangi statistika
    conn.commit()
    await state.clear()

    await message.answer("✅ <b>Reklama saqlandi!</b> Foydalanuvchiga shunday ko'rinadi:", parse_mode="HTML")
    await send_ad(message.chat.id, force=True)
    ad = get_ad()
    await message.answer(ad_menu_text(ad), parse_mode="HTML", reply_markup=ad_menu_markup(ad))

@dp.callback_query(F.data == "ad_preview")
async def ad_preview(call: CallbackQuery):
    if not has_perm(call.from_user.id, "ad"):
        await call.answer("❌ Siz admin emassiz!", show_alert=True)
        return
    if not get_ad():
        await call.answer("Reklama yo'q", show_alert=True)
        return
    await call.answer()
    await send_ad(call.from_user.id, force=True)

@dp.callback_query(F.data == "ad_toggle")
async def ad_toggle(call: CallbackQuery):
    if not has_perm(call.from_user.id, "ad"):
        await call.answer("❌ Siz admin emassiz!", show_alert=True)
        return
    cursor.execute("UPDATE ad SET active = 1 - active WHERE id = 1")
    conn.commit()
    await call.answer()
    await show_ad_menu(call)

@dp.callback_query(F.data == "ad_delete")
async def ad_delete(call: CallbackQuery):
    if not has_perm(call.from_user.id, "ad"):
        await call.answer("❌ Siz admin emassiz!", show_alert=True)
        return
    cursor.execute("DELETE FROM ad WHERE id = 1")
    conn.commit()
    await call.answer("✅ Reklama o'chirildi", show_alert=True)
    await show_ad_menu(call)

# ============================================
# 🤖 MAJBURIY BOT (EGA + ADMIN)
# ============================================
def get_all_bots():
    cursor.execute(
        "SELECT id, bot_username, bot_token, title, link FROM mandatory_bots ORDER BY id"
    )
    return cursor.fetchall()

_bot_cache = {}

async def bot_started(token: str, user_id: int):
    """True — foydalanuvchi botni ishga tushirgan, False — yo'q / bloklagan,
    None — tekshirib bo'lmadi (tarmoq, token bekor qilingan va h.k.; bunda bloklamaymiz)."""
    try:
        b2 = _bot_cache.get(token)
        if b2 is None:
            b2 = Bot(token=token)
            _bot_cache[token] = b2
        await b2.send_chat_action(chat_id=user_id, action="typing")
        return True
    except TelegramForbiddenError:
        return False
    except TelegramBadRequest as e:
        err = str(e).lower()
        if "chat not found" in err or "user not found" in err or "peer_id_invalid" in err:
            return False
        print(f"❌ Majburiy bot xato: {e}")
        return None
    except Exception as e:
        print(f"❌ Majburiy bot xato: {e}")
        return None

def bots_menu_text(bots):
    text = f'<tg-emoji emoji-id="{EMOJI_APK}">🤖</tg-emoji> <b>MAJBURIY BOTLAR</b>\n\n'
    if not bots:
        text += "Hozircha majburiy bot yo'q.\n\n"
    else:
        for i, (bid, uname, token, title, link) in enumerate(bots, 1):
            mode = "✅ aniq tekshiriladi" if token else "⚠️ tekshirilmaydi (faqat havola)"
            text += f"{i}. @{uname} — {mode}\n"
        text += "\n"
    text += (
        "<i>Token bilan qo'shsangiz — foydalanuvchi botni /start qilganmi, aniq tekshiriladi. "
        "Faqat username bilan — tekshirib bo'lmaydi, foydalanuvchi «Tekshirish» ni bosganda o'tadi.</i>"
    )
    return text

def bots_menu_markup(bots):
    buttons = [[InlineKeyboardButton(
        text="Bot qo'shish", callback_data="admin_bot_add",
        icon_custom_emoji_id=EMOJI_ADD_GAME, style="success"
    )]]
    for bid, uname, token, title, link in bots:
        buttons.append([InlineKeyboardButton(
            text=f"@{uname}", callback_data=f"bot_del_{bid}",
            icon_custom_emoji_id=EMOJI_DEL_GAME, style="danger"
        )])
    buttons.append([InlineKeyboardButton(
        text="Orqaga", callback_data="admin_back",
        icon_custom_emoji_id=EMOJI_BACK, style="primary"
    )])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

async def show_bots_menu(call: CallbackQuery):
    bots = get_all_bots()
    await safe_edit(call, bots_menu_text(bots), bots_menu_markup(bots))

@dp.callback_query(F.data == "admin_bots")
async def bots_menu(call: CallbackQuery, state: FSMContext):
    if not has_perm(call.from_user.id, "bots"):
        await call.answer("❌ Siz admin emassiz!", show_alert=True)
        return
    await state.clear()
    await show_bots_menu(call)

@dp.callback_query(F.data == "admin_bot_add")
async def bot_add_start(call: CallbackQuery, state: FSMContext):
    if not has_perm(call.from_user.id, "bots"):
        await call.answer("❌ Siz admin emassiz!", show_alert=True)
        return
    await safe_edit(
        call,
        f'<tg-emoji emoji-id="{EMOJI_APK}">🤖</tg-emoji> <b>Majburiy bot qo\'shish</b>\n\n'
        f'Quyidagilardan birini yuboring:\n\n'
        f'1️⃣ <b>Bot tokeni</b> — aniq tekshiradi (foydalanuvchi botni ishga tushirganmi)\n'
        f'2️⃣ <b>@username</b> — faqat havola, tekshirib bo\'lmaydi\n\n'
        f'<i>Token xavfsizlik uchun yuborilgach chatdan o\'chiriladi.</i>\n'
        f'<i>Bekor qilish uchun /cancel</i>',
        InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
            text="Orqaga", callback_data="admin_bots",
            icon_custom_emoji_id=EMOJI_BACK, style="primary"
        )]])
    )
    await state.set_state(AddBot.value)

@dp.message(AddBot.value)
async def bot_add_process(message: Message, state: FSMContext):
    if message.text == "/cancel":
        await state.clear()
        await message.answer("❌ Bekor qilindi")
        return

    raw = (message.text or "").strip()
    token = None
    own = await bot.get_me()

    if re.fullmatch(r"\d{6,}:[A-Za-z0-9_-]{30,}", raw):
        token = raw
        try:
            await message.delete()   # token chatda qolmasin
        except Exception:
            pass
        try:
            b2 = Bot(token=token)
            me = await b2.get_me()
        except Exception:
            await message.answer("❌ Token noto'g'ri yoki bot topilmadi. Qaytadan yuboring yoki /cancel.")
            return
        _bot_cache[token] = b2
        username, title = me.username, me.full_name
    else:
        m = re.fullmatch(r"(?:https?://t\.me/|@)?([A-Za-z][A-Za-z0-9_]{3,31})", raw)
        if not m or not m.group(1).lower().endswith("bot"):
            await message.answer(
                "❌ Noto'g'ri format. Token yoki <code>@username</code> yuboring "
                "(username <b>bot</b> bilan tugashi kerak).",
                parse_mode="HTML"
            )
            return
        username = m.group(1)
        try:
            chat = await bot.get_chat(f"@{username}")
            title = chat.full_name or f"@{username}"
        except Exception:
            await message.answer("❌ Bunday bot topilmadi. Username ni tekshiring.")
            return

    if (username or "").lower() == (own.username or "").lower():
        await message.answer("⚠️ Bu — shu botning o'zi. Boshqa bot kiriting.")
        return

    link = f"https://t.me/{username}"
    cursor.execute(
        "INSERT OR REPLACE INTO mandatory_bots (bot_username, bot_token, title, link) VALUES (?, ?, ?, ?)",
        (username, token, title, link)
    )
    conn.commit()
    await state.clear()

    mode = (
        "✅ Aniq tekshiriladi — foydalanuvchi botni /start qilmaguncha o'tmaydi."
        if token else
        "⚠️ Faqat havola — tekshirib bo'lmaydi. Aniq tekshirish uchun tokenini qo'shing."
    )
    await message.answer(
        f"✅ <b>Majburiy bot qo'shildi!</b>\n\n@{username}\n\n{mode}",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
            text="Majburiy botlar", callback_data="admin_bots",
            icon_custom_emoji_id=EMOJI_APK, style="primary"
        )]])
    )

@dp.callback_query(F.data.startswith("bot_del_"))
async def bot_delete(call: CallbackQuery):
    if not has_perm(call.from_user.id, "bots"):
        await call.answer("❌ Siz admin emassiz!", show_alert=True)
        return
    bid = int(call.data.replace("bot_del_", ""))
    cursor.execute("DELETE FROM mandatory_bots WHERE id = ?", (bid,))
    cursor.execute("DELETE FROM bot_confirm WHERE bot_id = ?", (bid,))
    conn.commit()
    await call.answer("✅ O'chirildi", show_alert=True)
    await show_bots_menu(call)

# ============================================
# ⚙️ IMKONIYATLAR: TOP/YANGI, VIP, ZAXIRA, GIVEAWAY
# (hammasini ega "Imkoniyatlar" bo'limidan yoqadi / yashiradi)
# ============================================
BTN_NEWS = "Yangiliklar"
# Bosh menyudagi tugmalar — ega ularning nomini admin paneldan o'zgartira oladi
BTN_DEFAULT = {"top": "Top 10", "new": "Yangi o'yinlar", "vip": "VIP obuna", "gw": "Giveaway"}
BTN_EMO = {"top": "🏆", "new": "🆕", "vip": "👑", "gw": "🎁"}

def btn(k):
    v = (get_setting("btn_" + k) or "").strip()
    return v or BTN_DEFAULT[k]

def is_btn(k):
    return lambda m: (getattr(m, "text", None) or "") == btn(k)

DEFAULTS = {
    "f_top": "1", "f_userapp": "1", "f_vip": "0", "f_backup": "1", "f_gamepost": "1", "f_protect": "1", "f_maint": "0", "f_banner": "0", "banner_photos": "[]", "banner_text": "", "f_gift": "1",
    "daily_limit": "0", "f_board": "1",
    "backup_hours": "24", "last_backup": "0", "pay_ttl": "20",
    "f_winback": "1", "winback_pct": "20", "f_news": "1", "f_flood": "1", "flood_limit": "15", "flood_mute": "60", "disc_pct": "0", "disc_until": "0", "disc_msg": "",
    "f_giveaway": "1", "promo_channel": "", "promo_channel_title": "", "f_remind": "1", "f_report": "1", "remind_days": "3", "report_hour": "9", "last_report": "",
}
FEATURES = {  # qisqa nom -> (sozlama kaliti, sarlavha, sozlamalar menyusi)
    "top": ("f_top", "Top 10 / Yangi", None),
    "userapp": ("f_userapp", "Web App (foydalanuvchilar uchun katalog)", None),
    "board": ("f_board", "Web App: Shaxmat / Shashka", None),
    "vip": ("f_vip", "VIP obuna", "admin_vip"),
    "backup": ("f_backup", "Avto zaxira", "admin_backup"),
    "gift": ("f_gift", "VIP: gift bilan to'lov", None),
    "protect": ("f_protect", "VIP fayl: forward taqiqi", None),
    "gamepost": ("f_gamepost", "Yangi o'yin → kanalga post", None),
    "remind": ("f_remind", "VIP eslatma", "setval_remind_days"),
    "report": ("f_report", "Kunlik hisobot", "admin_report"),
    "winback": ("f_winback", "VIP tugaganda shaxsiy chegirma", "setval_winback_pct"),
    "news": ("f_news", "Yangiliklar bo'limi", "admin_news"),
    "flood": ("f_flood", "Flood himoyasi (spamga qarshi)", "admin_flood"),
    "giveaway": ("f_giveaway", "Giveaway", "admin_giveaway"),
}

def get_setting(key):
    cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
    r = cursor.fetchone()
    return r[0] if r else DEFAULTS.get(key, "")

def set_setting(key, value):
    cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, str(value)))
    conn.commit()

def flag(key) -> bool:
    return get_setting(key) == "1"

def num(key) -> int:
    try:
        return int(get_setting(key))
    except Exception:
        return 0

def esc_name(name):
    return html_lib.escape(clean_html(name or ""))

# ---------- VIP yordamchilari ----------
def vip_until(uid):
    cursor.execute("SELECT until FROM vip WHERE user_id = ?", (uid,))
    r = cursor.fetchone()
    if not r:
        return None
    try:
        return datetime.strptime(r[0], "%Y-%m-%d %H:%M:%S")
    except Exception:
        return None

def is_vip(uid) -> bool:
    u = vip_until(uid)
    return bool(u and u > datetime.utcnow())

def grant_vip(uid, days):
    cur = vip_until(uid)
    base = cur if (cur and cur > datetime.utcnow()) else datetime.utcnow()
    until = (base + timedelta(days=days)).replace(microsecond=0)
    cursor.execute("INSERT OR REPLACE INTO vip (user_id, until) VALUES (?, ?)",
                   (uid, until.strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    return until

def restricted(uid) -> bool:
    """VIP tizimi yoqilgan bo'lsa va foydalanuvchi VIP/admin bo'lmasa — True."""
    return flag("f_vip") and not is_vip(uid) and not is_admin(uid)

def vip_tag(gid):
    if not flag("f_vip"):
        return ""
    cursor.execute("SELECT vip FROM games WHERE id = ?", (gid,))
    r = cursor.fetchone()
    return "  👑 <b>VIP</b>" if r and r[0] else ""

# ---------- CHEGIRMA (so'mdagi tariflarga, vaqtli) ----------
def disc_pct() -> int:
    p = num("disc_pct")
    if p <= 0 or time.time() >= num("disc_until"):
        return 0
    return min(p, 90)

def _personal(uid):
    if not uid:
        return 0, 0
    cursor.execute("SELECT pct, until FROM winback WHERE user_id = ?", (uid,))
    r = cursor.fetchone()
    return (r[0], r[1]) if r and time.time() < r[1] else (0, 0)

def user_pct(uid=None) -> int:
    return max(disc_pct(), _personal(uid)[0])

def user_until(uid=None) -> int:
    g, p = (disc_pct(), num("disc_until")), _personal(uid)
    return (p if p[0] > g[0] else g)[1]

def eff_uzs(u, uid=None):
    p = user_pct(uid)
    if not p or not u or u <= 0:
        return u
    return max(1000, int(round(u * (100 - p) / 100 / 100.0)) * 100)

def disc_until_str() -> str:
    return f"{datetime.utcfromtimestamp(num('disc_until')) + timedelta(hours=5):%d.%m %H:%M}"

def vip_text(uid):
    until = vip_until(uid)
    active = bool(until and until > datetime.utcnow())
    t = "👑 <b>VIP obuna</b>\n\n"
    t += (f"✅ Faol: <b>{until:%d.%m.%Y %H:%M}</b> gacha\n\n" if active
          else "Hozir sizda VIP yo'q.\n\n")
    if user_pct(uid):
        t += (f"🔥 <b>CHEGIRMA −{user_pct(uid)}%</b> (so'mdagi tariflarga) — "
              f"{datetime.utcfromtimestamp(user_until(uid)) + timedelta(hours=5):%d.%m %H:%M} gacha!\n\n")
    t += "<b>Imtiyozlar:</b>\n🚫 APK dan keyin reklama ko'rsatilmaydi\n🔓 VIP modlar ochiladi\n"
    lim = num("daily_limit")
    if lim:
        t += f"♾ Kunlik yuklash limiti yo'q (oddiy foydalanuvchi: kuniga {lim} ta)\n"
    cursor.execute("SELECT COUNT(*) FROM vip_plans")
    if not cursor.fetchone()[0]:
        t += "\n<i>Tariflar hali qo'shilmagan.</i>"
    else:
        t += "\nTarifni va to'lov usulini tanlang:"
    return t

def fmt_sum(n) -> str:
    return f"{int(n):,}".replace(",", " ")

# ---------- GIFT bilan to'lov (eganing akkauntiga gift yuboriladi) ----------
GIFT_MIN = 15            # Telegram'dagi eng arzon gift — 15 ⭐
GIFT_TTL = 60 * 60       # buyurtma 60 daqiqa amal qiladi
_gift_account = {}

def gift_mode() -> bool:
    return flag("f_gift") and pay_listener_on() and bool(_gift_account)

def gift_need(stars) -> int:
    return max(GIFT_MIN, int(stars or 0))

def new_gift_order(uid, days, stars) -> int:
    cursor.execute("UPDATE gift_orders SET status = 'cancelled' WHERE user_id = ? AND status = 'pending'", (uid,))
    cursor.execute("INSERT INTO gift_orders (user_id, days, stars, expires) VALUES (?, ?, ?, ?)",
                   (uid, days, gift_need(stars), int(time.time()) + GIFT_TTL))
    conn.commit()
    return gift_need(stars)

async def handle_gift(uid, stars, key):
    """Egaga kelgan gift: yuboruvchining ochiq buyurtmasi bo'lsa VIP beradi."""
    if not uid or is_banned(uid):
        return
    cursor.execute("SELECT 1 FROM pay_seen WHERE key = ?", (key,))
    if cursor.fetchone():
        return
    cursor.execute("INSERT INTO pay_seen (key) VALUES (?)", (key,))
    conn.commit()
    cursor.execute("SELECT id, days, stars FROM gift_orders WHERE user_id = ? AND status = 'pending' "
                   "AND expires + 900 > ? AND stars <= ? ORDER BY stars DESC, id DESC LIMIT 1",
                   (uid, int(time.time()), stars))
    r = cursor.fetchone()
    if not r:
        try:
            await bot.send_message(ADMIN_ID, f"🎁 Gift keldi: <code>{uid}</code> — {stars or '?'} ⭐, lekin mos buyurtma yo'q "
                                             f"(yoki gift narxi yetmadi). Kerak bo'lsa VIP'ni qo'lda bering.", parse_mode="HTML")
        except Exception:
            pass
        return
    oid, days, need = r
    cursor.execute("UPDATE gift_orders SET status = 'paid' WHERE id = ?", (oid,))
    until = grant_vip(uid, days)
    cursor.execute("INSERT INTO payments (user_id, stars, days, charge_id, method) VALUES (?, ?, ?, ?, 'gift')",
                   (uid, stars, days, f"gift_{oid}"))
    conn.commit()
    try:
        await bot.send_message(uid, f"✅ Gift qabul qilindi! Rahmat ❤️\n👑 VIP <b>{until:%d.%m.%Y %H:%M}</b> gacha faol.",
                               parse_mode="HTML", reply_markup=main_reply(uid))
    except Exception:
        pass
    try:
        await bot.send_message(ADMIN_ID, f"🎁 Gift orqali VIP: <code>{uid}</code> — {days} kun, {stars} ⭐", parse_mode="HTML")
    except Exception:
        pass

def vip_markup(uid=None):
    card = get_setting("pay_card")
    cursor.execute("SELECT id, days, stars, COALESCE(uzs, 0) FROM vip_plans ORDER BY days")
    rows = []
    for pid, d, s, u in cursor.fetchall():
        if s > 0 and gift_mode():
            rows.append([InlineKeyboardButton(text=f"{d} kun — {gift_need(s)} ⭐ gift",
                                              callback_data=f"vipbuy_{pid}",
                                              icon_custom_emoji_id=EMOJI_ADMINS, style="success")])
        if u > 0 and card:
            e = eff_uzs(u, uid)
            lbl = f"{d} kun — {fmt_sum(e)} so'm" + (f" (−{user_pct(uid)}%)" if e != u else "")
            rows.append([InlineKeyboardButton(text=lbl, callback_data=f"vipuzs_{pid}",
                                              icon_custom_emoji_id=EMOJI_ADMINS, style="primary")])
    return InlineKeyboardMarkup(inline_keyboard=rows) if rows else None

async def send_vip_offer(chat_id, uid):
    await bot.send_message(chat_id, vip_text(uid), parse_mode="HTML", reply_markup=vip_markup(uid))

# ---------- yordamchilar ----------
_bot_username = None

async def get_bot_username():
    global _bot_username
    if not _bot_username:
        _bot_username = (await bot.get_me()).username
    return _bot_username

# ---------- O'YIN KARTASI VA RO'YXATLAR ----------
def game_list_markup(rows):
    buttons = []
    for i, row in enumerate(rows, 1):
        gid, name = row[0], row[1]
        label = f"{i}. {clean_html(name)[:32]}"
        if len(row) > 2 and row[2]:
            label += f" · {row[2]}⬇"
        buttons.append([InlineKeyboardButton(text=label, callback_data=f"gm_{gid}",
                                             icon_custom_emoji_id=EMOJI_GAME, style="primary")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

# ---------- ALOHIDA SOTILADIGAN O'YINLAR (narx qo'yilgan o'yin) ----------
# To'lov oqimida days manfiy bo'lsa: days = -o'yin_ID (o'yin sotib olish), musbat bo'lsa VIP kunlari.
GAME_SALES_ON = False   # alohida o'yin sotish o'chirilgan: hamma o'yin narxsiz (True qilsangiz qayta ishlaydi)

def game_price(gid) -> int:
    if not GAME_SALES_ON:
        return 0
    cursor.execute("SELECT COALESCE(price, 0) FROM games WHERE id = ?", (gid,))
    r = cursor.fetchone()
    return int(r[0]) if r and r[0] else 0

def owns_game(uid, gid) -> bool:
    cursor.execute("SELECT 1 FROM game_buys WHERE user_id = ? AND game_id = ?", (uid, gid))
    return cursor.fetchone() is not None

def game_open_for(uid, gid) -> bool:
    """Narxli o'yin: admin, VIP yoki sotib olgan uchun ochiq. Narxsiz o'yin — hamma uchun."""
    return (not game_price(gid)) or is_admin(uid) or is_vip(uid) or owns_game(uid, gid)

def price_tag(gid, uid):
    p = game_price(gid)
    if not p:
        return ""
    if is_admin(uid) or is_vip(uid):
        return "  💰 <b>Pullik</b> · sizga ochiq"
    if owns_game(uid, gid):
        return "  ✅ <b>Sotib olingan</b>"
    return f"  💰 <b>{fmt_sum(p)} so'm</b>"

def game_kb(gid, uid):
    if game_open_for(uid, gid):
        return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
            text="APK ni yuklash", callback_data=f"download_{gid}",
            icon_custom_emoji_id=EMOJI_DOWNLOAD, style="success")]])
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
        text=f"Sotib olish — {fmt_sum(game_price(gid))} so'm", callback_data=f"gbuy_{gid}", style="danger")]])

def item_label(days):
    if days and days < 0:
        cursor.execute("SELECT name FROM games WHERE id = ?", (-days,))
        r = cursor.fetchone()
        return "🎮 " + (clean_html(r[0])[:30] if r else "o'yin")
    return f"👑 VIP {days} kun"

def fulfill(uid, days) -> str:
    """To'lov tasdiqlanganda: VIP kunlarini beradi yoki o'yinni egasiga ochadi. Foydalanuvchiga matn qaytaradi."""
    if days and days < 0:
        cursor.execute("INSERT OR IGNORE INTO game_buys (user_id, game_id) VALUES (?, ?)", (uid, -days))
        conn.commit()
        return f"{item_label(days)} sotib olindi! Endi uni yuklab olishingiz mumkin."
    until = grant_vip(uid, days)
    return f"👑 VIP <b>{until:%d.%m.%Y %H:%M}</b> gacha faol."

async def after_fulfill(uid, days):
    if days and days < 0:
        try:
            await send_game_card(uid, -days)
        except Exception:
            pass

async def send_game_card(chat_id, gid) -> bool:
    cursor.execute("SELECT name, description, photo_id FROM games WHERE id = ?", (gid,))
    g = cursor.fetchone()
    if not g:
        return False
    name, desc, photo_id = g
    kb = game_kb(gid, chat_id)
    caption = f"🎮 <b>{name}</b>{vip_tag(gid)}{price_tag(gid, chat_id)}"
    if desc:
        caption += f"\n\n📄 {short_desc(desc)}"
    try:
        if photo_id:
            await bot.send_photo(chat_id, photo_id, caption=caption, parse_mode="HTML", reply_markup=kb)
        else:
            await bot.send_message(chat_id, caption, parse_mode="HTML", reply_markup=kb)
    except Exception:
        await bot.send_message(chat_id, f"🎮 <b>{name}</b>\n\n📄 {desc or '—'}",
                               parse_mode="HTML", reply_markup=kb)
    return True

# ---------- ZAXIRA ----------
async def do_backup(manual=False):
    path = f"backup_{int(time.time())}.db"
    dst = sqlite3.connect(path)
    try:
        conn.backup(dst)
    finally:
        dst.close()
    try:
        await bot.send_document(
            ADMIN_ID, FSInputFile(path, filename=f"games_{datetime.now():%Y-%m-%d_%H-%M}.db"),
            caption=("💾 <b>Zaxira nusxa</b>" + (" (qo'lda)" if manual else " (avtomatik)")
                     + "\n\nTiklash: faylni <code>games.db</code> nomi bilan bot papkasiga qo'ying."),
            parse_mode="HTML")
        set_setting("last_backup", time.time())
    finally:
        try:
            os.remove(path)
        except OSError:
            pass

async def backup_loop():
    await asyncio.sleep(30)
    while True:
        try:
            if flag("f_backup"):
                hours = max(1, num("backup_hours"))
                last = float(get_setting("last_backup") or 0)
                if time.time() - last >= hours * 3600:
                    await do_backup()
        except Exception as e:
            print(f"❌ Zaxira xato: {e}")
        await asyncio.sleep(300)

# ---------- ADMIN: IMKONIYATLAR MENYUSI (faqat ega) ----------
SETVAL = {  # kalit: (savol, min, max, qaytish menyusi)
    "daily_limit": ("Oddiy foydalanuvchi kuniga nechta APK yuklay oladi? (0 — cheksiz)", 0, 1000, "admin_vip"),
    "backup_hours": ("Zaxira necha soatda bir marta olinsin? (1–168)", 1, 168, "admin_backup"),
    "pay_ttl": ("To'lov buyurtmasi necha daqiqa amal qilsin? (5–120)", 5, 120, "admin_autopay"),
    "flood_limit": ("10 soniyada eng ko'pi bilan nechta bosish/xabar ruxsat? Oshsa — vaqtincha to'xtatiladi (5–100)", 5, 100, "admin_flood"),
    "flood_mute": ("Flood qilganni necha soniya to'xtatib turish? (10–3600)", 10, 3600, "admin_flood"),
    "winback_pct": ("VIP tugagan foydalanuvchiga necha foiz shaxsiy chegirma (24 soat)? (5–70)", 5, 70, "admin_feat"),
    "remind_days": ("VIP tugashiga necha kun qolganda eslatilsin? (1–14)", 1, 14, "admin_feat"),
    "report_hour": ("Hisobot soat nechada yuborilsin? (Toshkent vaqti, 0–23)", 0, 23, "admin_report"),
}

def back_to(cb):
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
        text="Orqaga", callback_data=cb, icon_custom_emoji_id=EMOJI_BACK, style="primary")]])

# Imkoniyatlar menyusida ko'rsatilmaydi, lekin botda doim yoqilgan holda ishlaydi
# Top 10 — doim yoqilgan; "Yangi o'yin → kanalga post" va "Yangiliklar" — butunlay o'chirilgan.
HIDDEN_FEATURES = ("top", "gamepost", "news", "backup", "remind")
# Avto zaxira: menyuda ko'rinmaydi, lekin doim yoqilgan va haftada bir marta (168 soat) egaga yuboriladi.
set_setting("f_backup", "1")
# VIP eslatma: menyuda ko'rinmaydi, doim yoqilgan — VIP tugashiga 3 kun qolganda foydalanuvchiga xabar boradi.
set_setting("f_remind", "1")
set_setting("remind_days", "3")
set_setting("backup_hours", "168")
set_setting("f_top", "1")
set_setting("f_gamepost", "0")
set_setting("f_news", "0")

def feat_markup():
    rows = []
    for short, (key, title, sub) in FEATURES.items():
        if short in HIDDEN_FEATURES:
            continue
        on = flag(key)
        row = [InlineKeyboardButton(text=f"{title} {'✅' if on else '❌'}", callback_data=f"feat_t_{short}",
                                    style="success" if on else "danger")]
        if sub:
            row.append(InlineKeyboardButton(text="⚙️ Sozlash", callback_data=sub, style="primary"))
        rows.append(row)
    rows.append([InlineKeyboardButton(text="Orqaga", callback_data="admin_back",
                                      icon_custom_emoji_id=EMOJI_BACK, style="primary")])
    return InlineKeyboardMarkup(inline_keyboard=rows)

FEAT_TEXT = (
    f'<tg-emoji emoji-id="{EMOJI_ADMIN}">🛠</tg-emoji> <b>IMKONIYATLAR</b>\n\n'
    "✅ — foydalanuvchilarga ko'rinadi\n❌ — butunlay yashirin (tugmalar ham yo'qoladi)\n\n"
    "<i>Foydalanuvchilarda tugmalar /start bosganda yangilanadi.</i>"
)

@dp.callback_query(F.data == "admin_feat")
async def feat_menu(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    await state.clear()
    await safe_edit(call, FEAT_TEXT, feat_markup())

@dp.callback_query(F.data.startswith("feat_t_"))
async def feat_toggle(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    short = call.data.replace("feat_t_", "")
    if short not in FEATURES:
        return
    key = FEATURES[short][0]
    if short == "vip" and not flag(key):
        cursor.execute("SELECT COUNT(*) FROM vip_plans")
        if not cursor.fetchone()[0]:
            await call.answer("⚠️ Avval ⚙️ Sozlash orqali VIP tarif qo'shing!", show_alert=True)
            return
    set_setting(key, "0" if flag(key) else "1")
    await call.answer("✅ Yoqildi" if flag(key) else "🙈 Yashirildi")
    await safe_edit(call, FEAT_TEXT, feat_markup())

# ----- umumiy raqamli sozlama -----
@dp.callback_query(F.data.startswith("setval_"))
async def setval_start(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    key = call.data.replace("setval_", "")
    if key not in SETVAL:
        return
    q, lo, hi, back = SETVAL[key]
    await state.set_state(SetVal.value)
    await state.update_data(key=key)
    await safe_edit(call, f"✏️ <b>{q}</b>\n\nHozirgi qiymat: <b>{get_setting(key)}</b>\n"
                          f"Raqam yuboring ({lo}–{hi}).\n\n<i>Bekor qilish: /cancel</i>", back_to(back))

@dp.message(SetVal.value)
async def setval_process(message: Message, state: FSMContext):
    if message.text == "/cancel":
        await state.clear()
        await message.answer("❌ Bekor qilindi")
        return
    data = await state.get_data()
    key = data.get("key")
    if key not in SETVAL:
        await state.clear()
        return
    q, lo, hi, back = SETVAL[key]
    try:
        v = int((message.text or "").strip())
        assert lo <= v <= hi
    except Exception:
        await message.answer(f"❌ {lo} dan {hi} gacha raqam yuboring.")
        return
    set_setting(key, v)
    await state.clear()
    await message.answer(f"✅ Saqlandi: <b>{v}</b>", parse_mode="HTML", reply_markup=back_to(back))

# ----- VIP sozlamalari -----
def plan_label(d, s, u):
    parts = []
    if s > 0:
        parts.append(f"{s} ⭐")
    if u > 0:
        parts.append(f"{fmt_sum(u)} so'm")
    return f"{d} kun — " + " / ".join(parts)

@dp.callback_query(F.data == "admin_vip")
async def vip_admin(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    await state.clear()
    cursor.execute("SELECT id, days, stars, COALESCE(uzs, 0) FROM vip_plans ORDER BY days")
    plans = cursor.fetchall()
    cursor.execute("SELECT COUNT(*) FROM vip WHERE until > datetime('now')")
    active = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*), COALESCE(SUM(stars), 0), COALESCE(SUM(uzs), 0) FROM payments")
    pc, ps, pu = cursor.fetchone()
    cursor.execute("SELECT COUNT(*) FROM pay_requests WHERE status = 'pending'")
    pend = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM games WHERE vip = 1")
    vg = cursor.fetchone()[0]
    lim = num("daily_limit")
    card = get_setting("pay_card")
    state_s = "✅ yoqilgan" if flag("f_vip") else "❌ yashirin"
    card_s = f"✅ <code>{card}</code>" if card else "❌ kiritilmagan"
    auto_s = "✅ ulangan" if pay_listener_on() else "❌ ulanmagan (chek bilan qo'lda tasdiqlanadi)"
    warn = ""
    if any(u > 0 for _, _, _, u in plans) and not card:
        warn += "\n⚠️ So'mli tarif bor, lekin karta kiritilmagan — so'mda to'lov ko'rinmaydi."
    if any(s == 0 and not card for _, _, s, _ in plans):
        warn += "\n⚠️ Ba'zi tariflarga hozircha hech qanday to'lov usuli yo'q."
    text = (f"👑 <b>VIP SOZLAMALARI</b> — {state_s}\n\n"
            f"Faol VIP: <b>{active}</b>\nTo'lovlar: <b>{pc}</b> ta · <b>{ps} ⭐</b> · <b>{fmt_sum(pu)} so'm</b>\n"
            f"Kutilayotgan cheklar: <b>{pend}</b>\nVIP modlar: <b>{vg}</b> ta\n"
            f"Oddiy foydalanuvchi limiti: <b>{lim if lim else 'cheksiz'}</b>\n\n"
            f"💳 Karta: {card_s}\n🤖 Avto to'lov (Humo/CardXabar): {auto_s}\n\n"
            f"<b>Tariflar:</b>\n" + ("\n".join("• " + plan_label(d, s, u) for _, d, s, u in plans) if plans else "yo'q")
            + warn)
    rows = [[InlineKeyboardButton(text="Tarif qo'shish", callback_data="vip_plan_add",
                                  icon_custom_emoji_id=EMOJI_ADD_GAME, style="success")]]
    for pid, d, s, u in plans:
        rows.append([InlineKeyboardButton(text="✖ " + plan_label(d, s, u), callback_data=f"vip_plan_del_{pid}", style="danger")])
    rows += [
        [InlineKeyboardButton(text="VIP modlarni tanlash", callback_data="vip_games", style="primary")],
        [InlineKeyboardButton(text="Kunlik limit", callback_data="setval_daily_limit", style="primary"),
         InlineKeyboardButton(text="VIP berish", callback_data="vip_grant", style="primary")],
        [InlineKeyboardButton(text="Karta raqami", callback_data="settext_pay_card", style="primary"),
         InlineKeyboardButton(text="Karta egasi", callback_data="settext_pay_card_owner", style="primary")],
        [InlineKeyboardButton(text=f"To'lovlar ({pend} ta kutilmoqda)" if pend else "To'lovlar",
                              callback_data="admin_pays", style="success")],
        [InlineKeyboardButton(text=("Chegirma: −%d%% YOQIQ" % disc_pct()) if disc_pct() else "Chegirma", callback_data="adm_disc", style="success")],
        [InlineKeyboardButton(text="Avto to'lov (Humo / CardXabar)", callback_data="admin_autopay", style="success")],
        [InlineKeyboardButton(text="Orqaga", callback_data="admin_feat",
                              icon_custom_emoji_id=EMOJI_BACK, style="primary")],
    ]
    await safe_edit(call, text, InlineKeyboardMarkup(inline_keyboard=rows))

@dp.callback_query(F.data == "vip_plan_add")
async def plan_add_start(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        return
    await state.set_state(AddPlan.value)
    await safe_edit(call, "👑 <b>Yangi tarif</b>\n\nFormat: <code>kun gift_narxi so'm</code>\n"
                          "Misol: <code>30 15 15000</code> — 30 kun: 15 ⭐lik gift yoki 15 000 so'm\n"
                          "Faqat so'mda: <code>30 0 15000</code>\nFaqat gift: <code>30 15</code>\n\n"
                          "<i>Bekor qilish: /cancel</i>", back_to("admin_vip"))

@dp.message(AddPlan.value)
async def plan_add_process(message: Message, state: FSMContext):
    if message.text == "/cancel":
        await state.clear()
        await message.answer("❌ Bekor qilindi")
        return
    try:
        v = [int(x) for x in (message.text or "").split()]
        assert len(v) in (2, 3)
        d, s, u = v[0], v[1], (v[2] if len(v) == 3 else 0)
        assert 1 <= d <= 3650 and 0 <= s <= 100000 and (u == 0 or 1000 <= u <= 100000000) and (s > 0 or u > 0)
    except Exception:
        await message.answer("❌ Format: <code>30 100 15000</code> (kun, gift narxi ⭐, so'm). "
                             "Yulduz yoki so'm 0 bo'lishi mumkin, lekin ikkalasi emas.", parse_mode="HTML")
        return
    cursor.execute("INSERT INTO vip_plans (days, stars, uzs) VALUES (?, ?, ?)", (d, s, u))
    conn.commit()
    await state.clear()
    await message.answer("✅ Tarif qo'shildi: " + plan_label(d, s, u), reply_markup=back_to("admin_vip"))

@dp.callback_query(F.data.startswith("vip_plan_del_"))
async def plan_del(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        return
    cursor.execute("DELETE FROM vip_plans WHERE id = ?", (int(call.data.replace("vip_plan_del_", "")),))
    conn.commit()
    cursor.execute("SELECT COUNT(*) FROM vip_plans")
    hidden = False
    if not cursor.fetchone()[0] and flag("f_vip"):
        set_setting("f_vip", "0")   # tarif qolmasa VIP avtomatik yashiriladi
        hidden = True
    await call.answer("✅ O'chirildi" + (" · tarif qolmadi, VIP yashirildi" if hidden else ""), show_alert=hidden)
    await vip_admin(call, state)

@dp.callback_query(F.data == "vip_games")
async def vip_games_menu(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        return
    cursor.execute(f"SELECT id, name, COALESCE(vip, 0) FROM games {GAME_ORDER} LIMIT 50")
    rows = [[InlineKeyboardButton(text=f"{'👑' if v else '▫️'} {clean_html(n)[:32]}", callback_data=f"vg_{gid}",
                                  style="success" if v else "primary")] for gid, n, v in cursor.fetchall()]
    rows.append([InlineKeyboardButton(text="Orqaga", callback_data="admin_vip",
                                      icon_custom_emoji_id=EMOJI_BACK, style="primary")])
    await safe_edit(call, "👑 <b>VIP modlar</b>\n\nBosib belgilang — 👑 belgili o'yinni faqat VIP yuklay oladi.",
                    InlineKeyboardMarkup(inline_keyboard=rows))

@dp.callback_query(F.data.startswith("vg_"))
async def vip_game_toggle(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        return
    cursor.execute("UPDATE games SET vip = 1 - COALESCE(vip, 0) WHERE id = ?", (int(call.data[3:]),))
    conn.commit()
    await call.answer("✅")
    await vip_games_menu(call)

@dp.callback_query(F.data == "vip_grant")
async def vip_grant_start(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        return
    await state.set_state(GrantVip.value)
    await safe_edit(call, "🎁 <b>VIP berish</b>\n\nFormat: <code>foydalanuvchi_ID kun</code>\n"
                          "Misol: <code>123456789 30</code>\n(kunni minus qilsangiz VIP kamayadi — masalan <code>-5</code>)\n\n"
                          "<i>Bekor qilish: /cancel</i>", back_to("admin_vip"))

@dp.message(GrantVip.value)
async def vip_grant_process(message: Message, state: FSMContext):
    if message.text == "/cancel":
        await state.clear()
        await message.answer("❌ Bekor qilindi")
        return
    try:
        uid, d = (int(x) for x in (message.text or "").split())
        assert -3650 <= d <= 3650 and d != 0
    except Exception:
        await message.answer("❌ Format: <code>123456789 30</code>", parse_mode="HTML")
        return
    until = grant_vip(uid, d)
    await state.clear()
    await message.answer(f"✅ {uid} uchun VIP: <b>{until:%d.%m.%Y %H:%M}</b> gacha", parse_mode="HTML",
                         reply_markup=back_to("admin_vip"))
    if d > 0:
        try:
            await bot.send_message(uid, f"🎁 Sizga <b>{d} kun VIP</b> berildi!", parse_mode="HTML")
        except Exception:
            pass

# ----- Zaxira sozlamalari -----
@dp.callback_query(F.data == "admin_backup")
async def backup_admin(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    await state.clear()
    last = float(get_setting("last_backup") or 0)
    last_s = datetime.fromtimestamp(last).strftime("%d.%m.%Y %H:%M") if last else "hali olinmagan"
    bstate = "✅ yoqilgan" if flag("f_backup") else "❌ o'chirilgan"
    text = (f"💾 <b>ZAXIRA</b> — {bstate}\n\n"
            f"Har <b>{max(1, num('backup_hours'))}</b> soatda ega'ga fayl yuboriladi.\nOxirgi: <b>{last_s}</b>")
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Hozir olish", callback_data="backup_now", style="success"),
         InlineKeyboardButton(text="Interval", callback_data="setval_backup_hours", style="primary")],
        [InlineKeyboardButton(text="Orqaga", callback_data="admin_feat",
                              icon_custom_emoji_id=EMOJI_BACK, style="primary")]])
    await safe_edit(call, text, kb)

@dp.callback_query(F.data == "backup_now")
async def backup_now(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        return
    await call.answer("⏳ Tayyorlanmoqda...")
    try:
        await do_backup(manual=True)
    except Exception as e:
        await call.message.answer(f"❌ Zaxira olinmadi: {e}")
        return
    await backup_admin(call, state)

# ----- Reklama statistikasi (admin) -----
def ad_stats_text():
    def one(q):
        cursor.execute(q)
        return cursor.fetchone()[0]
    views = one("SELECT COUNT(*) FROM ad_events WHERE kind = 'view'")
    uv = one("SELECT COUNT(DISTINCT user_id) FROM ad_events WHERE kind = 'view'")
    today = one("SELECT COUNT(*) FROM ad_events WHERE kind = 'view' AND date(date) = date('now')")
    return (f"📊 <b>REKLAMA STATISTIKASI</b>\n\n👁 Ko'rishlar: <b>{views}</b> (bugun: {today})\n"
            f"👤 Noyob ko'rganlar: <b>{uv}</b>\n\n"
            f"<i>Statistika yangi reklama qo'yilganda nolga tushadi. VIP foydalanuvchilarga reklama ko'rsatilmaydi.</i>")

@dp.callback_query(F.data == "ad_stats")
async def ad_stats(call: CallbackQuery):
    if not has_perm(call.from_user.id, "ad"):
        await call.answer("❌ Siz admin emassiz!", show_alert=True)
        return
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Nolga tushirish", callback_data="ad_stats_reset", style="danger")],
        [InlineKeyboardButton(text="Orqaga", callback_data="admin_ad",
                              icon_custom_emoji_id=EMOJI_BACK, style="primary")]])
    await safe_edit(call, ad_stats_text(), kb)

@dp.callback_query(F.data == "ad_stats_reset")
async def ad_stats_reset(call: CallbackQuery):
    if not has_perm(call.from_user.id, "ad"):
        return
    cursor.execute("DELETE FROM ad_events")
    conn.commit()
    await call.answer("✅ Nolga tushirildi")
    await ad_stats(call)


# ============================================
# 🆕 ADMIN: FOYDALANUVCHI QIDIRISH · BAN · TO'LOVLAR STATISTIKASI · VIP RO'YXATI · KANALGA AVTO POST
# ============================================
_pending_game = {}

def is_banned(uid) -> bool:
    cursor.execute("SELECT 1 FROM banned WHERE user_id = ?", (uid,))
    return cursor.fetchone() is not None

class BanMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        u = getattr(event, "from_user", None)
        if u and not is_admin(u.id) and is_banned(u.id):
            try:
                if isinstance(event, CallbackQuery):
                    await event.answer("🚫 Siz botdan foydalanishdan chetlatilgansiz.", show_alert=True)
                elif isinstance(event, Message):
                    await event.answer("🚫 Siz botdan foydalanishdan chetlatilgansiz.")
                elif isinstance(event, PreCheckoutQuery):
                    await event.answer(ok=False, error_message="Siz botdan foydalanishdan chetlatilgansiz.")
            except Exception:
                pass
            return None
        return await handler(event, data)

dp.message.outer_middleware(BanMiddleware())
dp.callback_query.outer_middleware(BanMiddleware())
dp.pre_checkout_query.outer_middleware(BanMiddleware())

def _owner_only(call) -> bool:
    return is_owner(call.from_user.id)

# ---------- kartochka ----------
def user_card(uid):
    cursor.execute("SELECT username, full_name, joined_date FROM users WHERE user_id = ?", (uid,))
    u = cursor.fetchone()
    if not u:
        return None
    uname, fname, jd = u
    until = vip_until(uid)
    vip_s = f"✅ {until:%d.%m.%Y %H:%M} gacha" if until and until > datetime.utcnow() else "❌ yo'q"
    cursor.execute("SELECT COUNT(*), COALESCE(MAX(date), '') FROM downloads WHERE user_id = ?", (uid,))
    dl, last = cursor.fetchone()
    cursor.execute("SELECT COUNT(*), COALESCE(SUM(uzs), 0), COALESCE(SUM(stars), 0) FROM payments WHERE user_id = ?", (uid,))
    pc, pu, ps = cursor.fetchone()
    banned = is_banned(uid)
    cursor.execute("SELECT is_premium FROM users WHERE user_id = ?", (uid,))
    _pr = cursor.fetchone()[0]
    prem_s = "ha" if _pr == 1 else ("yo'q" if _pr == 0 else "noma'lum")
    text = (f"👤 <b>Foydalanuvchi</b>\n\n🆔 <code>{uid}</code>\n"
            f"Ism: <b>{html_lib.escape(fname or '—')}</b>\n"
            f"Username: {('@' + html_lib.escape(uname)) if uname else '—'}\n"
            f"📅 Qo'shilgan: {jd}\n⭐ Premium: {prem_s}\n\n"
            f"👑 VIP: {vip_s}\n⬇️ Yuklashlar: <b>{dl}</b>" + (f" (oxirgisi: {last})" if last else "") + "\n"
            f"💰 To'lovlar: <b>{pc}</b> ta · {fmt_sum(pu)} so'm · {ps} ⭐\n"
            f"🚫 Holat: {'<b>BANLANGAN</b>' if banned else 'faol'}")
    rows = []
    if not is_admin(uid):
        rows.append([InlineKeyboardButton(text="Banni ochish" if banned else "Ban qilish",
                                          callback_data=f"adm_unban_{uid}" if banned else f"adm_ban_{uid}",
                                          style="success" if banned else "danger")])
    if uname:
        rows.append([InlineKeyboardButton(text="Foydalanuvchiga yozish", url=f"https://t.me/{uname}", style="primary")])
    rows.append([InlineKeyboardButton(text="Orqaga", callback_data="admin_back",
                                      icon_custom_emoji_id=EMOJI_BACK, style="primary")])
    return text, InlineKeyboardMarkup(inline_keyboard=rows)

@dp.callback_query(F.data == "adm_find")
async def adm_find(call: CallbackQuery, state: FSMContext):
    if not _owner_only(call):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    await state.set_state(FindUser.value)
    await safe_edit(call, "🔎 <b>Foydalanuvchi qidirish</b>\n\nID yoki @username yuboring.\n\n<i>Bekor qilish: /cancel</i>",
                    back_to("admin_back"))

@dp.message(FindUser.value)
async def adm_find_process(message: Message, state: FSMContext):
    if not is_owner(message.from_user.id):
        return
    raw = (message.text or "").strip()
    if raw == "/cancel":
        await state.clear()
        await message.answer("❌ Bekor qilindi")
        return
    if raw.lstrip("-").isdigit():
        cursor.execute("SELECT user_id FROM users WHERE user_id = ?", (int(raw),))
    else:
        cursor.execute("SELECT user_id FROM users WHERE LOWER(username) = LOWER(?)", (raw.lstrip("@"),))
    r = cursor.fetchone()
    if not r:
        await message.answer("❌ Topilmadi. Boshqa ID/@username yuboring yoki /cancel.")
        return
    await state.clear()
    text, kb = user_card(r[0])
    await message.answer(text, parse_mode="HTML", reply_markup=kb)

@dp.callback_query(F.data.startswith("adm_card_"))
async def adm_card(call: CallbackQuery):
    if not _owner_only(call):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    c = user_card(int(call.data.replace("adm_card_", "")))
    if not c:
        await call.answer("Topilmadi", show_alert=True)
        return
    await safe_edit(call, c[0], c[1])

# ---------- ban ----------
@dp.callback_query(F.data.startswith("adm_ban_"))
async def adm_ban(call: CallbackQuery):
    if not _owner_only(call):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    uid = int(call.data.replace("adm_ban_", ""))
    if is_admin(uid):
        await call.answer("❌ Adminni ban qilib bo'lmaydi", show_alert=True)
        return
    cursor.execute("INSERT OR IGNORE INTO banned (user_id) VALUES (?)", (uid,))
    conn.commit()
    await call.answer("🚫 Banlandi")
    c = user_card(uid)
    if c:
        await safe_edit(call, c[0], c[1])

@dp.callback_query(F.data.startswith("adm_unban_"))
async def adm_unban(call: CallbackQuery):
    if not _owner_only(call):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    uid = int(call.data.replace("adm_unban_", ""))
    cursor.execute("DELETE FROM banned WHERE user_id = ?", (uid,))
    conn.commit()
    await call.answer("✅ Ban ochildi")
    c = user_card(uid)
    if c:
        await safe_edit(call, c[0], c[1])

@dp.callback_query(F.data == "adm_bans")
async def adm_bans(call: CallbackQuery):
    if not _owner_only(call):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    cursor.execute("SELECT b.user_id, COALESCE(u.username, ''), COALESCE(u.full_name, '') FROM banned b "
                   "LEFT JOIN users u ON u.user_id = b.user_id ORDER BY b.date DESC LIMIT 30")
    rows_db = cursor.fetchall()
    text = f"🚫 <b>BANLANGANLAR</b> — {len(rows_db)} ta\n\n" + (
        "Ochish uchun foydalanuvchini tanlang." if rows_db else "Hozircha hech kim banlanmagan.\n"
        "Ban qilish uchun «Foydalanuvchi qidirish» orqali topib, ban tugmasini bosing.")
    rows = []
    for uid, un, fn in rows_db:
        disp = f"@{un}" if un else (fn or "—")
        rows.append([InlineKeyboardButton(text=f"{uid} | {disp}"[:60], callback_data=f"adm_card_{uid}", style="danger")])
    rows.append([InlineKeyboardButton(text="Foydalanuvchi qidirish", callback_data="adm_find", style="primary")])
    rows.append([InlineKeyboardButton(text="Orqaga", callback_data="admin_back",
                                      icon_custom_emoji_id=EMOJI_BACK, style="primary")])
    await safe_edit(call, text, InlineKeyboardMarkup(inline_keyboard=rows))

# ---------- to'lovlar statistikasi ----------
@dp.callback_query(F.data == "adm_paystat")
async def adm_paystat(call: CallbackQuery):
    if not _owner_only(call):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    periods = [
        ("Bugun", "date(date, '+5 hours') = date('now', '+5 hours')"),
        ("Oxirgi 7 kun", "date >= datetime('now', '-7 days')"),
        ("Shu oy", "strftime('%Y-%m', date, '+5 hours') = strftime('%Y-%m', 'now', '+5 hours')"),
        ("Hammasi", "1 = 1"),
    ]
    text = "📊 <b>TO'LOVLAR STATISTIKASI</b>\n"
    for title, cond in periods:
        cursor.execute(f"SELECT COUNT(*), COALESCE(SUM(uzs), 0), COALESCE(SUM(stars), 0) FROM payments WHERE {cond}")
        c, u, st = cursor.fetchone()
        text += f"\n<b>{title}:</b> {c} ta · {fmt_sum(u)} so'm · {st} ⭐"
    cursor.execute("SELECT COALESCE(method, 'stars'), COUNT(*) FROM payments GROUP BY 1 ORDER BY 2 DESC")
    names = {"stars": "Stars", "gift": "Gift", "card_auto": "Karta (avto)", "card_check": "Karta (chek)"}
    meth = cursor.fetchall()
    if meth:
        text += "\n\n<b>Usullar:</b> " + " · ".join(f"{names.get(m, m)} {c}" for m, c in meth)
    cursor.execute("SELECT days, COUNT(*) c FROM payments WHERE days > 0 GROUP BY days ORDER BY c DESC LIMIT 3")
    top = cursor.fetchall()
    if top:
        text += "\n<b>Eng ko'p sotilgan tarif:</b> " + ", ".join(f"{d} kun ({c} ta)" for d, c in top)
    cursor.execute("SELECT COUNT(*) FROM pay_requests WHERE status = 'pending'")
    text += f"\n\n⏳ Kutilayotgan cheklar: <b>{cursor.fetchone()[0]}</b>"
    rows = [[InlineKeyboardButton(text="Cheklar (To'lovlar)", callback_data="admin_pays", style="success"),
             InlineKeyboardButton(text="Yangilash", callback_data="adm_paystat", style="primary")],
            [InlineKeyboardButton(text="Orqaga", callback_data="admin_back",
                                  icon_custom_emoji_id=EMOJI_BACK, style="primary")]]
    await safe_edit(call, text, InlineKeyboardMarkup(inline_keyboard=rows))

# ---------- VIP ro'yxati ----------
VIPL_PER = 15

@dp.callback_query(F.data.startswith("adm_viplist"))
async def adm_viplist(call: CallbackQuery):
    if not _owner_only(call):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    parts = call.data.split("_")          # adm_viplist | adm_viplist_all_0 | adm_viplist_soon_1
    mode = parts[2] if len(parts) > 2 else "all"
    page = int(parts[3]) if len(parts) > 3 else 0
    now = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    soon_lim = (datetime.utcnow() + timedelta(days=3)).strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("SELECT COUNT(*) FROM vip WHERE until > ?", (now,))
    active = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM vip WHERE until > ? AND until <= ?", (now, soon_lim))
    soon = cursor.fetchone()[0]
    where, args = ("until > ? AND until <= ?", (now, soon_lim)) if mode == "soon" else ("until > ?", (now,))
    total = soon if mode == "soon" else active
    pages = max(1, (total + VIPL_PER - 1) // VIPL_PER)
    page = max(0, min(page, pages - 1))
    cursor.execute(f"SELECT v.user_id, v.until, COALESCE(u.username, ''), COALESCE(u.full_name, '') FROM vip v "
                   f"LEFT JOIN users u ON u.user_id = v.user_id WHERE {where} ORDER BY v.until ASC LIMIT ? OFFSET ?",
                   args + (VIPL_PER, page * VIPL_PER))
    lines = []
    for i, (uid, until, un, fn) in enumerate(cursor.fetchall(), page * VIPL_PER + 1):
        try:
            left = (datetime.strptime(until, "%Y-%m-%d %H:%M:%S") - datetime.utcnow()).days
        except Exception:
            left = "?"
        who = f"@{html_lib.escape(un)}" if un else html_lib.escape(fn or str(uid))
        lines.append(f"{i}. {who} (<code>{uid}</code>) — {until[:10]} ({left} kun)")
    title = "Tez tugaydiganlar (3 kun ichida)" if mode == "soon" else "Faol VIP lar"
    text = (f"👑 <b>VIP RO'YXATI</b>\n\nFaol: <b>{active}</b> · 3 kun ichida tugaydi: <b>{soon}</b>\n\n"
            f"<b>{title}</b> — sahifa {page + 1}/{pages}\n\n" + ("\n".join(lines) if lines else "Ro'yxat bo'sh."))
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="◀️", callback_data=f"adm_viplist_{mode}_{page - 1}", style="primary"))
    if page < pages - 1:
        nav.append(InlineKeyboardButton(text="▶️", callback_data=f"adm_viplist_{mode}_{page + 1}", style="primary"))
    rows = [nav] if nav else []
    rows.append([InlineKeyboardButton(text="Hammasi" if mode == "soon" else f"Tez tugaydiganlar ({soon})",
                                      callback_data=f"adm_viplist_{'all' if mode == 'soon' else 'soon'}_0", style="success")])
    if active:
        rows.append([InlineKeyboardButton(text="Hammadan VIP ni olish", callback_data="adm_vipclear", style="danger")])
    rows.append([InlineKeyboardButton(text="Orqaga", callback_data="admin_back",
                                      icon_custom_emoji_id=EMOJI_BACK, style="primary")])
    await safe_edit(call, text, InlineKeyboardMarkup(inline_keyboard=rows))

@dp.callback_query(F.data == "adm_vipclear")
async def adm_vipclear(call: CallbackQuery):
    if not _owner_only(call):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    cursor.execute("SELECT COUNT(*) FROM vip WHERE until > ?", (datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),))
    n = cursor.fetchone()[0]
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Ha, hammasidan olish", callback_data="adm_vipclear_yes", style="danger")],
        [InlineKeyboardButton(text="Bekor qilish", callback_data="adm_viplist", style="success")]])
    await safe_edit(call, f"⚠️ <b>Hammadan VIP olinsinmi?</b>\n\nFaol VIP foydalanuvchilar: <b>{n}</b> ta.\n"
                          "Hammasi oddiy foydalanuvchiga aylanadi. Bu amalni qaytarib bo'lmaydi.", kb)

@dp.callback_query(F.data == "adm_vipclear_yes")
async def adm_vipclear_yes(call: CallbackQuery):
    if not _owner_only(call):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    cursor.execute("SELECT COUNT(*) FROM vip")
    n = cursor.fetchone()[0]
    cursor.execute("DELETE FROM vip")
    cursor.execute("DELETE FROM vip_reminded")
    conn.commit()
    await call.answer("✅ Bajarildi")
    await safe_edit(call, f"✅ <b>Hammadan VIP olindi.</b>\n\n{n} ta foydalanuvchi oddiy holatga o'tdi.",
                    back_to("admin_back"))


# ============================================
# 🛠 TEXNIK ISHLAR REJIMI · 🖼 START E'LONI (rasm/rasmlar + matn)
# ============================================
class MaintenanceMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        u = getattr(event, "from_user", None)
        if u and flag("f_maint") and not is_admin(u.id):
            txt = "🛠 Bot hozir texnik ishlar uchun vaqtincha to'xtatilgan. Tez orada qaytamiz!"
            try:
                if isinstance(event, CallbackQuery):
                    await event.answer(txt, show_alert=True)
                elif isinstance(event, Message):
                    await event.answer(txt)
                elif isinstance(event, PreCheckoutQuery):
                    await event.answer(ok=False, error_message=txt)
            except Exception:
                pass
            return None
        return await handler(event, data)

dp.message.outer_middleware(MaintenanceMiddleware())
dp.callback_query.outer_middleware(MaintenanceMiddleware())
dp.pre_checkout_query.outer_middleware(MaintenanceMiddleware())

@dp.callback_query(F.data == "adm_maint")
async def adm_maint(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    set_setting("f_maint", "0" if flag("f_maint") else "1")
    await call.answer("🛠 Texnik ishlar YOQILDI — foydalanuvchilar kira olmaydi" if flag("f_maint")
                      else "✅ Bot hamma uchun ochildi", show_alert=True)
    await safe_edit(call, admin_panel_text(True), admin_inline(True))

def _banner_photos() -> list:
    try:
        v = json.loads(get_setting("banner_photos") or "[]")
        return [x for x in v if isinstance(x, str)][:10]
    except Exception:
        return []

async def send_banner(chat_id, force=False):
    """/start da: rasm(lar) va matn. Rasm bo'lmasa — faqat matn."""
    if not force and not flag("f_banner"):
        return
    photos, text = _banner_photos(), (get_setting("banner_text") or "").strip()
    if not photos and not text:
        return
    cap = text if (text and len(text) <= 1000) else ""
    try:
        if photos:
            if len(photos) == 1:
                await bot.send_photo(chat_id, photos[0], caption=cap or None, parse_mode="HTML")
            else:
                media = [InputMediaPhoto(media=f, caption=(cap or None) if i == 0 else None, parse_mode="HTML")
                         for i, f in enumerate(photos)]
                await bot.send_media_group(chat_id, media)
            if text and not cap:
                await bot.send_message(chat_id, text, parse_mode="HTML")
        else:
            await bot.send_message(chat_id, text, parse_mode="HTML")
    except Exception as e:
        print(f"❌ E'lon yuborilmadi: {e}")

def banner_admin_view():
    on = flag("f_banner")
    photos, text = _banner_photos(), get_setting("banner_text") or ""
    prev = clean_html(text)[:150] + ("…" if len(clean_html(text)) > 150 else "") if text else "—"
    t = (f"🖼 <b>START E'LONI</b> — {'✅ yoqilgan' if on else '❌ o`chirilgan'}\n\n"
         f"Rasmlar: <b>{len(photos)}</b> ta\nMatn: {html_lib.escape(prev)}\n\n"
         "Foydalanuvchi /start bosganda avval shu e'lon, keyin salomlashuv chiqadi.")
    rows = [[InlineKeyboardButton(text="Yangi e'lon sozlash", callback_data="adm_banner_set", style="success")]]
    if photos or text:
        rows.append([InlineKeyboardButton(text="Ko'rish", callback_data="adm_banner_view", style="primary"),
                     InlineKeyboardButton(text="O'chirish" if on else "Yoqish", callback_data="adm_banner_t",
                                          style="danger" if on else "success")])
        rows.append([InlineKeyboardButton(text="E'lonni butunlay o'chirib tashlash", callback_data="adm_banner_clear", style="danger")])
    rows.append([InlineKeyboardButton(text="Orqaga", callback_data="admin_back", icon_custom_emoji_id=EMOJI_BACK, style="primary")])
    return t, InlineKeyboardMarkup(inline_keyboard=rows)

@dp.callback_query(F.data == "adm_banner")
async def adm_banner(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    await state.clear()
    t, kb = banner_admin_view()
    await safe_edit(call, t, kb)

@dp.callback_query(F.data == "adm_banner_t")
async def adm_banner_t(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        return
    set_setting("f_banner", "0" if flag("f_banner") else "1")
    await adm_banner(call, state)

@dp.callback_query(F.data == "adm_banner_view")
async def adm_banner_view(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        return
    await call.answer()
    await send_banner(call.from_user.id, force=True)

@dp.callback_query(F.data == "adm_banner_clear")
async def adm_banner_clear(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        return
    set_setting("banner_photos", "[]")
    set_setting("banner_text", "")
    set_setting("f_banner", "0")
    await call.answer("🗑 O'chirildi")
    await adm_banner(call, state)

@dp.callback_query(F.data == "adm_banner_set")
async def adm_banner_set(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    await state.set_state(SetBanner.content)
    await state.update_data(photos=[], text="")
    await safe_edit(call, "🖼 <b>Yangi start e'loni</b>\n\n"
                          "Ketma-ket yuboring:\n• <b>rasm</b> (10 tagacha, bitta-bitta yoki albom)\n• <b>matn</b> (yoki rasm izohi — u e'lon matni bo'ladi)\n\n"
                          "Hammasini yuborib bo'lgach, pastdagi <b>Saqlash</b> tugmasini bosing.\n"
                          "Faqat matn yoki faqat rasm ham bo'ladi.\n\n<i>Bekor qilish: /cancel</i>",
                    InlineKeyboardMarkup(inline_keyboard=[
                        [InlineKeyboardButton(text="Saqlash", callback_data="adm_banner_save", style="success")],
                        [InlineKeyboardButton(text="Bekor qilish", callback_data="adm_banner", style="danger")]]))

@dp.message(SetBanner.content)
async def adm_banner_collect(message: Message, state: FSMContext):
    if not is_owner(message.from_user.id):
        return
    if message.text == "/cancel":
        await state.clear()
        await message.answer("❌ Bekor qilindi")
        return
    d = await state.get_data()
    photos, text = list(d.get("photos") or []), d.get("text") or ""
    if message.photo:
        if len(photos) >= 10:
            await message.answer("❌ Eng ko'pi bilan 10 ta rasm.")
            return
        photos.append(message.photo[-1].file_id)
        if message.caption:
            text = message.html_text
    elif message.text:
        text = message.html_text
    else:
        await message.answer("❌ Faqat rasm yoki matn yuboring.")
        return
    await state.update_data(photos=photos, text=text)
    await message.answer(f"✅ Qabul qilindi: {len(photos)} ta rasm, matn: {'bor' if text else 'yo`q'}.\n"
                         "Yana yuborishingiz yoki saqlashingiz mumkin.",
                         reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
                             InlineKeyboardButton(text="Saqlash", callback_data="adm_banner_save", style="success")]]))

@dp.callback_query(F.data == "adm_banner_save")
async def adm_banner_save(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        return
    d = await state.get_data()
    photos, text = d.get("photos") or [], d.get("text") or ""
    if not photos and not text:
        await call.answer("Avval rasm yoki matn yuboring", show_alert=True)
        return
    set_setting("banner_photos", json.dumps(photos))
    set_setting("banner_text", text)
    set_setting("f_banner", "1")
    await state.clear()
    await call.answer("✅ Saqlandi va yoqildi")
    t, kb = banner_admin_view()
    await call.message.answer(t, parse_mode="HTML", reply_markup=kb)

# ---------- chegirma: admin boshqaruvi va kanal posti ----------
async def post_discount() -> str:
    ch = get_setting("promo_channel")
    if not ch:
        return "no_channel"
    cursor.execute("SELECT days, COALESCE(uzs, 0) FROM vip_plans WHERE COALESCE(uzs, 0) > 0 ORDER BY days")
    plans = cursor.fetchall()
    if not plans:
        return "err:so'mli tarif yo'q"
    p = disc_pct()
    t = f"🔥 <b>BUGUN CHEGIRMA −{p}%!</b>\n\n👑 <b>VIP obuna</b>\n"
    for d, u in plans:
        t += f"• {d} kun: <s>{fmt_sum(u)}</s> → <b>{fmt_sum(eff_uzs(u))} so'm</b>\n"
    t += (f"\n🎮 Barcha VIP modlar · 🚫 reklamasiz · ♾ limitsiz\n"
          f"⏳ <b>{disc_until_str()}</b> gacha (Toshkent vaqti)")
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
        text="VIP olish", url=f"https://t.me/{await get_bot_username()}", style="success")]])
    try:
        m = await bot.send_message(int(ch), t, parse_mode="HTML", reply_markup=kb)
        set_setting("disc_msg", f"{ch}:{m.message_id}")
        return "ok"
    except Exception as e:
        return f"err:{str(e)[:150]}"

async def end_discount(notify=True):
    ref = get_setting("disc_msg")
    set_setting("disc_pct", "0")
    set_setting("disc_msg", "")
    if ref and ":" in ref:
        ch, mid = ref.rsplit(":", 1)
        try:
            await bot.edit_message_text("❌ <b>Chegirma tugadi.</b>\nKeyingi aksiyani kuzatib boring!",
                                        chat_id=int(ch), message_id=int(mid), parse_mode="HTML")
        except Exception:
            pass
    if notify:
        try:
            await bot.send_message(ADMIN_ID, "🔥 Chegirma tugadi, narxlar asl holiga qaytdi.")
        except Exception:
            pass

async def maybe_end_discount():
    if num("disc_pct") > 0 and time.time() >= num("disc_until"):
        await end_discount()

def disc_admin_view():
    on = disc_pct() > 0
    t = "🔥 <b>CHEGIRMA</b>\n\n"
    t += (f"Holat: ✅ <b>−{disc_pct()}%</b> — {disc_until_str()} gacha (Toshkent)\n" if on else "Holat: ❌ o'chiq\n")
    t += ("\nChegirma faqat <b>so'mdagi</b> tariflarga ta'sir qiladi. Yoqilganda kanalga «Bugun chegirma» posti "
          "avtomatik chiqadi, tugaganda narxlar o'zi qaytadi va post «tugadi» deb o'zgaradi.")
    rows = [[InlineKeyboardButton(text="Yangi chegirma yoqish", callback_data="disc_new", style="success")]]
    if on:
        rows.append([InlineKeyboardButton(text="Kanalga qayta post", callback_data="disc_repost", style="primary"),
                     InlineKeyboardButton(text="O'chirish", callback_data="disc_off", style="danger")])
    rows.append([InlineKeyboardButton(text="Orqaga", callback_data="admin_vip", icon_custom_emoji_id=EMOJI_BACK, style="primary")])
    return t, InlineKeyboardMarkup(inline_keyboard=rows)

@dp.callback_query(F.data == "adm_disc")
async def disc_admin(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    await state.clear()
    t, kb = disc_admin_view()
    await safe_edit(call, t, kb)

@dp.callback_query(F.data == "disc_new")
async def disc_new(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        return
    await state.set_state(Disc.pct)
    await call.answer()
    await call.message.answer("🔥 Necha foiz chegirma? (5 dan 90 gacha, masalan: <code>30</code>)\n<i>Bekor qilish: /cancel</i>", parse_mode="HTML")

@dp.message(Disc.pct)
async def disc_pct_in(message: Message, state: FSMContext):
    if not is_owner(message.from_user.id):
        return
    if (message.text or "").strip() == "/cancel":
        await state.clear(); await message.answer("❌ Bekor qilindi"); return
    try:
        v = int((message.text or "").strip().rstrip("%"))
        assert 5 <= v <= 90
    except Exception:
        await message.answer("❌ 5 dan 90 gacha butun son yozing yoki /cancel.")
        return
    await state.update_data(pct=v)
    await state.set_state(Disc.hours)
    await message.answer("⏳ Necha soat davom etsin? (1 dan 168 gacha, masalan: <code>24</code>)", parse_mode="HTML")

@dp.message(Disc.hours)
async def disc_hours_in(message: Message, state: FSMContext):
    if not is_owner(message.from_user.id):
        return
    if (message.text or "").strip() == "/cancel":
        await state.clear(); await message.answer("❌ Bekor qilindi"); return
    try:
        h = int((message.text or "").strip())
        assert 1 <= h <= 168
    except Exception:
        await message.answer("❌ 1 dan 168 gacha butun son yozing yoki /cancel.")
        return
    d = await state.get_data()
    await state.clear()
    set_setting("disc_pct", d["pct"])
    set_setting("disc_until", int(time.time()) + h * 3600)
    res = await post_discount()
    note = {"ok": "📢 Kanalga post yuborildi.", "no_channel": "⚠️ Kanal sozlanmagan — post yuborilmadi (Giveaway bo'limida kanal kiriting).",
            }.get(res, "⚠️ Post yuborilmadi: " + html_lib.escape(res[4:]) if res.startswith("err:") else res)
    t, kb = disc_admin_view()
    await message.answer(f"✅ Chegirma yoqildi: −{d['pct']}% · {h} soat\n{note}\n\n" + t, parse_mode="HTML", reply_markup=kb)

@dp.callback_query(F.data == "disc_off")
async def disc_off(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        return
    await end_discount(notify=False)
    await call.answer("✅ O'chirildi")
    t, kb = disc_admin_view()
    await safe_edit(call, t, kb)

@dp.callback_query(F.data == "disc_repost")
async def disc_repost(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        return
    if not disc_pct():
        await call.answer("Chegirma yoqilmagan", show_alert=True)
        return
    res = await post_discount()
    await call.answer("📢 Yuborildi" if res == "ok" else "⚠️ " + res[:150], show_alert=res != "ok")

# ---------- yangi o'yin → kanalga avto post ----------
async def post_new_game(gid, title="🆕 <b>Yangi o'yin!</b>", force=False) -> str:
    if not force and not flag("f_gamepost"):
        return "off"
    ch = get_setting("promo_channel")
    if not ch:
        return "no_channel"
    cursor.execute("SELECT name, description, photo_id FROM games WHERE id = ?", (gid,))
    g = cursor.fetchone()
    if not g:
        return "err:o'yin topilmadi"
    name, desc, photo_id = g
    caption = f"{title}\n\n🎮 <b>{esc_name(name)}</b>{vip_tag(gid)}"
    if desc:
        caption += f"\n\n📄 {short_desc(desc)}"
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
        text="Yuklab olish", url=f"https://t.me/{await get_bot_username()}?start=game_{gid}", style="success")]])
    async def _send(cap, pm):
        if photo_id:
            await bot.send_photo(int(ch), photo_id, caption=cap, parse_mode=pm, reply_markup=kb)
        else:
            await bot.send_message(int(ch), cap, parse_mode=pm, reply_markup=kb)
    try:
        try:
            await _send(caption, "HTML")
        except Exception:
            await _send(clean_html(caption), None)
        return "ok"
    except Exception as e:
        return f"err:{str(e)[:150]}"

# ============================================
# 💳 SO'MDA TO'LOV: KARTA — AVTO (HumoCardBot / CardXabarBot) + CHEK BILAN
# ============================================
PAY_BOTS = ["humocardbot", "cardxabarbot"]
_pay_client = None
_login = {}

def pay_listener_on() -> bool:
    return _pay_client is not None

# ---------- xabardan summani o'qish ----------
def norm_amount(s):
    s = re.sub(r"[\s\u00a0]", "", s or "").strip(".,")
    if not s:
        return None
    if "," in s and "." in s:
        s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", "") if len(s.split(",")[-1]) == 3 else s.replace(",", ".")
    elif "." in s and len(s.split(".")[-1]) == 3:
        s = s.replace(".", "")
    try:
        v = float(s)
    except ValueError:
        return None
    return int(v) if v == int(v) and v > 0 else None

def parse_amount(text):
    """Kirim xabaridan summani (so'mda, butun) qaytaradi; chiqim yoki tushunarsiz bo'lsa None."""
    t = text or ""
    if "➖" in t and "➕" not in t:
        return None
    m = re.search(r"➕\s*([\d][\d \u00a0.,]*)", t)
    if not m:
        m = re.search(r"(?:kirim|пополнение|поступление|credit|to'ldirish)[^\d\n]{0,25}([\d][\d \u00a0.,]*)", t, re.I)
    return norm_amount(m.group(1)) if m else None

def _log_pay(text, amount):
    try:
        arr = json.loads(get_setting("pay_last") or "[]")
    except Exception:
        arr = []
    arr.insert(0, {"t": datetime.now().strftime("%d.%m %H:%M"), "a": amount, "x": (text or "")[:300]})
    set_setting("pay_last", json.dumps(arr[:5], ensure_ascii=False))

# ---------- buyurtma (noyob summa) ----------
def new_order(uid, days, base):
    now = int(time.time())
    ttl = max(5, num("pay_ttl")) * 60
    cursor.execute("UPDATE pay_orders SET status = 'cancelled' WHERE user_id = ? AND status = 'pending'", (uid,))
    cursor.execute("SELECT amount FROM pay_orders WHERE status = 'pending' AND expires + 900 > ?", (now,))
    used = {r[0] for r in cursor.fetchall()}
    for k in (1, 2, 3, 4, 5, 6, 7, 8, 9):   # avval +1, +2; band bo'lsa keyingisi
        if base + k not in used:
            amt = base + k
            break
    else:
        return None
    cursor.execute("INSERT INTO pay_orders (user_id, days, amount, base, status, expires) "
                   "VALUES (?, ?, ?, ?, 'pending', ?)", (uid, days, amt, base, now + ttl))
    conn.commit()
    return amt, now + ttl

def card_text(uid, days, base, order):
    card, owner = get_setting("pay_card"), get_setting("pay_card_owner")
    t = f"💳 <b>Kartaga o'tkazma</b>\n\n{item_label(days)}\n"
    if order:
        t += (f"💰 Aniq summa: <b>{fmt_sum(order[0])} so'm</b> (narx + {order[0] - base} so'm)\n"
              f"<i>Summa aynan shunday bo'lishi shart — to'lov shu summa orqali avtomatik aniqlanadi.</i>\n")
    else:
        t += f"💰 Summa: <b>{fmt_sum(base)} so'm</b>\n"
    t += f"\nKarta: <code>{card}</code>\n"
    if owner:
        t += f"Egasi: <b>{html_lib.escape(owner)}</b>\n"
    if order:
        t += (f"\n⏳ Muddat: <b>{max(5, num('pay_ttl'))} daqiqa</b>. Pul tushgach avtomatik yoqiladi (1–2 daqiqa).\n"
              f"Yoqilmasa «Chek yuborish» tugmasini bosing.")
    else:
        t += (f"\nIzohga ID raqamingizni yozing: <code>{uid}</code>\n"
              f"To'lovdan so'ng <b>chek rasmini (skrinshot)</b> shu yerga yuboring. Admin tekshirib tasdiqlaydi.\n"
              f"<i>Bekor qilish: /cancel</i>")
    return t

async def start_check_flow(chat_message, uid, state, days, uzs):
    await state.set_state(PayCheck.photo)
    await state.update_data(days=days, uzs=uzs)
    await chat_message.answer(card_text(uid, days, uzs, None), parse_mode="HTML")

@dp.callback_query(F.data.startswith("vipuzs_"))
async def vip_uzs(call: CallbackQuery, state: FSMContext):
    if not flag("f_vip"):
        await call.answer("Hozircha mavjud emas", show_alert=True)
        return
    cursor.execute("SELECT days, COALESCE(uzs, 0) FROM vip_plans WHERE id = ?", (int(call.data.replace("vipuzs_", "")),))
    p = cursor.fetchone()
    if not p or not p[1] or not get_setting("pay_card"):
        await call.answer("❌ To'lov usuli sozlanmagan", show_alert=True)
        return
    days, uzs = p[0], eff_uzs(p[1], call.from_user.id)
    uid = call.from_user.id
    await call.answer()
    if pay_listener_on():
        order = new_order(uid, days, uzs)
        if order is None:
            await call.message.answer("⏳ Hozir band. 1–2 daqiqadan keyin qayta urinib ko'ring.")
            return
        pid = int(call.data.replace("vipuzs_", ""))
        await call.message.answer(card_text(uid, days, uzs, order), parse_mode="HTML",
                                  reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
                                      text="Chek yuborish", callback_data=f"paychk_{pid}", style="primary")]]))
    else:
        await start_check_flow(call.message, uid, state, days, uzs)

@dp.callback_query(F.data.startswith("gbuy_"))
async def game_buy(call: CallbackQuery, state: FSMContext):
    gid = int(call.data.replace("gbuy_", ""))
    price, uid = game_price(gid), call.from_user.id
    if not price:
        await call.answer("Bu o'yin hozir pullik emas", show_alert=True)
        return
    if game_open_for(uid, gid):
        await call.answer("✅ Bu o'yin sizga ochiq", show_alert=True)
        await send_game_card(uid, gid)
        return
    if not get_setting("pay_card"):
        await call.answer("❌ To'lov usuli sozlanmagan", show_alert=True)
        return
    await call.answer()
    if pay_listener_on():
        order = new_order(uid, -gid, price)
        if order is None:
            await call.message.answer("⏳ Hozir band. 1–2 daqiqadan keyin qayta urinib ko'ring.")
            return
        await call.message.answer(card_text(uid, -gid, price, order), parse_mode="HTML",
                                  reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
                                      text="Chek yuborish", callback_data=f"gchk_{gid}", style="primary")]]))
    else:
        await start_check_flow(call.message, uid, state, -gid, price)

@dp.callback_query(F.data.startswith("gchk_"))
async def game_chk(call: CallbackQuery, state: FSMContext):
    gid = int(call.data.replace("gchk_", ""))
    price = game_price(gid)
    if not price:
        await call.answer("❌ O'yin topilmadi", show_alert=True)
        return
    await call.answer()
    await start_check_flow(call.message, call.from_user.id, state, -gid, price)

@dp.callback_query(F.data.startswith("paychk_"))
async def pay_chk(call: CallbackQuery, state: FSMContext):
    cursor.execute("SELECT days, COALESCE(uzs, 0) FROM vip_plans WHERE id = ?", (int(call.data.replace("paychk_", "")),))
    p = cursor.fetchone()
    if not p:
        await call.answer("❌ Tarif topilmadi", show_alert=True)
        return
    await call.answer()
    await start_check_flow(call.message, call.from_user.id, state, p[0], eff_uzs(p[1], call.from_user.id))

async def _check_hashes(message):
    """Chek faylining SHA-256 va (Pillow bo'lsa) o'xshashlik izi (aHash). Xato bo'lsa (None, None)."""
    try:
        import io, hashlib
        f = message.photo[-1] if message.photo else message.document
        if not f or (getattr(f, "file_size", 0) or 0) > 10 * 1024 * 1024:
            return None, None
        buf = io.BytesIO()
        await bot.download(f.file_id, destination=buf)
        raw = buf.getvalue()
        fh = hashlib.sha256(raw).hexdigest()
        ah = None
        try:
            from PIL import Image
            im = Image.open(io.BytesIO(raw)).convert("L").resize((8, 8))
            px = list(im.getdata())
            avg = sum(px) / 64
            ah = "%016x" % int("".join("1" if p > avg else "0" for p in px), 2)
        except Exception:
            pass
        return fh, ah
    except Exception as e:
        print(f"❌ Chek hash xatosi: {e}")
        return None, None

def _find_dup(fh, ah):
    """Avval yuborilgan chek bilan mos kelsa (id, user_id, status, aynanmi) qaytaradi."""
    if not fh:
        return None
    cursor.execute("SELECT id, user_id, status FROM pay_requests WHERE fhash = ? ORDER BY id DESC LIMIT 1", (fh,))
    r = cursor.fetchone()
    if r:
        return (*r, True)
    if ah:
        cursor.execute("SELECT id, user_id, status, ahash FROM pay_requests WHERE ahash IS NOT NULL ORDER BY id DESC LIMIT 2000")
        a = int(ah, 16)
        for i, u, st, h in cursor.fetchall():
            if bin(a ^ int(h, 16)).count("1") <= 2:
                return (i, u, st, False)
    return None

@dp.message(PayCheck.photo)
async def pay_check_photo(message: Message, state: FSMContext):
    if message.text == "/cancel":
        await state.clear()
        await message.answer("❌ Bekor qilindi")
        return
    if _is_menu_text(message.text):
        await state.clear()
        await message.answer("❌ Bekor qilindi", reply_markup=main_reply(message.from_user.id))
        return
    fid, is_photo = None, 0
    if message.photo:
        fid, is_photo = message.photo[-1].file_id, 1
    elif message.document:
        fid = message.document.file_id
    if not fid:
        await message.answer("❌ Chek rasmini (skrinshot) yuboring yoki /cancel.")
        return
    d = await state.get_data()
    days, uzs = d.get("days"), d.get("uzs")
    uid = message.from_user.id
    await state.clear()
    if not days:
        return
    cursor.execute("SELECT COUNT(*) FROM pay_requests WHERE user_id = ? AND status = 'pending'", (uid,))
    if cursor.fetchone()[0] >= 3:
        await message.answer("⏳ Avvalgi cheklaringiz hali ko'rib chiqilmoqda. Iltimos, kuting.")
        return
    fh, ah = await _check_hashes(message)
    dup = _find_dup(fh, ah)
    cursor.execute("INSERT INTO pay_requests (user_id, days, uzs, file_id, is_photo, fhash, ahash) VALUES (?, ?, ?, ?, ?, ?, ?)",
                   (uid, days, uzs, fid, is_photo, fh, ah))
    rid = cursor.lastrowid
    conn.commit()
    await message.answer("✅ Chek qabul qilindi. Admin tekshirib, VIP ni yoqadi.", reply_markup=main_reply(uid))
    name = html_lib.escape(message.from_user.full_name or str(uid))
    cap = (f'💳 <b>Yangi to\'lov cheki</b> #{rid}\n👤 <a href="tg://user?id={uid}">{name}</a> (<code>{uid}</code>)\n'
           f'{item_label(days)} · 💰 {fmt_sum(uzs)} so\'m')
    if dup:
        d_id, d_uid, d_st, d_exact = dup
        d_word = "aynan bir xil" if d_exact else "juda o'xshash"
        cap += (f"\n\n⚠️ <b>DIQQAT:</b> bu chek {d_word} — "
                f"avval #{d_id} sifatida yuborilgan (ID <code>{d_uid}</code>, holati: {_PAY_ST.get(d_st, d_st)}). Tasdiqlashdan oldin tekshiring!")
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="Tasdiqlash", callback_data=f"payok_{rid}", style="success"),
        InlineKeyboardButton(text="Rad etish", callback_data=f"payno_{rid}", style="danger")]])
    try:
        if is_photo:
            await bot.send_photo(ADMIN_ID, fid, caption=cap, parse_mode="HTML", reply_markup=kb)
        else:
            await bot.send_document(ADMIN_ID, fid, caption=cap, parse_mode="HTML", reply_markup=kb)
    except Exception as e:
        print(f"❌ Chekni adminga yuborishda xato: {e}")

async def _finish_request(call, rid, ok_):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    cursor.execute("SELECT user_id, days, uzs, status FROM pay_requests WHERE id = ?", (rid,))
    r = cursor.fetchone()
    if not r or r[3] != "pending":
        await call.answer("Allaqachon ko'rib chiqilgan", show_alert=True)
        return
    uid, days, uzs, _ = r
    cursor.execute("UPDATE pay_requests SET status = ? WHERE id = ?", ("approved" if ok_ else "rejected", rid))
    done_txt = ""
    if ok_:
        done_txt = fulfill(uid, days)
        cursor.execute("INSERT INTO payments (user_id, stars, days, charge_id, uzs, method) VALUES (?, 0, ?, ?, ?, 'card_check')",
                       (uid, days, f"chk_{rid}", uzs))
    conn.commit()
    try:
        if ok_:
            await bot.send_message(uid, f"✅ To'lov tasdiqlandi!\n{done_txt}",
                                   parse_mode="HTML", reply_markup=main_reply(uid))
            await after_fulfill(uid, days)
        else:
            await bot.send_message(uid, "❌ To'lov cheki rad etildi. Muammo bo'lsa admin bilan bog'laning.")
    except Exception:
        pass
    await call.answer("✅ Tasdiqlandi" if ok_ else "❌ Rad etildi")
    label = f"💳 #{rid} — {'✅ Tasdiqlandi' if ok_ else '❌ Rad etildi'} ({item_label(days)}, {uid})"
    try:
        await call.message.edit_caption(caption=label, reply_markup=None)
    except Exception:
        try:
            await call.message.edit_text(label, reply_markup=None)
        except Exception:
            pass

# ---------- TO'LOVLAR: foydalanuvchi cheklari ro'yxati (chek shu yerda turadi) ----------
_PAY_ST = {"pending": "⏳", "approved": "✅", "rejected": "❌"}

@dp.callback_query(F.data == "admin_pays")
async def admin_pays(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    await state.clear()
    sel = ("SELECT r.id, r.status, r.days, COALESCE(r.uzs, 0), r.user_id, COALESCE(u.full_name, ''), r.date "
           "FROM pay_requests r LEFT JOIN users u ON u.user_id = r.user_id ")
    cursor.execute(sel + "WHERE r.status = 'pending' ORDER BY r.id DESC LIMIT 20")
    pend = cursor.fetchall()
    cursor.execute(sel + "WHERE r.status != 'pending' ORDER BY r.id DESC LIMIT 10")
    done = cursor.fetchall()
    text = (f"💳 <b>TO'LOVLAR</b>\n\nKutilayotgan cheklar: <b>{len(pend)}</b>\n"
            "Chekni ochish uchun ustiga bosing. Tasdiqlanmaguncha shu yerda turadi.")
    rows = []
    for rid, st, days, uzs, uid, fn, dt in pend + done:
        who = (fn or str(uid))[:18]
        rows.append([InlineKeyboardButton(
            text=f"{_PAY_ST.get(st, '')} #{rid} · {fmt_sum(uzs)} · {item_label(days)} · {who}",
            callback_data=f"payview_{rid}", style="primary" if st == "pending" else None)])
    if not rows:
        text += "\n\nHozircha cheklar yo'q."
    rows.append([InlineKeyboardButton(text="Yangilash", callback_data="admin_pays", style="success")])
    rows.append([InlineKeyboardButton(text="Orqaga", callback_data="admin_vip",
                                      icon_custom_emoji_id=EMOJI_BACK, style="primary")])
    await safe_edit(call, text, InlineKeyboardMarkup(inline_keyboard=rows))

@dp.callback_query(F.data.startswith("payview_"))
async def pay_view(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    rid = int(call.data.replace("payview_", ""))
    cursor.execute("SELECT r.user_id, r.days, COALESCE(r.uzs, 0), r.file_id, r.is_photo, r.status, r.date, "
                   "COALESCE(u.full_name, ''), COALESCE(u.username, '') "
                   "FROM pay_requests r LEFT JOIN users u ON u.user_id = r.user_id WHERE r.id = ?", (rid,))
    r = cursor.fetchone()
    if not r:
        await call.answer("Topilmadi", show_alert=True)
        return
    uid, days, uzs, fid, is_photo, st, dt, fn, un = r
    name = html_lib.escape(fn or str(uid))
    cap = (f'💳 <b>Chek</b> #{rid} — {_PAY_ST.get(st, "")} {st}\n'
           f'👤 <a href="tg://user?id={uid}">{name}</a>' + (f' @{html_lib.escape(un)}' if un else '') +
           f' (<code>{uid}</code>)\n{item_label(days)} · 💰 {fmt_sum(uzs)} so\'m\n📅 {dt}')
    btns = []
    if st == "pending":
        btns.append([InlineKeyboardButton(text="Tasdiqlash", callback_data=f"payok_{rid}", style="success"),
                     InlineKeyboardButton(text="Rad etish", callback_data=f"payno_{rid}", style="danger")])
    btns.append([InlineKeyboardButton(text="To'lovlar ro'yxati", callback_data="admin_pays", style="primary")])
    kb = InlineKeyboardMarkup(inline_keyboard=btns)
    await call.answer()
    try:
        if is_photo:
            await bot.send_photo(call.from_user.id, fid, caption=cap, parse_mode="HTML", reply_markup=kb)
        else:
            await bot.send_document(call.from_user.id, fid, caption=cap, parse_mode="HTML", reply_markup=kb)
    except Exception as e:
        await call.message.answer(f"❌ Chekni ochib bo'lmadi: {html_lib.escape(str(e))}", parse_mode="HTML")

@dp.callback_query(F.data.startswith("payok_"))
async def pay_ok(call: CallbackQuery):
    await _finish_request(call, int(call.data.replace("payok_", "")), True)

@dp.callback_query(F.data.startswith("payno_"))
async def pay_no(call: CallbackQuery):
    await _finish_request(call, int(call.data.replace("payno_", "")), False)

# ---------- karta raqami / egasi (matnli sozlama) ----------
def _v_card(v):
    d = re.sub(r"\D", "", v or "")
    return " ".join(d[i:i + 4] for i in range(0, 16, 4)) if len(d) == 16 else None

def _v_owner(v):
    v = (v or "").strip()
    return v if 2 <= len(v) <= 60 else None

SETTEXT = {
    "pay_card": ("Karta raqamini yuboring (16 ta raqam).", _v_card),
    "pay_card_owner": ("Karta egasining ismini yuboring.", _v_owner),
}

@dp.callback_query(F.data.startswith("settext_"))
async def settext_start(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    key = call.data.replace("settext_", "")
    if key not in SETTEXT:
        return
    await state.set_state(SetText.value)
    await state.update_data(key=key)
    cur_v = get_setting(key)
    await safe_edit(call, f"✏️ <b>{SETTEXT[key][0]}</b>\n\nHozirgi: <b>{html_lib.escape(cur_v) if cur_v else '—'}</b>\n"
                          f"O'chirish uchun <code>-</code> yuboring.\n\n<i>Bekor qilish: /cancel</i>", back_to("admin_vip"))

@dp.message(SetText.value)
async def settext_process(message: Message, state: FSMContext):
    if message.text == "/cancel":
        await state.clear()
        await message.answer("❌ Bekor qilindi")
        return
    key = (await state.get_data()).get("key")
    if key not in SETTEXT:
        await state.clear()
        return
    raw = (message.text or "").strip()
    if raw == "-":
        set_setting(key, "")
        await state.clear()
        await message.answer("✅ O'chirildi", reply_markup=back_to("admin_vip"))
        return
    v = SETTEXT[key][1](raw)
    if v is None:
        await message.answer("❌ Noto'g'ri format. Qaytadan yuboring yoki /cancel.")
        return
    set_setting(key, v)
    await state.clear()
    await message.answer(f"✅ Saqlandi: <b>{html_lib.escape(v)}</b>", parse_mode="HTML", reply_markup=back_to("admin_vip"))

# ---------- avto to'lov: xabarni qabul qilish ----------
async def handle_card_notification(text, key):
    cursor.execute("SELECT 1 FROM pay_seen WHERE key = ?", (key,))
    if cursor.fetchone():
        return
    cursor.execute("INSERT INTO pay_seen (key) VALUES (?)", (key,))
    conn.commit()
    amount = parse_amount(text)
    _log_pay(text, amount)
    if amount is None:
        return
    last4 = re.sub(r"\D", "", get_setting("pay_card"))[-4:]
    masks = re.findall(r"\*(\d{4})", text or "")
    if last4 and masks and last4 not in masks:
        return   # boshqa kartaga tushgan pul
    cursor.execute("SELECT id, user_id, days FROM pay_orders WHERE status = 'pending' AND amount = ? "
                   "AND expires + 900 > ? ORDER BY id DESC", (amount, int(time.time())))
    rows = cursor.fetchall()
    if not rows:
        return
    if len(rows) > 1:
        try:
            await bot.send_message(ADMIN_ID, f"⚠️ {fmt_sum(amount)} so'm tushdi, lekin {len(rows)} ta buyurtma mos keldi "
                                   f"(user: {', '.join(str(x[1]) for x in rows)}). VIP avtomatik berilmadi — qo'lda tekshiring.")
        except Exception:
            pass
        return
    r = rows[0]
    oid, uid, days = r
    cursor.execute("UPDATE pay_orders SET status = 'paid' WHERE id = ?", (oid,))
    done_txt = fulfill(uid, days)
    cursor.execute("INSERT INTO payments (user_id, stars, days, charge_id, uzs, method) VALUES (?, 0, ?, ?, ?, 'card_auto')",
                   (uid, days, f"order_{oid}", amount))
    conn.commit()
    try:
        await bot.send_message(uid, f"✅ To'lov qabul qilindi!\n{done_txt}",
                               parse_mode="HTML", reply_markup=main_reply(uid))
        await after_fulfill(uid, days)
    except Exception:
        pass
    try:
        await bot.send_message(ADMIN_ID, f"💰 Avto to'lov: <code>{uid}</code> — {item_label(days)}, {fmt_sum(amount)} so'm",
                               parse_mode="HTML")
    except Exception:
        pass

async def start_pay_listener() -> bool:
    global _pay_client
    sess, aid, ah = get_setting("tg_session"), get_setting("tg_api_id"), get_setting("tg_api_hash")
    if not (sess and aid and ah):
        return False
    try:
        from telethon import TelegramClient, events
        from telethon.sessions import StringSession
    except ImportError:
        print("❌ Telethon o'rnatilmagan: pip install telethon")
        return False
    if _pay_client is not None:
        try:
            await _pay_client.disconnect()
        except Exception:
            pass
        _pay_client = None
    try:
        client = TelegramClient(StringSession(sess), int(aid), ah)
        await client.connect()
        if not await client.is_user_authorized():
            await client.disconnect()
            await bot.send_message(ADMIN_ID, "⚠️ Avto to'lov sessiyasi eskirgan. Admin panel → Imkoniyatlar → VIP → "
                                             "Avto to'lov orqali qayta ulang.")
            return False

        @client.on(events.NewMessage(incoming=True, from_users=PAY_BOTS))
        async def _on_msg(event):
            try:
                await handle_card_notification(event.raw_text or "", f"{event.chat_id}:{event.id}")
            except Exception as e:
                print(f"❌ Avto to'lov xato: {e}")

        @client.on(events.Raw())
        async def _on_raw(update):
            try:
                if type(update).__name__ != "UpdateNewMessage":
                    return
                m = update.message
                if type(m).__name__ != "MessageService" or getattr(m, "out", False):
                    return
                act = m.action
                if type(act).__name__ not in ("MessageActionStarGift", "MessageActionStarGiftUnique"):
                    return
                uid = getattr(getattr(m, "peer_id", None), "user_id", None)
                stars = int(getattr(getattr(act, "gift", None), "stars", 0) or 0)
                await handle_gift(uid, stars, f"gift:{m.id}:{uid}")
            except Exception as e:
                print(f"❌ Gift xato: {e}")

        try:
            me = await client.get_me()
            _gift_account.clear()
            _gift_account.update(username=getattr(me, "username", "") or "",
                                 name=(getattr(me, "first_name", "") or "") + " " + (getattr(me, "last_name", "") or ""))
        except Exception as e:
            print(f"❌ Akkaunt ma'lumoti olinmadi: {e}")
        _pay_client = client
        print("✅ Avto to'lov tinglovchisi ishga tushdi")
        return True
    except Exception as e:
        print(f"❌ Avto to'lov ulanmadi: {e}")
        return False

# ---------- avto to'lov: admin menyu ----------
@dp.callback_query(F.data == "admin_autopay")
async def autopay_admin(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    await state.clear()
    await _login_abort(call.from_user.id)
    has_tl = importlib.util.find_spec("telethon") is not None
    try:
        last = json.loads(get_setting("pay_last") or "[]")
    except Exception:
        last = []
    lines = "\n".join(f"• {x['t']} — " + (f"{fmt_sum(x['a'])} so'm" if x.get("a") else "❓ o'qilmadi") for x in last[:3])
    text = ("🤖 <b>AVTO TO'LOV</b> (HumoCardBot / CardXabarBot)\n\n"
            f"Holat: {'✅ ishlayapti' if pay_listener_on() else '❌ ulanmagan'}\n"
            f"Telethon: {'✅' if has_tl else '❌ o‘rnatilmagan (pip install telethon)'}\n"
            f"Sessiya: {'✅ saqlangan' if get_setting('tg_session') else '—'}\n"
            f"Buyurtma muddati: <b>{max(5, num('pay_ttl'))} daqiqa</b>\n\n"
            "<b>Oxirgi kelgan xabarlar:</b>\n" + (lines or "hali yo'q") +
            "\n\n<i>Qanday ishlaydi: foydalanuvchiga noyob summa beriladi (masalan 15 003). "
            "Karta botlari xabari kelganda shu summa topilsa — VIP o'zi yoqiladi.</i>")
    rows = [[InlineKeyboardButton(text="Ulash / qayta ulash", callback_data="autopay_connect", style="success")]]
    if get_setting("tg_session"):
        rows.append([InlineKeyboardButton(text="Qayta ishga tushirish", callback_data="autopay_restart", style="primary"),
                     InlineKeyboardButton(text="Uzish", callback_data="autopay_logout", style="danger")])
    rows += [[InlineKeyboardButton(text="Xabarlarni ko'rish", callback_data="autopay_last", style="primary"),
              InlineKeyboardButton(text="Muddat", callback_data="setval_pay_ttl", style="primary")],
             [InlineKeyboardButton(text="Orqaga", callback_data="admin_vip", icon_custom_emoji_id=EMOJI_BACK, style="primary")]]
    await safe_edit(call, text, InlineKeyboardMarkup(inline_keyboard=rows))

@dp.callback_query(F.data == "autopay_last")
async def autopay_last(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        return
    try:
        last = json.loads(get_setting("pay_last") or "[]")
    except Exception:
        last = []
    await call.answer()
    if not last:
        await call.message.answer("Hali xabar kelmagan.")
        return
    for x in last[:3]:
        shown = (fmt_sum(x["a"]) + " so'm") if x.get("a") else "❓ summa o'qilmadi"
        await call.message.answer(f"<b>{x['t']}</b> → {shown}\n<code>{html_lib.escape(x['x'])}</code>", parse_mode="HTML")

@dp.callback_query(F.data == "autopay_restart")
async def autopay_restart(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        return
    ok_ = await start_pay_listener()
    await call.answer("✅ Ishga tushdi" if ok_ else "❌ Ulanmadi (konsol loglarini ko'ring)", show_alert=not ok_)
    await autopay_admin(call, state)

@dp.callback_query(F.data == "autopay_logout")
async def autopay_logout(call: CallbackQuery, state: FSMContext):
    global _pay_client
    if not is_owner(call.from_user.id):
        return
    if _pay_client is not None:
        try:
            await _pay_client.log_out()
        except Exception:
            try:
                await _pay_client.disconnect()
            except Exception:
                pass
        _pay_client = None
    for k in ("tg_session", "tg_api_id", "tg_api_hash"):
        set_setting(k, "")
    await call.answer("✅ Uzildi")
    await autopay_admin(call, state)

# ---------- avto to'lov: akkauntni ulash (bot ichida) ----------
async def _login_abort(uid):
    d = _login.pop(uid, None)
    if d:
        try:
            await d["client"].disconnect()
        except Exception:
            pass

async def _del(message):
    try:
        await message.delete()
    except Exception:
        pass

async def _cancelled(message, state):
    await state.clear()
    await _login_abort(message.from_user.id)
    await message.answer("❌ Bekor qilindi", reply_markup=back_to("admin_autopay"))

@dp.callback_query(F.data == "autopay_connect")
async def autopay_connect(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    if importlib.util.find_spec("telethon") is None:
        await call.answer("Avval serverda o'rnating: pip install telethon", show_alert=True)
        return
    await state.set_state(TgLogin.api_id)
    await safe_edit(
        call,
        "🔌 <b>Avto to'lovni ulash</b>\n\n"
        "Karta botlari (HumoCardBot / CardXabarBot) xabarlari keladigan <b>akkaunt</b> kerak — kartangiz ulangan akkaunt.\n"
        "⚠️ Sessiya shu akkauntga to'liq kirish beradi. Faqat o'z serveringizda ishlating, 2 bosqichli parolni yoqib qo'ying.\n\n"
        "<b>1/4</b> — <code>api_id</code> yuboring.\nOlish: <b>my.telegram.org</b> → API development tools → ilova yarating.\n\n"
        "<i>Bekor qilish: /cancel</i>", back_to("admin_autopay"))

@dp.message(TgLogin.api_id)
async def tg_api_id(message: Message, state: FSMContext):
    if message.text == "/cancel":
        return await _cancelled(message, state)
    t = (message.text or "").strip()
    if not t.isdigit():
        await message.answer("❌ api_id faqat raqam. Qaytadan yuboring yoki /cancel.")
        return
    await state.update_data(api_id=int(t))
    await state.set_state(TgLogin.api_hash)
    await message.answer("<b>2/4</b> — <code>api_hash</code> yuboring (32 ta harf-raqam).", parse_mode="HTML")

@dp.message(TgLogin.api_hash)
async def tg_api_hash(message: Message, state: FSMContext):
    if message.text == "/cancel":
        return await _cancelled(message, state)
    t = (message.text or "").strip()
    await _del(message)
    if not re.fullmatch(r"[0-9a-fA-F]{32}", t):
        await message.answer("❌ api_hash 32 ta belgi bo'lishi kerak. Qaytadan yuboring yoki /cancel.")
        return
    await state.update_data(api_hash=t)
    await state.set_state(TgLogin.phone)
    await message.answer("<b>3/4</b> — akkaunt telefon raqami: <code>+998901234567</code>", parse_mode="HTML")

@dp.message(TgLogin.phone)
async def tg_phone(message: Message, state: FSMContext):
    if message.text == "/cancel":
        return await _cancelled(message, state)
    phone = "+" + re.sub(r"\D", "", message.text or "")
    if len(phone) < 9:
        await message.answer("❌ Raqam noto'g'ri. Misol: <code>+998901234567</code>", parse_mode="HTML")
        return
    d = await state.get_data()
    try:
        from telethon import TelegramClient
        from telethon.sessions import StringSession
        client = TelegramClient(StringSession(), d["api_id"], d["api_hash"])
        await client.connect()
        sent = await client.send_code_request(phone)
    except Exception as e:
        await state.clear()
        await message.answer(f"❌ Kod yuborilmadi: {html_lib.escape(str(e))[:200]}", reply_markup=back_to("admin_autopay"))
        return
    _login[message.from_user.id] = {"client": client, "phone": phone, "hash": sent.phone_code_hash}
    await state.set_state(TgLogin.code)
    await message.answer("<b>4/4</b> — Telegram yuborgan kodni raqamlar orasiga <b>bo'sh joy</b> qo'yib yuboring:\n"
                         "<code>1 2 3 4 5</code>\n<i>(oddiy yozsangiz Telegram kodni bloklaydi)</i>", parse_mode="HTML")

async def _tg_finish(message, state, client):
    uid = message.from_user.id
    d = await state.get_data()
    set_setting("tg_api_id", d["api_id"])
    set_setting("tg_api_hash", d["api_hash"])
    set_setting("tg_session", client.session.save())
    await state.clear()
    await _login_abort(uid)
    ok_ = await start_pay_listener()
    await message.answer("✅ Akkaunt ulandi, avto to'lov ishlayapti!" if ok_ else
                         "⚠️ Akkaunt saqlandi, lekin tinglovchi ishga tushmadi (loglarni ko'ring).",
                         reply_markup=back_to("admin_autopay"))

@dp.message(TgLogin.code)
async def tg_code(message: Message, state: FSMContext):
    if message.text == "/cancel":
        return await _cancelled(message, state)
    code = re.sub(r"\D", "", message.text or "")
    await _del(message)
    d = _login.get(message.from_user.id)
    if not d:
        await state.clear()
        await message.answer("❌ Sessiya topilmadi, qaytadan boshlang.", reply_markup=back_to("admin_autopay"))
        return
    from telethon.errors import SessionPasswordNeededError, PhoneCodeInvalidError, PhoneCodeExpiredError
    try:
        await d["client"].sign_in(phone=d["phone"], code=code, phone_code_hash=d["hash"])
    except SessionPasswordNeededError:
        await state.set_state(TgLogin.password)
        await message.answer("🔐 Akkauntda 2 bosqichli parol bor. Parolni yuboring (xabar o'chiriladi).")
        return
    except PhoneCodeInvalidError:
        await message.answer("❌ Kod noto'g'ri. Qaytadan yuboring yoki /cancel.")
        return
    except PhoneCodeExpiredError:
        await _cancelled(message, state)
        await message.answer("⌛ Kod eskirdi. Qaytadan boshlang.")
        return
    except Exception as e:
        await _cancelled(message, state)
        await message.answer(f"❌ Xato: {html_lib.escape(str(e))[:200]}")
        return
    await _tg_finish(message, state, d["client"])

@dp.message(TgLogin.password)
async def tg_password(message: Message, state: FSMContext):
    if message.text == "/cancel":
        return await _cancelled(message, state)
    pw = message.text or ""
    await _del(message)
    d = _login.get(message.from_user.id)
    if not d:
        await state.clear()
        return
    try:
        await d["client"].sign_in(password=pw)
    except Exception as e:
        if "password" in str(e).lower() and "invalid" in str(e).lower():
            await message.answer("❌ Parol noto'g'ri. Qaytadan yuboring yoki /cancel.")
            return
        await _cancelled(message, state)
        await message.answer(f"❌ Xato: {html_lib.escape(str(e))[:200]}")
        return
    await _tg_finish(message, state, d["client"])

# ============================================
# ⏰ VIP ESLATMA · 📈 KUNLIK HISOBOT  (hammasini ega boshqaradi)
# ============================================
def _is_menu_text(t) -> bool:
    return (t or "") in {btn("top"), btn("new"), btn("vip"), btn("gw"), BTN_NEWS, "Admin Panel"}
TK = timedelta(hours=5)   # Toshkent vaqti (UTC+5)

def utc_s(dt) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S")

# ---------- Giveaway / post kanali ----------
# ---------- kanalga avto post ----------
_RE_TGEMOJI = re.compile(r"</?tg-emoji[^>]*>")

POST_NOTES = {
    "ok": "\n\n📣 Kanalga yuborildi ✅",
    "no_channel": "\n\nℹ️ Kanal sozlanmagan — avto post yuborilmadi («Kanalni sozlash»).",
    "off": "",
    "no_vip": "\n\n⚠️ VIP yashirin — kanalga post yuborilmadi.",
}

@dp.callback_query(F.data == "promo_ch")
async def promo_ch_start(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        return
    await state.set_state(SetPromoCh.value)
    cur_t = get_setting("promo_channel_title")
    await safe_edit(call, "📣 <b>Kanal</b>\n\nGiveaway postlari shu kanalga chiqadi.\n\n"
                          "1️⃣ Botni kanalga <b>admin</b> qiling (xabar yuborish huquqi bilan)\n"
                          "2️⃣ Kanal <code>@username</code> yoki ID sini yuboring\n\n"
                          f"Hozirgi: <b>{html_lib.escape(cur_t) if cur_t else '—'}</b>\n"
                          "O'chirish uchun <code>-</code> yuboring.\n\n<i>Bekor qilish: /cancel</i>", back_to("admin_giveaway"))

@dp.message(SetPromoCh.value)
async def promo_ch_process(message: Message, state: FSMContext):
    if message.text == "/cancel":
        await state.clear()
        await message.answer("❌ Bekor qilindi")
        return
    raw = (message.text or "").strip()
    if raw == "-":
        set_setting("promo_channel", "")
        set_setting("promo_channel_title", "")
        await state.clear()
        await message.answer("✅ Kanal o'chirildi", reply_markup=back_to("admin_giveaway"))
        return
    try:
        chat = await bot.get_chat(raw)
        assert chat.type in ("channel", "supergroup", "group")
        me = await bot.get_me()
        mem = await bot.get_chat_member(chat.id, me.id)
        st = str(getattr(mem.status, "value", mem.status))
        can = st == "creator" or (st == "administrator" and getattr(mem, "can_post_messages", True) is not False)
    except Exception as e:
        await message.answer(f"❌ Kanal topilmadi yoki tekshirib bo'lmadi.\n<code>{html_lib.escape(str(e))[:150]}</code>\n\n"
                             f"Qaytadan yuboring yoki /cancel.", parse_mode="HTML")
        return
    if not can:
        await message.answer("❌ Bot bu kanalda admin emas yoki xabar yuborish huquqi yo'q. "
                             "Botni admin qilib, qayta yuboring.")
        return
    set_setting("promo_channel", chat.id)
    set_setting("promo_channel_title", chat.title or raw)
    await state.clear()
    await message.answer(f"✅ Kanal ulandi: <b>{html_lib.escape(chat.title or raw)}</b>\n"
                         f"Endi giveaway postlari shu kanalga chiqadi.",
                         parse_mode="HTML", reply_markup=back_to("admin_giveaway"))


@dp.callback_query(F.data == "vipoffer")
async def vip_offer_cb(call: CallbackQuery):
    await call.answer()
    if flag("f_vip"):
        await send_vip_offer(call.message.chat.id, call.from_user.id)

# ---------- VIP ESLATMA ----------
def _reminded(uid, until, kind) -> bool:
    cursor.execute("SELECT 1 FROM vip_reminded WHERE user_id = ? AND until = ? AND kind = ?", (uid, until, kind))
    return bool(cursor.fetchone())

def _mark_reminded(uid, until, kind):
    cursor.execute("INSERT OR IGNORE INTO vip_reminded (user_id, until, kind) VALUES (?, ?, ?)", (uid, until, kind))
    conn.commit()

async def remind_vips() -> int:
    if not (flag("f_vip") and flag("f_remind")):
        return 0
    now = datetime.utcnow()
    soon = now + timedelta(days=max(1, num("remind_days")))
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
        text="VIP ni uzaytirish", callback_data="vipoffer", icon_custom_emoji_id=EMOJI_ADMINS, style="success")]])
    sent = 0
    cursor.execute("SELECT user_id, until FROM vip WHERE until > ? AND until <= ?", (utc_s(now), utc_s(soon)))
    for uid, until in cursor.fetchall():
        if _reminded(uid, until, "soon"):
            continue
        _mark_reminded(uid, until, "soon")
        left = max(1, -(-int((datetime.strptime(until, "%Y-%m-%d %H:%M:%S") - now).total_seconds()) // 86400))
        try:
            await bot.send_message(uid, f"⏰ <b>VIP {left} kundan keyin tugaydi</b>\n\nUzaytirsangiz yangi muddat "
                                        f"mavjud muddat ustiga qo'shiladi.", parse_mode="HTML", reply_markup=kb)
            sent += 1
        except Exception:
            pass
        await asyncio.sleep(0.05)
    cursor.execute("SELECT user_id, until FROM vip WHERE until <= ? AND until > ?",
                   (utc_s(now), utc_s(now - timedelta(days=2))))
    for uid, until in cursor.fetchall():
        if _reminded(uid, until, "ended"):
            continue
        _mark_reminded(uid, until, "ended")
        extra = ""
        if flag("f_winback") and num("winback_pct") > 0:
            cursor.execute("INSERT OR REPLACE INTO winback (user_id, pct, until) VALUES (?, ?, ?)",
                           (uid, min(70, num("winback_pct")), int(time.time()) + 24 * 3600))
            conn.commit()
            extra = (f"\n\n🎁 <b>Sizga shaxsiy chegirma: −{min(70, num('winback_pct'))}%</b> "
                     f"(so'mdagi tariflarga, 24 soat amal qiladi)")
        try:
            await bot.send_message(uid, "😔 <b>VIP muddatingiz tugadi.</b>\n\nQayta yoqish uchun tarifni tanlang:" + extra,
                                   parse_mode="HTML", reply_markup=kb)
            sent += 1
        except Exception:
            pass
        await asyncio.sleep(0.05)
    return sent

# ---------- KUNLIK HISOBOT ----------
def build_report(start_utc, end_utc, title) -> str:
    s, e = utc_s(start_utc), utc_s(end_utc)

    def one(sql, *a):
        cursor.execute(sql, a)
        return cursor.fetchone()

    new_users = one("SELECT COUNT(*) FROM users WHERE joined_date >= ? AND joined_date < ?", s, e)[0]
    total = one("SELECT COUNT(*) FROM users")[0]
    dl, du = one("SELECT COUNT(*), COUNT(DISTINCT user_id) FROM downloads WHERE date >= ? AND date < ?", s, e)
    cursor.execute("SELECT g.name, COUNT(*) c FROM downloads d JOIN games g ON g.id = d.game_id "
                   "WHERE d.date >= ? AND d.date < ? GROUP BY g.id ORDER BY c DESC LIMIT 3", (s, e))
    top = cursor.fetchall()
    pc, ps, pu = one("SELECT COUNT(*), COALESCE(SUM(stars), 0), COALESCE(SUM(uzs), 0) FROM payments "
                     "WHERE date >= ? AND date < ?", s, e)
    vip_now = one("SELECT COUNT(*) FROM vip WHERE until > ?", utc_s(datetime.utcnow()))[0]
    av = one("SELECT COUNT(*) FROM ad_events WHERE kind = 'view' AND date >= ? AND date < ?", s, e)[0]
    t = (f"📈 <b>HISOBOT</b> — {title}\n\n"
         f"👤 Yangi foydalanuvchi: <b>{new_users}</b> (jami {total})\n"
         f"⬇️ Yuklashlar: <b>{dl}</b> ({du} kishi)\n")
    if top:
        t += "🔥 Top: " + ", ".join(f"{esc_name(n)[:24]} ({c})" for n, c in top) + "\n"
    t += (f"👑 Yangi to'lovlar: <b>{pc}</b> · {ps} ⭐ · {fmt_sum(pu)} so'm\n"
          f"👑 Faol VIP: <b>{vip_now}</b>\n📣 Reklama ko'rishlar: {av}")
    return t

def tk_now():
    return datetime.utcnow() + TK

async def maybe_send_report():
    if not flag("f_report"):
        return
    now = tk_now()
    today = now.strftime("%Y-%m-%d")
    if now.hour < num("report_hour") or get_setting("last_report") == today:
        return
    start_local = datetime(now.year, now.month, now.day) - timedelta(days=1)
    await bot.send_message(ADMIN_ID, build_report(start_local - TK, start_local + timedelta(days=1) - TK,
                                                  f"{start_local:%d.%m.%Y}"), parse_mode="HTML")
    set_setting("last_report", today)

async def maintenance_loop():
    await asyncio.sleep(45)
    while True:
        try:
            await maybe_end_discount()
            prune_flood()
            await remind_vips()
            await check_giveaways()
            await maybe_send_report()
        except Exception as e:
            print(f"❌ Vazifa xatosi: {e}")
        await asyncio.sleep(120)

@dp.callback_query(F.data == "admin_report")
async def report_admin(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    await state.clear()
    last = get_setting("last_report") or "hali yuborilmagan"
    text = (f"📈 <b>KUNLIK HISOBOT</b> — {'✅ yoqilgan' if flag('f_report') else '❌ o`chirilgan'}\n\n"
            f"Har kuni <b>{num('report_hour'):02d}:00</b> (Toshkent vaqti) da kechagi kun hisoboti egaga yuboriladi.\n"
            f"Oxirgi yuborilgan: <b>{last}</b>")
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Hozir (oxirgi 24 soat)", callback_data="report_now", style="success"),
         InlineKeyboardButton(text="Soat", callback_data="setval_report_hour", style="primary")],
        [InlineKeyboardButton(text="Orqaga", callback_data="admin_feat",
                              icon_custom_emoji_id=EMOJI_BACK, style="primary")]])
    await safe_edit(call, text, kb)

@dp.callback_query(F.data == "report_now")
async def report_now(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        return
    now = datetime.utcnow()
    await call.answer("📈 Yuborildi")
    await bot.send_message(ADMIN_ID, build_report(now - timedelta(hours=24), now, "oxirgi 24 soat"), parse_mode="HTML")

# ============================================
# 🎁 GIVEAWAY (ega yaratadi, kanalga post, tasodifiy g'olib, VIP sovrin)
# ============================================
_pending_gw = {}
_rng = random.SystemRandom()

def active_giveaway():
    cursor.execute("SELECT id, days, winners, COALESCE(ends, '') FROM giveaways WHERE status = 'active' ORDER BY id DESC LIMIT 1")
    return cursor.fetchone()

def gw_count(gid) -> int:
    cursor.execute("SELECT COUNT(*) FROM giveaway_entries WHERE gw_id = ?", (gid,))
    return cursor.fetchone()[0]

def gw_ends_text(ends) -> str:
    if not ends:
        return "admin e'lon qiladi"
    return f"{datetime.strptime(ends, '%Y-%m-%d %H:%M:%S') + TK:%d.%m.%Y %H:%M} (Toshkent)"

def gw_post_text(days, winners, ends) -> str:
    return (f'<tg-emoji emoji-id="{EMOJI_AD}">🎁</tg-emoji> <b>GIVEAWAY!</b>\n\n'
            f'👑 Sovrin: <b>{days} kun VIP</b>\n🏆 G\'oliblar: <b>{winners}</b> ta\n⏳ Yakun: <b>{gw_ends_text(ends)}</b>\n\n'
            f'Qatnashish uchun pastdagi tugmani bosing 👇')

async def post_giveaway(gid) -> str:
    ch = get_setting("promo_channel")
    if not ch:
        return "no_channel"
    cursor.execute("SELECT days, winners, COALESCE(ends, '') FROM giveaways WHERE id = ?", (gid,))
    r = cursor.fetchone()
    if not r:
        return "err:topilmadi"
    text = gw_post_text(*r)
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
        text="🎁 Qatnashish", url=f"https://t.me/{await get_bot_username()}?start=gw_{gid}")]])
    try:
        try:
            await bot.send_message(int(ch), text, parse_mode="HTML", reply_markup=kb)
        except Exception:
            await bot.send_message(int(ch), _RE_TGEMOJI.sub("", text), parse_mode="HTML", reply_markup=kb)
        return "ok"
    except Exception as e:
        return f"err:{str(e)[:150]}"

def gw_note(res) -> str:
    if res == "ok":
        return "\n\n📣 Kanalga yuborildi ✅"
    if res == "no_channel":
        return "\n\nℹ️ Kanal sozlanmagan — post yuborilmadi (Giveaway → «Kanalni sozlash»). Foydalanuvchilar botdagi «Giveaway» tugmasi orqali qatnashadi."
    return f"\n\n⚠️ Kanalga yuborilmadi: {html_lib.escape(res[4:])}"

async def join_giveaway(uid, gid) -> str:
    cursor.execute("SELECT status FROM giveaways WHERE id = ?", (gid,))
    r = cursor.fetchone()
    if not r or r[0] != "active":
        return "⌛ Bu giveaway yakunlangan."
    cursor.execute("INSERT OR IGNORE INTO giveaway_entries (gw_id, user_id) VALUES (?, ?)", (gid, uid))
    new = cursor.rowcount > 0
    conn.commit()
    return ("✅ <b>Siz giveaway da qatnashyapsiz!</b>" if new else "ℹ️ Siz allaqachon qatnashyapsiz.") + \
           f"\n👥 Ishtirokchilar: <b>{gw_count(gid)}</b>\n\n<i>G'oliblar tasodifiy tanlanadi.</i>"

async def apply_pending_gw(target, uid):
    gid = _pending_gw.pop(uid, None)
    if gid and flag("f_giveaway") and flag("f_vip"):
        await target.answer(await join_giveaway(uid, gid), parse_mode="HTML")

def _who(uid):
    cursor.execute("SELECT username, full_name FROM users WHERE user_id = ?", (uid,))
    r = cursor.fetchone()
    name = html_lib.escape((r[1] if r and r[1] else str(uid)))
    return f"@{r[0]}" if r and r[0] else f'<a href="tg://user?id={uid}">{name}</a>'

async def draw_giveaway(gid) -> str:
    cursor.execute("SELECT days, winners, status FROM giveaways WHERE id = ?", (gid,))
    r = cursor.fetchone()
    if not r or r[2] != "active":
        return "Giveaway topilmadi yoki allaqachon yakunlangan."
    days, nwin, _ = r
    cursor.execute("UPDATE giveaways SET status = 'done' WHERE id = ?", (gid,))
    cursor.execute("SELECT user_id FROM giveaway_entries WHERE gw_id = ?", (gid,))
    ids = [x[0] for x in cursor.fetchall()]
    winners = _rng.sample(ids, min(nwin, len(ids))) if ids else []
    for uid in winners:
        grant_vip(uid, days)
    cursor.execute("UPDATE giveaways SET result = ? WHERE id = ?", (json.dumps(winners), gid))
    conn.commit()
    for uid in winners:
        try:
            await bot.send_message(uid, f"🎉 <b>Tabriklaymiz!</b> Siz giveaway g'olibisiz!\n👑 Sovrin: <b>{days} kun VIP</b> — yoqildi.",
                                   parse_mode="HTML", reply_markup=main_reply(uid))
        except Exception:
            pass
    if winners:
        lines = "\n".join(f"{i}. {_who(u)}" for i, u in enumerate(winners, 1))
        res = f"🏆 <b>GIVEAWAY YAKUNLANDI</b>\n\n👑 Sovrin: <b>{days} kun VIP</b>\n👥 Ishtirokchilar: <b>{len(ids)}</b>\n\n<b>G'oliblar:</b>\n{lines}\n\nTabriklaymiz! 🎉"
    else:
        res = "🏆 <b>GIVEAWAY YAKUNLANDI</b>\n\nIshtirokchi bo'lmadi."
    ch = get_setting("promo_channel")
    if ch:
        try:
            await bot.send_message(int(ch), res, parse_mode="HTML")
        except Exception as e:
            print(f"❌ Giveaway natijasi kanalga yuborilmadi: {e}")
    try:
        await bot.send_message(ADMIN_ID, res, parse_mode="HTML")
    except Exception:
        pass
    return "ok"

async def check_giveaways():
    cursor.execute("SELECT id FROM giveaways WHERE status = 'active' AND COALESCE(ends, '') != '' AND ends <= ?",
                   (utc_s(datetime.utcnow()),))
    for (gid,) in cursor.fetchall():
        await draw_giveaway(gid)

# ---------- admin ----------
@dp.callback_query(F.data == "admin_giveaway")
async def gw_admin(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    await state.clear()
    a = active_giveaway()
    cursor.execute("SELECT id, days, result FROM giveaways WHERE status = 'done' ORDER BY id DESC LIMIT 1")
    last = cursor.fetchone()
    t = f"🎁 <b>GIVEAWAY</b> — {'✅ yoqilgan' if flag('f_giveaway') else '❌ yashirin'}\n"
    if not flag("f_vip"):
        t += "⚠️ VIP yashirin — sovrin VIP bo'lgani uchun giveaway ishlamaydi.\n"
    ch = get_setting("promo_channel_title")
    t += f"📣 Kanal: {html_lib.escape(ch) if ch else '❌ sozlanmagan'}\n\n"
    rows = []
    if a:
        gid, days, nw, ends = a
        t += (f"<b>Faol giveaway #{gid}</b>\n👑 {days} kun VIP · 🏆 {nw} g'olib\n"
              f"👥 Ishtirokchilar: <b>{gw_count(gid)}</b>\n⏳ Yakun: <b>{gw_ends_text(ends)}</b>")
        rows += [[InlineKeyboardButton(text="G'olib tanlash", callback_data="gw_draw", style="success"),
                  InlineKeyboardButton(text="📣 Kanalga", callback_data="gw_repost", style="primary")],
                 [InlineKeyboardButton(text="Bekor qilish", callback_data="gw_cancel", style="danger")]]
    else:
        t += "Faol giveaway yo'q."
        rows.append([InlineKeyboardButton(text="Giveaway yaratish", callback_data="gw_add",
                                          icon_custom_emoji_id=EMOJI_ADD_GAME, style="success")])
    if last:
        try:
            n = len(json.loads(last[2] or "[]"))
        except Exception:
            n = 0
        t += f"\n\n<i>Oxirgisi: #{last[0]} — {last[1]} kun VIP, {n} g'olib.</i>"
    rows.append([InlineKeyboardButton(text="Kanalni sozlash", callback_data="promo_ch", style="primary")])
    rows.append([InlineKeyboardButton(text="Orqaga", callback_data="admin_feat",
                                      icon_custom_emoji_id=EMOJI_BACK, style="primary")])
    await safe_edit(call, t, InlineKeyboardMarkup(inline_keyboard=rows))

@dp.callback_query(F.data == "gw_add")
async def gw_add_start(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        return
    if active_giveaway():
        await call.answer("Avval joriy giveaway ni yakunlang yoki bekor qiling", show_alert=True)
        return
    if not flag("f_vip"):
        await call.answer("Avval VIP ni yoqing — sovrin VIP kunlari", show_alert=True)
        return
    await state.set_state(AddGw.value)
    await safe_edit(call, "🎁 <b>Yangi giveaway</b>\n\nFormat: <code>kun g'olib soat</code>\n"
                          "Misol: <code>30 3 24</code> — 30 kun VIP, 3 g'olib, 24 soatdan keyin avtomatik yakunlanadi\n"
                          "Qo'lda yakunlash uchun soat o'rniga <code>0</code>: <code>30 3 0</code>\n\n"
                          "<i>Bekor qilish: /cancel</i>", back_to("admin_giveaway"))

@dp.message(AddGw.value)
async def gw_add_process(message: Message, state: FSMContext):
    if message.text == "/cancel":
        await state.clear()
        await message.answer("❌ Bekor qilindi")
        return
    try:
        d, w, h = (int(x) for x in (message.text or "").split())
        assert 1 <= d <= 3650 and 1 <= w <= 50 and 0 <= h <= 720
    except Exception:
        await message.answer("❌ Format: <code>30 3 24</code> (kun, g'olib soni, soat; 0 = qo'lda)", parse_mode="HTML")
        return
    if active_giveaway():
        await state.clear()
        await message.answer("⚠️ Faol giveaway bor.")
        return
    ends = utc_s(datetime.utcnow() + timedelta(hours=h)) if h else None
    cursor.execute("INSERT INTO giveaways (days, winners, ends) VALUES (?, ?, ?)", (d, w, ends))
    gid = cursor.lastrowid
    conn.commit()
    await state.clear()
    note = gw_note(await post_giveaway(gid))
    await message.answer(f"✅ Giveaway #{gid} boshlandi!\n👑 {d} kun VIP · 🏆 {w} g'olib · ⏳ {gw_ends_text(ends)}{note}",
                         parse_mode="HTML", reply_markup=back_to("admin_giveaway"))

@dp.callback_query(F.data == "gw_repost")
async def gw_repost(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        return
    a = active_giveaway()
    if not a:
        await call.answer("Faol giveaway yo'q", show_alert=True)
        return
    res = await post_giveaway(a[0])
    await call.answer("📣 Kanalga yuborildi" if res == "ok" else ("Avval kanalni sozlang" if res == "no_channel" else "Xato: " + res[4:]),
                      show_alert=res != "ok")

@dp.callback_query(F.data == "gw_draw")
async def gw_draw_ask(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        return
    a = active_giveaway()
    if not a:
        await call.answer("Faol giveaway yo'q", show_alert=True)
        return
    await safe_edit(call, f"🎁 <b>G'olib tanlaymizmi?</b>\n\nIshtirokchilar: <b>{gw_count(a[0])}</b>. "
                          f"Tanlangach bekor qilib bo'lmaydi: g'oliblarga {a[1]} kun VIP beriladi va natija kanalga chiqadi.",
                    InlineKeyboardMarkup(inline_keyboard=[[
                        InlineKeyboardButton(text="Ha, tanlash", callback_data="gw_draw_ok", style="success"),
                        InlineKeyboardButton(text="Yo'q", callback_data="admin_giveaway", style="danger")]]))

@dp.callback_query(F.data == "gw_draw_ok")
async def gw_draw_ok(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        return
    a = active_giveaway()
    if not a:
        await call.answer("Allaqachon yakunlangan", show_alert=True)
        await gw_admin(call, state)
        return
    await call.answer("🎲 Tanlanmoqda...")
    await draw_giveaway(a[0])
    await gw_admin(call, state)

@dp.callback_query(F.data == "gw_cancel")
async def gw_cancel(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        return
    a = active_giveaway()
    if a:
        cursor.execute("UPDATE giveaways SET status = 'cancelled' WHERE id = ?", (a[0],))
        conn.commit()
    await call.answer("✅ Bekor qilindi")
    await gw_admin(call, state)

# ---------- foydalanuvchi ----------
@dp.message(is_btn("gw"))
async def gw_button(message: Message):
    a = active_giveaway()
    if not (flag("f_giveaway") and flag("f_vip") and a):
        return await hidden_reply(message)
    gid, days, nw, ends = a
    await message.answer(gw_post_text(days, nw, ends) + f"\n\n👥 Ishtirokchilar: <b>{gw_count(gid)}</b>", parse_mode="HTML",
                         reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
                             text="🎁 Qatnashish", callback_data=f"gwjoin_{gid}", style="success")]]))

@dp.callback_query(F.data.startswith("gwjoin_"))
async def gw_join_cb(call: CallbackQuery):
    if not (flag("f_giveaway") and flag("f_vip")):
        await call.answer("Hozircha mavjud emas", show_alert=True)
        return
    unsub = await get_unsubscribed_channels(call.from_user.id)
    if unsub:
        await call.answer("❌ Avval kanallarga a'zo bo'ling!", show_alert=True)
        await call.message.answer(SUB_TEXT, reply_markup=sub_keyboard(unsub), parse_mode="HTML")
        return
    await call.answer()
    await call.message.answer(await join_giveaway(call.from_user.id, int(call.data.replace("gwjoin_", ""))), parse_mode="HTML")

# ============================================
# 👤 FOYDALANUVCHI TUGMALARI (Top / Yangi / VIP)
# ============================================
async def hidden_reply(message: Message):
    await message.answer("Bu bo'lim hozircha mavjud emas.", reply_markup=main_reply(message.from_user.id))

@dp.message(is_btn("top"))
async def top_games(message: Message):
    if not flag("f_top"):
        return await hidden_reply(message)
    cursor.execute("""SELECT g.id, g.name, COUNT(d.id) c FROM games g
                      LEFT JOIN downloads d ON d.game_id = g.id
                      GROUP BY g.id ORDER BY c DESC, g.id DESC LIMIT 10""")
    rows = cursor.fetchall()
    if not rows:
        return await message.answer("Hozircha o'yinlar yo'q.")
    await message.answer("🔥 <b>Top 10</b>\n<i>Eng ko'p yuklanganlar</i>", parse_mode="HTML",
                         reply_markup=game_list_markup(rows))

@dp.message(is_btn("new"))
async def new_games(message: Message):
    if not flag("f_top"):
        return await hidden_reply(message)
    cursor.execute("SELECT id, name FROM games ORDER BY id DESC LIMIT 10")
    rows = cursor.fetchall()
    if not rows:
        return await message.answer("Hozircha o'yinlar yo'q.")
    await message.answer("🆕 <b>Yangi o'yinlar</b>", parse_mode="HTML", reply_markup=game_list_markup(rows))

# ============================================
# 📰 YANGILIKLAR (foydalanuvchi o'qiydi, ega admin paneldan boshqaradi)
# ============================================
def news_total() -> int:
    try:
        cursor.execute("SELECT COUNT(*) FROM news")
        return cursor.fetchone()[0]
    except Exception:
        return 0

def _news_date(d) -> str:
    try:
        return f"{datetime.strptime(d, '%Y-%m-%d %H:%M:%S') + timedelta(hours=5):%d.%m.%Y}"
    except Exception:
        return ""

def news_kb(off, total):
    row = []
    if off > 0:
        row.append(InlineKeyboardButton(text="◀ Yangiroq", callback_data=f"nws_{off - 1}", style="primary"))
    row.append(InlineKeyboardButton(text=f"{off + 1}/{total}", callback_data="nw_noop"))
    if off < total - 1:
        row.append(InlineKeyboardButton(text="Eskiroq ▶", callback_data=f"nws_{off + 1}", style="primary"))
    return InlineKeyboardMarkup(inline_keyboard=[row])

async def news_send(chat_id, off=0):
    total = news_total()
    if not total:
        await bot.send_message(chat_id, "📰 Hozircha yangilik yo'q.")
        return
    off = max(0, min(int(off), total - 1))
    cursor.execute("SELECT text, photo_id, date FROM news ORDER BY id DESC LIMIT 1 OFFSET ?", (off,))
    text, photo_id, dt = cursor.fetchone()
    body = f"📰 <b>Yangilik</b> · {_news_date(dt)}\n\n{text or ''}"
    kb = news_kb(off, total)
    try:
        if photo_id:
            await bot.send_photo(chat_id, photo_id, caption=body, parse_mode="HTML", reply_markup=kb)
        else:
            await bot.send_message(chat_id, body, parse_mode="HTML", reply_markup=kb, disable_web_page_preview=True)
    except TelegramBadRequest:
        plain = clean_html(body)
        if photo_id:
            await bot.send_photo(chat_id, photo_id, caption=plain, reply_markup=kb)
        else:
            await bot.send_message(chat_id, plain, reply_markup=kb)

@dp.message(F.text == BTN_NEWS)
async def news_open(message: Message):
    if not flag("f_news"):
        return await hidden_reply(message)
    await news_send(message.chat.id, 0)

@dp.callback_query(F.data.startswith("nws_"))
async def news_page(call: CallbackQuery):
    if not flag("f_news"):
        await call.answer("Hozircha mavjud emas", show_alert=True)
        return
    try:
        off = int(call.data.replace("nws_", ""))
    except ValueError:
        return
    await call.answer()
    try:
        await call.message.delete()
    except Exception:
        pass
    await news_send(call.message.chat.id, off)

@dp.callback_query(F.data == "nw_noop")
async def news_noop(call: CallbackQuery):
    await call.answer()

# ---------- admin: yangiliklarni boshqarish ----------
def news_admin_view():
    total = news_total()
    t = (f"📰 <b>YANGILIKLAR</b>\n\n"
         f"Jami: <b>{total}</b> ta. Foydalanuvchilar bosh menyudagi «{BTN_NEWS}» tugmasidan o'qiydi "
         f"(kamida 1 ta yangilik bo'lsa tugma ko'rinadi).\n"
         "Yangilik ustiga bossangiz — ko'rish va o'chirish.")
    rows = [[InlineKeyboardButton(text="Yangilik qo'shish", callback_data="nw_add", icon_custom_emoji_id=EMOJI_ADD_GAME, style="success")]]
    cursor.execute("SELECT id, text, date FROM news ORDER BY id DESC LIMIT 8")
    for nid, tx, dt in cursor.fetchall():
        prev = clean_html((tx or "").replace("\n", " "))[:26] or "(rasm)"
        rows.append([InlineKeyboardButton(text=f"{_news_date(dt)} · {prev}", callback_data=f"nwv_{nid}", style="primary")])
    rows.append([InlineKeyboardButton(text="Orqaga", callback_data="admin_back", icon_custom_emoji_id=EMOJI_BACK, style="primary")])
    return t, InlineKeyboardMarkup(inline_keyboard=rows)

@dp.callback_query(F.data == "admin_news")
async def news_admin(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    await state.clear()
    t, kb = news_admin_view()
    await safe_edit(call, t, kb)

@dp.callback_query(F.data == "nw_add")
async def news_add_start(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        return
    await state.set_state(AddNews.content)
    await call.answer()
    await call.message.answer("📰 <b>Yangi yangilik</b>\n\nMatn yuboring yoki <b>rasm + izoh</b> yuboring "
                              "(qalin/qiya/havola formatlari saqlanadi).\n"
                              "Matn 3000, rasm izohi 800 belgigacha.\n\n<i>Bekor qilish: /cancel</i>", parse_mode="HTML")

@dp.message(AddNews.content)
async def news_add_collect(message: Message, state: FSMContext):
    if not is_owner(message.from_user.id):
        return
    if message.text == "/cancel":
        await state.clear()
        await message.answer("❌ Bekor qilindi")
        return
    photo_id = message.photo[-1].file_id if message.photo else None
    text = (message.html_text or "").strip() if (message.text or message.caption) else ""
    if not photo_id and not text:
        await message.answer("❌ Matn yoki rasm yuboring (yoki /cancel).")
        return
    if len(text) > (800 if photo_id else 3000):
        await message.answer(f"❌ Matn juda uzun ({len(text)}). Rasm izohi 800, oddiy matn 3000 belgigacha.")
        return
    cursor.execute("INSERT INTO news (text, photo_id) VALUES (?, ?)", (text, photo_id))
    nid = cursor.lastrowid
    conn.commit()
    await state.clear()
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Hamma foydalanuvchiga xabar qilish", callback_data=f"nwp_{nid}_all", style="success")],
        [InlineKeyboardButton(text="Kanalga ham joylash", callback_data=f"nwp_{nid}_ch", style="primary")],
        [InlineKeyboardButton(text="Tayyor (faqat saqlash)", callback_data="admin_news", style="primary")]])
    await message.answer("✅ Yangilik saqlandi va «Yangiliklar» bo'limida ko'rinadi.\n\nXohlasangiz tarqating:", reply_markup=kb)

@dp.callback_query(F.data.startswith("nwv_"))
async def news_view_admin(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        return
    nid = int(call.data.replace("nwv_", ""))
    cursor.execute("SELECT text, photo_id, date FROM news WHERE id = ?", (nid,))
    r = cursor.fetchone()
    if not r:
        await call.answer("Topilmadi", show_alert=True)
        return
    await call.answer()
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="O'chirish", callback_data=f"nwd_{nid}", style="danger"),
        InlineKeyboardButton(text="Tarqatish", callback_data=f"nwp_{nid}_all", style="success")]])
    body = f"📰 <b>Yangilik</b> · {_news_date(r[2])}\n\n{r[0] or ''}"
    try:
        if r[1]:
            await bot.send_photo(call.from_user.id, r[1], caption=body, parse_mode="HTML", reply_markup=kb)
        else:
            await bot.send_message(call.from_user.id, body, parse_mode="HTML", reply_markup=kb)
    except TelegramBadRequest:
        await bot.send_message(call.from_user.id, clean_html(body), reply_markup=kb)

@dp.callback_query(F.data.startswith("nwd_"))
async def news_delete(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        return
    cursor.execute("DELETE FROM news WHERE id = ?", (int(call.data.replace("nwd_", "")),))
    conn.commit()
    await call.answer("🗑 O'chirildi", show_alert=True)
    try:
        await call.message.delete()
    except Exception:
        pass
    t, kb = news_admin_view()
    await bot.send_message(call.from_user.id, t, parse_mode="HTML", reply_markup=kb)

_news_pushing = False

async def _news_push_all(nid, admin_chat):
    global _news_pushing
    cursor.execute("SELECT text, photo_id, date FROM news WHERE id = ?", (nid,))
    r = cursor.fetchone()
    if not r:
        _news_pushing = False
        return
    body = f"📰 <b>Yangilik</b>\n\n{r[0] or ''}"
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Barcha yangiliklar", callback_data="nws_0", style="primary")]])
    cursor.execute("SELECT user_id FROM users WHERE user_id NOT IN (SELECT user_id FROM banned)")
    ids = [x[0] for x in cursor.fetchall()]
    sent = failed = 0
    for uid in ids:
        try:
            if r[1]:
                await bot.send_photo(uid, r[1], caption=body, parse_mode="HTML", reply_markup=kb)
            else:
                await bot.send_message(uid, body, parse_mode="HTML", reply_markup=kb, disable_web_page_preview=True)
            sent += 1
        except Exception as e:
            ra = getattr(e, "retry_after", None)
            if ra:
                await asyncio.sleep(min(int(ra) + 1, 30))
            failed += 1
        await asyncio.sleep(0.05)
    _news_pushing = False
    try:
        await bot.send_message(admin_chat, f"📰 Yangilik tarqatildi: ✔ {sent} · ❌ {failed} (jami {len(ids)})")
    except Exception:
        pass

@dp.callback_query(F.data.startswith("nwp_"))
async def news_push(call: CallbackQuery):
    global _news_pushing
    if not is_owner(call.from_user.id):
        return
    _, nid, mode = call.data.split("_")
    nid = int(nid)
    if mode == "all":
        if _news_pushing:
            await call.answer("Boshqa tarqatish davom etmoqda", show_alert=True)
            return
        _news_pushing = True
        await call.answer("📤 Tarqatish boshlandi, tugagach xabar beraman", show_alert=True)
        asyncio.create_task(_news_push_all(nid, call.from_user.id))
        return
    ch = get_setting("promo_channel")
    if not ch:
        await call.answer("⚠️ Kanal sozlanmagan (Giveaway bo'limida kanal kiriting)", show_alert=True)
        return
    cursor.execute("SELECT text, photo_id FROM news WHERE id = ?", (nid,))
    r = cursor.fetchone()
    if not r:
        await call.answer("Topilmadi", show_alert=True)
        return
    body = f"📰 <b>Yangilik</b>\n\n{r[0] or ''}"
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
        text="Botga o'tish", url=f"https://t.me/{await get_bot_username()}", style="success")]])
    try:
        if r[1]:
            await bot.send_photo(int(ch), r[1], caption=body, parse_mode="HTML", reply_markup=kb)
        else:
            await bot.send_message(int(ch), body, parse_mode="HTML", reply_markup=kb, disable_web_page_preview=True)
        await call.answer("📢 Kanalga joylandi", show_alert=True)
    except Exception as e:
        await call.answer("❌ Kanalga yuborilmadi: " + str(e)[:150], show_alert=True)

# ============================================
# 🛡 FLOOD HIMOYASI (tez-tez bosish / spamga qarshi)
# ============================================
_FLOOD = {}   # user_id -> {"h": [vaqtlar], "until": vaqt, "strikes": [vaqtlar], "told": bool, "alerted": bool}

class FloodMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        u = getattr(event, "from_user", None)
        if not u or not flag("f_flood") or is_admin(u.id):
            return await handler(event, data)
        now = time.time()
        st = _FLOOD.setdefault(u.id, {"h": [], "until": 0.0, "strikes": [], "told": False, "alerted": False})
        if now < st["until"]:
            try:
                if isinstance(event, CallbackQuery):
                    await event.answer()
            except Exception:
                pass
            return None
        st["h"] = [t for t in st["h"] if now - t < 10] + [now]
        if len(st["h"]) > max(5, num("flood_limit")):
            mute = max(10, num("flood_mute"))
            st["until"], st["h"] = now + mute, []
            st["strikes"] = [t for t in st["strikes"] if now - t < 3600] + [now]
            try:
                msg = f"⏳ Juda tez! Iltimos, {mute} soniya kuting."
                if isinstance(event, CallbackQuery):
                    await event.answer(msg, show_alert=True)
                elif isinstance(event, Message):
                    await event.answer(msg)
            except Exception:
                pass
            if len(st["strikes"]) >= 3 and not st["alerted"]:
                st["alerted"] = True
                try:
                    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
                        text="Ban qilish", callback_data=f"adm_ban_{u.id}", style="danger")]])
                    await bot.send_message(ADMIN_ID, f"⚠️ <b>Flood:</b> <a href=\"tg://user?id={u.id}\">{html_lib.escape(u.full_name or str(u.id))}</a> "
                                                     f"(<code>{u.id}</code>) 1 soat ichida {len(st['strikes'])} marta to'xtatildi.",
                                           parse_mode="HTML", reply_markup=kb)
                except Exception:
                    pass
            return None
        return await handler(event, data)

dp.message.outer_middleware(FloodMiddleware())
dp.callback_query.outer_middleware(FloodMiddleware())

def prune_flood():
    now = time.time()
    for k in [k for k, v in _FLOOD.items() if now > v["until"] and (not v["h"] or now - v["h"][-1] > 3600)]:
        _FLOOD.pop(k, None)

@dp.callback_query(F.data == "admin_flood")
async def flood_admin(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    await state.clear()
    now = time.time()
    muted = sum(1 for v in _FLOOD.values() if now < v["until"])
    t = (f"🛡 <b>FLOOD HIMOYASI</b> — {'✅ yoqilgan' if flag('f_flood') else '❌ o`chirilgan'}\n\n"
         f"10 soniyada <b>{num('flood_limit')}</b> tadan ko'p bosish/xabar yuborgan foydalanuvchi "
         f"<b>{num('flood_mute')} soniya</b> to'xtatiladi.\n"
         f"Hozir to'xtatilganlar: <b>{muted}</b>\n"
         "Bir soatda 3 marta to'xtatilsa — sizga «Ban qilish» tugmali ogohlantirish keladi.\n"
         "<i>Adminlarga ta'sir qilmaydi.</i>")
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Limit", callback_data="setval_flood_limit", style="primary"),
         InlineKeyboardButton(text="To'xtatish vaqti", callback_data="setval_flood_mute", style="primary")],
        [InlineKeyboardButton(text="Orqaga", callback_data="admin_feat", icon_custom_emoji_id=EMOJI_BACK, style="primary")]])
    await safe_edit(call, t, kb)

# ============================================
# 📜 ADMIN AMALLARI JURNALI + ⭐ PREMIUM ANIQLASH
# ============================================
def log_admin(admin_id, action, detail=""):
    try:
        cursor.execute("INSERT INTO admin_log (admin_id, action, detail) VALUES (?, ?, ?)",
                       (admin_id, action, (detail or "")[:200]))
        cursor.execute("DELETE FROM admin_log WHERE id <= (SELECT MAX(id) FROM admin_log) - 3000")
        conn.commit()
    except Exception as e:
        print(f"❌ Jurnal xatosi: {e}")

# callback prefiksi -> (nomi, tekshiruv(call_data, user) yoki None). Faqat muvaffaqiyatli bo'lsa yoziladi.
def _audit_cb(data):
    d = data or ""
    def tail(p): return d[len(p):]
    if d.startswith("adm_ban_"):
        return "Ban qilindi", f"ID {tail('adm_ban_')}", (lambda: is_banned(int(tail('adm_ban_'))))
    if d.startswith("adm_unban_"):
        return "Ban olib tashlandi", f"ID {tail('adm_unban_')}", (lambda: not is_banned(int(tail('adm_unban_'))))
    if d == "adm_vipclear_yes":
        return "Hamma VIP olib tashlandi", "", None
    if d.startswith("vip_plan_del_"):
        return "VIP tarif o'chirildi", f"tarif #{tail('vip_plan_del_')}", None
    if d.startswith("feat_t_"):
        sh = tail("feat_t_")
        return "Imkoniyat almashtirildi", f"{sh} → " + ("yoqildi" if (sh in FEATURES and flag(FEATURES[sh][0])) else "yashirildi"), None
    if d == "adm_maint":
        return "Texnik ishlar", "yoqildi" if flag("f_maint") else "o'chirildi", None
    if d == "adm_banner_t":
        return "Start e'loni", "yoqildi" if flag("f_banner") else "o'chirildi", None
    if d == "adm_banner_clear":
        return "Start e'loni tozalandi", "", None
    if d == "adm_banner_save":
        return "Start e'loni saqlandi", "", None
    if d.startswith("del_admin_"):
        return "Admin o'chirildi", f"ID {tail('del_admin_')}", None
    if d.startswith("del_") and d[4:].isdigit():
        return "O'yin o'chirildi", f"#{d[4:]}", None
    if d.startswith("admpt_"):
        return "Admin huquqi o'zgartirildi", tail("admpt_"), None
    if d == "game_confirm":
        return "O'yin/ilova qo'shildi", "", None
    if d == "broadcast_confirm":
        return "Ommaviy xabar yuborildi", "", None
    if d.startswith("payok_"):
        return "Chek tasdiqlandi", f"#{tail('payok_')}", None
    if d.startswith("payno_"):
        return "Chek rad etildi", f"#{tail('payno_')}", None
    if d.startswith("nwd_"):
        return "Yangilik o'chirildi", f"#{tail('nwd_')}", None
    if d.startswith("nwp_"):
        return "Yangilik tarqatildi", tail("nwp_").replace("_", " → "), None
    if d.startswith("bnr_"):
        return "Tugma nomi asl holiga qaytarildi", BTN_DEFAULT.get(d[4:], d[4:]), None
    if d.startswith("gpd_"):
        return "O'yin narxi olib tashlandi", f"#{d[4:]}", None
    if d.startswith(("ordu_", "ordd_", "ordt_")):
        return "O'yinlar tartibi o'zgartirildi", f"#{d[5:]}", None
    if d == "disc_off":
        return "Chegirma o'chirildi", "", None
    if d == "ad_toggle":
        return "Reklama yoqildi/o'chirildi", "", None
    if d == "ad_delete":
        return "Reklama o'chirildi", "", None
    if d.startswith("bot_del_"):
        return "Majburiy bot o'chirildi", f"#{tail('bot_del_')}", None
    if d.startswith("channel_del_"):
        return "Majburiy kanal o'chirildi", f"#{tail('channel_del_')}", None
    if d.startswith("vg_"):
        return "VIP o'yin belgisi o'zgartirildi", tail("vg_"), None
    return None

# FSM holati (guruh) -> yakuniy amal nomi. Faqat holat tugaganda (state tozalanganda) yoziladi.
_AUDIT_STATES = {
    "GrantVip": "VIP berildi/olindi", "AddPlan": "VIP tarif qo'shildi", "SetVal": "Qiymat o'zgartirildi",
    "SetText": "Matn sozlamasi o'zgartirildi", "AddAdmin": "Admin qo'shildi", "AddBot": "Majburiy bot qo'shildi",
    "SetChannel": "Majburiy kanal qo'shildi", "AddNews": "Yangilik qo'shildi", "Disc": "Chegirma yoqildi",
    "GamePrice": "O'yin narxi o'zgartirildi", "BtnName": "Tugma nomi o'zgartirildi", "SetPromoCh": "Kanal (promo) o'zgartirildi", "SetAd": "Reklama o'rnatildi", "AddGw": "Giveaway yaratildi",
}
_SECRET_KEYS = {"pay_card", "pay_card_owner"}

class AuditMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        u = getattr(event, "from_user", None)
        if not u or not is_admin(u.id):
            return await handler(event, data)
        state = data.get("state")
        before_state, before_data = None, {}
        if isinstance(event, Message) and state is not None:
            try:
                before_state = await state.get_state()
                before_data = await state.get_data() if before_state else {}
            except Exception:
                before_state = None
        res = await handler(event, data)
        try:
            if isinstance(event, CallbackQuery):
                a = _audit_cb(event.data)
                if a and (a[2] is None or a[2]()):
                    log_admin(u.id, a[0], a[1])
            elif before_state and state is not None:
                grp = before_state.split(":")[0]
                if grp in _AUDIT_STATES and await state.get_state() is None:
                    txt = (event.text or event.caption or "").strip()
                    key = before_data.get("key", "")
                    if grp == "SetText" and key in _SECRET_KEYS:
                        detail = key
                    elif grp == "Disc":
                        detail = f"−{before_data.get('pct')}% · {txt} soat"
                    elif grp in ("SetVal", "SetText"):
                        detail = f"{key} = {txt[:60]}"
                    elif grp == "BtnName":
                        detail = f"{before_data.get('bk')} → {txt[:24]}"
                    elif grp == "GamePrice":
                        detail = f"#{before_data.get('gid')} → {txt[:20]} so'm"
                    elif grp == "AddNews":
                        detail = f"{txt[:60]}"
                    else:
                        detail = txt[:80]
                    if txt != "/cancel":
                        log_admin(u.id, _AUDIT_STATES[grp], detail)
        except Exception as e:
            print(f"❌ Audit xatosi: {e}")
        return res

dp.message.outer_middleware(AuditMiddleware())
dp.callback_query.outer_middleware(AuditMiddleware())

LOG_PAGE = 12

def log_view(off):
    cursor.execute("SELECT COUNT(*) FROM admin_log")
    total = cursor.fetchone()[0]
    off = max(0, min(off, max(0, total - 1)))
    cursor.execute("SELECT l.ts, l.admin_id, COALESCE(u.full_name, ''), l.action, COALESCE(l.detail, '') FROM admin_log l "
                   "LEFT JOIN users u ON u.user_id = l.admin_id ORDER BY l.id DESC LIMIT ? OFFSET ?", (LOG_PAGE, off))
    rows = cursor.fetchall()
    t = f"📜 <b>AMALLAR JURNALI</b> — jami {total} ta\n\n"
    if not rows:
        t += "Hozircha yozuvlar yo'q. Admin biror amal qilganda shu yerda ko'rinadi."
    for ts, aid, nm, act, det in rows:
        try:
            when = f"{datetime.strptime(ts, '%Y-%m-%d %H:%M:%S') + timedelta(hours=5):%d.%m %H:%M}"
        except Exception:
            when = ts
        who = html_lib.escape((nm or str(aid))[:16]) + (" 👑" if aid == ADMIN_ID else "")
        t += f"<code>{when}</code> {who}\n  • {html_lib.escape(act)}" + (f" — {html_lib.escape(det)}" if det else "") + "\n"
    nav = []
    if off > 0:
        nav.append(InlineKeyboardButton(text="◀ Yangiroq", callback_data=f"adm_log_{max(0, off - LOG_PAGE)}", style="primary"))
    if off + LOG_PAGE < total:
        nav.append(InlineKeyboardButton(text="Eskiroq ▶", callback_data=f"adm_log_{off + LOG_PAGE}", style="primary"))
    kb = [nav] if nav else []
    kb.append([InlineKeyboardButton(text="Orqaga", callback_data="admin_back", icon_custom_emoji_id=EMOJI_BACK, style="primary")])
    return t, InlineKeyboardMarkup(inline_keyboard=kb)

@dp.callback_query(F.data == "adm_log")
@dp.callback_query(F.data.startswith("adm_log_"))
async def adm_log(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        await call.answer("❌ Faqat ega uchun!", show_alert=True)
        return
    try:
        off = int(call.data.replace("adm_log_", "")) if call.data.startswith("adm_log_") else 0
    except ValueError:
        off = 0
    t, kb = log_view(off)
    await safe_edit(call, t, kb)

# ---------- Premium aniqlash: foydalanuvchi har gal yozganda (Telegram is_premium maydoni) ----------
_PREM = {}

class PremiumMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        u = getattr(event, "from_user", None)
        if u and not getattr(u, "is_bot", False):
            val = 1 if getattr(u, "is_premium", None) else 0
            if _PREM.get(u.id) != val:
                _PREM[u.id] = val
                try:
                    cursor.execute("UPDATE users SET is_premium = ? WHERE user_id = ? AND (is_premium IS NULL OR is_premium != ?)",
                                   (val, u.id, val))
                    conn.commit()
                except Exception:
                    pass
        return await handler(event, data)

dp.message.outer_middleware(PremiumMiddleware())
dp.callback_query.outer_middleware(PremiumMiddleware())

# ============================================
# ↕️ O'YINLAR TARTIBI (EGA) — bosh menyudagi tugmalar joyi
# ============================================
def _game_order_ids():
    cursor.execute(f"SELECT id FROM games {GAME_ORDER}")
    return [r[0] for r in cursor.fetchall()]

def _game_move(gid, mode):
    ids = _game_order_ids()
    if gid not in ids:
        return
    keys = []
    cursor.execute(f"SELECT COALESCE(pos, id) FROM games {GAME_ORDER}")
    keys = [r[0] for r in cursor.fetchall()]
    i = ids.index(gid)
    if mode == "u" and i > 0:
        ids[i - 1], ids[i] = ids[i], ids[i - 1]
    elif mode == "d" and i < len(ids) - 1:
        ids[i + 1], ids[i] = ids[i], ids[i + 1]
    elif mode == "t" and i > 0:
        ids.insert(0, ids.pop(i))
    else:
        return
    for k, g in zip(keys, ids):      # kalitlar to'plami o'zgarmaydi, faqat egalari almashadi
        cursor.execute("UPDATE games SET pos = ? WHERE id = ?", (k, g))
    conn.commit()

async def _order_view(call):
    cursor.execute(f"SELECT id, name FROM games {GAME_ORDER} LIMIT 20")
    games = cursor.fetchall()
    rows = []
    for n, (gid, name) in enumerate(games, 1):
        rows.append([InlineKeyboardButton(text=f"{n}. {clean_html(name)[:22]}", callback_data="ord_noop"),
                     InlineKeyboardButton(text="⏫", callback_data=f"ordt_{gid}"),
                     InlineKeyboardButton(text="⬆️", callback_data=f"ordu_{gid}"),
                     InlineKeyboardButton(text="⬇️", callback_data=f"ordd_{gid}")])
    rows.append([InlineKeyboardButton(text="Orqaga", callback_data="admin_back", icon_custom_emoji_id=EMOJI_BACK, style="primary")])
    await safe_edit(call, "↕️ <b>O'YINLAR TARTIBI</b>\n\nBosh menyudagi birinchi 20 ta o'yin shu tartibda ko'rinadi.\n"
                          "⏫ eng tepaga · ⬆️ bir joy yuqoriga · ⬇️ bir joy pastga\n"
                          "<i>Menyu foydalanuvchida keyingi /start yoki xabarda yangilanadi.</i>",
                    InlineKeyboardMarkup(inline_keyboard=rows))

@dp.callback_query(F.data == "adm_order")
async def adm_order(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        return await call.answer("❌ Faqat ega uchun!", show_alert=True)
    await _order_view(call)

@dp.callback_query(F.data == "ord_noop")
async def ord_noop(call: CallbackQuery):
    await call.answer()

@dp.callback_query(F.data.startswith(("ordu_", "ordd_", "ordt_")))
async def ord_move(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        return await call.answer("❌ Faqat ega uchun!", show_alert=True)
    try:
        _game_move(int(call.data[5:]), call.data[3])
    except ValueError:
        pass
    await call.answer()
    await _order_view(call)

# ============================================
# 🔘 TUGMA NOMLARI (EGA) — bosh menyudagi tugmalarni tahrirlash
# ============================================
_BTN_TITLES = {"games": "1-tugma (o'yinlar)", "apps": "2-tugma (ilovalar)", "online": "3-tugma (online)",
               "vipget": "4-tugma (VIP)", "gw": "Giveaway"}

def _btn_default(k):
    return START_BTNS[k][0] if k in START_BTNS else BTN_DEFAULT[k]

def _btn_now(k):
    return start_name(k) if k in START_BTNS else btn(k)

def _btns_view():
    rows = []
    t = ("🔘 <b>START TUGMALARI</b>\n\nNomini o'zgartirish uchun chapdagi, rangini almashtirish uchun o'ngdagi tugmani bosing.\n"
         "<i>Yangi ko'rinish keyingi /start da chiqadi.</i>\n")
    for k, title in _BTN_TITLES.items():
        cur = _btn_now(k)
        t += f"\n• {title}: <b>{html_lib.escape(cur)}</b>"
        row = [InlineKeyboardButton(text=cur, callback_data=f"bn_{k}",
                                    style=start_color(k) if k in START_BTNS and start_color(k) != "none" else None)]
        if k in START_BTNS:
            row.append(InlineKeyboardButton(text=BTN_COLORS[start_color(k)], callback_data=f"sbclr_{k}"))
        rows.append(row)
    rows.append([InlineKeyboardButton(text="Orqaga", callback_data="admin_back", icon_custom_emoji_id=EMOJI_BACK, style="primary")])
    return t, InlineKeyboardMarkup(inline_keyboard=rows)

@dp.callback_query(F.data.startswith("sbclr_"))
async def start_btn_color(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        return await call.answer("❌ Faqat ega uchun!", show_alert=True)
    k = call.data[6:]
    if k not in START_BTNS:
        return await call.answer()
    order = list(BTN_COLORS)
    new = order[(order.index(start_color(k)) + 1) % len(order)]
    set_setting("clr_" + k, new)
    await call.answer(BTN_COLORS[new])
    t, kb = _btns_view()
    await safe_edit(call, t, kb)

@dp.callback_query(F.data == "adm_btns")
async def adm_btns(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        return await call.answer("❌ Faqat ega uchun!", show_alert=True)
    await state.clear()
    t, kb = _btns_view()
    await safe_edit(call, t, kb)

@dp.callback_query(F.data.startswith("bn_"))
async def btn_pick(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        return await call.answer("❌ Faqat ega uchun!", show_alert=True)
    k = call.data[3:]
    if k not in _BTN_TITLES:
        return await call.answer()
    await state.set_state(BtnName.value)
    await state.update_data(bk=k)
    kb = []
    if _btn_now(k) != _btn_default(k):
        kb.append([InlineKeyboardButton(text=f"Asl nomiga qaytarish ({_btn_default(k)})", callback_data=f"bnr_{k}", style="danger")])
    kb.append([InlineKeyboardButton(text="Orqaga", callback_data="adm_btns", icon_custom_emoji_id=EMOJI_BACK, style="primary")])
    await safe_edit(call, f"🔘 <b>{_BTN_TITLES[k]}</b>\n\nHozirgi yozuv: <b>{html_lib.escape(_btn_now(k))}</b>\n\n"
                          f"Yangi yozuvni yuboring (1–24 belgi, oddiy matn).\n<i>Bekor qilish: /cancel</i>",
                    InlineKeyboardMarkup(inline_keyboard=kb))

@dp.message(BtnName.value)
async def btn_set(message: Message, state: FSMContext):
    t = (message.text or "").strip()
    if t == "/cancel":
        await state.clear()
        return await message.answer("❌ Bekor qilindi")
    if not is_owner(message.from_user.id):
        return
    d = await state.get_data()
    k = d.get("bk")
    if k not in _BTN_TITLES:
        await state.clear()
        return
    if not t or len(t) > 24 or "\n" in t or t.startswith("/"):
        return await message.answer("❌ Yozuv 1–24 belgi, bir qator bo'lishi va «/» bilan boshlanmasligi kerak. Qayta yozing yoki /cancel.")
    taken = {_btn_now(x) for x in _BTN_TITLES if x != k} | {BTN_NEWS, "Admin Panel"}
    cursor.execute("SELECT name FROM games")
    taken |= {clean_html(n[0]) for n in cursor.fetchall()}
    if t in taken:
        return await message.answer("❌ Bu nom boshqa tugma yoki o'yin nomi bilan bir xil. Boshqa nom yozing.")
    set_setting("btn_" + k, t)
    await state.clear()
    await message.answer(f"✅ Tugma nomi o'zgardi: <b>{html_lib.escape(t)}</b>", parse_mode="HTML",
                         reply_markup=main_reply(message.from_user.id))
    tt, kb = _btns_view()
    await message.answer(tt, parse_mode="HTML", reply_markup=kb)

@dp.callback_query(F.data.startswith("bnr_"))
async def btn_reset(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        return await call.answer("❌ Faqat ega uchun!", show_alert=True)
    k = call.data[4:]
    if k in _BTN_TITLES:
        set_setting("btn_" + k, "")
    await state.clear()
    await call.answer("✅ Asl nomga qaytdi")
    t, kb = _btns_view()
    await safe_edit(call, t, kb)

@dp.callback_query(F.data.startswith("gm_"))
async def game_card_cb(call: CallbackQuery):
    unsub = await get_unsubscribed_channels(call.from_user.id)
    if unsub:
        await call.answer("❌ Avval kanallarga a'zo bo'ling!", show_alert=True)
        await call.message.answer(SUB_TEXT, reply_markup=sub_keyboard(unsub), parse_mode="HTML")
        return
    if await send_game_card(call.message.chat.id, int(call.data[3:])):
        await call.answer()
    else:
        await call.answer("❌ O'yin topilmadi!", show_alert=True)

@dp.message(is_btn("vip"))
async def vip_screen(message: Message):
    if not flag("f_vip"):
        return await hidden_reply(message)
    await send_vip_offer(message.chat.id, message.from_user.id)

@dp.callback_query(F.data.startswith("vipbuy_"))
async def vip_buy(call: CallbackQuery):
    if not flag("f_vip"):
        await call.answer("Hozircha mavjud emas", show_alert=True)
        return
    cursor.execute("SELECT days, stars FROM vip_plans WHERE id = ?", (int(call.data.replace("vipbuy_", "")),))
    p = cursor.fetchone()
    if not p:
        await call.answer("❌ Tarif topilmadi", show_alert=True)
        return
    days, stars = p
    if not gift_mode():
        await call.answer("Gift orqali to'lov hozircha mavjud emas", show_alert=True)
        return
    await call.answer()
    if True:
        need = new_gift_order(call.from_user.id, days, stars)
        un = _gift_account.get("username")
        acct = f"@{html_lib.escape(un)}" if un else f"<b>{html_lib.escape(_gift_account.get('name') or '—')}</b>"
        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
            text="Akkauntga o'tish", url=f"https://t.me/{un}", style="success")]]) if un else None
        await call.message.answer(
            f"🎁 <b>Gift bilan to'lov</b>\n\n👑 VIP {days} kun\n\n"
            f"1️⃣ Mana bu akkauntga o'ting: {acct}\n"
            f"2️⃣ Profilidan «Gift yuborish» ni bosing\n"
            f"3️⃣ Narxi <b>{need} ⭐</b> (yoki undan qimmat) bo'lgan giftni tanlab yuboring\n\n"
            f"Gift kelishi bilan VIP avtomatik yoqiladi. Buyurtma {GIFT_TTL // 60} daqiqa amal qiladi.\n"
            f"<i>Giftni aynan shu Telegram akkauntingizdan yuboring.</i>",
            parse_mode="HTML", reply_markup=kb)

@dp.pre_checkout_query()
async def pre_checkout(q: PreCheckoutQuery):
    await q.answer(ok=False, error_message="Bu to'lov usuli o'chirilgan. VIP ni gift orqali oling.")

# ============================================
# 🔘 START TAGIDAGI TUGMALAR
# ============================================
@dp.callback_query(F.data.in_({"start_vip", "start_noweb", "start_gw"}))
async def start_buttons_cb(call: CallbackQuery):
    if call.data == "start_noweb":
        return await call.answer("Katalog hozircha ishlamayapti", show_alert=True)
    if call.data == "start_gw":
        a = active_giveaway()
        if not (flag("f_giveaway") and flag("f_vip") and a):
            return await call.answer("Hozircha giveaway yo'q", show_alert=True)
        gid, days, nw, ends = a
        await call.answer()
        return await call.message.answer(
            gw_post_text(days, nw, ends) + f"\n\n👥 Ishtirokchilar: <b>{gw_count(gid)}</b>", parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(
                text="🎁 Qatnashish", callback_data=f"gwjoin_{gid}", style="success")]]))
    if not flag("f_vip"):
        return await call.answer("VIP hozircha mavjud emas", show_alert=True)
    await call.answer()
    await send_vip_offer(call.message.chat.id, call.from_user.id)

# ============================================
# 💾 ZAXIRA KANAL: o'yin va ilovalar (fayllar + JSON ro'yxat)
# ============================================
CAT_COLS = ("name", "description", "photo_id", "apk_id", "file_type", "kind", "vip", "pos", "added_date")

class SetBackupCh(StatesGroup):
    value = State()

def backup_channel() -> str:
    return get_setting("backup_channel") or (os.getenv("BACKUP_CHANNEL") or "").strip()

def catalog_items() -> list:
    cursor.execute(f"SELECT {', '.join(CAT_COLS)} FROM games ORDER BY id")
    return [dict(zip(CAT_COLS, r)) for r in cursor.fetchall()]

def catalog_json(items) -> bytes:
    return json.dumps({"type": "katalog_backup", "version": 1, "items": items},
                      ensure_ascii=False, indent=1).encode("utf-8")

async def send_catalog_json(force=False) -> str:
    ch = backup_channel()
    if not ch:
        return "no_channel"
    items = catalog_items()
    if not items:
        return "empty"                      # bo'sh bazani zaxiraga yozmaymiz
    body = catalog_json(items)
    mark = f"{ch}:{len(body)}:{hash_bytes(body)}"
    if not force and get_setting("catalog_mark") == mark:
        return "same"
    apps = sum(1 for x in items if x["kind"] == "app")
    try:
        msg = await bot.send_document(
            int(ch), BufferedInputFile(body, filename=f"katalog_backup_{datetime.now():%Y-%m-%d_%H-%M}.json"),
            caption=f"💾 <b>Katalog zaxirasi</b>\n🎮 O'yinlar: <b>{len(items) - apps}</b>\n📱 Ilovalar: <b>{apps}</b>\n\n"
                    f"<i>Tiklash: shu faylni botga yuboring.</i>", parse_mode="HTML")
    except Exception as e:
        return f"err:{str(e)[:150]}"
    set_setting("catalog_mark", mark)
    try:
        await bot.pin_chat_message(int(ch), msg.message_id, disable_notification=True)
    except Exception:
        pass
    return "ok"

def hash_bytes(b: bytes) -> str:
    import hashlib
    return hashlib.sha256(b).hexdigest()[:20]

async def send_item_file(ch, gid):
    cursor.execute("SELECT name, apk_id, file_type, COALESCE(kind, 'game') FROM games WHERE id = ?", (gid,))
    r = cursor.fetchone()
    if not r:
        return
    name, apk_id, ftype, kind = r
    cap = f"{'📱 Ilova' if kind == 'app' else '🎮 Oʻyin'}: <b>{esc_name(name)}</b>"
    send = {"video": bot.send_video, "audio": bot.send_audio}.get(ftype, bot.send_document)
    await send(int(ch), apk_id, caption=cap, parse_mode="HTML")

async def backup_item(gid) -> str:
    """Yangi qo'shilgan o'yin/ilova faylini va yangilangan ro'yxatni kanalga yuboradi."""
    ch = backup_channel()
    if not ch:
        return "no_channel"
    try:
        await send_item_file(ch, gid)
    except Exception as e:
        return f"err:{str(e)[:150]}"
    return await send_catalog_json()

async def catalog_backup_loop():
    """Tahrirlash/o'chirish (botdan ham, Web App'dan ham) bo'lsa ro'yxat qayta yuboriladi."""
    while True:
        await asyncio.sleep(600)
        try:
            res = await send_catalog_json()
            if res.startswith("err:"):
                print(f"❌ Zaxira kanal: {res[4:]}")
        except Exception as e:
            print(f"❌ Zaxira kanal xato: {e}")

def bkch_view():
    ch = backup_channel()
    title = get_setting("backup_channel_title") or ch
    text = ("💾 <b>ZAXIRA KANAL</b>\n\n"
            + (f"Kanal: <b>{html_lib.escape(title)}</b>\n" if ch else "Kanal ulanmagan.\n")
            + "\nHar yangi o'yin/ilova fayli va ro'yxat (JSON) shu kanalga saqlanadi.\n"
              "Tiklash: oxirgi <code>katalog_backup_….json</code> faylini botga yuboring.")
    rows = [[InlineKeyboardButton(text="Kanalni ulash" if not ch else "Kanalni almashtirish", callback_data="bkch_set", style="primary")]]
    if ch:
        rows.append([InlineKeyboardButton(text="Ro'yxatni hozir yuborish", callback_data="bkch_now", style="success")])
        rows.append([InlineKeyboardButton(text="Hamma faylni kanalga yuborish", callback_data="bkch_all", style="success")])
    rows.append([InlineKeyboardButton(text="Orqaga", callback_data="admin_back", icon_custom_emoji_id=EMOJI_BACK, style="primary")])
    return text, InlineKeyboardMarkup(inline_keyboard=rows)

BKCH_ASK = ("📢 <b>Zaxira kanalni ulash</b>\n\n1. Yopiq kanal oching\n2. Botni kanalga <b>admin</b> qiling\n"
            "3. Kanaldan istalgan postni shu yerga forward qiling (yoki <code>-100…</code> ID / @username yuboring)\n\n"
            "<i>Bekor qilish: /cancel</i>")

@dp.message(Command("backup"))
async def backup_cmd(message: Message, state: FSMContext):
    if not is_owner(message.from_user.id):
        return
    await state.clear()
    parts = (message.text or "").split(maxsplit=1)
    arg = parts[1].strip() if len(parts) > 1 else ""
    if arg.lower() == "channel":
        await state.set_state(SetBackupCh.value)
        return await message.answer(BKCH_ASK, parse_mode="HTML")
    if arg:
        return await set_backup_channel(message, arg)
    text, kb = bkch_view()
    await message.answer(text, parse_mode="HTML", reply_markup=kb)

async def set_backup_channel(message: Message, ref) -> bool:
    try:
        chat = await bot.get_chat(int(ref) if str(ref).lstrip("-").isdigit() else ref)
        if chat.type != "channel":
            raise ValueError("bu kanal emas")
        await bot.send_message(chat.id, "✅ Zaxira kanal ulandi")
    except Exception as e:
        await message.answer(f"❌ Ulanmadi: {html_lib.escape(str(e)[:150])}\n\nBot kanalda admin ekanini tekshiring.", parse_mode="HTML")
        return False
    set_setting("backup_channel", chat.id)
    set_setting("backup_channel_title", chat.title or str(chat.id))
    await message.answer(f"✅ Zaxira kanal: <b>{html_lib.escape(chat.title or str(chat.id))}</b>", parse_mode="HTML")
    await send_catalog_json(force=True)
    text, kb = bkch_view()
    await message.answer(text, parse_mode="HTML", reply_markup=kb)
    return True

@dp.message(SetBackupCh.value)
async def backup_channel_input(message: Message, state: FSMContext):
    if message.text == "/cancel":
        await state.clear()
        return await message.answer("❌ Bekor qilindi")
    if not is_owner(message.from_user.id):
        return
    origin = getattr(message, "forward_origin", None)
    chat = getattr(origin, "chat", None)
    ref = chat.id if chat else (message.text or "").strip()
    if not ref:
        return await message.answer("❌ Kanaldan post forward qiling yoki ID yuboring. /cancel")
    if await set_backup_channel(message, ref):
        await state.clear()

@dp.callback_query(F.data.in_({"adm_bkch", "bkch_set", "bkch_now", "bkch_all"}))
async def bkch_cb(call: CallbackQuery, state: FSMContext):
    if not is_owner(call.from_user.id):
        return await call.answer("❌ Faqat ega uchun!", show_alert=True)
    await state.clear()
    if call.data == "adm_bkch":
        await call.answer()
        return await safe_edit(call, *bkch_view())
    if call.data == "bkch_set":
        await call.answer()
        await state.set_state(SetBackupCh.value)
        return await safe_edit(call, BKCH_ASK, back_to("adm_bkch"))
    if call.data == "bkch_now":
        res = await send_catalog_json(force=True)
        notes = {"ok": "✅ Yuborildi", "empty": "Katalog bo'sh", "no_channel": "Kanal ulanmagan"}
        return await call.answer(notes.get(res, "❌ " + res[4:]), show_alert=True)
    await call.answer("⏳ Yuborilmoqda...")
    cursor.execute("SELECT id FROM games ORDER BY id")
    ids, failed = [r[0] for r in cursor.fetchall()], 0
    for gid in ids:
        try:
            await send_item_file(backup_channel(), gid)
        except Exception as e:
            failed += 1
            print(f"❌ Zaxira fayl #{gid}: {e}")
        await asyncio.sleep(3)              # kanal limiti: daqiqasiga ~20 xabar
    await send_catalog_json(force=True)
    await call.message.answer(f"✅ Kanalga yuborildi: {len(ids) - failed} ta" + (f" · xato: {failed}" if failed else ""))

# ---------- tiklash: JSON faylni botga yuborish ----------
def restore_catalog(items) -> int:
    """Bazada yo'qlarini qo'shadi (apk_id bo'yicha), borlariga tegmaydi."""
    cursor.execute("SELECT apk_id FROM games")
    have, added = {r[0] for r in cursor.fetchall()}, 0
    for it in items:
        if not isinstance(it, dict) or not it.get("name") or not it.get("apk_id") or it["apk_id"] in have:
            continue
        cols = [c for c in CAT_COLS if it.get(c) is not None]
        cursor.execute(f"INSERT INTO games ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})", [it[c] for c in cols])
        have.add(it["apk_id"])
        added += 1
    conn.commit()
    return added

@dp.message(F.document.file_name.regexp(r"^katalog_backup.*\.json$"), StateFilter(None))
async def restore_cmd(message: Message):
    if not is_owner(message.from_user.id):
        return
    try:
        buf = await bot.download(message.document.file_id)
        data = json.loads(buf.read().decode("utf-8"))
        if data.get("type") != "katalog_backup":
            raise ValueError("bu katalog zaxirasi emas")
        added = restore_catalog(data["items"])
    except Exception as e:
        conn.rollback()
        return await message.answer(f"❌ Tiklanmadi: {html_lib.escape(str(e)[:150])}", parse_mode="HTML")
    await message.answer(f"✅ Tiklandi: <b>{added}</b> ta qo'shildi (fayldagi jami: {len(data['items'])}).", parse_mode="HTML")

# ============================================
# 🎮 O'YIN TANLANGANDA (ENG OXIRGI!)
# ============================================
@dp.message(F.text)
async def game_from_reply(message: Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state is not None:
        return

    if not message.text:
        return

    if message.text == "Admin Panel":
        return

    if message.text.startswith("/"):
        return

    game_name = message.text.strip()

    cursor.execute(
        "SELECT id, name, description, photo_id, apk_id FROM games WHERE name = ? LIMIT 1",
        (game_name,)
    )
    game = cursor.fetchone()

    if not game and len(game_name) >= 3:
        cursor.execute(
            "SELECT id, name, description, photo_id, apk_id FROM games WHERE name LIKE ? LIMIT 1",
            (f"%{game_name}%",)
        )
        game = cursor.fetchone()

    if not game:
        cursor.execute("SELECT id, name, description, photo_id, apk_id FROM games")
        all_games = cursor.fetchall()
        for g in all_games:
            clean_name = clean_html(g[1] or "")
            if clean_name and clean_name in game_name:
                game = g
                break

    if not game:
        return

    # Majburiy obuna: o'yin tugmasi bosilganda ham tekshiramiz
    unsub = await get_unsubscribed_channels(message.from_user.id)
    if unsub:
        await message.answer(SUB_TEXT, reply_markup=sub_keyboard(unsub), parse_mode="HTML")
        return

    gid, name, desc, photo_id, apk_id = game

    download_kb = game_kb(gid, message.from_user.id)

    caption = f"🎮 <b>{name}</b>{vip_tag(gid)}{price_tag(gid, message.from_user.id)}"
    if desc:
        desc_short = short_desc(desc)
        caption += f"\n\n📄 {desc_short}"

    try:
        if photo_id:
            await message.answer_photo(
                photo=photo_id,
                caption=caption,
                parse_mode="HTML",
                reply_markup=download_kb
            )
        else:
            await message.answer(
                caption,
                parse_mode="HTML",
                reply_markup=download_kb
            )
    except Exception as e:
        await message.answer(
            f"🎮 <b>{name}</b>\n\n📄 {desc if desc else '—'}",
            parse_mode="HTML",
            reply_markup=download_kb
        )

# ============================================
# 📥 APK YUKLASH (+ reklama)
# ============================================
@dp.callback_query(F.data.startswith("download_"))
async def download_game(call: CallbackQuery):
    # Majburiy obuna
    unsub = await get_unsubscribed_channels(call.from_user.id)
    if unsub:
        await call.answer("❌ Avval kanallarga a'zo bo'ling!", show_alert=True)
        await call.message.answer(SUB_TEXT, reply_markup=sub_keyboard(unsub), parse_mode="HTML")
        return

    gid = int(call.data.replace("download_", ""))

    cursor.execute("SELECT name, apk_id, file_type, COALESCE(vip, 0) FROM games WHERE id = ?", (gid,))
    game = cursor.fetchone()

    if not game:
        await call.answer("❌ O'yin topilmadi!", show_alert=True)
        return

    name, apk_id, file_type, g_vip = game
    uid = call.from_user.id

    g_price = game_price(gid)
    if not game_open_for(uid, gid):
        await call.answer("💰 Bu o'yin pullik!", show_alert=True)
        await call.message.answer(f"🎮 <b>{name}</b>\n\n💰 Narxi: <b>{fmt_sum(g_price)} so'm</b> (bir marta to'lov, doimiy).\n"
                                  f"👑 VIP egalari uchun bepul.", parse_mode="HTML", reply_markup=game_kb(gid, uid))
        return
    bought = bool(g_price) and owns_game(uid, gid)

    # VIP / kunlik limit (faqat VIP tizimi yoqilgan bo'lsa)
    if restricted(uid) and not bought:
        if g_vip:
            await call.answer("👑 Bu mod faqat VIP uchun!", show_alert=True)
            await send_vip_offer(call.message.chat.id, uid)
            return
        lim = num("daily_limit")
        if lim:
            cursor.execute("SELECT COUNT(*) FROM downloads WHERE user_id = ? AND date(date) = date('now')", (uid,))
            if cursor.fetchone()[0] >= lim:
                await call.answer(f"⏳ Kunlik limit ({lim} ta) tugadi!", show_alert=True)
                await send_vip_offer(call.message.chat.id, uid)
                return

    clean_name = clean_html(name)
    caption = f"🎮 <b>{clean_name}</b> — APK fayl"
    chat_id = call.message.chat.id
    # VIP o'yin fayli: yuborish/saqlash taqiqlanadi (adminlar bundan mustasno)
    protect = bool((g_vip and flag("f_vip") and flag("f_protect") and not is_admin(uid))
                   or (g_price and not is_admin(uid)))

    try:
        if file_type == "video":
            await bot.send_video(chat_id, apk_id, caption=caption, parse_mode="HTML", protect_content=protect)
        elif file_type == "audio":
            await bot.send_audio(chat_id, apk_id, caption=caption, parse_mode="HTML", protect_content=protect)
        else:
            await bot.send_document(chat_id, apk_id, caption=caption, parse_mode="HTML", protect_content=protect)
    except Exception as e:
        await call.answer(f"❌ Xato: {e}", show_alert=True)
        return

    cursor.execute("INSERT INTO downloads (game_id, user_id) VALUES (?, ?)", (gid, uid))
    conn.commit()
    await call.answer("✅ Fayl yuborildi!")
    # O'yin bilan birga admin qo'ygan 1 ta reklama (VIP larga ko'rsatilmaydi)
    if not (flag("f_vip") and is_vip(uid)):
        await send_ad(chat_id)

# ============================================
# 🌐 WEB APP — server qismi (admin va foydalanuvchi uchun, bitta index.html)
# Admin: /app/api/*  (faqat adminlar) · Foydalanuvchi: /user/api/*  (alohida)
# Xavfsizlik: har so'rovda Telegram initData imzosi (HMAC) tekshiriladi.
# ============================================
import io
import csv
import hmac
import hashlib
from urllib.parse import parse_qsl

WEB_DIR = os.path.dirname(os.path.abspath(__file__))
START = time.time()
_RATE = {}                                    # admin API: uid -> so'rov vaqtlari (tezlik cheklovi)
_URATE = {}                                   # foydalanuvchi API uchun
_PHOTOS = {}                                  # gid -> (bayt, content-type, vaqt)


class ApiError(Exception):
    def __init__(self, msg, code=400):
        super().__init__(msg)
        self.msg, self.code = msg, code


# ---------- Telegram initData tekshiruvi ----------
def verify_init_data(init_data: str, token: str, max_age: int = 86400):
    """To'g'ri bo'lsa Telegram foydalanuvchisi (dict), aks holda None."""
    try:
        fields = dict(parse_qsl(init_data, keep_blank_values=True))
        got = fields.pop("hash", None)
        if not got:
            return None
        check = "\n".join(f"{k}={fields[k]}" for k in sorted(fields))
        secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
        calc = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(calc, got):
            return None
        if time.time() - int(fields.get("auth_date", "0")) > max_age:
            return None
        user = json.loads(fields.get("user", "{}"))
        return user if isinstance(user, dict) and user.get("id") else None
    except Exception:
        return None


# ---------- yordamchilar ----------
def _s(dt) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def _now_utc() -> datetime:
    return datetime.utcnow()


def _day_start_utc(days_ago: int = 0) -> datetime:
    """Toshkent bo'yicha bugundan `days_ago` kun oldingi yarim tun (UTC da)."""
    tk = _now_utc() + TK
    return datetime(tk.year, tk.month, tk.day) - timedelta(days=days_ago) - TK


def _int(v, lo, hi, name="Qiymat") -> int:
    try:
        n = int(str(v).strip())
    except Exception:
        raise ApiError(f"{name} butun son bo'lishi kerak")
    if not lo <= n <= hi:
        raise ApiError(f"{name} {lo}–{hi} oralig'ida bo'lishi kerak")
    return n


def _clean(G, name):
    f = G.get("clean_html")
    return f(name) if f else re.sub(r"<[^>]+>", "", name or "")


def _user_row(cur, uid):
    cur.execute("SELECT username, full_name, joined_date FROM users WHERE user_id = ?", (uid,))
    return cur.fetchone()


# ---------- marshrutlar ----------
async def r_me(G, uid, data):
    pending = 0
    if G["is_owner"](uid):
        cur = G["conn"].cursor()
        cur.execute("SELECT COUNT(*) FROM pay_requests WHERE status = 'pending'")
        pending = cur.fetchone()[0]
    return {"id": uid, "owner": G["is_owner"](uid), "perms": G["get_perms"](uid),
            "perm_names": G["PERMS"], "vip_on": G["flag"]("f_vip"), "pending": pending}


async def r_dashboard(G, uid, data):
    cur = G["conn"].cursor()
    q1 = lambda sql, *a: (cur.execute(sql, a), cur.fetchone())[1]
    today0, week0 = _s(_day_start_utc(0)), _s(_day_start_utc(6))
    now_s = _s(_now_utc())
    out = {
        "users": q1("SELECT COUNT(*) FROM users")[0],
        "users_today": q1("SELECT COUNT(*) FROM users WHERE joined_date >= ?", today0)[0],
        "users_week": q1("SELECT COUNT(*) FROM users WHERE joined_date >= ?", week0)[0],
        "games": q1("SELECT COUNT(*) FROM games")[0],
        "vip_games": q1("SELECT COUNT(*) FROM games WHERE COALESCE(vip, 0) = 1")[0],
        "vip_active": q1("SELECT COUNT(*) FROM vip WHERE until > ?", now_s)[0],
        "banned": q1("SELECT COUNT(*) FROM banned")[0],
        "dl_today": q1("SELECT COUNT(*) FROM downloads WHERE date >= ?", today0)[0],
        "dl_week": q1("SELECT COUNT(*) FROM downloads WHERE date >= ?", week0)[0],
        "dl_total": q1("SELECT COUNT(*) FROM downloads")[0],
        "pending": q1("SELECT COUNT(*) FROM pay_requests WHERE status = 'pending'")[0],
        "maint": G["flag"]("f_maint"),
    }
    for key, since in (("today", today0), ("week", week0), ("total", "0000-00-00 00:00:00")):
        c, u, st = q1("SELECT COUNT(*), COALESCE(SUM(uzs), 0), COALESCE(SUM(stars), 0) FROM payments WHERE date >= ?", since)
        out["pay_" + key] = {"count": c, "uzs": u, "stars": st}
    days_n = int(data.get("days")) if str(data.get("days")) in ("7", "30", "90") else 7
    soon_s = _s(_now_utc() + timedelta(days=3))
    out["expiring_count"] = q1("SELECT COUNT(*) FROM vip WHERE until > ? AND until <= ?", now_s, soon_s)[0]
    cur.execute("SELECT v.user_id, COALESCE(u.full_name, ''), COALESCE(u.username, ''), v.until FROM vip v "
                "LEFT JOIN users u ON u.user_id = v.user_id WHERE v.until > ? AND v.until <= ? ORDER BY v.until LIMIT 8",
                (now_s, soon_s))
    out["expiring"] = [{"id": r[0], "name": r[1] or r[2] or str(r[0]), "until": r[3][:16]} for r in cur.fetchall()]
    cur.execute("SELECT COALESCE(method, 'stars'), COUNT(*), COALESCE(SUM(uzs), 0), COALESCE(SUM(stars), 0) "
                "FROM payments GROUP BY COALESCE(method, 'stars') ORDER BY 3 DESC")
    out["methods"] = [{"method": r[0], "count": r[1], "uzs": r[2], "stars": r[3]} for r in cur.fetchall()]
    out["conv"] = round(out["vip_active"] * 100.0 / out["users"], 1) if out["users"] else 0
    out["days"] = days_n
    series = []
    lo_all, hi_all = _day_start_utc(2 * days_n - 1), _day_start_utc(0) + timedelta(days=1)

    def per_day(expr, table, col):
        cur.execute(f"SELECT strftime('%Y-%m-%d', {col}, '+5 hours'), {expr} FROM {table} "
                    f"WHERE {col} >= ? AND {col} < ? GROUP BY 1", (_s(lo_all), _s(hi_all)))
        return {r[0]: r[1] for r in cur.fetchall()}
    mu = per_day("COUNT(*)", "users", "joined_date")
    md = per_day("COUNT(*)", "downloads", "date")
    mp = per_day("COALESCE(SUM(uzs), 0)", "payments", "date")
    mc = per_day("COUNT(*)", "payments", "date")
    key = lambda i: (_day_start_utc(i) + TK).strftime("%Y-%m-%d")
    for i in range(days_n - 1, -1, -1):
        k = key(i)
        series.append({"day": f"{k[8:]}.{k[5:7]}", "users": mu.get(k, 0), "downloads": md.get(k, 0),
                       "uzs": mp.get(k, 0), "pays": mc.get(k, 0)})
    prev = {"users": 0, "downloads": 0, "uzs": 0, "pays": 0}
    for i in range(2 * days_n - 1, days_n - 1, -1):
        k = key(i)
        prev["users"] += mu.get(k, 0)
        prev["downloads"] += md.get(k, 0)
        prev["uzs"] += mp.get(k, 0)
        prev["pays"] += mc.get(k, 0)
    out["series"] = series
    out["prev"] = prev
    try:
        pn, pk = q1("SELECT COALESCE(SUM(is_premium = 1), 0), COUNT(is_premium) FROM users")
        out["premium"] = {"n": pn, "known": pk}
    except Exception:
        out["premium"] = {"n": 0, "known": 0}
    try:
        gn, gp = q1("SELECT COUNT(*), COUNT(passed_at) FROM sub_gate")
        out["sub_gate"] = {"n": gn, "passed": gp}
    except Exception:
        out["sub_gate"] = {"n": 0, "passed": 0}
    hours = [0] * 24
    cur.execute("SELECT CAST(strftime('%H', date) AS INTEGER), COUNT(*) FROM downloads WHERE date >= ? GROUP BY 1",
                (_s(_day_start_utc(29)),))
    for h, c in cur.fetchall():
        hours[(int(h) + 5) % 24] += c               # UTC -> Toshkent
    out["hours"] = hours
    cur.execute("SELECT g.id, g.name, COUNT(*) c FROM downloads d JOIN games g ON g.id = d.game_id "
                "WHERE d.date >= ? GROUP BY g.id ORDER BY c DESC LIMIT 5", (_s(_day_start_utc(29)),))
    out["top"] = [{"id": r[0], "name": _clean(G, r[1]), "count": r[2]} for r in cur.fetchall()]
    return out


async def r_users(G, uid, data):
    cur = G["conn"].cursor()
    q = str(data.get("q") or "").strip().lstrip("@")
    offset = _int(data.get("offset", 0), 0, 10 ** 9, "offset")
    conds, args = [], []
    if q:
        if q.isdigit():
            conds.append("u.user_id = ?"); args.append(int(q))
        else:
            conds.append("(u.username LIKE ? OR u.full_name LIKE ?)"); args += [f"%{q}%", f"%{q}%"]
    flt = str(data.get("filter") or "all")
    now_s_ = _s(_now_utc())
    if flt == "vip":
        conds.append("v.until > ?"); args.append(now_s_)
    elif flt == "banned":
        conds.append("b.user_id IS NOT NULL")
    elif flt == "expiring":
        conds.append("v.until > ? AND v.until <= ?"); args += [now_s_, _s(_now_utc() + timedelta(days=3))]
    elif flt == "premium":
        conds.append("u.is_premium = 1")
    elif flt == "nodl":
        conds.append("NOT EXISTS (SELECT 1 FROM downloads d WHERE d.user_id = u.user_id)")
    elif flt == "new7":
        conds.append("u.joined_date >= ?"); args.append(_s(_now_utc() - timedelta(days=7)))
    elif flt == "inactive":
        conds.append("NOT EXISTS (SELECT 1 FROM downloads d WHERE d.user_id = u.user_id AND d.date >= ?) AND u.joined_date < ?")
        args += [_s(_now_utc() - timedelta(days=30)), _s(_now_utc() - timedelta(days=7))]
    where = ("WHERE " + " AND ".join(conds)) if conds else ""
    sort_ = data.get("sort")
    order = "7 DESC, u.joined_date DESC" if sort_ == "dl" else "u.joined_date ASC" if sort_ == "old" else "u.joined_date DESC"
    total = None
    if offset == 0:
        cur.execute("SELECT COUNT(*) FROM users u LEFT JOIN vip v ON v.user_id = u.user_id "
                    f"LEFT JOIN banned b ON b.user_id = u.user_id {where}", args)
        total = cur.fetchone()[0]
    cur.execute(
        "SELECT u.user_id, u.username, u.full_name, u.joined_date, v.until, (b.user_id IS NOT NULL), "
        "(SELECT COUNT(*) FROM downloads d WHERE d.user_id = u.user_id), COALESCE(u.is_premium, 0) "
        "FROM users u LEFT JOIN vip v ON v.user_id = u.user_id LEFT JOIN banned b ON b.user_id = u.user_id "
        f"{where} ORDER BY {order} LIMIT 21 OFFSET ?", args + [offset])
    rows = cur.fetchall()
    now_s = _s(_now_utc())
    items = [{"id": r[0], "username": r[1] or "", "name": r[2] or "", "joined": (r[3] or "")[:16],
              "vip_until": r[4], "vip": bool(r[4] and r[4] > now_s), "banned": bool(r[5]), "downloads": r[6],
              "premium": bool(r[7])}
             for r in rows[:20]]
    return {"items": items, "more": len(rows) > 20, "total": total}


async def r_user(G, uid, data):
    cur = G["conn"].cursor()
    t = _int(data.get("id"), 1, 10 ** 13, "ID")
    u = _user_row(cur, t)
    if not u:
        raise ApiError("Foydalanuvchi topilmadi", 404)
    cur.execute("SELECT until FROM vip WHERE user_id = ?", (t,))
    v = cur.fetchone()
    cur.execute("SELECT 1 FROM banned WHERE user_id = ?", (t,))
    banned = cur.fetchone() is not None
    cur.execute("SELECT COUNT(*) FROM downloads WHERE user_id = ?", (t,))
    dl = cur.fetchone()[0]
    cur.execute("SELECT days, COALESCE(uzs, 0), COALESCE(stars, 0), COALESCE(method, ''), date FROM payments "
                "WHERE user_id = ? ORDER BY id DESC LIMIT 10", (t,))
    pays = [{"days": r[0], "uzs": r[1], "stars": r[2], "method": r[3], "date": (r[4] or "")[:16]} for r in cur.fetchall()]
    cur.execute("SELECT MAX(date) FROM downloads WHERE user_id = ?", (t,))
    last_dl = (cur.fetchone()[0] or "")[:16]
    try:
        cur.execute("SELECT is_premium FROM users WHERE user_id = ?", (t,))
        pr = cur.fetchone()[0]
    except Exception:
        pr = None
    return {"id": t, "username": u[0] or "", "name": u[1] or "", "joined": (u[2] or "")[:16],
            "vip_until": v[0] if v else None, "vip": bool(v and v[0] > _s(_now_utc())), "banned": banned,
            "downloads": dl, "payments": pays, "is_admin": G["is_admin"](t), "last_dl": last_dl,
            "premium": None if pr is None else bool(pr)}


async def r_user_ban(G, uid, data):
    t = _int(data.get("id"), 1, 10 ** 13, "ID")
    ban = bool(data.get("ban"))
    if G["is_admin"](t):
        raise ApiError("Adminni ban qilib bo'lmaydi")
    cur = G["conn"].cursor()
    if ban:
        cur.execute("INSERT OR IGNORE INTO banned (user_id) VALUES (?)", (t,))
    else:
        cur.execute("DELETE FROM banned WHERE user_id = ?", (t,))
    G["conn"].commit()
    return {"ok": True, "banned": ban}


async def r_user_vip(G, uid, data):
    t = _int(data.get("id"), 1, 10 ** 13, "ID")
    cur = G["conn"].cursor()
    if data.get("remove"):
        cur.execute("DELETE FROM vip WHERE user_id = ?", (t,))
        G["conn"].commit()
        return {"ok": True, "vip": False}
    days = _int(data.get("days"), 1, 3650, "Kun")
    until = G["grant_vip"](t, days)
    try:
        await G["bot"].send_message(t, f"👑 <b>Sizga {days} kun VIP berildi!</b>", parse_mode="HTML")
    except Exception:
        pass
    return {"ok": True, "vip": True, "until": _s(until)}


async def r_games(G, uid, data):
    cur = G["conn"].cursor()
    order = G.get("GAME_ORDER") or "ORDER BY id DESC"
    cur.execute("SELECT id, name, COALESCE(vip, 0), added_date, "
                f"(SELECT COUNT(*) FROM downloads d WHERE d.game_id = games.id), COALESCE(kind, 'game') FROM games {order}")
    return {"items": [{"id": r[0], "name": ("📱 " if r[5] == "app" else "") + _clean(G, r[1]), "vip": bool(r[2]), "added": (r[3] or "")[:10],
                       "downloads": r[4]} for r in cur.fetchall()]}


async def r_game_vip(G, uid, data):
    gid = _int(data.get("id"), 1, 10 ** 12, "ID")
    cur = G["conn"].cursor()
    cur.execute("UPDATE games SET vip = ? WHERE id = ?", (1 if data.get("vip") else 0, gid))
    G["conn"].commit()
    return {"ok": True}


async def r_game_move(G, uid, data):
    gid = _int(data.get("id"), 1, 10 ** 12, "ID")
    mode = str(data.get("mode") or "")
    if mode not in ("u", "d", "t"):
        raise ApiError("Noto'g'ri amal")
    G["_game_move"](gid, mode)
    return {"ok": True}


async def r_game_delete(G, uid, data):
    gid = _int(data.get("id"), 1, 10 ** 12, "ID")
    cur = G["conn"].cursor()
    cur.execute("DELETE FROM games WHERE id = ?", (gid,))
    G["conn"].commit()
    return {"ok": True}


async def r_settings(G, uid, data):
    flag, get = G["flag"], G["get_setting"]
    hidden = set(G.get("HIDDEN_FEATURES") or ())
    feats = [{"key": short, "title": t, "on": flag(k)} for short, (k, t, _m) in G["FEATURES"].items() if short not in hidden]
    feats.append({"key": "maint", "title": "Texnik ishlar (bot yopiq)", "on": flag("f_maint")})
    vals = [{"key": k, "q": q, "min": lo, "max": hi, "value": get(k)} for k, (q, lo, hi, _b) in G["SETVAL"].items()]
    cur = G["conn"].cursor()
    cur.execute("SELECT id, days, stars, COALESCE(uzs, 0) FROM vip_plans ORDER BY days")
    plans = [{"id": r[0], "days": r[1], "stars": r[2], "uzs": r[3]} for r in cur.fetchall()]
    pct = G["disc_pct"]()
    disc = {"pct": pct, "until": G["disc_until_str"]() if pct else ""}
    return {"features": feats, "values": vals, "plans": plans, "discount": disc,
            "pay_card": get("pay_card"), "pay_card_owner": get("pay_card_owner"),
            "autopay": bool(G["pay_listener_on"]())}


async def r_toggle(G, uid, data):
    short = str(data.get("key") or "")
    flag, set_setting = G["flag"], G["set_setting"]
    if short == "maint":
        key = "f_maint"
    elif short in G["FEATURES"]:
        key = G["FEATURES"][short][0]
    else:
        raise ApiError("Noma'lum sozlama")
    if short == "vip" and not flag(key):
        cur = G["conn"].cursor()
        cur.execute("SELECT COUNT(*) FROM vip_plans")
        if not cur.fetchone()[0]:
            raise ApiError("Avval VIP tarif qo'shing")
    set_setting(key, "0" if flag(key) else "1")
    return {"ok": True, "on": flag(key)}


async def r_set_value(G, uid, data):
    key = str(data.get("key") or "")
    if key in G["SETVAL"]:
        _q, lo, hi, _b = G["SETVAL"][key]
        G["set_setting"](key, _int(data.get("value"), lo, hi))
        return {"ok": True}
    if key == "pay_card":
        v = re.sub(r"\s+", " ", str(data.get("value") or "")).strip()
        if v and not re.fullmatch(r"[0-9 ]{12,23}", v):
            raise ApiError("Karta raqami faqat raqamlardan iborat bo'lsin")
        G["set_setting"](key, v)
        return {"ok": True}
    if key == "pay_card_owner":
        G["set_setting"](key, str(data.get("value") or "").strip()[:60])
        return {"ok": True}
    raise ApiError("Noma'lum sozlama")


async def r_btns(G, uid, data):
    return {"items": [{"key": k, "title": t, "value": G["btn"](k), "default": G["BTN_DEFAULT"][k]}
                      for k, t in G["_BTN_TITLES"].items()]}


async def r_btn_set(G, uid, data):
    k = str(data.get("key") or "")
    if k not in G["_BTN_TITLES"]:
        raise ApiError("Noma'lum tugma")
    t = str(data.get("value") or "").strip()
    if not t:                                       # bo'sh = asl nomga qaytarish
        G["set_setting"]("btn_" + k, "")
        return {"ok": True, "value": G["BTN_DEFAULT"][k]}
    if len(t) > 24 or "\n" in t or t.startswith("/"):
        raise ApiError("Yozuv 1–24 belgi, bir qator va «/» bilan boshlanmasin")
    taken = {G["btn"](x) for x in G["_BTN_TITLES"] if x != k} | {G.get("BTN_NEWS", ""), "Admin Panel"}
    cur = G["conn"].cursor()
    cur.execute("SELECT name FROM games")
    taken |= {_clean(G, n[0]) for n in cur.fetchall()}
    if t in taken:
        raise ApiError("Bu nom boshqa tugma yoki o'yin nomi bilan bir xil")
    G["set_setting"]("btn_" + k, t)
    return {"ok": True, "value": t}


async def r_plan_add(G, uid, data):
    d = _int(data.get("days"), 1, 3650, "Kun")
    s = _int(data.get("stars", 0) or 0, 0, 100000, "Stars")
    u = _int(data.get("uzs", 0) or 0, 0, 100000000, "So'm")
    if s == 0 and u == 0:
        raise ApiError("Kamida bitta narx kiriting (stars yoki so'm)")
    cur = G["conn"].cursor()
    cur.execute("INSERT INTO vip_plans (days, stars, uzs) VALUES (?, ?, ?)", (d, s, u))
    G["conn"].commit()
    return {"ok": True}


async def r_plan_del(G, uid, data):
    pid = _int(data.get("id"), 1, 10 ** 12, "ID")
    cur = G["conn"].cursor()
    cur.execute("DELETE FROM vip_plans WHERE id = ?", (pid,))
    G["conn"].commit()
    return {"ok": True}


async def r_disc_start(G, uid, data):
    pct = _int(data.get("pct"), 5, 90, "Foiz")
    hours = _int(data.get("hours"), 1, 168, "Soat")
    G["set_setting"]("disc_pct", pct)
    G["set_setting"]("disc_until", int(time.time()) + hours * 3600)
    res = await G["post_discount"]()
    return {"ok": True, "post": res}


async def r_disc_stop(G, uid, data):
    await G["end_discount"](notify=False)
    return {"ok": True}


async def r_admins(G, uid, data):
    cur = G["conn"].cursor()
    out = []
    for a in G["get_all_admins"]():
        u = _user_row(cur, a)
        out.append({"id": a, "username": (u[0] if u else "") or "", "name": (u[1] if u else "") or "",
                    "perms": G["get_perms"](a)})
    return {"items": out, "perm_names": G["PERMS"], "owner": G["ADMIN_ID"]}


async def r_admin_add(G, uid, data):
    t = _int(data.get("id"), 1, 10 ** 13, "ID")
    if t == G["ADMIN_ID"]:
        raise ApiError("Bu siz — ega")
    cur = G["conn"].cursor()
    cur.execute("SELECT 1 FROM admins WHERE user_id = ?", (t,))
    if cur.fetchone():
        raise ApiError("Bu allaqachon admin")
    cur.execute("INSERT INTO admins (user_id, added_by) VALUES (?, ?)", (t, G["ADMIN_ID"]))
    G["conn"].commit()
    return {"ok": True}


async def r_admin_del(G, uid, data):
    t = _int(data.get("id"), 1, 10 ** 13, "ID")
    cur = G["conn"].cursor()
    cur.execute("DELETE FROM admins WHERE user_id = ?", (t,))
    G["conn"].commit()
    return {"ok": True}


async def r_admin_perms(G, uid, data):
    t = _int(data.get("id"), 1, 10 ** 13, "ID")
    perms = [p for p in (data.get("perms") or []) if p in G["PERMS"]]
    cur = G["conn"].cursor()
    cur.execute("SELECT 1 FROM admins WHERE user_id = ?", (t,))
    if not cur.fetchone():
        raise ApiError("Admin topilmadi", 404)
    cur.execute("UPDATE admins SET perms = ? WHERE user_id = ?", (",".join(perms), t))
    G["conn"].commit()
    return {"ok": True}


async def r_pays(G, uid, data):
    cur = G["conn"].cursor()
    cur.execute("SELECT p.user_id, COALESCE(u.full_name, ''), COALESCE(u.username, ''), p.days, COALESCE(p.uzs, 0), "
                "COALESCE(p.stars, 0), COALESCE(p.method, ''), p.date FROM payments p "
                "LEFT JOIN users u ON u.user_id = p.user_id ORDER BY p.id DESC LIMIT 40")
    items = [{"id": r[0], "name": r[1], "username": r[2], "days": r[3], "uzs": r[4], "stars": r[5],
              "method": r[6], "date": (r[7] or "")[:16]} for r in cur.fetchall()]
    cur.execute("SELECT COUNT(*) FROM pay_requests WHERE status = 'pending'")
    return {"items": items, "pending": cur.fetchone()[0]}


# ---------- cheklar ----------
async def r_checks(G, uid, data):
    cur = G["conn"].cursor()
    cur.execute("SELECT r.id, r.status, r.user_id, r.days, COALESCE(r.uzs, 0), r.date, COALESCE(u.full_name, ''), "
                "COALESCE(u.username, ''), COALESCE(r.is_photo, 1) FROM pay_requests r "
                "LEFT JOIN users u ON u.user_id = r.user_id ORDER BY (r.status = 'pending') DESC, r.id DESC LIMIT 30")
    rows = cur.fetchall()
    items = []
    for r in rows:
        dup = None
        try:
            cur.execute("SELECT b.id FROM pay_requests a JOIN pay_requests b ON b.fhash = a.fhash AND b.id < a.id "
                        "WHERE a.id = ? AND a.fhash IS NOT NULL ORDER BY b.id DESC LIMIT 1", (r[0],))
            d = cur.fetchone()
            dup = d[0] if d else None
        except Exception:
            pass
        items.append({"id": r[0], "status": r[1], "uid": r[2], "days": r[3], "uzs": r[4], "date": (r[5] or "")[:16],
                      "name": r[6], "username": r[7], "photo": bool(r[8]), "dup": dup})
    return {"items": items}


async def r_check_img(G, uid, data):
    rid = _int(data.get("id"), 1, 10 ** 12, "ID")
    cur = G["conn"].cursor()
    cur.execute("SELECT file_id, COALESCE(is_photo, 1) FROM pay_requests WHERE id = ?", (rid,))
    r = cur.fetchone()
    if not r:
        raise ApiError("Chek topilmadi", 404)
    if not r[1]:
        raise ApiError("Bu chek rasm emas (fayl) — botdan oching")
    buf = io.BytesIO()
    try:
        await G["bot"].download(r[0], destination=buf)
    except Exception:
        raise ApiError("Chekni yuklab bo'lmadi")
    b = buf.getvalue()
    ctype = "image/png" if b[:4] == b"\x89PNG" else "image/jpeg" if b[:2] == b"\xff\xd8" else "application/octet-stream"
    return (b, ctype)


async def r_check_decide(G, uid, data):
    rid = _int(data.get("id"), 1, 10 ** 12, "ID")
    ok = bool(data.get("ok"))
    cur = G["conn"].cursor()
    cur.execute("SELECT user_id, days, COALESCE(uzs, 0), status FROM pay_requests WHERE id = ?", (rid,))
    r = cur.fetchone()
    if not r:
        raise ApiError("Chek topilmadi", 404)
    if r[3] != "pending":
        raise ApiError("Bu chek allaqachon ko'rib chiqilgan")
    t, days, uzs, _ = r
    cur.execute("UPDATE pay_requests SET status = ? WHERE id = ?", ("approved" if ok else "rejected", rid))
    until = None
    if ok:
        until = G["grant_vip"](t, days)
        cur.execute("INSERT INTO payments (user_id, stars, days, charge_id, uzs, method) VALUES (?, 0, ?, ?, ?, 'card_check')",
                    (t, days, f"chk_{rid}", uzs))
    G["conn"].commit()
    try:
        if ok:
            await G["bot"].send_message(t, f"✅ To'lov tasdiqlandi!\n👑 VIP <b>{until:%d.%m.%Y %H:%M}</b> gacha faol.", parse_mode="HTML")
        else:
            await G["bot"].send_message(t, "❌ To'lov cheki rad etildi. Muammo bo'lsa admin bilan bog'laning.")
    except Exception:
        pass
    return {"ok": True, "approved": ok}


# ---------- ommaviy xabar ----------
JOBS = {}


def _audience_ids(G, aud):
    cur = G["conn"].cursor()
    now_s = _s(_now_utc())
    base = "SELECT u.user_id FROM users u WHERE u.user_id NOT IN (SELECT user_id FROM banned)"
    if aud == "vip":
        base += " AND u.user_id IN (SELECT user_id FROM vip WHERE until > ?)"
        cur.execute(base, (now_s,))
    elif aud == "nonvip":
        base += " AND u.user_id NOT IN (SELECT user_id FROM vip WHERE until > ?)"
        cur.execute(base, (now_s,))
    elif aud == "premium":
        cur.execute(base + " AND u.is_premium = 1")
    elif aud == "active7":
        cur.execute(base + " AND u.user_id IN (SELECT user_id FROM downloads WHERE date >= ?)", (_s(_now_utc() - timedelta(days=7)),))
    elif aud == "inactive30":
        cur.execute(base + " AND u.user_id NOT IN (SELECT user_id FROM downloads WHERE date >= ?) AND u.joined_date < ?",
                    (_s(_now_utc() - timedelta(days=30)), _s(_now_utc() - timedelta(days=7))))
    else:
        cur.execute(base)
    return [r[0] for r in cur.fetchall()]


def _markup(G, btn_text, btn_url):
    btn_text, btn_url = (btn_text or "").strip(), (btn_url or "").strip()
    if not btn_text and not btn_url:
        return None
    if not btn_text or not re.match(r"^(https?://|tg://)", btn_url):
        raise ApiError("Tugma uchun matn va https:// bilan boshlanuvchi havola kerak")
    return G["InlineKeyboardMarkup"](inline_keyboard=[[G["InlineKeyboardButton"](text=btn_text[:60], url=btn_url)]])


async def _run_job(G, jid, ids, text, markup):
    job = JOBS[jid]
    for i, t in enumerate(ids, 1):
        for attempt in (1, 2):
            try:
                await G["bot"].send_message(t, text, parse_mode="HTML", reply_markup=markup, disable_web_page_preview=True)
                job["sent"] += 1
                break
            except Exception as e:
                ra = getattr(e, "retry_after", None)
                if ra and attempt == 1:
                    await asyncio.sleep(min(int(ra) + 1, 30))
                    continue
                low = str(e).lower()
                if "blocked" in low or "kicked" in low or "deactivated" in low or "not found" in low:
                    job["blocked"] += 1
                    try:
                        G["conn"].execute("INSERT OR IGNORE INTO blocked_users (user_id) VALUES (?)", (t,))
                        G["conn"].commit()
                    except Exception:
                        pass
                else:
                    job["failed"] += 1
                break
        job["done_n"] = i
        await asyncio.sleep(0.05)
    job["finished"] = True


async def r_broadcast(G, uid, data):
    text = str(data.get("text") or "").strip()
    if not text:
        raise ApiError("Xabar matnini yozing")
    if len(text) > 3800:
        raise ApiError("Matn juda uzun (3800 belgigacha)")
    markup = _markup(G, data.get("btn_text"), data.get("btn_url"))
    if data.get("test"):
        try:
            await G["bot"].send_message(uid, text, parse_mode="HTML", reply_markup=markup, disable_web_page_preview=True)
        except Exception as e:
            raise ApiError("Telegram xabarni qabul qilmadi: " + str(e)[:150])
        return {"ok": True, "test": True}
    if any(not j["finished"] for j in JOBS.values()):
        raise ApiError("Boshqa yuborish hali davom etmoqda")
    try:
        cur = G["conn"].cursor()
        cur.execute("SELECT COUNT(*) FROM bcast WHERE status = 'running'")
        if cur.fetchone()[0]:
            raise ApiError("Botdagi ommaviy xabar hali yuborilmoqda")
    except ApiError:
        raise
    except Exception:
        pass
    aud = str(data.get("audience") or "all")
    ids = _audience_ids(G, aud if aud in ("all", "vip", "nonvip", "premium", "active7", "inactive30") else "all")
    if not ids:
        raise ApiError("Qabul qiluvchi topilmadi")
    jid = str(int(time.time() * 1000))
    JOBS[jid] = {"total": len(ids), "done_n": 0, "sent": 0, "blocked": 0, "failed": 0, "finished": False}
    for old in sorted(JOBS)[:-5]:
        JOBS.pop(old, None)
    asyncio.get_running_loop().create_task(_run_job(G, jid, ids, text, markup))
    return {"ok": True, "job": jid, "total": len(ids)}


async def r_broadcast_status(G, uid, data):
    j = JOBS.get(str(data.get("job")))
    if not j:
        raise ApiError("Topilmadi", 404)
    return dict(j)


# ---------- o'yinni tahrirlash ----------
async def r_game_get(G, uid, data):
    gid = _int(data.get("id"), 1, 10 ** 12, "ID")
    cur = G["conn"].cursor()
    cur.execute("SELECT name, COALESCE(description, ''), COALESCE(vip, 0), added_date, COALESCE(photo_id, ''), "
                "COALESCE(file_type, 'document') FROM games WHERE id = ?", (gid,))
    r = cur.fetchone()
    if not r:
        raise ApiError("O'yin topilmadi", 404)
    q1 = lambda sql, *a: (cur.execute(sql, a), cur.fetchone())[1][0]
    now = _now_utc()
    return {"id": gid, "name": r[0], "description": r[1], "vip": bool(r[2]), "added": (r[3] or "")[:10],
            "has_photo": bool(r[4]), "ftype": r[5],
            "dl_total": q1("SELECT COUNT(*) FROM downloads WHERE game_id = ?", gid),
            "dl_7": q1("SELECT COUNT(*) FROM downloads WHERE game_id = ? AND date >= ?", gid, _s(now - timedelta(days=7))),
            "dl_30": q1("SELECT COUNT(*) FROM downloads WHERE game_id = ? AND date >= ?", gid, _s(now - timedelta(days=30))),
            "last_dl": (q1("SELECT MAX(date) FROM downloads WHERE game_id = ?", gid) or "")[:16]}


async def r_game_edit(G, uid, data):
    gid = _int(data.get("id"), 1, 10 ** 12, "ID")
    name = str(data.get("name") or "").strip()
    desc = str(data.get("description") or "").strip()
    if not name or len(name) > 120:
        raise ApiError("Nom 1–120 belgi bo'lsin")
    if len(desc) > 800:
        raise ApiError("Tavsif 800 belgidan oshmasin")
    cur = G["conn"].cursor()
    cur.execute("UPDATE games SET name = ?, description = ? WHERE id = ?", (name, desc, gid))
    if cur.rowcount == 0:
        raise ApiError("O'yin topilmadi", 404)
    G["conn"].commit()
    return {"ok": True}


# ---------- odamga shaxsiy xabar ----------
async def r_user_msg(G, uid, data):
    t = _int(data.get("id"), 1, 10 ** 13, "ID")
    text = str(data.get("text") or "").strip()
    if not text:
        raise ApiError("Xabar matnini yozing")
    if len(text) > 3800:
        raise ApiError("Matn juda uzun (3800 belgigacha)")
    if not _user_row(G["conn"].cursor(), t):
        raise ApiError("Foydalanuvchi topilmadi", 404)
    markup = _markup(G, data.get("btn_text"), data.get("btn_url"))
    try:
        await G["bot"].send_message(t, text, parse_mode="HTML", reply_markup=markup, disable_web_page_preview=True)
    except Exception as e:
        low = str(e).lower()
        if "blocked" in low or "deactivated" in low or "kicked" in low:
            raise ApiError("Foydalanuvchi botni bloklagan")
        raise ApiError("Yuborib bo'lmadi: " + str(e)[:120])
    return {"ok": True}


# ---------- o'yinni sinash uchun adminga yuborish ----------
async def r_game_send(G, uid, data):
    gid = _int(data.get("id"), 1, 10 ** 12, "ID")
    cur = G["conn"].cursor()
    cur.execute("SELECT name, apk_id, COALESCE(file_type, 'document') FROM games WHERE id = ?", (gid,))
    r = cur.fetchone()
    if not r:
        raise ApiError("O'yin topilmadi", 404)
    cap = f"🎮 <b>{G['clean_html'](r[0])}</b> — sinov nusxasi"
    try:
        if r[2] == "video":
            await G["bot"].send_video(uid, r[1], caption=cap, parse_mode="HTML")
        elif r[2] == "audio":
            await G["bot"].send_audio(uid, r[1], caption=cap, parse_mode="HTML")
        else:
            await G["bot"].send_document(uid, r[1], caption=cap, parse_mode="HTML")
    except Exception as e:
        raise ApiError("Faylni yuborib bo'lmadi: " + str(e)[:120])
    return {"ok": True}


# ---------- rejalashtirilgan reklama ----------
_AUDS = ("all", "vip", "nonvip", "premium", "active7", "inactive30")


def _parse_local(v):
    try:
        dt = datetime.strptime(str(v or "").strip().replace("T", " ")[:16], "%Y-%m-%d %H:%M")
    except Exception:
        raise ApiError("Vaqt noto'g'ri (YYYY-MM-DD HH:MM)")
    return dt - TK


async def r_bc_sched_add(G, uid, data):
    text = str(data.get("text") or "").strip()
    if not text:
        raise ApiError("Xabar matnini yozing")
    if len(text) > 3800:
        raise ApiError("Matn juda uzun (3800 belgigacha)")
    aud = str(data.get("audience") or "all")
    if aud not in _AUDS:
        aud = "all"
    _markup(G, data.get("btn_text"), data.get("btn_url"))          # tekshiruv (xato bo'lsa ApiError)
    run = _parse_local(data.get("when"))
    now = _now_utc()
    if run < now + timedelta(seconds=30):
        raise ApiError("Vaqt kelajakda bo'lishi kerak")
    if run > now + timedelta(days=60):
        raise ApiError("Eng ko'pi bilan 60 kun oldindan rejalashtiriladi")
    cur = G["conn"].cursor()
    cur.execute("SELECT COUNT(*) FROM bcast_sched WHERE status = 'pending'")
    if cur.fetchone()[0] >= 20:
        raise ApiError("Kutilayotgan reklamalar 20 tadan oshmasin")
    cur.execute("INSERT INTO bcast_sched (text, audience, btn_text, btn_url, run_at, status, created_by) "
                "VALUES (?, ?, ?, ?, ?, 'pending', ?)",
                (text, aud, (data.get("btn_text") or "").strip(), (data.get("btn_url") or "").strip(), _s(run), uid))
    G["conn"].commit()
    return {"ok": True, "id": cur.lastrowid, "count": len(_audience_ids(G, aud))}


async def r_bc_sched_list(G, uid, data):
    cur = G["conn"].cursor()
    cur.execute("SELECT id, text, audience, run_at, status, total, sent, blocked, failed FROM bcast_sched "
                "ORDER BY CASE status WHEN 'pending' THEN 0 WHEN 'running' THEN 1 ELSE 2 END, run_at DESC LIMIT 30")
    items = []
    for r in cur.fetchall():
        try:
            when = (datetime.strptime(r[3], "%Y-%m-%d %H:%M:%S") + TK).strftime("%d.%m.%Y %H:%M")
        except Exception:
            when = r[3] or ""
        items.append({"id": r[0], "text": re.sub(r"<[^>]+>", "", r[1] or "")[:90], "audience": r[2], "when": when,
                      "status": r[4], "total": r[5], "sent": r[6], "blocked": r[7], "failed": r[8]})
    return {"items": items}


async def r_bc_sched_cancel(G, uid, data):
    sid = _int(data.get("id"), 1, 10 ** 12, "ID")
    cur = G["conn"].cursor()
    cur.execute("UPDATE bcast_sched SET status = 'cancelled' WHERE id = ? AND status = 'pending'", (sid,))
    G["conn"].commit()
    if cur.rowcount == 0:
        raise ApiError("Bekor qilib bo'lmadi (allaqachon yuborilgan yoki o'chirilgan)")
    return {"ok": True}


async def _run_sched(G, r):
    sid, text, aud, bt, bu = r
    ids = _audience_ids(G, aud)
    try:
        markup = _markup(G, bt, bu)
    except ApiError:
        markup = None
    jid = "s" + str(int(time.time() * 1000))
    JOBS[jid] = {"total": len(ids), "done_n": 0, "sent": 0, "blocked": 0, "failed": 0, "finished": not ids}
    for old in sorted(JOBS)[:-5]:
        JOBS.pop(old, None)
    if ids:
        await _run_job(G, jid, ids, text, markup)
    j = JOBS.get(jid) or {"sent": 0, "blocked": 0, "failed": 0}
    cur = G["conn"].cursor()
    cur.execute("UPDATE bcast_sched SET status = 'done', total = ?, sent = ?, blocked = ?, failed = ?, finished_at = ? WHERE id = ?",
                (len(ids), j["sent"], j["blocked"], j["failed"], _s(_now_utc()), sid))
    G["conn"].commit()
    try:
        await G["bot"].send_message(G["ADMIN_ID"], f"📣 Rejalashtirilgan reklama #{sid} yuborildi\n"
                                    f"✔ {j['sent']} · 🚫 {j['blocked']} · ❌ {j['failed']} (jami {len(ids)})")
    except Exception:
        pass


async def sched_loop(G):
    """Vaqti kelgan rejalashtirilgan reklamalarni yuboradi (har 20 soniyada tekshiradi)."""
    try:
        G["conn"].execute("UPDATE bcast_sched SET status = 'interrupted' WHERE status = 'running'")
        G["conn"].commit()
    except Exception:
        pass
    await asyncio.sleep(10)
    while True:
        try:
            cur = G["conn"].cursor()
            busy = any(not j["finished"] for j in JOBS.values())
            cur.execute("SELECT 1 FROM bcast WHERE status = 'running'")
            busy = busy or cur.fetchone() is not None
            if not busy:
                cur.execute("SELECT id, text, audience, btn_text, btn_url FROM bcast_sched "
                            "WHERE status = 'pending' AND run_at <= ? ORDER BY run_at LIMIT 1", (_s(_now_utc()),))
                r = cur.fetchone()
                if r:
                    cur.execute("UPDATE bcast_sched SET status = 'running' WHERE id = ? AND status = 'pending'", (r[0],))
                    G["conn"].commit()
                    if cur.rowcount:
                        await _run_sched(G, r)
        except Exception as e:
            print(f"❌ Reklama rejalashtiruvchisi xatosi: {e}")
        await asyncio.sleep(20)


# ---------- eksport (CSV adminga botdan fayl bo'lib keladi) ----------
async def r_export(G, uid, data):
    what = str(data.get("what") or "")
    cur = G["conn"].cursor()
    out = io.StringIO()
    w = csv.writer(out)
    if what == "users":
        w.writerow(["id", "username", "ism", "qo'shilgan", "vip_gacha", "ban", "yuklashlar"])
        cur.execute("SELECT u.user_id, u.username, u.full_name, u.joined_date, v.until, (b.user_id IS NOT NULL), "
                    "(SELECT COUNT(*) FROM downloads d WHERE d.user_id = u.user_id) FROM users u "
                    "LEFT JOIN vip v ON v.user_id = u.user_id LEFT JOIN banned b ON b.user_id = u.user_id ORDER BY u.joined_date")
    elif what == "payments":
        w.writerow(["id", "user_id", "kun", "som", "stars", "usul", "sana"])
        cur.execute("SELECT id, user_id, days, COALESCE(uzs, 0), COALESCE(stars, 0), COALESCE(method, ''), date FROM payments ORDER BY id")
    elif what == "games":
        w.writerow(["id", "nom", "vip", "qo'shilgan", "yuklashlar"])
        cur.execute("SELECT id, name, COALESCE(vip, 0), added_date, (SELECT COUNT(*) FROM downloads d WHERE d.game_id = games.id) FROM games ORDER BY id")
    else:
        raise ApiError("Noma'lum eksport turi")
    rows = cur.fetchall()
    w.writerows(rows)
    data_b = out.getvalue().encode("utf-8-sig")
    fname = f"{what}_{(_now_utc() + TK):%Y%m%d_%H%M}.csv"
    try:
        await G["bot"].send_document(uid, G["BufferedInputFile"](data_b, filename=fname), caption=f"📄 {what}: {len(rows)} ta qator")
    except Exception as e:
        raise ApiError("Faylni yuborib bo'lmadi: " + str(e)[:120])
    return {"ok": True, "rows": len(rows)}


# ---------- amallar jurnali (botdagi "Amallar jurnali" bilan bir xil jadval) ----------
LABELS = {
    "user_ban": "Ban o'zgartirildi", "user_vip": "VIP berildi/olindi", "game_vip": "O'yin VIP belgisi", "game_delete": "O'yin o'chirildi",
    "game_edit": "O'yin tahrirlandi", "game_move": "O'yin tartibi", "toggle": "Imkoniyat almashtirildi", "set_value": "Qiymat o'zgartirildi",
    "plan_add": "VIP tarif qo'shildi", "plan_del": "VIP tarif o'chirildi", "disc_start": "Chegirma yoqildi", "disc_stop": "Chegirma o'chirildi",
    "admin_add": "Admin qo'shildi", "admin_del": "Admin o'chirildi", "admin_perms": "Admin huquqi", "check_decide": "Chek ko'rib chiqildi",
    "broadcast": "Ommaviy xabar", "export": "Eksport", "btn_set": "Tugma nomi", "backup_now": "Zaxira olindi",
    "user_msg": "Odamga xabar", "bc_sched_add": "Reklama rejalashtirildi", "bc_sched_cancel": "Reklama bekor qilindi",
    "game_send": "O'yin sinash uchun yuborildi",
}


def _log(G, uid, route, data):
    try:
        d = {k: v for k, v in (data or {}).items() if k not in ("text", "description", "btn_url", "btn_text", "value")
             or (k == "value" and data.get("key") not in ("pay_card", "pay_card_owner"))}
        base = route.split(":")[0]
        G["log_admin"](uid, "Web App: " + LABELS.get(base, base) + (" (sinov)" if route.endswith(":test") else ""),
                       json.dumps(d, ensure_ascii=False))
    except Exception:
        pass


async def r_log(G, uid, data):
    cur = G["conn"].cursor()
    cur.execute("SELECT l.ts, l.admin_id, COALESCE(u.full_name, ''), l.action, COALESCE(l.detail, '') FROM admin_log l "
                "LEFT JOIN users u ON u.user_id = l.admin_id ORDER BY l.id DESC LIMIT 80")
    return {"items": [{"ts": (datetime.strptime(r[0], "%Y-%m-%d %H:%M:%S") + TK).strftime("%d.%m %H:%M") if r[0] else "",
                       "admin": r[2] or str(r[1]), "action": r[3], "detail": r[4]} for r in cur.fetchall()]}


# ---------- tizim holati va zaxira ----------
async def r_health(G, uid, data):
    t0 = time.time()
    try:
        await G["bot"].get_me()
        ping = int((time.time() - t0) * 1000)
    except Exception:
        ping = None
    try:
        db_mb = round(os.path.getsize("games.db") / 1048576, 2)
    except OSError:
        db_mb = None
    try:
        last = float(G["get_setting"]("last_backup") or 0)
    except Exception:
        last = 0
    cur = G["conn"].cursor()
    cur.execute("SELECT COUNT(*) FROM pay_requests WHERE status = 'pending'")
    pend = cur.fetchone()[0]
    return {"ping": ping, "db_mb": db_mb, "uptime_h": round((time.time() - START) / 3600, 1),
            "autopay": bool(G["pay_listener_on"]()), "backup_on": G["flag"]("f_backup"),
            "last_backup": (datetime.utcfromtimestamp(last) + TK).strftime("%d.%m.%Y %H:%M") if last else "",
            "pending": pend, "maint": G["flag"]("f_maint")}


async def r_backup_now(G, uid, data):
    try:
        await G["do_backup"](manual=True)
    except Exception as e:
        raise ApiError("Zaxirani yuborib bo'lmadi: " + str(e)[:120])
    return {"ok": True}


MUTATING = {"user_ban", "user_vip", "game_vip", "game_delete", "game_edit", "game_move", "toggle", "set_value", "plan_add", "plan_del",
            "disc_start", "disc_stop", "admin_add", "admin_del", "admin_perms", "check_decide", "broadcast", "export",
            "btn_set", "backup_now", "user_msg", "bc_sched_add", "bc_sched_cancel", "game_send"}


OWNER_ROUTES = {
    "dashboard": r_dashboard, "users": r_users, "user": r_user, "user_ban": r_user_ban, "user_vip": r_user_vip,
    "game_vip": r_game_vip, "settings": r_settings, "toggle": r_toggle, "set_value": r_set_value,
    "plan_add": r_plan_add, "plan_del": r_plan_del, "disc_start": r_disc_start, "disc_stop": r_disc_stop,
    "admins": r_admins, "admin_add": r_admin_add, "admin_del": r_admin_del, "admin_perms": r_admin_perms,
    "pays": r_pays, "checks": r_checks, "check_img": r_check_img, "check_decide": r_check_decide,
    "broadcast": r_broadcast, "broadcast_status": r_broadcast_status, "export": r_export, "log": r_log,
    "game_move": r_game_move, "btns": r_btns, "btn_set": r_btn_set, "health": r_health, "backup_now": r_backup_now,
    "user_msg": r_user_msg, "bc_sched_add": r_bc_sched_add, "bc_sched_list": r_bc_sched_list, "bc_sched_cancel": r_bc_sched_cancel,
}
ANY_ADMIN = {"me": r_me, "games": r_games}
PERM_ROUTES = {"game_delete": ("del", r_game_delete), "game_get": ("add", r_game_get), "game_edit": ("add", r_game_edit),
               "game_send": ("add", r_game_send)}


async def admin_dispatch(G, route, uid, data):
    """Huquqni tekshirib, marshrutni bajaradi. Xatoda ApiError ko'taradi. Muvaffaqiyatli o'zgartirishlar jurnalga yoziladi."""
    if not G["is_admin"](uid):
        raise ApiError("Ruxsat yo'q", 403)
    if route in ANY_ADMIN:
        res = await ANY_ADMIN[route](G, uid, data)
    elif route in PERM_ROUTES:
        perm, fn = PERM_ROUTES[route]
        if not G["has_perm"](uid, perm):
            raise ApiError("Bu amal uchun huquqingiz yo'q", 403)
        res = await fn(G, uid, data)
    elif route in OWNER_ROUTES:
        if not G["is_owner"](uid):
            raise ApiError("Faqat ega uchun", 403)
        res = await OWNER_ROUTES[route](G, uid, data)
    else:
        raise ApiError("Topilmadi", 404)
    if route in MUTATING:
        _log(G, uid, route + (":test" if data.get("test") else ""), data)
    return res


# ---------- aiohttp serveri ----------
def build_page(raw: bytes, admin: bool) -> bytes:
    """index.html ichidan kerakli sahifani ajratib beradi. Brauzerdagi document.write ishlatilmaydi:
    u sekin internetda Telegram skriptini birinchi ochishda bloklab qo'yishi mumkin."""
    try:
        text = raw.decode("utf-8")
        name = "ADMIN_PAGE" if admin else "USER_PAGE"
        page = json.loads(re.search(rf'^const {name} = (".*");?\s*$', text, re.M).group(1))
        pe = text[text.index("function peInit()"):text.index("\nlet PAGE =")]
        head, sep, tail = page.rpartition("</body>")
        if not sep:
            return raw
        return f"{head}<script>({pe.strip()})();</script></body>{tail}".encode("utf-8")
    except Exception as e:
        print(f"⚠️ index.html ni ajratib bo'lmadi: {e}")
        return raw


def make_app(G):
    from aiohttp import web

    async def api(request):
        user = verify_init_data(request.headers.get("X-Init-Data", ""), G["BOT_TOKEN"])
        if not user:
            return web.json_response({"error": "Telegram ichidan oching"}, status=401)
        now = time.time()
        hits = [t for t in _RATE.get(int(user["id"]), []) if now - t < 60]
        if len(hits) >= 120:
            return web.json_response({"error": "Juda ko'p so'rov, bir daqiqa kuting"}, status=429)
        hits.append(now)
        _RATE[int(user["id"])] = hits
        try:
            data = await request.json() if request.can_read_body else {}
            if not isinstance(data, dict):
                data = {}
        except Exception:
            data = {}
        try:
            res = await admin_dispatch(G, request.match_info["name"], int(user["id"]), data)
            if isinstance(res, tuple):                    # (bayt, content-type) — masalan chek rasmi
                return web.Response(body=res[0], content_type=res[1],
                                    headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"})
            return web.json_response(res, headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})
        except ApiError as e:
            return web.json_response({"error": e.msg}, status=e.code)
        except Exception as e:                       # kutilmagan xato — ichki tafsilotni chiqarmaymiz
            print(f"❌ WebApp xatosi [{request.match_info['name']}]: {e}")
            return web.json_response({"error": "Server xatosi"}, status=500)

    async def index(request):
        try:
            with open(os.path.join(WEB_DIR, "index.html"), "rb") as f:
                body = build_page(f.read(), request.query.get("m") == "admin")
        except OSError:
            return web.Response(text="index.html topilmadi (bot.py bilan bir papkada bo'lishi kerak)", status=500)
        return web.Response(body=body, content_type="text/html", charset="utf-8",
                            headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
                                     "Referrer-Policy": "no-referrer"})

    # ---- Premium emoji (Web App uchun): jadval botdagi /setemoji bilan umumiy ----
    _EMO = {}                                          # id -> (bayt, content-type)

    async def emoji_map_h(request):
        mp = {k: v for k, v in G["emoji_map"]().items() if str(v).isdigit()}
        return web.json_response(mp, headers={"Cache-Control": "no-cache", "X-Content-Type-Options": "nosniff"})

    async def emoji_h(request):
        eid = request.match_info["eid"]
        if not eid.isdigit() or len(eid) > 25 or eid not in set(map(str, G["emoji_map"]().values())):
            return web.Response(status=404)
        hit = _EMO.get(eid)
        if not hit:
            try:
                import gzip
                st = (await G["bot"].get_custom_emoji_stickers([eid]))[0]
                buf = io.BytesIO()
                await G["bot"].download(st.file_id, destination=buf)
                b = buf.getvalue()
                if st.is_video:
                    hit = (b, "video/webm")
                elif st.is_animated:                    # .tgs = gzip(Lottie JSON)
                    hit = (gzip.decompress(b), "application/json")
                else:
                    hit = (b, "image/webp")
                if len(_EMO) > 400:
                    _EMO.pop(next(iter(_EMO)))
                _EMO[eid] = hit
            except Exception as e:
                print(f"⚠️ Premium emoji yuklanmadi [{eid}]: {e}")
                return web.Response(status=404)
        return web.Response(body=hit[0], content_type=hit[1],
                            headers={"Cache-Control": "public, max-age=86400", "X-Content-Type-Options": "nosniff"})

    app = web.Application(client_max_size=64 * 1024)
    app.router.add_get("/emoji-map.json", emoji_map_h)
    app.router.add_get("/emoji/{eid}", emoji_h)
    app.router.add_get("/", index)                    # bitta index.html: ?m=admin — admin, aks holda foydalanuvchi sahifasi
    app.router.add_post("/app/api/{name}", api)       # admin API (faqat adminlar)
    register_user_api(app, G)                         # foydalanuvchi API (/user/api/*) — alohida
    return app


async def start_webapp(G):
    try:
        from aiohttp import web
    except ImportError:
        print("⚠️ Mini App ishga tushmadi: aiohttp o'rnatilmagan (pip install aiohttp)")
        return
    host = os.getenv("WEBAPP_HOST", "127.0.0.1")
    try:
        port = int(os.getenv("WEBAPP_PORT", "8080"))
        runner = web.AppRunner(make_app(G))
        await runner.setup()
        await web.TCPSite(runner, host, port).start()
    except Exception as e:
        print(f"❌ Web App serveri ishga tushmadi ({host}:{os.getenv('WEBAPP_PORT', '8080')}): {e}  "
              f"— port band bo'lishi mumkin, .env da WEBAPP_PORT ni o'zgartiring")
        return
    print(f"🌐 Web App serveri ishlayapti: http://{host}:{port}/  (tashqariga HTTPS orqali Nginx/Caddy yoki tunnel ochadi)")


@dp.message(Command("webapp"))
async def webapp_diag(message: Message):
    """Egaga Web App nima uchun ochilmayotganini ko'rsatadi."""
    if not is_owner(message.from_user.id):
        return
    host = os.getenv("WEBAPP_HOST", "127.0.0.1")
    port = int(os.getenv("WEBAPP_PORT", "8080") or 8080)
    L = []
    L.append(("WEBAPP_URL", bool(WEBAPP_URL), WEBAPP_URL or ".env da yo'q"))
    L.append(("Manzil https:// bilan", web_ok(), "ha" if web_ok() else "Telegram faqat https qabul qiladi"))
    has_aio = importlib.util.find_spec("aiohttp") is not None
    L.append(("aiohttp o'rnatilgan", has_aio, "ha" if has_aio else "pip install aiohttp"))
    L.append(("index.html bor", os.path.exists(os.path.join(WEB_DIR, "index.html")), "bot.py bilan bir papkada bo'lsin"))
    try:
        r_, w_ = await asyncio.wait_for(asyncio.open_connection("127.0.0.1" if host in ("0.0.0.0", "") else host, port), 3)
        w_.close()
        L.append((f"Server {host}:{port}", True, "ishlayapti"))
    except Exception:
        L.append((f"Server {host}:{port}", False, "javob bermayapti (bot konsolidagi xatoga qarang)"))
    if has_aio and web_ok():
        try:
            import aiohttp
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=8)) as ses:
                async with ses.get(WEBAPP_URL + "/") as resp:
                    ok_ = resp.status == 200
                    L.append(("Domen orqali ochilishi", ok_, f"HTTP {resp.status}" + ("" if ok_ else " — Caddy/Nginx sozlamasini tekshiring")))
        except Exception as e:
            L.append(("Domen orqali ochilishi", False, f"{type(e).__name__}: {str(e)[:90]}"))
    t = "🌐 <b>WEB APP TEKSHIRUVI</b>\n\n" + "\n".join(f"{'✅' if ok_ else '❌'} {html_lib.escape(n)} — {html_lib.escape(str(d))}" for n, ok_, d in L)
    if all(x[1] for x in L):
        t += "\n\nHammasi joyida. /admin da «Web App» tugmasi chiqadi."
    await message.answer(t, parse_mode="HTML")


# ---------- foydalanuvchi API ----------
def _uclean(G, t):
    return html_lib.unescape(G["clean_html"](t or "")).strip()


def _fmt_tk(dt_str):
    from datetime import datetime
    try:
        return (datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S") + TK).strftime("%d.%m.%Y %H:%M")
    except Exception:
        return ""


def _game_row(G, r):
    return {"id": r[0], "name": _uclean(G, r[1]), "vip": bool(r[2]), "downloads": r[3], "new": bool(len(r) > 4 and r[4])}


async def u_home(G, uid, data):
    cur = G["conn"].cursor()
    until = G["vip_until"](uid)
    from datetime import datetime
    active = bool(until and until > datetime.utcnow())
    cur.execute("SELECT COUNT(*) FROM downloads WHERE user_id = ?", (uid,))
    dl = cur.fetchone()[0]
    out = {"vip_on": G["flag"]("f_vip"), "vip": active,
           "vip_until": _fmt_tk(until.strftime("%Y-%m-%d %H:%M:%S")) if active else "",
           "days_left": max(0, (until - datetime.utcnow()).days) if active else 0,
           "downloads": dl, "top_on": G["flag"]("f_top"), "board_on": G["flag"]("f_board"),
           "daily_limit": G["num"]("daily_limit") if G["flag"]("f_vip") and not active else 0}
    if out["daily_limit"]:
        cur.execute("SELECT COUNT(*) FROM downloads WHERE user_id = ? AND date(date) = date('now')", (uid,))
        out["today_used"] = cur.fetchone()[0]
    q = ("SELECT g.id, g.name, COALESCE(g.vip, 0), (SELECT COUNT(*) FROM downloads d WHERE d.game_id = g.id) c, "
         "(julianday('now') - julianday(g.added_date) < 7) FROM games g WHERE COALESCE(g.kind, 'game') != 'app' ")
    if out["top_on"]:
        cur.execute(q + "ORDER BY c DESC, g.id DESC LIMIT 10")
        out["top"] = [_game_row(G, r) for r in cur.fetchall()]
        cur.execute(q + "ORDER BY g.id DESC LIMIT 10")
        out["new"] = [_game_row(G, r) for r in cur.fetchall()]
    return out


async def u_games(G, uid, data):
    cur = G["conn"].cursor()
    q = str(data.get("q") or "").strip()[:50]
    off = _int(data.get("offset", 0), 0, 10 ** 6, "offset")
    flt, srt = str(data.get("filter") or "all"), str(data.get("sort") or "rec")
    kind = "app" if data.get("kind") == "app" else "game"
    conds, args = ["COALESCE(g.kind, 'game') = ?"], [kind]
    if q:
        conds.append("g.name LIKE ?"); args.append(f"%{q}%")
    if flt == "vip":
        conds.append("COALESCE(g.vip, 0) = 1")
    elif flt == "free":
        conds.append("COALESCE(g.vip, 0) = 0")
    where = ("WHERE " + " AND ".join(conds) + " ") if conds else ""
    cnt = "(SELECT COUNT(*) FROM downloads d WHERE d.game_id = g.id)"
    if srt == "new":
        order = "ORDER BY g.id DESC"
    elif srt == "top":
        order = f"ORDER BY {cnt} DESC, g.id DESC"
    elif srt == "az":
        order = ("ORDER BY LOWER(REPLACE(REPLACE(REPLACE(REPLACE(g.name, '<b>', ''), '</b>', ''), '<i>', ''), '</i>', '')) ASC")
    else:
        order = G.get("GAME_ORDER") or "ORDER BY g.id DESC"
        order = order.replace("COALESCE(pos, id)", "COALESCE(g.pos, g.id)").replace(", id DESC", ", g.id DESC")
    total = None
    if off == 0:
        cur.execute(f"SELECT COUNT(*) FROM games g {where}", args)
        total = cur.fetchone()[0]
    cur.execute(f"SELECT g.id, g.name, COALESCE(g.vip, 0), {cnt}, (julianday('now') - julianday(g.added_date) < 7) "
                f"FROM games g {where}{order} LIMIT 31 OFFSET ?", args + [off])
    rows = cur.fetchall()
    return {"items": [_game_row(G, r) for r in rows[:30]], "more": len(rows) > 30, "total": total}


async def u_game(G, uid, data):
    gid = _int(data.get("id"), 1, 10 ** 12, "ID")
    cur = G["conn"].cursor()
    cur.execute("SELECT id, name, COALESCE(description, ''), COALESCE(vip, 0), photo_id, "
                "(SELECT COUNT(*) FROM downloads d WHERE d.game_id = games.id), COALESCE(kind, 'game') FROM games WHERE id = ?", (gid,))
    r = cur.fetchone()
    if not r:
        raise ApiError("O'yin topilmadi", 404)
    need_vip = bool(r[3] and G["restricted"](uid))
    return {"id": r[0], "name": _uclean(G, r[1]), "description": _uclean(G, r[2])[:900], "vip": bool(r[3]),
            "downloads": r[5], "has_photo": bool(r[4]), "need_vip": need_vip, "kind": r[6]}


async def u_photo(G, uid, data):
    gid = _int(data.get("id"), 1, 10 ** 12, "ID")
    hit = _PHOTOS.get(gid)
    if hit and time.time() - hit[2] < 86400:
        return (hit[0], hit[1])
    cur = G["conn"].cursor()
    cur.execute("SELECT photo_id FROM games WHERE id = ?", (gid,))
    r = cur.fetchone()
    if not r or not r[0]:
        raise ApiError("Rasm yo'q", 404)
    import io
    buf = io.BytesIO()
    try:
        await G["bot"].download(r[0], destination=buf)
    except Exception:
        raise ApiError("Rasmni yuklab bo'lmadi", 404)
    b = buf.getvalue()
    if not b or len(b) > 3 * 1024 * 1024:
        raise ApiError("Rasm topilmadi", 404)
    ctype = "image/png" if b[:4] == b"\x89PNG" else "image/jpeg" if b[:2] == b"\xff\xd8" else "image/webp" if b[:4] == b"RIFF" else None
    if not ctype:
        raise ApiError("Rasm formati qo'llanmaydi", 404)
    if len(_PHOTOS) > 150:
        _PHOTOS.pop(min(_PHOTOS, key=lambda k: _PHOTOS[k][2]), None)
    _PHOTOS[gid] = (b, ctype, time.time())
    return (b, ctype)


async def u_download(G, uid, data):
    gid = _int(data.get("id"), 1, 10 ** 12, "ID")
    unsub = await G["get_unsubscribed_channels"](uid)
    if unsub:
        raise ApiError("Avval kanallarga a'zo bo'ling", 402)
    cur = G["conn"].cursor()
    cur.execute("SELECT name, apk_id, file_type, COALESCE(vip, 0) FROM games WHERE id = ?", (gid,))
    g = cur.fetchone()
    if not g:
        raise ApiError("O'yin topilmadi", 404)
    name, apk_id, ftype, g_vip = g
    if G["restricted"](uid):
        if g_vip:
            raise ApiError("Bu mod faqat VIP uchun", 403)
        lim = G["num"]("daily_limit")
        if lim:
            cur.execute("SELECT COUNT(*) FROM downloads WHERE user_id = ? AND date(date) = date('now')", (uid,))
            if cur.fetchone()[0] >= lim:
                raise ApiError(f"Kunlik limit ({lim} ta) tugadi", 429)
    protect = bool(g_vip and G["flag"]("f_vip") and G["flag"]("f_protect") and not G["is_admin"](uid))
    cap = f"🎮 <b>{G['clean_html'](name)}</b> — APK fayl"
    try:
        if ftype == "video":
            await G["bot"].send_video(uid, apk_id, caption=cap, parse_mode="HTML", protect_content=protect)
        elif ftype == "audio":
            await G["bot"].send_audio(uid, apk_id, caption=cap, parse_mode="HTML", protect_content=protect)
        else:
            await G["bot"].send_document(uid, apk_id, caption=cap, parse_mode="HTML", protect_content=protect)
    except Exception as e:
        raise ApiError("Faylni yuborib bo'lmadi. Avval botda /start bosing.", 502)
    cur.execute("INSERT INTO downloads (game_id, user_id) VALUES (?, ?)", (gid, uid))
    G["conn"].commit()
    if not (G["flag"]("f_vip") and G["is_vip"](uid)) and G.get("send_ad"):
        try:
            await G["send_ad"](uid)
        except Exception:
            pass
    return {"ok": True}


async def u_channels(G, uid, data):
    unsub = await G["get_unsubscribed_channels"](uid)
    return {"items": [{"title": html_lib.unescape(G["clean_html"](str(c[3] or "Kanal"))), "link": c[2]} for c in unsub]}


async def u_vip_offer(G, uid, data):
    if not G["flag"]("f_vip"):
        raise ApiError("VIP hozircha mavjud emas", 400)
    await G["send_vip_offer"](uid, uid)
    return {"ok": True}



# ---------- Shaxmat / Shashka qoidalari (serverda yurishlarni tekshirish uchun) ----------
# Web App dagi (JS) dvigatel bilan bir xil; kataklar 0..63, 0 = a8, 63 = h1.
def _sqn(i):
    return "abcdefgh"[i & 7] + str(8 - (i >> 3))


def _sqi(s):
    return (8 - int(s[1])) * 8 + "abcdefgh".index(s[0])


_KN = [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)]
_KG = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
_DG = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
_ST = [(-1, 0), (1, 0), (0, -1), (0, 1)]


def _isw(p):
    return p != "" and p == p.upper()


def ch_init():
    b = []
    for ch in "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR":
        if ch == "/":
            continue
        if ch.isdigit():
            b += [""] * int(ch)
        else:
            b.append(ch)
    return {"b": b, "t": "w", "c": {"K": True, "Q": True, "k": True, "q": True}, "ep": -1, "hm": 0}


def ch_parse(fen):
    pl, t, c, ep, hm = fen.split(" ")[:5]
    b = []
    for ch in pl:
        if ch == "/":
            continue
        if ch.isdigit():
            b += [""] * int(ch)
        else:
            b.append(ch)
    return {"b": b, "t": t, "c": {k: (k in c) for k in "KQkq"}, "ep": -1 if ep == "-" else _sqi(ep), "hm": int(hm)}


def _ch_att(b, sq, by_w):
    r, c = sq >> 3, sq & 7
    P, N, B, R, Q, K = ("P", "N", "B", "R", "Q", "K") if by_w else ("p", "n", "b", "r", "q", "k")
    pr = r + (1 if by_w else -1)
    if 0 <= pr < 8:
        for dc in (-1, 1):
            cc = c + dc
            if 0 <= cc < 8 and b[pr * 8 + cc] == P:
                return True
    for dr, dc in _KN:
        rr, cc = r + dr, c + dc
        if 0 <= rr < 8 and 0 <= cc < 8 and b[rr * 8 + cc] == N:
            return True
    for dr, dc in _KG:
        rr, cc = r + dr, c + dc
        if 0 <= rr < 8 and 0 <= cc < 8 and b[rr * 8 + cc] == K:
            return True
    for dirs, a1, a2 in ((_DG, B, Q), (_ST, R, Q)):
        for dr, dc in dirs:
            rr, cc = r + dr, c + dc
            while 0 <= rr < 8 and 0 <= cc < 8:
                p = b[rr * 8 + cc]
                if p:
                    if p == a1 or p == a2:
                        return True
                    break
                rr += dr
                cc += dc
    return False


def _ch_pseudo(s):
    out, b, w = [], s["b"], s["t"] == "w"
    for i in range(64):
        p = b[i]
        if not p or _isw(p) != w:
            continue
        r, c, t = i >> 3, i & 7, p.lower()
        if t == "p":
            dr, start, last = (-1, 6, 0) if w else (1, 1, 7)

            def add(to, cap, extra=None):
                if (to >> 3) == last:
                    for pr in "qrbn":
                        out.append({"f": i, "t": to, "p": pr, "cap": cap})
                else:
                    m = {"f": i, "t": to, "p": "", "cap": cap}
                    if extra:
                        m.update(extra)
                    out.append(m)
            r1 = r + dr
            if 0 <= r1 < 8:
                if not b[r1 * 8 + c]:
                    add(r1 * 8 + c, False)
                    if r == start and not b[(r + 2 * dr) * 8 + c]:
                        out.append({"f": i, "t": (r + 2 * dr) * 8 + c, "p": "", "cap": False, "dp": True})
                for dc in (-1, 1):
                    cc = c + dc
                    if cc < 0 or cc > 7:
                        continue
                    to = r1 * 8 + cc
                    q = b[to]
                    if q and _isw(q) != w:
                        add(to, True)
                    elif to == s["ep"]:
                        out.append({"f": i, "t": to, "p": "", "cap": True, "ep": True})
        elif t in ("n", "k"):
            for dr, dc in (_KN if t == "n" else _KG):
                rr, cc = r + dr, c + dc
                if rr < 0 or rr > 7 or cc < 0 or cc > 7:
                    continue
                to = rr * 8 + cc
                q = b[to]
                if not q:
                    out.append({"f": i, "t": to, "p": "", "cap": False})
                elif _isw(q) != w:
                    out.append({"f": i, "t": to, "p": "", "cap": True})
            if t == "k":
                row = 7 if w else 0
                if i == row * 8 + 4 and not _ch_att(b, i, not w):
                    R = "R" if w else "r"
                    if (s["c"]["K" if w else "k"] and not b[row * 8 + 5] and not b[row * 8 + 6] and b[row * 8 + 7] == R
                            and not _ch_att(b, row * 8 + 5, not w) and not _ch_att(b, row * 8 + 6, not w)):
                        out.append({"f": i, "t": row * 8 + 6, "p": "", "cap": False, "cas": (row * 8 + 7, row * 8 + 5)})
                    if (s["c"]["Q" if w else "q"] and not b[row * 8 + 3] and not b[row * 8 + 2] and not b[row * 8 + 1] and b[row * 8] == R
                            and not _ch_att(b, row * 8 + 3, not w) and not _ch_att(b, row * 8 + 2, not w)):
                        out.append({"f": i, "t": row * 8 + 2, "p": "", "cap": False, "cas": (row * 8, row * 8 + 3)})
        else:
            dirs = _DG if t == "b" else _ST if t == "r" else _DG + _ST
            for dr, dc in dirs:
                rr, cc = r + dr, c + dc
                while 0 <= rr < 8 and 0 <= cc < 8:
                    to = rr * 8 + cc
                    q = b[to]
                    if not q:
                        out.append({"f": i, "t": to, "p": "", "cap": False})
                    else:
                        if _isw(q) != w:
                            out.append({"f": i, "t": to, "p": "", "cap": True})
                        break
                    rr += dr
                    cc += dc
    return out


def ch_apply(s, m):
    b, w = list(s["b"]), s["t"] == "w"
    piece = b[m["f"]]
    c = dict(s["c"])
    cap, ep, hm = b[m["t"]], -1, s["hm"] + 1
    b[m["f"]] = ""
    if m.get("ep"):
        cp = m["t"] + (8 if w else -8)
        cap = b[cp]
        b[cp] = ""
    b[m["t"]] = (m["p"].upper() if w else m["p"]) if m["p"] else piece
    if m.get("cas"):
        b[m["cas"][1]] = b[m["cas"][0]]
        b[m["cas"][0]] = ""
    if m.get("dp"):
        ep = (m["f"] + m["t"]) >> 1
    if piece.lower() == "p" or cap:
        hm = 0
    if piece == "K":
        c["K"] = c["Q"] = False
    elif piece == "k":
        c["k"] = c["q"] = False
    for sq in (m["f"], m["t"]):
        if sq == 63:
            c["K"] = False
        if sq == 56:
            c["Q"] = False
        if sq == 7:
            c["k"] = False
        if sq == 0:
            c["q"] = False
    return {"b": b, "t": "b" if w else "w", "c": c, "ep": ep, "hm": hm}


def ch_legal(s):
    w, out = s["t"] == "w", []
    for m in _ch_pseudo(s):
        n = ch_apply(s, m)
        if not _ch_att(n["b"], n["b"].index("K" if w else "k"), not w):
            out.append(m)
    return out


def ch_str(m):
    return _sqn(m["f"]) + _sqn(m["t"]) + (m["p"] or "")


def ch_key(s):
    c = s["c"]
    return "".join(x or "." for x in s["b"]) + s["t"] + ("K" if c["K"] else "") + ("Q" if c["Q"] else "") + ("k" if c["k"] else "") + ("q" if c["q"] else "") + str(s["ep"])


def ch_status(s, keys):
    mv = ch_legal(s)
    w = s["t"] == "w"
    if not mv:
        if _ch_att(s["b"], s["b"].index("K" if w else "k"), not w):
            return ("b" if w else "w"), "mat"
        return "d", "pat"
    ps = [x for x in s["b"] if x and x.lower() != "k"]
    if not ps or (len(ps) == 1 and ps[0].lower() in "nb"):
        return "d", "material"
    if s["hm"] >= 100:
        return "d", "50"
    if keys.count(ch_key(s)) >= 3:
        return "d", "3x"
    return None


_CKD = [(-1, -1), (-1, 1), (1, -1), (1, 1)]


def _ckw(p):
    return p in ("w", "W")


def ck_init():
    b = [""] * 64
    for r in range(8):
        for c in range(8):
            if (r + c) % 2 == 1:
                if r < 3:
                    b[r * 8 + c] = "b"
                elif r > 4:
                    b[r * 8 + c] = "w"
    return {"b": b, "t": "w", "q": 0}


def _ck_seqs(b, frm, w):
    king0 = b[frm] in ("W", "B")

    def enemy(p):
        return bool(p) and _ckw(p) != w

    def free(i):
        return b[i] == "" or i == frm

    def rec(pos, king, caps):
        out = []
        r, c = pos >> 3, pos & 7
        for dr, dc in _CKD:
            if not king:
                lr, lc = r + 2 * dr, c + 2 * dc
                if lr < 0 or lr > 7 or lc < 0 or lc > 7:
                    continue
                mid, land = (r + dr) * 8 + c + dc, lr * 8 + lc
                if not enemy(b[mid]) or mid in caps or not free(land):
                    continue
                nk = (lr == 0) if w else (lr == 7)
                cont = rec(land, nk, caps + [mid])
                if cont:
                    for x in cont:
                        out.append(([land] + x[0], [mid] + x[1]))
                else:
                    out.append(([land], [mid]))
            else:
                rr, cc = r + dr, c + dc
                while 0 <= rr < 8 and 0 <= cc < 8 and free(rr * 8 + cc):
                    rr += dr
                    cc += dc
                if rr < 0 or rr > 7 or cc < 0 or cc > 7:
                    continue
                mid = rr * 8 + cc
                if not enemy(b[mid]) or mid in caps:
                    continue
                lands = []
                lr, lc = rr + dr, cc + dc
                while 0 <= lr < 8 and 0 <= lc < 8 and free(lr * 8 + lc):
                    lands.append(lr * 8 + lc)
                    lr += dr
                    lc += dc
                if not lands:
                    continue
                subs = [(l, rec(l, True, caps + [mid])) for l in lands]
                cont = [x for x in subs if x[1]]
                if cont:
                    for l, cs in cont:
                        for x in cs:
                            out.append(([l] + x[0], [mid] + x[1]))
                else:
                    for l in lands:
                        out.append(([l], [mid]))
        return out
    return [([frm] + p, c) for p, c in rec(frm, king0, [])]


def ck_legal(s):
    w, b = s["t"] == "w", s["b"]
    caps, quiet = [], []
    for i in range(64):
        p = b[i]
        if not p or _ckw(p) != w:
            continue
        for path, cp in _ck_seqs(b, i, w):
            caps.append({"f": i, "t": path[-1], "path": path, "caps": cp})
    if caps:
        return caps
    for i in range(64):
        p = b[i]
        if not p or _ckw(p) != w:
            continue
        r, c, king = i >> 3, i & 7, p in ("W", "B")
        for dr, dc in _CKD:
            if not king and dr != (-1 if w else 1):
                continue
            rr, cc = r + dr, c + dc
            while 0 <= rr < 8 and 0 <= cc < 8 and not b[rr * 8 + cc]:
                quiet.append({"f": i, "t": rr * 8 + cc, "path": [i, rr * 8 + cc], "caps": []})
                if not king:
                    break
                rr += dr
                cc += dc
    return quiet


def ck_apply(s, m):
    b, w = list(s["b"]), s["t"] == "w"
    p = b[m["f"]]
    b[m["f"]] = ""
    for c in m["caps"]:
        b[c] = ""
    last = m["t"] >> 3
    if p == "w" and last == 0:
        p = "W"
    elif p == "b" and last == 7:
        p = "B"
    for sq in m["path"]:
        if ((sq >> 3) == 0 if w else (sq >> 3) == 7) and p in ("w", "b"):
            p = "W" if w else "B"
    b[m["t"]] = p
    king_move = p in ("W", "B") and not m["caps"] and s["b"][m["f"]] == p
    return {"b": b, "t": "b" if w else "w", "q": s["q"] + 1 if king_move else 0}


def ck_str(m):
    return ":".join(_sqn(x) for x in m["path"])


def ck_key(s):
    return "".join(x or "." for x in s["b"]) + s["t"]


def ck_status(s, keys):
    if not ck_legal(s):
        return ("b" if s["t"] == "w" else "w"), "mat"
    if s["q"] >= 30:
        return "d", "15"
    if keys.count(ck_key(s)) >= 3:
        return "d", "3x"
    return None


RULES = {"chess": (ch_init, ch_legal, ch_str, ch_apply, ch_key, ch_status),
         "checkers": (ck_init, ck_legal, ck_str, ck_apply, ck_key, ck_status)}


# ---------- Shaxmat / Shashka: online sherik (Web App) ----------
# O'yinlar xotirada saqlanadi (bot qayta ishga tushsa, davom etayotgan o'yinlar tugaydi).
# Har bir yurishni va o'yin natijasini server o'zi tekshiradi (aldab bo'lmaydi).
cursor.execute("CREATE TABLE IF NOT EXISTS board_stats (user_id INTEGER, game TEXT, wins INTEGER DEFAULT 0, losses INTEGER DEFAULT 0, draws INTEGER DEFAULT 0, PRIMARY KEY (user_id, game))")
conn.commit()
BD_GAMES = ("chess", "checkers")
BD = {}        # id -> o'yin
BD_Q = {}      # o'yin turi -> {uid: oxirgi_vaqt}
BD_USER = {}   # uid -> faol o'yin id
_bd_n = [0]
_BD_MOVE = re.compile(r"^[a-h1-8:qrbn]{2,70}$")
BD_GONE = 45   # soniya: raqib shuncha vaqt javob bermasa — g'alaba da'vo qilish mumkin


def _bd_name(uid):
    cursor.execute("SELECT full_name, username FROM users WHERE user_id = ?", (uid,))
    r = cursor.fetchone()
    n = ((r[0] or r[1]) if r else "") or "Foydalanuvchi"
    return str(n)[:24]


def _bd_gc():
    now = time.time()
    for gid in [k for k, g in BD.items() if (g["status"] == "end" and now - g["ended"] > 600) or now - g["created"] > 6 * 3600]:
        g = BD.pop(gid)
        for u in (g["w"], g["b"]):
            if BD_USER.get(u) == gid:
                BD_USER.pop(u, None)
    for q in BD_Q.values():
        for u in [u for u, t in q.items() if now - t > 12]:
            q.pop(u, None)


def _bd_stat(uid, game, col):
    cursor.execute("INSERT OR IGNORE INTO board_stats (user_id, game) VALUES (?, ?)", (uid, game))
    cursor.execute(f"UPDATE board_stats SET {col} = {col} + 1 WHERE user_id = ? AND game = ?", (uid, game))


def _bd_finish(g, result, reason, stats=True):
    if g["status"] == "end":
        return
    g["status"], g["result"], g["reason"], g["ended"] = "end", result, reason, time.time()
    for u in (g["w"], g["b"]):
        if BD_USER.get(u) == g["id"]:
            BD_USER.pop(u, None)
    if stats:
        for u, side in ((g["w"], "w"), (g["b"], "b")):
            _bd_stat(u, g["game"], "draws" if result == "d" else ("wins" if result == side else "losses"))
    conn.commit()


def _bd_new(game, a, b):
    _bd_n[0] += 1
    gid = f"{int(time.time())}{_bd_n[0]}"
    w, bl = (a, b) if random.random() < 0.5 else (b, a)
    now = time.time()
    g = {"id": gid, "game": game, "w": w, "b": bl, "moves": [], "status": "play", "result": "", "reason": "",
         "created": now, "ended": 0, "seen": {w: now, bl: now}, "draw_by": 0,
         "st": RULES[game][0](), "keys": []}
    g["keys"].append(RULES[game][4](g["st"]))
    BD[gid] = g
    BD_USER[w] = BD_USER[bl] = gid
    return g


def _bd_get(uid, data):
    g = BD.get(str(data.get("id") or ""))
    if not g or uid not in (g["w"], g["b"]):
        raise ApiError("O'yin topilmadi", 404)
    return g


def _bd_view(g, uid, since=0):
    now = time.time()
    me = "w" if g["w"] == uid else "b"
    opp = g["b"] if me == "w" else g["w"]
    g["seen"][uid] = now
    return {"id": g["id"], "game": g["game"], "me": me, "opp": _bd_name(opp), "opp_id": opp,
            "moves": g["moves"][max(0, int(since or 0)):], "n": len(g["moves"]),
            "turn": "w" if len(g["moves"]) % 2 == 0 else "b", "status": g["status"], "result": g["result"],
            "reason": g["reason"], "draw": ("me" if g["draw_by"] == uid else "opp") if g["draw_by"] else "",
            "opp_gone": g["status"] == "play" and now - g["seen"].get(opp, now) > BD_GONE}


def _bd_game(data):
    game = str(data.get("game") or "")
    if game not in BD_GAMES:
        raise ApiError("Noto'g'ri o'yin", 400)
    return game


async def u_bd_find(G, uid, data):
    game = _bd_game(data)
    _bd_gc()
    gid = BD_USER.get(uid)
    if gid in BD and BD[gid]["status"] == "play":
        return {"match": _bd_view(BD[gid], uid)}
    if data.get("peek"):
        return {"none": True}
    now = time.time()
    q = BD_Q.setdefault(game, {})
    q[uid] = now
    others = sorted((t, u) for u, t in q.items() if u != uid and now - t < 12)
    if others:
        o = others[0][1]
        q.pop(o, None)
        q.pop(uid, None)
        g = _bd_new(game, uid, o)
        return {"match": _bd_view(g, uid)}
    return {"wait": True}


async def u_bd_cancel(G, uid, data):
    for q in BD_Q.values():
        q.pop(uid, None)
    return {"ok": True}


async def u_bd_state(G, uid, data):
    return _bd_view(_bd_get(uid, data), uid, data.get("since"))


async def u_bd_move(G, uid, data):
    g = _bd_get(uid, data)
    mv = str(data.get("move") or "")
    if g["status"] != "play":
        raise ApiError("O'yin tugagan", 409)
    me = "w" if g["w"] == uid else "b"
    if ("w" if len(g["moves"]) % 2 == 0 else "b") != me or len(g["moves"]) != int(data.get("n", -1)):
        raise ApiError("Navbat sizniki emas", 409)
    if not _BD_MOVE.match(mv):
        raise ApiError("Noto'g'ri yurish", 400)
    _, legal, strf, apply, key, status = RULES[g["game"]]
    m = next((x for x in legal(g["st"]) if strf(x) == mv), None)
    if m is None:
        raise ApiError("Bunday yurish mumkin emas", 400)
    g["moves"].append(mv)
    g["st"] = apply(g["st"], m)
    g["keys"].append(key(g["st"]))
    g["draw_by"] = 0
    res = status(g["st"], g["keys"])
    if res:
        _bd_finish(g, res[0], res[1])
    return _bd_view(g, uid, len(g["moves"]) - 1)


async def u_bd_resign(G, uid, data):
    g = _bd_get(uid, data)
    _bd_finish(g, "b" if g["w"] == uid else "w", "resign")
    return _bd_view(g, uid, len(g["moves"]))


async def u_bd_claim(G, uid, data):
    g = _bd_get(uid, data)
    v = _bd_view(g, uid, len(g["moves"]))
    if g["status"] == "play":
        if not v["opp_gone"]:
            raise ApiError("Raqib hali o'yinda", 400)
        _bd_finish(g, v["me"], "left")
    return _bd_view(g, uid, len(g["moves"]))


async def u_bd_draw(G, uid, data):
    g = _bd_get(uid, data)
    if g["status"] != "play":
        raise ApiError("O'yin tugagan", 409)
    act = str(data.get("act") or "")
    if act == "offer":
        g["draw_by"] = uid
    elif act == "accept" and g["draw_by"] and g["draw_by"] != uid:
        _bd_finish(g, "d", "agreed")
    elif act == "decline":
        g["draw_by"] = 0
    return _bd_view(g, uid, len(g["moves"]))


async def u_bd_report(G, uid, data):
    # Natijani server o'zi aniqlaydi; bu yo'l eski mijozlar bilan moslik uchun qoldirilgan.
    g = _bd_get(uid, data)
    return _bd_view(g, uid, len(g["moves"]))


async def u_bd_top(G, uid, data):
    game = _bd_game(data)
    cur = G["conn"].cursor()
    cur.execute("SELECT s.user_id, s.wins, s.losses, s.draws, COALESCE(NULLIF(u.full_name, ''), u.username, 'Foydalanuvchi') "
                "FROM board_stats s LEFT JOIN users u ON u.user_id = s.user_id WHERE s.game = ? AND s.wins > 0 "
                "ORDER BY s.wins DESC, s.losses ASC LIMIT 10", (game,))
    top = [{"name": str(r[4])[:24], "wins": r[1], "losses": r[2], "draws": r[3], "me": r[0] == uid} for r in cur.fetchall()]
    cur.execute("SELECT wins, losses, draws FROM board_stats WHERE user_id = ? AND game = ?", (uid, game))
    r = cur.fetchone() or (0, 0, 0)
    return {"top": top, "me": {"wins": r[0], "losses": r[1], "draws": r[2]}}


ROUTES = {"home": u_home, "games": u_games, "game": u_game, "photo": u_photo, "download": u_download,
          "channels": u_channels, "vip_offer": u_vip_offer,
          "bd_find": u_bd_find, "bd_cancel": u_bd_cancel, "bd_state": u_bd_state, "bd_move": u_bd_move,
          "bd_resign": u_bd_resign, "bd_claim": u_bd_claim, "bd_draw": u_bd_draw, "bd_report": u_bd_report, "bd_top": u_bd_top}


async def user_dispatch(G, route, uid, data):
    if G["is_banned"](uid):
        raise ApiError("Siz bloklangansiz", 403)
    if G["flag"]("f_maint") and not G["is_admin"](uid):
        raise ApiError("Texnik ishlar olib borilmoqda, keyinroq urinib ko'ring", 503)
    if not G["flag"]("f_userapp"):
        raise ApiError("Web App hozircha o'chirilgan", 403)
    fn = ROUTES.get(route)
    if not fn:
        raise ApiError("Topilmadi", 404)
    return await fn(G, uid, data)


def register_user_api(app, G):
    from aiohttp import web

    async def api(request):
        user = verify_init_data(request.headers.get("X-Init-Data", ""), G["BOT_TOKEN"])
        if not user:
            return web.json_response({"error": "Telegram ichidan oching"}, status=401)
        uid = int(user["id"])
        now = time.time()
        hits = [t for t in _URATE.get(uid, []) if now - t < 60]
        if len(hits) >= 90:
            return web.json_response({"error": "Juda ko'p so'rov, biroz kuting"}, status=429)
        hits.append(now)
        _URATE[uid] = hits
        try:
            data = await request.json() if request.can_read_body else {}
            if not isinstance(data, dict):
                data = {}
        except Exception:
            data = {}
        try:
            res = await user_dispatch(G, request.match_info["name"], uid, data)
            h = {"X-Content-Type-Options": "nosniff"}
            if isinstance(res, tuple):
                return web.Response(body=res[0], content_type=res[1], headers={**h, "Cache-Control": "private, max-age=3600"})
            return web.json_response(res, headers={**h, "Cache-Control": "no-store"})
        except ApiError as e:
            return web.json_response({"error": e.msg}, status=e.code)
        except Exception as e:
            print(f"❌ UserApp xatosi [{request.match_info['name']}]: {e}")
            return web.json_response({"error": "Server xatosi"}, status=500)

    app.router.add_post("/user/api/{name}", api)


# ============================================
# 🛑 XATOLARNI USHLASH — handlerda xato chiqsa, ega botda sababini ko'radi
# ============================================
_ERR_SEEN = {}

@dp.errors()
async def on_error(event):
    import traceback
    exc = event.exception
    try:
        traceback.print_exception(type(exc), exc, exc.__traceback__)
    except Exception:
        pass
    upd = event.update
    try:
        if getattr(upd, "callback_query", None):
            await upd.callback_query.answer("⚠️ Xatolik yuz berdi, keyinroq urinib ko'ring", show_alert=True)
    except Exception:
        pass
    key = f"{type(exc).__name__}:{str(exc)[:80]}"
    now = time.time()
    if now - _ERR_SEEN.get(key, 0) < 60:
        return True
    _ERR_SEEN[key] = now
    where = ""
    try:
        if upd.callback_query:
            where = f"callback: {upd.callback_query.data}"
        elif upd.message:
            where = f"xabar: {(upd.message.text or upd.message.caption or '')[:40]}"
    except Exception:
        pass
    tb = traceback.format_exception(type(exc), exc, exc.__traceback__)
    last = next((l.strip() for l in reversed(tb[:-1]) if "bot.py" in l), "")
    try:
        await bot.send_message(ADMIN_ID, "⚠️ Bot xatosi\n" + f"{where}\n{type(exc).__name__}: {str(exc)[:300]}\n{last[:200]}")
    except Exception:
        pass
    return True


# ============================================
# 🚀 ISHGA TUSHIRISH
# ============================================
async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    print("=" * 40)
    print("✅ Bot ishga tushdi!")
    print(f"👑 Ega ID: {ADMIN_ID}")
    print("=" * 40)
    asyncio.create_task(backup_loop())
    asyncio.create_task(catalog_backup_loop())
    asyncio.create_task(start_pay_listener())
    asyncio.create_task(maintenance_loop())
    asyncio.create_task(resume_broadcasts())
    asyncio.create_task(sched_loop(globals()))
    if WEBAPP_URL and not web_ok():
        print(f"⚠️ WEBAPP_URL noto'g'ri: «{WEBAPP_URL}» — manzil https:// bilan boshlanishi kerak. Web App tugmalari ko'rsatilmaydi.")
    if WEBAPP_URL:
        asyncio.create_task(start_webapp(globals()))
        try:
            from aiogram.types import MenuButtonWebApp
            if web_ok() and flag("f_userapp"):
                await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text="Katalog", web_app=WebAppInfo(url=WEBAPP_URL + "/?m=user")))
        except Exception as e:
            print(f"⚠️ Menyu tugmasi o'rnatilmadi: {e}")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
