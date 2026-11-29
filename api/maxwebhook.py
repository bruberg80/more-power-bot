import os
import logging
from datetime import datetime
import urllib3

import httpx
from fastapi import FastAPI, Request

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

# Отключаем SSL предупреждения
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ===== НАСТРОЙКИ =====
BOT_TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])
MAX_TOKEN = os.environ["MAX_TOKEN"]

MAX_API = "https://platform-api2.max.ru"
MAX_HEADERS = {"Authorization": MAX_TOKEN, "Content-Type": "application/json"}

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

tg_bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
app = FastAPI()

# ===== ТЕКСТЫ (ИДЕНТИЧНЫ WEBHOOK.PY) =====
CALC_TEXT = (
    "📊 <b>Калькулятор автономии</b>\n\n"
    "На сайте есть интерактивный калькулятор: выбираете ёмкость АКБ и нагрузку, "
    "а система показывает, сколько дом протянет без сети.\n\n"
    "👉 <a href='https://www.more-power.ru/#calculator'>Открыть калькулятор</a>\n\n"
    "Пример: 32 кВт·ч АКБ при нагрузке 500 Вт = <b>≈46 часов (1,9 суток)</b>.\n\n"
    "Хотите точный расчёт под ваш дом? Нажмите «📞 Связаться с инженером»."
)

PRICES_TEXT = (
    "💰 <b>Стоимость комплектов</b>\n\n"
    "Точная смета зависит от объекта — считаем после расчёта нагрузки.\n\n"
    "Ориентиры:\n"
    "• <b>Базовый</b> (10 кВт·ч) — от 350 000 ₽\n"
    "• <b>Комфорт</b> (20 кВт·ч + панели) — от 550 000 ₽\n"
    "• <b>Максимум</b> (40 кВт·ч + панели) — от 900 000 ₽\n\n"
    "В цену входит: оборудование, доставка, монтаж, программирование, пусконаладка."
)

KIT_TEXT = (
    "📋 <b>Что входит в комплект</b>\n\n"
    "• Гибридный инвертор (3/6/10 кВт), переключение &lt; 10 мс\n"
    "• Аккумуляторы LiFePO4 (10/20/40 кВт·ч), 6000+ циклов\n"
    "• Солнечные панели с креплениями (в «Комфорт» и «Максимум»)\n"
    "• Щит резервирования с автоматами и защитой\n"
    "• Программируемая автоматика (умный сброс нагрузки)\n"
    "• Мониторинг в приложении\n\n"
    "Гарантия: оборудование — от 5 лет, работы — 2 года."
)

PROCESS_TEXT = (
    "⚙️ <b>Как проходит монтаж</b>\n\n"
    "<b>01. Проект и смета</b> — удалённо, цену фиксируем в договоре.\n"
    "<b>02. Подготовка объекта</b> — вы готовите по нашему чек‑листу.\n"
    "<b>03. Выезд бригады</b> — прилетаем на 3–5 дней, полный цикл.\n"
    "<b>04. Сдача и поддержка</b> — тест, обучение, удалённая поддержка.\n\n"
    "Работаем в Крыму и Краснодарском крае."
)

CONTACT_TEXT = (
    "📞 <b>Связаться с инженером</b>\n\n"
    "Напишите в ОДНОМ сообщении 4 строки:\n"
    "1. Ваш город\n"
    "2. Площадь дома (м²)\n"
    "3. Газовый котёл (да/нет/планируется)\n"
    "4. Телефон или @telegram для связи\n\n"
    "Инженер свяжется в течение 2 часов в рабочее время."
)

# ===== КЛАВИАТУРА ДЛЯ MAX =====
def main_menu():
    """Создает inline-клавиатуру для MAX API."""
    return [
        {
            "type": "inline_keyboard",
            "payload": {
                "buttons": [
                    [{"type": "callback", "text": "📊 Рассчитать автономию", "payload": "calc"}],
                    [{"type": "callback", "text": "💰 Узнать цены", "payload": "prices"}],
                    [{"type": "callback", "text": "📋 Что входит в комплект", "payload": "kit"}],
                    [{"type": "callback", "text": "⚙️ Как проходит монтаж", "payload": "process"}],
                    [{"type": "callback", "text": "📞 Связаться с инженером", "payload": "contact"}]
                ]
            }
        }
    ]

async def max_send(user_id, text, keyboard=None):
    """Отправка сообщения пользователю в MAX."""
    try:
        async with httpx.AsyncClient(timeout=10, verify=False) as c:
            payload1 = {
                "recipient": {"user_id": user_id},
                "body": {"text": text}
            }
            if keyboard:
                payload1["body"]["attachments"] = keyboard
                
            r1 = await c.post(f"{MAX_API}/messages", headers=MAX_HEADERS, json=payload1)
            
            if r1.status_code != 200:
                payload2 = {
                    "recipient": {"chat_id": str(user_id)},
                    "body": {"text": text}
                }
                if keyboard:
                    payload2["body"]["attachments"] = keyboard
                r2 = await c.post(f"{MAX_API}/messages", headers=MAX_HEADERS, json=payload2)
    except Exception as e:
        logger.error(f"MAX send error: {e}")


@app.post("/api/max-webhook")
async def max_webhook(request: Request):
    logger.info("=== MAX WEBHOOK CALLED ===")
    data = await request.json()
    logger.info(f"MAX data: {data}")

    ut = data.get("update_type", "")
    msg = data.get("message", {})
    callback = data.get("callback", {})

    # Извлекаем ID пользователя (в MAX это sender, в отличие от Telegram)
    user_id = (
        msg.get("sender", {}).get("user_id") or 
        msg.get("recipient", {}).get("user_id") or 
        data.get("chat_id") or 
        callback.get("user", {}).get("user_id")
    )
    
    text = msg.get("body", {}).get("text", "").strip()
    payload = callback.get("payload", "").strip()

    # --- Запуск бота ---
    if ut == "bot_started" or text.startswith("/start") or (msg and data.get("payload") is not None):
        # Определяем источник (сайт или нет)
        payload_start = (data.get("payload") or "").lower() or (text.split(maxsplit=1)[1].strip().lower() if len(text.split()) > 1 else "")
        head = "Вижу, вы с сайта more-power.ru.\n\n" if payload_start == "site" else ""
        
        if user_id:
            await max_send(user_id,
                f"Здравствуйте! 👋\n\n{head}Я помощник More Power — инженерный бутик автономных систем.\n\n"
                "Помогу рассчитать систему резервирования для вашего дома, "
                "расскажу о комплектах и монтаже.\n\n"
                "Выберите интересующий пункт:",
                keyboard=main_menu()
            )
        return {"ok": True}

    # --- Обработка нажатий на кнопки (callbacks) ---
    if ut == "message_callback":
        if not user_id:
            return {"ok": True}
        if payload == "calc":
            await max_send(user_id, CALC_TEXT, keyboard=main_menu())
        elif payload == "prices":
            await max_send(user_id, PRICES_TEXT, keyboard=main_menu())
        elif payload == "kit":
            await max_send(user_id, KIT_TEXT, keyboard=main_menu())
        elif payload == "process":
            await max_send(user_id, PROCESS_TEXT, keyboard=main_menu())
        elif payload == "contact":
            await max_send(user_id, CONTACT_TEXT)
        return {"ok": True}

    # --- Новое сообщение (текст) ---
    if ut == "message_created" or (msg and not ut):
        if not user_id or not text:
            return {"ok": True}

        # Проверка нажатия на кнопки (если пользователь напишет текст кнопки)
        if text == "📊 Рассчитать автономию":
            await max_send(user_id, CALC_TEXT, keyboard=main_menu())
            return {"ok": True}
        elif text == "💰 Узнать цены":
            await max_send(user_id, PRICES_TEXT, keyboard=main_menu())
            return {"ok": True}
        elif text == "📋 Что входит в комплект":
            await max_send(user_id, KIT_TEXT, keyboard=main_menu())
            return {"ok": True}
        elif text == "⚙️ Как проходит монтаж":
            await max_send(user_id, PROCESS_TEXT, keyboard=main_menu())
            return {"ok": True}
        elif text == "📞 Связаться с инженером":
            await max_send(user_id, CONTACT_TEXT)
            return {"ok": True}

        # Сбор заявки (если больше 3 строк)
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        if len(lines) >= 3:
            sender = msg.get("sender", {})
            username = sender.get("username") or sender.get("nickname") or ""
            who = f"@{username}" if username else "без username"
            lead = (f"🔔 Новая заявка (MAX)\n\n👤 {who}\n🆔 {user_id}\n\n"
                    + "\n".join(lines) + f"\n\n⏰ {datetime.now():%d.%m.%Y %H:%M}")
            
            await tg_bot.send_message(ADMIN_ID, lead)
            await max_send(user_id, "✅ Заявка принята! Инженер свяжется в течение 2 часов.", keyboard=main_menu())
        else:
            await max_send(user_id,
                "Спасибо! Инженер ответит в течение 2 часов.\n\n"
                "Чтобы оставить заявку, напишите в одном сообщении:\n"
                "1. Город\n2. Площадь (м²)\n3. Газ. котёл\n4. Телефон или @telegram",
                keyboard=main_menu()
            )
        return {"ok": True}

    return {"ok": True}

logger.info("MAX webhook module loaded (Full menu version)")
