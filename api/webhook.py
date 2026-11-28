import os
import logging
from datetime import datetime

from fastapi import FastAPI, Request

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
# ID канала заявок (например: -1005748858481) или личный ID админа
ADMIN_ID = int(os.environ["ADMIN_ID"])

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
dp = Dispatcher(storage=MemoryStorage())
app = FastAPI()

# ===== КЛАВИАТУРА ГЛАВНОГО МЕНЮ =====
def main_menu() -> ReplyKeyboardMarkup:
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

# ===== ПРИВЕТСТВИЕ =====
@dp.message(CommandStart())
async def cmd_start(message: Message):
    """
    Обработка /start. Поддерживает deep link:
    /start site — пришёл с сайта
    /start — общее приветствие
    """
    # Проверяем, откуда пришёл пользователь (параметр после /start)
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

    await message.answer(greeting, reply_markup=main_menu())

@dp.message(F.text == "📊 Рассчитать автономию")
async def calc_autonomy(message: Message):
    await message.answer(
        "📊 <b>Калькулятор автономии</b>\n\n"
        "На сайте есть интерактивный калькулятор: выбираете ёмкость АКБ и нагрузку, "
        "а система показывает, сколько дом протянет без сети.\n\n"
        "👉 <a href='https://www.more-power.ru/#calculator'>Открыть калькулятор</a>\n\n"
        "Пример: 32 кВт·ч АКБ при нагрузке 500 Вт = <b>≈46 часов (1,9 суток)</b>.\n\n"
        "Хотите точный расчёт под ваш дом? Нажмите «📞 Связаться с инженером».",
        reply_markup=main_menu(),
    )

@dp.message(F.text == "💰 Узнать цены")
async def prices(message: Message):
    await message.answer(
        "💰 <b>Стоимость комплектов</b>\n\n"
        "Точная смета зависит от объекта — считаем после расчёта нагрузки.\n\n"
        "Ориентиры:\n"
        "• <b>Базовый</b> (10 кВт·ч) — от 350 000 ₽\n"
        "• <b>Комфорт</b> (20 кВт·ч + панели) — от 550 000 ₽\n"
        "• <b>Максимум</b> (40 кВт·ч + панели) — от 900 000 ₽\n\n"
        "В цену входит: оборудование, доставка, монтаж, программирование, пусконаладка.",
        reply_markup=main_menu(),
    )

@dp.message(F.text == "📋 Что входит в комплект")
async def kit_info(message: Message):
    await message.answer(
        "📋 <b>Что входит в комплект</b>\n\n"
        "• Гибридный инвертор (3/6/10 кВт), переключение &lt; 10 мс\n"
        "• Аккумуляторы LiFePO4 (10/20/40 кВт·ч), 6000+ циклов\n"
        "• Солнечные панели с креплениями (в «Комфорт» и «Максимум»)\n"
        "• Щит резервирования с автоматами и защитой\n"
        "• Программируемая автоматика (умный сброс нагрузки)\n"
        "• Мониторинг в приложении\n\n"
        "Гарантия: оборудование — от 5 лет, работы — 2 года.",
        reply_markup=main_menu(),
    )

@dp.message(F.text == "⚙️ Как проходит монтаж")
async def process_info(message: Message):
    await message.answer(
        "⚙️ <b>Как проходит монтаж</b>\n\n"
        "<b>01. Проект и смета</b> — удалённо, цену фиксируем в договоре.\n"
        "<b>02. Подготовка объекта</b> — вы готовите по нашему чек‑листу.\n"
        "<b>03. Выезд бригады</b> — прилетаем на 3–5 дней, полный цикл.\n"
        "<b>04. Сдача и поддержка</b> — тест, обучение, удалённая поддержка.\n\n"
        "Работаем в Крыму и Краснодарском крае.",
        reply_markup=main_menu(),
    )

@dp.message(F.text == "📞 Связаться с инженером")
async def ask_lead(message: Message):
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

# ===== СБОР ЗАЯВКИ (без FSM — работает на serverless) =====
@dp.message(F.text)
async def unknown(message: Message):
    lines = [l.strip() for l in message.text.splitlines() if l.strip()]

    # Если сообщение похоже на заявку (3+ строк) — отправляем в канал
    if len(lines) >= 3:
        # Определяем источник: если есть username — показываем, иначе "аноним"
        username = message.from_user.username or None
        user_display = f"@{username}" if username else "без username"

        admin_text = (
            "🔔 <b>Новая заявка с сайта More Power</b>\n\n"
            f"👤 {user_display}\n"
            f"🆔 ID: <code>{message.from_user.id}</code>\n\n"
            + "\n".join(lines)
            + f"\n\n⏰ {datetime.now().strftime('%d.%m.%Y %H:%M')}"
        )

        try:
            await bot.send_message(ADMIN_ID, admin_text)
            await message.answer(
                "✅ <b>Заявка принята!</b>\n\n"
                "Инженер свяжется с вами в течение 2 часов в рабочее время.",
                reply_markup=main_menu(),
            )
        except Exception as e:
            logger.error(f"Не удалось отправить заявку в канал: {e}")
            await message.answer(
                "⚠️ Не удалось отправить заявку. Напишите напрямую инженеру.",
                reply_markup=main_menu(),
            )
    else:
        # Короткое сообщение — не заявка, предлагаем меню
        await message.answer(
            "Выберите пункт из меню:",
            reply_markup=main_menu(),
        )

# ===== WEBHOOK-ТОЧКА ДЛЯ VERCEL =====
async def _handle(request: Request):
    data = await request.json()
    update = Update.model_validate(data, context={"bot": bot})
    await dp.feed_update(bot, update)
    return {"ok": True}

app.add_api_route("/api/webhook", _handle, methods=["POST"])
app.add_api_route("/", _handle, methods=["POST"])

logger.info("More Power bot loaded (FastAPI/Vercel, aiogram 3.15)")
