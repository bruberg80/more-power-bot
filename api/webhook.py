import os
import logging
from datetime import datetime

import httpx
from fastapi import FastAPI, Request, HTTPException

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import CommandStart
from aiogram.types import (
    Message,
    Update,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
)
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

# ===== НАСТРОЙКИ =====
BOT_TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])          # ID канала заявок
MAX_TOKEN = os.environ.get("MAX_TOKEN", "")

MAX_API = "https://platform-api2.max.ru"        # новый домен MAX [[5]]
MAX_HEADERS = {"Authorization": MAX_TOKEN,       # БЕЗ "Bearer" [[3]]
               "Content-Type": "application/json"}

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- Telegram ---
tg_bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
tg_dp = Dispatcher(storage=MemoryStorage())

# --- MAX ---
async def max_send(chat_id: int, text: str):
    if not MAX_TOKEN:
        logger.error("MAX_TOKEN пуст"); return
    try:
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.post(f"{MAX_API}/messages", headers=MAX_HEADERS,
                             json={"chat_id": chat_id, "text": text})
            if r.status_code != 200:
                logger.error(f"MAX send {r.status_code}: {r.text}")
    except Exception as e:
        logger.error(f"MAX send error: {e}")

app = FastAPI()

# ===== TELEGRAM: КЛАВИАТУРА =====
def tg_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📊 Рассчитать автономию")],
            [KeyboardButton(text="💰 Узнать цены")],
            [KeyboardButton(text="📋 Что входит в комплект")],
            [KeyboardButton(text="⚙️ Как проходит монтаж")],
            [KeyboardButton(text="📞 Связаться с инженером")],
        ],
        resize_keyboard=True,
    )

@tg_dp.message(CommandStart())
async def tg_start(message: Message):
    src = message.text.split(maxsplit=1)
    tag = src[1].strip().lower() if len(src) > 1 else ""
    head = ("Вижу, вы пришли с сайта <b>more-power.ru</b>.\n\n" if tag == "site" else "")
    await message.answer(
        f"Здравствуйте! 👋\n\n{head}"
        "Я помощник <b>More Power</b> — инженерного бутика автономных систем.\n\n"
        "Помогу рассчитать резервирование для дома, расскажу о комплектах и монтаже.\n\n"
        "Выберите пункт:", reply_markup=tg_menu())

@tg_dp.message(F.text == "📊 Рассчитать автономию")
async def tg_calc(m: Message):
    await m.answer(
        "📊 <b>Калькулятор автономии</b>\n\n"
        "👉 <a href='https://www.more-power.ru/#calculator'>Открыть калькулятор</a>\n\n"
        "Пример: 32 кВт·ч при 500 Вт ≈ <b>46 часов (1,9 суток)</b>.", reply_markup=tg_menu())

@tg_dp.message(F.text == "💰 Узнать цены")
async def tg_price(m: Message):
    await m.answer(
        "💰 <b>Ориентиры по комплектам</b>\n\n"
        "• Базовый (10 кВт·ч) — от 350 000 ₽\n"
        "• Комфорт (20 кВт·ч + панели) — от 550 000 ₽\n"
        "• Максимум (40 кВт·ч + панели) — от 900 000 ₽\n\n"
        "Точная смета — после расчёта нагрузки.", reply_markup=tg_menu())

@tg_dp.message(F.text == "📋 Что входит в комплект")
async def tg_kit(m: Message):
    await m.answer(
        "📋 <b>В комплект входит</b>\n\n"
        "• Гибридный инвертор (3/6/10 кВт), &lt; 10 мс\n"
        "• LiFePO4 (10/20/40 кВт·ч), 6000+ циклов\n"
        "• Панели с креплениями (Комфорт/Максимум)\n"
        "• Щит резервирования, автоматика сброса нагрузки\n"
        "• Мониторинг в приложении\n\nГарантия: железо 5 лет, работы 2 года.", reply_markup=tg_menu())

@tg_dp.message(F.text == "⚙️ Как проходит монтаж")
async def tg_proc(m: Message):
    await m.answer(
        "⚙️ <b>Монтаж</b>\n\n"
        "01 Проект и смета — удалённо.\n"
        "02 Подготовка объекта по чек-листу.\n"
        "03 Выезд бригады на 3–5 дней.\n"
        "04 Сдача, обучение, поддержка.\n\nКрым и Краснодарский край.", reply_markup=tg_menu())

@tg_dp.message(F.text == "📞 Связаться с инженером")
async def tg_lead(m: Message):
    await m.answer(
        "📞 <b>Заявка</b>\n\nНапишите ОДНИМ сообщением 4 строки:\n"
        "1. Город\n2. Площадь (м²)\n3. Газ. котёл (да/нет/планируется)\n4. Телефон или @telegram",
        reply_markup=ReplyKeyboardRemove())

@tg_dp.message(F.text)
async def tg_other(m: Message):
    lines = [l.strip() for l in m.text.splitlines() if l.strip()]
    if len(lines) >= 3:
        who = f"@{m.from_user.username}" if m.from_user.username else "без username"
        txt = (f"🔔 <b>Новая заявка (Telegram)</b>\n\n👤 {who}\n"
               f"🆔 <code>{m.from_user.id}</code>\n\n" + "\n".join(lines) +
               f"\n\n⏰ {datetime.now():%d.%m.%Y %H:%M}")
        try:
            await tg_bot.send_message(ADMIN_ID, txt)
            await m.answer("✅ <b>Заявка принята!</b> Инженер свяжется в течение 2 часов.", reply_markup=tg_menu())
        except Exception as e:
            logger.error(e); await m.answer("⚠️ Не удалось отправить. Напишите напрямую.", reply_markup=tg_menu())
    else:
        await m.answer("Выберите пункт из меню:", reply_markup=tg_menu())

# ===== MAX: обработчик webhook =====
@app.post("/api/max-webhook")
async def max_webhook(request: Request):
    if not MAX_TOKEN:
        raise HTTPException(500, "MAX_TOKEN не настроен")
    data = await request.json()
    ut = data.get("update_type")

    # --- запуск бота (диплинк ?start=site) ---
    if ut == "bot_started":
        chat_id = data.get("chat_id")
        payload = (data.get("payload") or "").lower()
        head = "Вижу, вы с сайта more-power.ru.\n\n" if payload == "site" else ""
        await max_send(chat_id,
            f"Здравствуйте! 👋\n\n{head}Я помощник More Power — инженерный бутик автономных систем.\n\n"
            "Напишите вопрос или отправьте заявку в ОДНОМ сообщении 4 строки:\n"
            "1. Город\n2. Площадь (м²)\n3. Газ. котёл (да/нет/планируется)\n4. Телефон или @telegram")
        return {"ok": True}

    # --- новое сообщение ---
    if ut == "message_created":
        msg = data.get("message", {})
        chat_id = msg.get("chat_id")
        sender = msg.get("sender", {})
        user_id = sender.get("user_id")
        username = sender.get("username") or ""
        text = (msg.get("text") or "").strip()
        if not chat_id or not text:
            return {"ok": True}

        lines = [l.strip() for l in text.splitlines() if l.strip()]
        if len(lines) >= 3:
            who = f"@{username}" if username else "без username"
            lead = (f"🔔 Новая заявка (MAX)\n\n👤 {who}\n🆔 {user_id}\n\n"
                    + "\n".join(lines) + f"\n\n⏰ {datetime.now():%d.%m.%Y %H:%M}")
            # Отправляем в Telegram-канал через Telegram API
            await tg_bot.send_message(ADMIN_ID, lead)
            await max_send(chat_id, "✅ Заявка принята! Инженер свяжется в течение 2 часов.")
        else:
            await max_send(chat_id,
                "Спасибо! Инженер ответит в течение 2 часов.\n\n"
                "Чтобы оставить заявку, напишите в одном сообщении:\n"
                "1. Город\n2. Площадь (м²)\n3. Газ. котёл\n4. Телефон или @telegram")
        return {"ok": True}

    return {"ok": True}

# ===== TELEGRAM: webhook =====
@app.post("/api/webhook")
async def tg_webhook(request: Request):
    data = await request.json()
    update = Update.model_validate(data, context={"bot": tg_bot})
    await tg_dp.feed_update(tg_bot, update)
    return {"ok": True}

@app.get("/")
async def root():
    return {"status": "ok", "services": ["telegram", "max"]}

logger.info("More Power bot loaded (Telegram + MAX platform-api2)")
