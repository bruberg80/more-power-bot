import os
import json
import logging
from datetime import datetime

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    Message,
    Update,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
)
from aiogram.enums import ParseMode
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web

# ===== НАСТРОЙКИ =====
BOT_TOKEN = os.environ.get("BOT_TOKEN")
ADMIN_ID = int(os.environ.get("ADMIN_ID"))
WEBHOOK_URL = os.environ.get("WEBHOOK_URL")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())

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

# ===== FSM: состояния для сбора заявки =====
class LeadForm(StatesGroup):
    city = State()
    area = State()
    boiler = State()
    contact = State()

# ===== ОБРАБОТЧИКИ =====

@dp.message(CommandStart())
async def cmd_start(message: Message):
    text = (
        "Здравствуйте! 👋\n\n"
        "Я помощник <b>More Power</b> — инженерного бутика автономных систем.\n\n"
        "Помогу рассчитать систему резервирования для вашего дома, "
        "расскажу о комплектах и монтаже.\n\n"
        "Выберите интересующий пункт:"
    )
    await message.answer(text, reply_markup=main_menu())

@dp.message(F.text == "📊 Рассчитать автономию")
async def calc_autonomy(message: Message):
    text = (
        "📊 <b>Калькулятор автономии</b>\n\n"
        "На нашем сайте есть интерактивный калькулятор: "
        "выбираете ёмкость аккумуляторов и нагрузку дома, "
        "а система показывает, сколько дом протянет без сети.\n\n"
        "👉 <a href='https://www.more-power.ru/#calculator'>Открыть калькулятор</a>\n\n"
        "Пример: 32 кВт·ч АКБ при нагрузке 500 Вт "
        "(свет, котёл, холодильник, Wi-Fi) = <b>≈46 часов (1,9 суток)</b> автономии.\n\n"
        "Хотите точный расчёт под ваш дом? Напишите площадь и список приборов — "
        "инженер посчитает бесплатно."
    )
    await message.answer(text, reply_markup=main_menu(), disable_web_page_preview=False)

@dp.message(F.text == "💰 Узнать цены")
async def prices(message: Message):
    text = (
        "💰 <b>Стоимость комплектов</b>\n\n"
        "Точная смета зависит от объекта — считаем её после расчёта нагрузки "
        "и фиксируем в договоре.\n\n"
        "Ориентировочные диапазоны:\n"
        "• <b>Базовый</b> (резерв критичных нагрузок, 10 кВт·ч) — от 350 000 ₽\n"
        "• <b>Комфорт</b> (солнечная станция + АКБ 20 кВт·ч) — от 550 000 ₽\n"
        "• <b>Максимум</b> (полная автономия, 40 кВт·ч) — от 900 000 ₽\n\n"
        "В стоимость входит: оборудование, доставка, монтаж, программирование, "
        "пусконаладка.\n\n"
        "Хотите точную смету? Нажмите «📞 Связаться с инженером»."
    )
    await message.answer(text, reply_markup=main_menu())

@dp.message(F.text == "📋 Что входит в комплект")
async def kit_info(message: Message):
    text = (
        "📋 <b>Что входит в комплект</b>\n\n"
        "• Гибридный инвертор (3/6/10 кВт) с переключением &lt; 10 мс\n"
        "• Аккумуляторы LiFePO4 (10/20/40 кВт·ч) — ресурс 6000+ циклов\n"
        "• Солнечные панели с креплениями (в пакетах Комфорт и Максимум)\n"
        "• Щит резервирования с автоматами и защитой\n"
        "• Программируемая автоматика (умный сброс нагрузки)\n"
        "• Мониторинг в мобильном приложении\n\n"
        "Всё оборудование — промышленного класса, IP65, "
        "рассчитано на влажный климат Юга России.\n\n"
        "Гарантия на оборудование — от 5 лет, на работы — 2 года."
    )
    await message.answer(text, reply_markup=main_menu())

@dp.message(F.text == "⚙️ Как проходит монтаж")
async def process_info(message: Message):
    text = (
        "⚙️ <b>Как проходит монтаж</b>\n\n"
        "<b>01. Проект и смета</b>\n"
        "Удалённо разрабатываем проект, подбираем оборудование, "
        "фиксируем цену в договоре.\n\n"
        "<b>02. Подготовка объекта</b>\n"
        "Вы готовите объект по нашему чек-листу: "
        "прокладка кабелей, подготовка места под щит.\n\n"
        "<b>03. Выезд бригады</b>\n"
        "Инженерная бригада прилетает на 3–5 дней. "
        "Полный цикл: сборка щита, монтаж, программирование.\n\n"
        "<b>04. Сдача и поддержка</b>\n"
        "Тестируем систему, обучаем работе с приложением, "
        "остаёмся на удалённой поддержке.\n\n"
        "Работаем в Крыму и Краснодарском крае."
    )
    await message.answer(text, reply_markup=main_menu())

@dp.message(F.text == "📞 Связаться с инженером")
async def start_lead(message: Message, state: FSMContext):
    await state.set_state(LeadForm.city)
    text = (
        "📞 <b>Связаться с инженером</b>\n\n"
        "Отвечаем в течение 2 часов в рабочее время.\n\n"
        "Чтобы подготовить предварительный расчёт, "
        "ответьте на 4 вопроса:\n\n"
        "<b>1. Ваш город?</b>"
    )
    await message.answer(text, reply_markup=ReplyKeyboardRemove())

@dp.message(LeadForm.city)
async def process_city(message: Message, state: FSMContext):
    await state.update_data(city=message.text)
    await state.set_state(LeadForm.area)
    await message.answer(
        "✅ Принято.\n\n<b>2. Площадь дома (м²)?</b>\n"
        "Например: 120"
    )

@dp.message(LeadForm.area)
async def process_area(message: Message, state: FSMContext):
    await state.update_data(area=message.text)
    await state.set_state(LeadForm.boiler)
    await message.answer(
        "✅ Принято.\n\n<b>3. Есть ли газовый котёл?</b>\n"
        "Да / Нет / Планируется"
    )

@dp.message(LeadForm.boiler)
async def process_boiler(message: Message, state: FSMContext):
    await state.update_data(boiler=message.text)
    await state.set_state(LeadForm.contact)
    await message.answer(
        "✅ Принято.\n\n<b>4. Телефон или Telegram для связи?</b>\n"
        "Инженер напишет в течение 2 часов."
    )

@dp.message(LeadForm.contact)
async def process_contact(message: Message, state: FSMContext):
    data = await state.get_data()
    await state.clear()

    admin_text = (
        "🔔 <b>Новая заявка с сайта More Power</b>\n\n"
        f"👤 От: @{message.from_user.username or 'нет username'} "
        f"(ID: {message.from_user.id})\n"
        f"🏙 Город: {data['city']}\n"
        f"📐 Площадь: {data['area']} м²\n"
        f"🔥 Котёл: {data['boiler']}\n"
        f"📱 Контакт: {message.text}\n"
        f"⏰ Время: {datetime.now().strftime('%d.%m.%Y %H:%M')}"
    )

    try:
        await bot.send_message(ADMIN_ID, admin_text, parse_mode=ParseMode.HTML)
    except Exception as e:
        logger.error(f"Не удалось отправить заявку админу: {e}")

    await message.answer(
        "✅ <b>Заявка принята!</b>\n\n"
        "Инженер свяжется с вами в течение 2 часов в рабочее время.\n\n"
        "Если нужно что-то уточнить — напишите в этот чат.",
        reply_markup=main_menu(),
    )

@dp.message()
async def unknown(message: Message):
    await message.answer(
        "Не понял команду. Выберите пункт из меню:",
        reply_markup=main_menu(),
    )

# ===== WEBHOOK ОБРАБОТЧИК =====
async def handle_webhook(request):
    """Принимает обновления от Telegram."""
    data = await request.json()
    update = Update.model_validate(data, context={"bot": bot})
    await dp.feed_update(bot, update)
    return web.Response()

# ===== ПРИЛОЖЕНИЕ ДЛЯ VERCEL =====
app = web.Application()
app.router.add_post('/', handle_webhook)  # Vercel уже маршрутизирует на /api/webhook

# ===== ЗАПУСК ПРИЛОЖЕНИЯ =====
app = web.Application()
app.router.add_post('/api/webhook', handle_webhook)

async def on_startup():
    """Устанавливает webhook при запуске."""
    await bot.set_webhook(WEBHOOK_URL)
    logger.info(f"Webhook установлен: {WEBHOOK_URL}")

async def on_shutdown():
    """Удаляет webhook при остановке."""
    await bot.delete_webhook()

app.on_startup.append(on_startup)
app.on_shutdown.append(on_shutdown)

setup_application(app, dp)
