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
ADMIN_ID = int(os.environ["ADMIN_ID"])
MAX_TOKEN = os.environ.get("MAX_TOKEN", "")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Telegram бот
tg_bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
tg_dp = Dispatcher(storage=MemoryStorage())

# MAX бот (используем httpx для отправки сообщений)
MAX_API_URL = "https://botapi.max.ru"

app = FastAPI()

# ===== КЛАВИАТУРА ГЛАВНОГО МЕНЮ (Telegram) =====
def tg_main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📊 Рассчитать автономию")],
            [KeyboardButton(text="💰 Узнать цены")],
            [KeyboardButton(text="📋 Что входит в комплект")],
            [KeyboardButton(text="⚙️ Как проходит монтаж")],
            [KeyboardButton(text="📞 Связаться с инженером")],
        ],
        resize_keyboard=True,
        one_time_keyboard=False,
    )

# ===== TELEGRAM ОБРАБОТЧИКИ =====

@tg_dp.message(CommandStart())
async def tg_cmd_start(message: Message):
    args = message.text.split(maxsplit=1)
    source = args[1].strip().lower() if len(args) > 1 else ""

    if source == "site":
        greeting = (
            "Здравствуйте! 👋\n\n"
            "Вижу, вы пришли с сайта <b>more-power.ru</b>.\n\n"
            "Я помощник <b>More Power</b> — инженерного бутика автономных систем.\n"
            "Помогу рассчитать систему резервирования для вашего дома, "
            "расскажу о комплектах и монтаже.\n\n"
            "Выберите интересующий пункт:"
        )
    else:
        greeting = (
            "Здравствуйте! 👋\n\n"
            "Я помощник <b>More Power</b> — инженерного бутика автономных систем.\n\n"
            "Помогу рассчитать систему резервирования для вашего дома, "
            "расскажу о комплектах и монтаже.\n\n"
            "Выберите интересующий пункт:"
        )

    await message.answer(greeting, reply_markup=tg_main_menu())

@tg_dp.message(F.text == "📊 Рассчитать автономию")
async def tg_calc_autonomy(message: Message):
    await message.answer(
        "📊 <b>Калькулятор автономии</b>\n\n"
        "На сайте есть интерактивный калькулятор: выбираете ёмкость АКБ и нагрузку, "
        "а система показывает, сколько дом протянет без сети.\n\n"
        "👉 <a href='https://www.more-power.ru/#calculator'>Открыть калькулятор</a>\n\n"
        "Пример: 32 кВт·ч АКБ при нагрузке 500 Вт = <b>≈46 часов (1,9 суток)</b>.\n\n"
        "Хотите точный расчёт под ваш дом? Нажмите «📞 Связаться с инженером».",
        reply_markup=tg_main_menu(),
    )

@tg_dp.message(F.text == "💰 Узнать цены")
async def tg_prices(message: Message):
    await message.answer(
        "💰 <b>Стоимость комплектов</b>\n\n"
        "Точная смета зависит от объекта — считаем после расчёта нагрузки.\n\n"
        "Ориентиры:\n"
        "• <b>Базовый</b> (10 кВт·ч) — от 350 000 ₽\n"
        "• <b>Комфорт</b> (20 кВт·ч + панели) — от 550 000 ₽\n"
        "• <b>Максимум</b> (40 кВт·ч + панели) — от 900 000 ₽\n\n"
        "В цену входит: оборудование, доставка, монтаж, программирование, пусконаладка.",
        reply_markup=tg_main_menu(),
    )

@tg_dp.message(F.text == "📋 Что входит в комплект")
async def tg_kit_info(message: Message):
    await message.answer(
        "📋 <b>Что входит в комплект</b>\n\n"
        "• Гибридный инвертор (3/6/10 кВт), переключение &lt; 10 мс\n"
        "• Аккумуляторы LiFePO4 (10/20/40 кВт·ч), 6000+ циклов\n"
        "• Солнечные панели с креплениями (в «Комфорт» и «Максимум»)\n"
        "• Щит резервирования с автоматами и защитой\n"
        "• Программируемая автоматика (умный сброс нагрузки)\n"
        "• Мониторинг в приложении\n\n"
        "Гарантия: оборудование — от 5 лет, работы — 2 года.",
        reply_markup=tg_main_menu(),
    )

@tg_dp.message(F.text == "⚙️ Как проходит монтаж")
async def tg_process_info(message: Message):
    await message.answer(
        "⚙️ <b>Как проходит монтаж</b>\n\n"
        "<b>01. Проект и смета</b> — удалённо, цену фиксируем в договоре.\n"
        "<b>02. Подготовка объекта</b> — вы готовите по нашему чек‑листу.\n"
        "<b>03. Выезд бригады</b> — прилетаем на 3–5 дней, полный цикл.\n"
        "<b>04. Сдача и поддержка</b> — тест, обучение, удалённая поддержка.\n\n"
        "Работаем в Крыму и Краснодарском крае.",
        reply_markup=tg_main_menu(),
    )

@tg_dp.message(F.text == "📞 Связаться с инженером")
async def tg_ask_lead(message: Message):
    await message.answer(
        "📞 <b>Связаться с инженером</b>\n\n"
        "Напишите в ОДНОМ сообщении 4 строки:\n"
        "1. Ваш город\n"
        "2. Площадь дома (м²)\n"
        "3. Газовый котёл (да/нет/планируется)\n"
        "4. Телефон или @telegram для связи\n\n"
        "Инженер свяжется в течение 2 часов в рабочее время.",
        reply_markup=ReplyKeyboardRemove(),
    )

@tg_dp.message(F.text)
async def tg_unknown(message: Message):
    lines = [l.strip() for l in message.text.splitlines() if l.strip()]
    if len(lines) >= 3:
        username = message.from_user.username or None
        user_display = f"@{username}" if username else "без username"
        admin_text = (
            "🔔 <b>Новая заявка (Telegram)</b>\n\n"
            f"👤 {user_display}\n"
            f"🆔 ID: <code>{message.from_user.id}</code>\n\n"
            + "\n".join(lines)
            + f"\n\n⏰ {datetime.now().strftime('%d.%m.%Y %H:%M')}"
        )
        try:
            await tg_bot.send_message(ADMIN_ID, admin_text)
            await message.answer(
                "✅ <b>Заявка принята!</b>\n\n"
                "Инженер свяжется с вами в течение 2 часов в рабочее время.",
                reply_markup=tg_main_menu(),
            )
        except Exception as e:
            logger.error(f"Не удалось отправить заявку в канал: {e}")
            await message.answer(
                "⚠️ Не удалось отправить заявку. Напишите напрямую инженеру.",
                reply_markup=tg_main_menu(),
            )
    else:
        await message.answer(
            "Выберите пункт из меню:",
            reply_markup=tg_main_menu(),
        )

# ===== MAX ОБРАБОТЧИКИ =====

async def max_send_message(chat_id: int, text: str):
    """Отправка сообщения через MAX Bot API."""
    if not MAX_TOKEN:
        logger.error("MAX_TOKEN не настроен")
        return
    headers = {"Authorization": f"Bearer {MAX_TOKEN}", "Content-Type": "application/json"}
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    async with httpx.AsyncClient() as client:
        resp = await client.post(f"{MAX_API_URL}/sendMessage", json=payload, headers=headers)
        if resp.status_code != 200:
            logger.error(f"MAX API error: {resp.status_code} {resp.text}")

async def max_send_lead_to_admin(user_id: int, username: str, lines: list):
    """Отправка заявки в канал из MAX."""
    if not MAX_TOKEN:
        return
    user_display = f"@{username}" if username else "без username"
    admin_text = (
        "🔔 <b>Новая заявка (MAX)</b>\n\n"
        f"👤 {user_display}\n"
        f"🆔 ID: <code>{user_id}</code>\n\n"
        + "\n".join(lines)
        + f"\n\n⏰ {datetime.now().strftime('%d.%m.%Y %H:%M')}"
    )
    headers = {"Authorization": f"Bearer {MAX_TOKEN}", "Content-Type": "application/json"}
    payload = {"chat_id": ADMIN_ID, "text": admin_text, "parse_mode": "HTML"}
    async with httpx.AsyncClient() as client:
        resp = await client.post(f"{MAX_API_URL}/sendMessage", json=payload, headers=headers)
        if resp.status_code != 200:
            logger.error(f"MAX API error при отправке заявки: {resp.status_code} {resp.text}")

@app.post("/api/max-webhook")
async def max_webhook(request: Request):
    """Webhook endpoint для MAX."""
    if not MAX_TOKEN:
        raise HTTPException(status_code=500, detail="MAX_TOKEN не настроен")
    
    data = await request.json()
    logger.info(f"MAX webhook received: {data}")
    
    # MAX отправляет сообщения в формате: {"message": {"chat": {"id": ...}, "from": {...}, "text": "..."}}
    message = data.get("message", {})
    chat_id = message.get("chat", {}).get("id")
    user = message.get("from", {})
    user_id = user.get("id")
    username = user.get("username", "")
    text = message.get("text", "")
    
    if not chat_id or not text:
        return {"ok": True}
    
    # Обработка команд
    if text == "/start":
        greeting = (
            "Здравствуйте! 👋\n\n"
            "Я помощник <b>More Power</b> — инженерного бутика автономных систем.\n\n"
            "Помогу рассчитать систему резервирования для вашего дома, "
            "расскажу о комплектах и монтаже.\n\n"
            "Напишите ваш вопрос или выберите тему:"
        )
        await max_send_message(chat_id, greeting)
        return {"ok": True}
    
    # Обработка заявки (3+ строк)
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if len(lines) >= 3:
        await max_send_lead_to_admin(user_id, username, lines)
        await max_send_message(
            chat_id,
            "✅ <b>Заявка принята!</b>\n\n"
            "Инженер свяжется с вами в течение 2 часов в рабочее время.",
        )
        return {"ok": True}
    
    # Ответ на другие сообщения
    await max_send_message(
        chat_id,
        "Спасибо за сообщение! Инженер ответит в течение 2 часов.\n\n"
        "Если хотите оставить заявку, напишите в одном сообщении:\n"
        "1. Ваш город\n"
        "2. Площадь дома (м²)\n"
        "3. Газовый котёл (да/нет/планируется)\n"
        "4. Телефон или @telegram для связи",
    )
    return {"ok": True}

# ===== TELEGRAM WEBHOOK =====

@app.post("/api/webhook")
async def tg_webhook(request: Request):
    data = await request.json()
    update = Update.model_validate(data, context={"bot": tg_bot})
    await tg_dp.feed_update(tg_bot, update)
    return {"ok": True}

@app.get("/")
async def root():
    return {"status": "ok", "services": ["telegram", "max"]}

logger.info("More Power bot loaded (FastAPI/Vercel, aiogram 3.15 + MAX)")
