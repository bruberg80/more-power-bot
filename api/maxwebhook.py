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


async def max_send(user_id, text):
    """Отправка сообщения пользователю в MAX."""
    try:
        async with httpx.AsyncClient(timeout=10, verify=False) as c:
            # Формат 1: recipient с user_id
            payload1 = {
                "recipient": {"user_id": user_id},
                "body": {"text": text}
            }
            logger.info(f"MAX send payload1: {payload1}")
            r1 = await c.post(f"{MAX_API}/messages", headers=MAX_HEADERS, json=payload1)
            logger.info(f"MAX send response1: {r1.status_code} {r1.text}")
            
            if r1.status_code != 200:
                # Формат 2: recipient с chat_id как строка
                payload2 = {
                    "recipient": {"chat_id": str(user_id)},
                    "body": {"text": text}
                }
                logger.info(f"MAX send payload2: {payload2}")
                r2 = await c.post(f"{MAX_API}/messages", headers=MAX_HEADERS, json=payload2)
                logger.info(f"MAX send response2: {r2.status_code} {r2.text}")
    except Exception as e:
        logger.error(f"MAX send error: {e}")


@app.post("/api/max-webhook")
async def max_webhook(request: Request):
    logger.info("=== MAX WEBHOOK CALLED ===")
    data = await request.json()
    logger.info(f"MAX data: {data}")

    ut = data.get("update_type", "")
    msg = data.get("message", {})

    # --- Запуск бота ---
    if ut == "bot_started" or (msg and data.get("payload") is not None):
        recipient = msg.get("recipient", {})
        user_id = recipient.get("user_id") or data.get("chat_id")
        payload = (data.get("payload") or "").lower()
        head = "Вижу, вы с сайта more-power.ru.\n\n" if payload == "site" else ""
        if user_id:
            await max_send(user_id,
                f"Здравствуйте! 👋\n\n{head}Я помощник More Power — инженерный бутик автономных систем.\n\n"
                "Напишите вопрос или отправьте заявку в ОДНОМ сообщении 4 строки:\n"
                "1. Город\n2. Площадь (м²)\n3. Газ. котёл (да/нет/планируется)\n4. Телефон или @telegram")
        return {"ok": True}

    # --- Новое сообщение ---
    if ut == "message_created" or (msg and not ut):
        recipient = msg.get("recipient", {})
        sender = msg.get("sender", {})
        body = msg.get("body", {})

        user_id = recipient.get("user_id")
        username = sender.get("username") or sender.get("nickname") or ""
        text = (body.get("text") or "").strip()

        if not user_id or not text:
            logger.warning(f"MAX: нет user_id/text: {data}")
            return {"ok": True}

        lines = [l.strip() for l in text.splitlines() if l.strip()]
        if len(lines) >= 3:
            who = f"@{username}" if username else "без username"
            lead = (f"🔔 Новая заявка (MAX)\n\n👤 {who}\n🆔 {user_id}\n\n"
                    + "\n".join(lines) + f"\n\n⏰ {datetime.now():%d.%m.%Y %H:%M}")
            await tg_bot.send_message(ADMIN_ID, lead)
            await max_send(user_id, "✅ Заявка принята! Инженер свяжется в течение 2 часов.")
        else:
            await max_send(user_id,
                "Спасибо! Инженер ответит в течение 2 часов.\n\n"
                "Чтобы оставить заявку, напишите в одном сообщении:\n"
                "1. Город\n2. Площадь (м²)\n3. Газ. котёл\n4. Телефон или @telegram")
        return {"ok": True}

    return {"ok": True}


logger.info("MAX webhook module loaded")
