import os
import logging
from datetime import datetime
import urllib3

import httpx
from fastapi import FastAPI, Request

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

# Отключаем предупреждения SSL (для MAX API с российским сертификатом)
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


async def max_send(chat_id, text):
    """Отправка сообщения пользователю в MAX (без проверки SSL)."""
    try:
        async with httpx.AsyncClient(timeout=10, verify=False) as c:
            r = await c.post(f"{MAX_API}/messages", headers=MAX_HEADERS,
                             json={"chat_id": chat_id, "text": text})
            if r.status_code != 200:
                logger.error(f"MAX send {r.status_code}: {r.text}")
    except Exception as e:
        logger.error(f"MAX send error: {e}")


@app.post("/api/max-webhook")
async def max_webhook(request: Request):
    logger.info("=== MAX WEBHOOK CALLED ===")
    data = await request.json()
    logger.info(f"MAX data: {data}")

    # MAX может слать события с update_type или без него
    ut = data.get("update_type", "")
    msg = data.get("message", {})

    # --- Запуск бота (диплинк ?start=site) ---
    if ut == "bot_started" or (msg and data.get("payload") is not None):
        chat_id = data.get("chat_id") or msg.get("recipient", {}).get("chat_id")
        payload = (data.get("payload") or "").lower()
        head = "Вижу, вы с сайта more-power.ru.\n\n" if payload == "site" else ""
        if chat_id:
            await max_send(chat_id,
                f"Здравствуйте! 👋\n\n{head}Я помощник More Power — инженерный бутик автономных систем.\n\n"
                "Напишите вопрос или отправьте заявку в ОДНОМ сообщении 4 строки:\n"
                "1. Город\n2. Площадь (м²)\n3. Газ. котёл (да/нет/планируется)\n4. Телефон или @telegram")
        return {"ok": True}

    # --- Новое сообщение ---
    if ut == "message_created" or (msg and not ut):
        recipient = msg.get("recipient", {})
        sender = msg.get("sender", {})
        body = msg.get("body", {})

        # Правильные пути к данным в MAX (из логов)
        chat_id = recipient.get("chat_id") or data.get("chat_id")
        user_id = recipient.get("user_id") or sender.get("user_id")
        username = sender.get("username") or sender.get("nickname") or ""
        text = (body.get("text") or "").strip()

        if not chat_id or not text:
            logger.warning(f"MAX: нет chat_id/text: {data}")
            return {"ok": True}

        lines = [l.strip() for l in text.splitlines() if l.strip()]
        if len(lines) >= 3:
            who = f"@{username}" if username else "без username"
            lead = (f"🔔 Новая заявка (MAX)\n\n👤 {who}\n🆔 {user_id}\n\n"
                    + "\n".join(lines) + f"\n\n⏰ {datetime.now():%d.%m.%Y %H:%M}")
            await tg_bot.send_message(ADMIN_ID, lead)
            await max_send(chat_id, "✅ Заявка принята! Инженер свяжется в течение 2 часов.")
        else:
            await max_send(chat_id,
                "Спасибо! Инженер ответит в течение 2 часов.\n\n"
                "Чтобы оставить заявку, напишите в одном сообщении:\n"
                "1. Город\n2. Площадь (м²)\n3. Газ. котёл\n4. Телефон или @telegram")
        return {"ok": True}

    return {"ok": True}


logger.info("MAX webhook module loaded")
