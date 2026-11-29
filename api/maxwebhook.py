"""MAX-бот More Power: меню, автоматические ответы, заявки в канал.

Один файл без внешних зависимостей — чтобы Vercel не тянул пакеты и ничего
не ломалось на сборке. Запускается как Vercel Python-функция:
  POST /api/max-webhook  — события от MAX
  GET  /api/max-webhook?setup=КЛЮЧ — разовая настройка подписки и команд

Почему встроены сертификаты: MAX с 2026 отдаёт API на platform-api2.max.ru
с сертификатом УЦ Минцифры, которого нет в стандартных хранилищах. Без него
любой запрос падает с UNABLE_TO_GET_ISSUER_CERT_LOCALLY. Сертификаты публичные.
"""

import hashlib
import hmac
import html
import json
import os
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler

# ===== Сертификаты УЦ Минцифры (публичные, gu-st.ru) =====
RU_ROOT_CA = """-----BEGIN CERTIFICATE-----
MIIFwjCCA6qgAwIBAgICEAAwDQYJKoZIhvcNAQELBQAwcDELMAkGA1UEBhMCUlUx
PzA9BgNVBAoMNlRoZSBNaW5pc3RyeSBvZiBEaWdpdGFsIERldmVsb3BtZW50IGFu
ZCBDb21tdW5pY2F0aW9uczEgMB4GA1UEAwwXUnVzc2lhbiBUcnVzdGVkIFJvb3Qg
Q0EwHhcNMjIwMzAxMjEwNDE1WhcNMzIwMjI3MjEwNDE1WjBwMQswCQYDVQQGEwJS
VTE/MD0GA1UECgw2VGhlIE1pbmlzdHJ5IG9mIERpZ2l0YWwgRGV2ZWxvcG1lbnQg
YW5kIENvbW11bmljYXRpb25zMSAwHgYDVQQDDBdSdXNzaWFuIFRydXN0ZWQgUm9v
dCBDQTCCAiIwDQYJKoZIhvcNAQEBBQADggIPADCCAgoCggIBAMfFOZ8pUAL3+r2n
qqE0Zp52selXsKGFYoG0GM5bwz1bSFtCt+AZQMhkWQheI3poZAToYJu69pHLKS6Q
XBiwBC1cvzYmUYKMYZC7jE5YhEU2bSL0mX7NaMxMDmH2/NwuOVRj8OImVa5s1F4U
zn4Kv3PFlDBjjSjXKVY9kmjUBsXQrIHeaqmUIsPIlNWUnimXS0I0abExqkbdrXbX
YwCOXhOO2pDUx3ckmJlCMUGacUTnylyQW2VsJIyIGA8V0xzdaeUXg0VZ6ZmNUr5Y
Ber/EAOLPb8NYpsAhJe2mXjMB/J9HNsoFMBFJ0lLOT/+dQvjbdRZoOT8eqJpWnVD
U+QL/qEZnz57N88OWM3rabJkRNdU/Z7x5SFIM9FrqtN8xewsiBWBI0K6XFuOBOTD
4V08o4TzJ8+Ccq5XlCUW2L48pZNCYuBDfBh7FxkB7qDgGDiaftEkZZfApRg2E+M9
G8wkNKTPLDc4wH0FDTijhgxR3Y4PiS1HL2Zhw7bD3CbslmEGgfnnZojNkJtcLeBH
BLa52/dSwNU4WWLubaYSiAmA9IUMX1/RpfpxOxd4Ykmhz97oFbUaDJFipIggx5sX
ePAlkTdWnv+RWBxlJwMQ25oEHmRguNYf4Zr/Rxr9cS93Y+mdXIZaBEE0KS2iLRqa
OiWBki9IMQU4phqPOBAaG7A+eP8PAgMBAAGjZjBkMB0GA1UdDgQWBBTh0YHlzlpf
BKrS6badZrHF+qwshzAfBgNVHSMEGDAWgBTh0YHlzlpfBKrS6badZrHF+qwshzAS
BgNVHRMBAf8ECDAGAQH/AgEEMA4GA1UdDwEB/wQEAwIBhjANBgkqhkiG9w0BAQsF
AAOCAgEAALIY1wkilt/urfEVM5vKzr6utOeDWCUczmWX/RX4ljpRdgF+5fAIS4vH
tmXkqpSCOVeWUrJV9QvZn6L227ZwuE15cWi8DCDal3Ue90WgAJJZMfTshN4OI8cq
W9E4EG9wglbEtMnObHlms8F3CHmrw3k6KmUkWGoa+/ENmcVl68u/cMRl1JbW2bM+
/3A+SAg2c6iPDlehczKx2oa95QW0SkPPWGuNA/CE8CpyANIhu9XFrj3RQ3EqeRcS
AQQod1RNuHpfETLU/A2gMmvn/w/sx7TB3W5BPs6rprOA37tutPq9u6FTZOcG1Oqj
C/B7yTqgI7rbyvox7DEXoX7rIiEqyNNUguTk/u3SZ4VXE2kmxdmSh3TQvybfbnXV
4JbCZVaqiZraqc7oZMnRoWrXRG3ztbnbes/9qhRGI7PqXqeKJBztxRTEVj8ONs1d
WN5szTwaPIvhkhO3CO5ErU2rVdUr89wKpNXbBODFKRtgxUT70YpmJ46VVaqdAhOZ
D9EUUn4YaeLaS8AjSF/h7UkjOibNc4qVDiPP+rkehFWM66PVnP1Msh93tc+taIfC
EYVMxjh8zNbFuoc7fzvvrFILLe7ifvEIUqSVIC/AzplM/Jxw7buXFeGP1qVCBEHq
391d/9RAfaZ12zkwFsl+IKwE/OZxW8AHa9i1p4GO0YSNuczzEm4=
-----END CERTIFICATE-----
"""

RU_SUB_CA = """-----BEGIN CERTIFICATE-----
MIIHQjCCBSqgAwIBAgICEAIwDQYJKoZIhvcNAQELBQAwcDELMAkGA1UEBhMCUlUx
PzA9BgNVBAoMNlRoZSBNaW5pc3RyeSBvZiBEaWdpdGFsIERldmVsb3BtZW50IGFu
ZCBDb21tdW5pY2F0aW9uczEgMB4GA1UEAwwXUnVzc2lhbiBUcnVzdGVkIFJvb3Qg
Q0EwHhcNMjIwMzAyMTEyNTE5WhcNMjcwMzA2MTEyNTE5WjBvMQswCQYDVQQGEwJS
VTE/MD0GA1UECgw2VGhlIE1pbmlzdHJ5IG9mIERpZ2l0YWwgRGV2ZWxvcG1lbnQg
YW5kIENvbW11bmljYXRpb25zMR8wHQYDVQQDDBZSdXNzaWFuIFRydXN0ZWQgU3Vi
IENBMIICIjANBgkqhkiG9w0BAQEFAAOCAg8AMIICCgKCAgEA9YPqBKOk19NFymrE
wehzrhBEgT2atLezpduB24mQ7CiOa/HVpFCDRZzdxqlh8drku408/tTmWzlNH/br
HuQhZ/miWKOf35lpKzjyBd6TPM23uAfJvEOQ2/dnKGGJbsUo1/udKSvxQwVHpVv3
S80OlluKfhWPDEXQpgyFqIzPoxIQTLZ0deirZwMVHarZ5u8HqHetRuAtmO2ZDGQn
vVOJYAjls+Hiueq7Lj7Oce7CQsTwVZeP+XQx28PAaEZ3y6sQEt6rL06ddpSdoTMp
BnCqTbxW+eWMyjkIn6t9GBtUV45yB1EkHNnj2Ex4GwCiN9T84QQjKSr+8f0psGrZ
vPbCbQAwNFJjisLixnjlGPLKa5vOmNwIh/LAyUW5DjpkCx004LPDuqPpFsKXNKpa
L2Dm6uc0x4Jo5m+gUTVORB6hOSzWnWDj2GWfomLzzyjG81DRGFBpco/O93zecsIN
3SL2Ysjpq1zdoS01CMYxie//9zWvYwzI25/OZigtnpCIrcd2j1Y6dMUFQAzAtHE+
qsXflSL8HIS+IJEFIQobLlYhHkoE3avgNx5jlu+OLYe0dF0Ykx1PGNjbwqvTX37R
Cn32NMjlotW2QcGEZhDKj+3urZizp5xdTPZitA+aEjZM/Ni71VOdiOP0igbw6asZ
2fxdozZ1TnSSYNYvNATwthNmZysCAwEAAaOCAeUwggHhMBIGA1UdEwEB/wQIMAYB
Af8CAQAwDgYDVR0PAQH/BAQDAgGGMB0GA1UdDgQWBBTR4XENCy2BTm6KSo9MI7NM
XqtpCzAfBgNVHSMEGDAWgBTh0YHlzlpfBKrS6badZrHF+qwshzCBxwYIKwYBBQUH
AQEEgbowgbcwOwYIKwYBBQUHMAKGL2h0dHA6Ly9yb3N0ZWxlY29tLnJ1L2NkcC9y
b290Y2Ffc3NsX3JzYTIwMjIuY3J0MDsGCCsGAQUFBzAChi9odHRwOi8vY29tcGFu
eS5ydC5ydS9jZHAvcm9vdGNhX3NzbF9yc2EyMDIyLmNydDA7BggrBgEFBQcwAoYv
aHR0cDovL3JlZXN0ci1wa2kucnUvY2RwL3Jvb3RjYV9zc2xfcnNhMjAyMi5jcnQw
gbAGA1UdHwSBqDCBpTA1oDOgMYYvaHR0cDovL3Jvc3RlbGVjb20ucnUvY2RwL3Jv
b3RjYV9zc2xfcnNhMjAyMi5jcmwwNaAzoDGGL2h0dHA6Ly9jb21wYW55LnJ0LnJ1
L2NkcC9yb290Y2Ffc3NsX3JzYTIwMjIuY3JsMDWgM6Axhi9odHRwOi8vcmVlc3Ry
LXBraS5ydS9jZHAvcm9vdGNhX3NzbF9yc2EyMDIyLmNybDANBgkqhkiG9w0BAQsF
AAOCAgEARBVzZls79AdiSCpar15dA5Hr/rrT4WbrOfzlpI+xrLeRPrUG6eUWIW4v
Sui1yx3iqGLCjPcKb+HOTwoRMbI6ytP/ndp3TlYua2advYBEhSvjs+4vDZNwXr/D
anbwIWdurZmViQRBDFebpkvnIvru/RpWud/5r624Wp8voZMRtj/cm6aI9LtvBfT9
cfzhOaexI/99c14dyiuk1+6QhdwKaCRTc1mdfNQmnfWNRbfWhWBlK3h4GGE9JK33
Gk8ZS8DMrkdAh0xby4xAQ/mSWAfWrBmfzlOqGyoB1U47WTOeqNbWkkoAP2ys94+s
Jg4NTkiDVtXRF6nr6fYi0bSOvOFg0IQrMXO2Y8gyg9ARdPJwKtvWX8VPADCYMiWH
h4n8bZokIrImVKLDQKHY4jCsND2HHdJfnrdL2YJw1qFskNO4cSNmZydw0Wkgjv9k
F+KxqrDKlB8MZu2Hclph6v/CZ0fQ9YuE8/lsHZ0Qc2HyiSMnvjgK5fDc3TD4fa8F
E8gMNurM+kV8PT8LNIM+4Zs+LKEV8nqRWBaxkIVJGekkVKO8xDBOG/aN62AZKHOe
GcyIdu7yNMMRihGVZCYr8rYiJoKiOzDqOkPkLOPdhtVlgnhowzHDxMHND/E2WA5p
ZHuNM/m0TXt2wTTPL7JH2YC0gPz/BvvSzjksgzU5rLbRyUKQkgU=
-----END CERTIFICATE-----
"""

# ===== Настройки =====
API_BASE = os.environ.get("MAX_API_BASE", "https://platform-api2.max.ru")
SITE_URL = os.environ.get("SITE_URL", "https://www.more-power.ru").rstrip("/")

MAX_TEXT_LEN = 3000
CLEAN_TEXT_LIMIT = 1500
MENU_TTL = 15 * 60
DEDUPE_WINDOW = 10 * 60

MESSAGES_PER_MINUTE = 6
MESSAGES_PER_HOUR = 30
MESSAGES_PER_DAY = 80
APPLICATIONS_PER_HOUR = 3
APPLICATIONS_PER_DAY = 8
APPLICATION_COOLDOWN = 60

ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff"), None)
CONTROL = {code: None for code in range(0, 32) if code not in (9, 10, 13)}

WELCOME_TEXT = (
    "Здравствуйте! 👋\n"
    "Я помощник <b>More Power</b> — инженерный бутик автономных систем.\n\n"
    "Солнечные станции, аккумуляторы LiFePO4, резервирование и умное "
    "распределение нагрузки. Работаем по Югу России под ключ.\n\n"
    "Выберите раздел кнопкой ниже, задайте вопрос или отправьте заявку."
)

MENU_HINT = "\n\n<i>Если ниже нет нужного — нажмите «Оставить заявку».</i>"


# ===== Утилиты =====
def escape(text):
    return html.escape(str(text or ""), quote=False)


def clean_text(raw):
    """Убирает управляющие и нулевые символы, схлопывает пробелы, режет длину."""
    if not raw:
        return ""
    text = str(raw).translate(ZERO_WIDTH).translate(CONTROL)
    text = re.sub(r"[ \t\u00a0]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text[:CLEAN_TEXT_LIMIT]


def count_links(text):
    return len(re.findall(r"https?://|www\.|t\.me/", text or "", flags=re.IGNORECASE))


def digits_count(text):
    return len(re.findall(r"\d", text or ""))


def looks_like_application(text):
    """Заявка без явного режима: несколько строк или телефон."""
    lines = [line for line in (text or "").splitlines() if line.strip()]
    if len(lines) >= 3:
        return True
    return digits_count(text) >= 10


def secret_ok(provided, expected):
    if not expected:
        return True
    return hmac.compare_digest(str(provided or ""), str(expected))


# ===== Клавиатура и ответы меню =====
def keyboard(buttons):
    return [{
        "type": "inline_keyboard",
        "payload": {"buttons": buttons},
    }]


def main_menu():
    return keyboard([
        [
            {"type": "callback", "text": "Услуги и цены", "payload": "menu_prices"},
            {"type": "callback", "text": "Калькулятор", "payload": "menu_calc"},
        ],
        [
            {"type": "callback", "text": "Как проходит монтаж", "payload": "menu_process"},
            {"type": "callback", "text": "Оставить заявку", "payload": "menu_apply"},
        ],
        [
            {"type": "link", "text": "Сайт more-power.ru", "url": SITE_URL + "/"},
        ],
    ])


def menu_with_back(extra_buttons=None):
    rows = list(extra_buttons or [])
    rows.append([{"type": "callback", "text": "← В меню", "payload": "menu_home"}])
    return keyboard(rows)


def answer_prices():
    text = (
        "<b>Услуги и цены</b>\n\n"
        "Три комплекта автономии:\n\n"
        "• <b>Базовый</b> — инвертор 3 кВт, АКБ 10 кВт·ч, щит резервирования. "
        "Критические нагрузки: свет, котёл, холодильник, интернет.\n"
        "• <b>Комфорт</b> — 6 кВт, 20 кВт·ч, солнечные панели 3 кВт, автоматика "
        "Wiren Board с приоритетами нагрузок.\n"
        "• <b>Максимум</b> — 10 кВт, 40 кВт·ч, панели 6 кВт, диспетчеризация "
        "и поддержка 12 месяцев.\n\n"
        "Стоимость считаем по объекту: зависит от нагрузки и оборудования. "
        "Точную смету присылаем после расчёта — цену фиксируем в договоре."
    )
    buttons = [[
        {"type": "link", "text": "Тарифы на сайте", "url": SITE_URL + "/#pricing"},
    ]]
    return text, menu_with_back(buttons)


def answer_calc():
    text = (
        "<b>Калькулятор автономии</b>\n\n"
        "На сайте считает время работы без сети и солнца: ползунки задают ёмкость "
        "АКБ и среднюю нагрузку дома, до 20 кВт.\n\n"
        "Формула: ёмкость × 1000 × КПД инвертора 0,9 × глубина разряда 0,8 ÷ "
        "нагрузка. Например, 32 кВт·ч при нагрузке 0,5 кВт — около 46 часов.\n\n"
        "Скажите вашу нагрузку и я подскажу подходящий комплект."
    )
    buttons = [[
        {"type": "link", "text": "Открыть калькулятор", "url": SITE_URL + "/#calculator"},
    ]]
    return text, menu_with_back(buttons)


def answer_process():
    text = (
        "<b>Как проходит монтаж</b>\n\n"
        "1. <b>Проект и смета</b> — разрабатываем удалённо, подбираем оборудование, "
        "цену фиксируем в договоре.\n"
        "2. <b>Подготовка объекта</b> — вы готовите место по нашему чек-листу: "
        "кабели и площадка под щит.\n"
        "3. <b>Выезд бригады</b> — 3–5 дней: сборка щита, монтаж, программирование.\n"
        "4. <b>Сдача и поддержка</b> — тесты, обучение приложению, удалённая поддержка."
    )
    return text, menu_with_back()


def answer_apply():
    text = (
        "<b>Оставить заявку</b>\n\n"
        "Отправьте <b>одним сообщением</b> четыре строки:\n"
        "1. Город или посёлок\n"
        "2. Площадь дома, м²\n"
        "3. Газовый котёл: есть / нет / планируется\n"
        "4. Телефон или @username в Telegram\n\n"
        "Чем точнее данные — тем быстрее посчитаем. Заявка уходит инженеру "
        "в рабочий канал, ответим в течение 2 часов в рабочее время."
    )
    return text, menu_with_back()


def handle_home():
    return WELCOME_TEXT + MENU_HINT, main_menu()


MENU_ANSWERS = {
    "menu_prices": answer_prices,
    "menu_calc": answer_calc,
    "menu_process": answer_process,
    "menu_apply": answer_apply,
    "menu_home": handle_home,
}


# ===== Автоответы на вопросы =====
FAQ = [
    (("цена", "стоим", "сколько", "прайс", "бюджет"), "price"),
    (("срок", "долго", "быстро", "когда"), "timing"),
    (("гарант",), "warranty"),
    (("аккумулятор", "акб", "lifepo", "батаре"), "battery"),
    (("панел", "солнеч", "солнц"), "solar"),
    (("окупа", "выгод", "экономи"), "payback"),
    (("котёл", "котел"), "boiler"),
    (("монтаж", "установ", "сборк"), "process"),
]

FAQ_ANSWERS = {
    "price": (
        "Стоимость зависит от нагрузки и оборудования — фиксированных цен нет "
        "специально, чтобы не считать по среднему.\n\n"
        "Три ориентира: Базовый, Комфорт и Максимум — состав в разделе «Услуги и цены». "
        "Точную смету присылаем после расчёта нагрузки."
    ),
    "timing": (
        "Проект и смета — обычно 2–3 дня после сбора данных. "
        "Монтаж бригада выполняет за 3–5 дней на объекте. "
        "Сроки фиксируем в договоре."
    ),
    "warranty": (
        "Гарантия на оборудование — по условиям производителя, на монтаж и "
        "программирование — наша. Точные сроки фиксируем в договоре, "
        "чтобы не было расхождений."
    ),
    "battery": (
        "Используем LiFePO4: ресурс 6000+ циклов, это более 15 лет ежедневной "
        "работы без деградации ёмкости. Глубину разряда держим 80 %, чтобы "
        "продлить ресурс."
    ),
    "solar": (
        "Панели ставим от 3 до 6 кВт в зависимости от задачи: подпитка днём "
        "или полная автономия. Точную мощность считаем по вашему потреблению "
        "и инсоляции региона."
    ),
    "payback": (
        "Окупаемость зависит от тарифа, отключений и нагрузки — обещать одну "
        "цифру для всех было бы нечестно. Посчитаем по вашим данным: "
        "пришлите нагрузку и тариф."
    ),
    "boiler": (
        "Газовый котёл держим на приоритетной линии: переключение меньше 10 мс, "
        "котёл не гаснет и не перезагружается. Бойлер и бассейн при блэкауте "
        "отключаются автоматикой, чтобы сохранить заряд."
    ),
    "process": None,
}


def faq_reply(text):
    lowered = (text or "").lower()
    for keywords, key in FAQ:
        if any(word in lowered for word in keywords):
            if key == "process":
                body, attachments = answer_process()
                return body, attachments
            body = FAQ_ANSWERS.get(key)
            if body:
                return body + MENU_HINT, main_menu()
    return None


def unknown_reply():
    text = (
        "Не нашёл готового ответа на этот вопрос — не буду угадывать.\n\n"
        "Нажмите <b>«Оставить заявку»</b>, и вопрос уйдёт инженеру в рабочий канал: "
        "ответим в течение 2 часов в рабочее время."
    )
    return text, keyboard([
        [{"type": "callback", "text": "Оставить заявку", "payload": "menu_apply"}],
        [{"type": "callback", "text": "Услуги и цены", "payload": "menu_prices"}],
    ])


# ===== Формат заявки для канала =====
def format_application(update, text):
    message = update.get("message") or {}
    sender = message.get("sender") or {}
    name = " ".join(p for p in (sender.get("first_name"), sender.get("last_name")) if p) \
        or sender.get("name") or "Без имени"
    username = sender.get("username")
    user_id = sender.get("user_id") or (message.get("recipient") or {}).get("user_id") or "—"
    when = time.strftime("%d.%m.%Y %H:%M", time.localtime((message.get("timestamp") or 0) / 1000 or time.time()))
    who = "@" + username if username else "без @username"

    lines = [
        "🔔 <b>Новая заявка из MAX</b>",
        "",
        "👤 <b>" + escape(name) + "</b> (" + escape(who) + ", id " + escape(user_id) + ")",
        "",
        escape(text),
        "",
        "🕒 " + escape(when),
    ]
    return "\n".join(lines)[:MAX_TEXT_LEN]


# ===== Состояние и лимиты =====
class State:
    """Счётчики частоты, дедупликация и режим ожидания заявки."""

    def __init__(self):
        self.messages = defaultdict(deque)
        self.applications = defaultdict(deque)
        self.last_text = {}
        self.mode = {}

    @staticmethod
    def _recent(bucket, now, window):
        while bucket and now - bucket[0] > window:
            bucket.popleft()

    def allow_message(self, user_id, now):
        bucket = self.messages[user_id]
        self._recent(bucket, now, 24 * 3600)
        per_minute = sum(1 for ts in bucket if now - ts <= 60)
        per_hour = sum(1 for ts in bucket if now - ts <= 3600)
        if per_minute >= MESSAGES_PER_MINUTE or per_hour >= MESSAGES_PER_HOUR:
            return False
        if len(bucket) >= MESSAGES_PER_DAY:
            return False
        bucket.append(now)
        return True

    def is_duplicate(self, user_id, text, now):
        signature = (user_id, hashlib.sha256((text or "").encode("utf-8")).hexdigest())
        previous = self.last_text.get(signature)
        if previous is not None and now - previous < DEDUPE_WINDOW:
            return True
        self.last_text[signature] = now
        return False

    def allow_application(self, user_id, now):
        bucket = self.applications[user_id]
        self._recent(bucket, now, 24 * 3600)
        per_hour = sum(1 for ts in bucket if now - ts <= 3600)
        if per_hour >= APPLICATIONS_PER_HOUR or len(bucket) >= APPLICATIONS_PER_DAY:
            return False
        if bucket and now - bucket[-1] < APPLICATION_COOLDOWN:
            return False
        bucket.append(now)
        return True

    def set_mode(self, user_id, mode, now):
        self.mode[user_id] = (mode, now)

    def get_mode(self, user_id, now):
        entry = self.mode.get(user_id)
        if not entry:
            return None
        mode, ts = entry
        if now - ts > MENU_TTL:
            self.mode.pop(user_id, None)
            return None
        return mode

    def clear_mode(self, user_id):
        self.mode.pop(user_id, None)


STATE = State()


# ===== Действия =====
def action_send(user_id, text, attachments=None):
    return {"type": "send", "user_id": user_id, "text": text, "attachments": attachments}


def action_send_chat(chat_id, text, attachments=None):
    return {"type": "send_chat", "chat_id": chat_id, "text": text, "attachments": attachments}


def action_answer(callback_id, text, attachments=None):
    return {"type": "answer", "callback_id": callback_id, "text": text, "attachments": attachments}


def action_channel(chat_id, text):
    return {"type": "channel", "chat_id": chat_id, "text": text}


def blocked_users():
    raw = os.environ.get("BLOCKED_USER_IDS", "")
    return {item.strip() for item in raw.split(",") if item.strip()}


def channel_id():
    return os.environ.get("MAX_CHANNEL_ID", "").strip()


# ===== Обработка события =====
def handle_update(update, state, now=None):
    """Чистая логика: возвращает список действий, без сетевых вызовов."""
    now = time.time() if now is None else now
    update_type = (update or {}).get("update_type")
    actions = []

    # Бота добавили в чат или канал — сразу подсказываем ID для настройки
    if update_type == "bot_added":
        chat_id = update.get("chat_id")
        if not chat_id:
            return []
        kind = "канала" if update.get("is_channel") else "чата"
        return [action_send_chat(
            chat_id,
            "✅ Бот подключён к этому %s.\n\n"
            "ID для настройки: <code>%s</code>\n\n"
            "Укажите его в переменной окружения <code>MAX_CHANNEL_ID</code>, "
            "чтобы заявки приходили сюда." % (kind, escape(chat_id)),
        )]

    if update_type == "bot_started":
        user = update.get("user") or {}
        user_id = update.get("chat_id") or user.get("user_id")
        if not user_id:
            return []
        state.clear_mode(user_id)
        intro = ""
        if (update.get("payload") or "").lower() == "site":
            intro = "Вижу, вы пришли с сайта more-power.ru.\n\n"
        return [action_send(user_id, intro + WELCOME_TEXT + MENU_HINT, main_menu())]

    if update_type == "message_callback":
        return handle_callback(update, state, now)

    if update_type != "message_created":
        return []

    message = update.get("message") or {}
    recipient = message.get("recipient") or {}
    sender = message.get("sender") or {}

    # Посты в канале и сообщения от ботов игнорируем — иначе циклы и мусор
    if recipient.get("chat_type") != "dialog":
        return []
    if sender.get("is_bot"):
        return []

    user_id = recipient.get("user_id") or sender.get("user_id")
    if not user_id:
        return []
    if str(user_id) in blocked_users():
        return []

    text = clean_text((message.get("body") or {}).get("text"))
    if not text:
        return []

    if not state.allow_message(user_id, now):
        return []
    if state.is_duplicate(user_id, text, now):
        return []

    lowered = text.lower()
    if lowered in ("/start", "start", "старт", "начать", "меню", "menu"):
        return [action_send(user_id, WELCOME_TEXT + MENU_HINT, main_menu())]

    target_channel = channel_id()
    mode = state.get_mode(user_id, now)
    wants_application = mode == "apply" or looks_like_application(text)

    if wants_application and target_channel:
        if count_links(text) >= 2:
            state.clear_mode(user_id)
            return [action_send(
                user_id,
                "В сообщении слишком много ссылок — такие заявки не пересылаю, "
                "это защита от спама.\n\nОпишите задачу текстом: город, площадь, котёл, контакт.",
                main_menu(),
            )]
        if len(text) < 10:
            return [action_send(user_id, "Добавьте пару деталей: город и площадь — и я передам заявку.", main_menu())]
        if not state.allow_application(user_id, now):
            state.clear_mode(user_id)
            return [action_send(
                user_id,
                "Слишком много заявок подряд — подождите немного и напишите снова.\n\n"
                "Если вопрос срочный, позвонить не сможем: мы на текстовой связи.",
                main_menu(),
            )]

        state.clear_mode(user_id)
        actions.append(action_channel(target_channel, format_application(update, text)))
        actions.append(action_send(
            user_id,
            "✅ <b>Заявка отправлена</b>\n\n"
            "Инженер ответит в течение 2 часов в рабочее время. "
            "Если нужно уточнить детали — просто напишите здесь.",
            main_menu(),
        ))
        return actions

    faq = faq_reply(text)
    if faq:
        body, attachments = faq
        return [action_send(user_id, body, attachments)]

    body, attachments = unknown_reply()
    return [action_send(user_id, body, attachments)]


def handle_callback(update, state, now):
    callback = update.get("callback") or {}
    payload = (callback.get("payload") or "").strip()
    user_id = (callback.get("user") or {}).get("user_id") or update.get("chat_id")
    callback_id = callback.get("callback_id")
    if not user_id or not callback_id:
        return []
    if str(user_id) in blocked_users():
        return []

    handler_fn = MENU_ANSWERS.get(payload)
    if not handler_fn:
        text, attachments = unknown_reply()
        return [action_answer(callback_id, text, attachments)]

    text, attachments = handler_fn()
    if payload == "menu_apply":
        state.set_mode(user_id, "apply", now)
    elif payload in ("menu_home", "menu_prices", "menu_calc", "menu_process"):
        state.clear_mode(user_id)

    return [action_answer(callback_id, text, attachments)]


# ===== Вызовы MAX API =====
class MaxApiError(Exception):
    pass


def _ssl_context():
    context = ssl.create_default_context()
    context.load_verify_locations(cadata=RU_ROOT_CA + RU_SUB_CA)
    return context


def api_call(method, path, query=None, payload=None):
    token = os.environ.get("MAX_BOT_TOKEN")
    if not token:
        raise MaxApiError("MAX_BOT_TOKEN не задан")

    url = API_BASE + path
    if query:
        url += "?" + urllib.parse.urlencode(query)

    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": token,
        "Content-Type": "application/json",
        "User-Agent": "more-power-max-bot/1.0",
    })

    try:
        with urllib.request.urlopen(request, timeout=12, context=_ssl_context()) as response:
            body = response.read().decode("utf-8", "replace")
            return response.status, (json.loads(body) if body.strip() else {})
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")[:300]
        raise MaxApiError("HTTP %s: %s" % (error.code, detail))
    except urllib.error.URLError as error:
        raise MaxApiError("сетевая ошибка: %s" % error.reason)


def message_body(text, attachments=None):
    body = {"text": text[:MAX_TEXT_LEN], "format": "html", "notify": True}
    if attachments:
        body["attachments"] = attachments
    return body


def execute(actions):
    """Выполняет план действий; возвращает список ошибок, не прерываясь на первой."""
    errors = []
    for action in actions:
        try:
            if action["type"] == "send":
                api_call("POST", "/messages", {"user_id": action["user_id"]},
                         message_body(action["text"], action.get("attachments")))
            elif action["type"] == "send_chat":
                api_call("POST", "/messages", {"chat_id": action["chat_id"]},
                         message_body(action["text"], action.get("attachments")))
            elif action["type"] == "answer":
                api_call("POST", "/answers", {"callback_id": action["callback_id"]},
                         {"message": message_body(action["text"], action.get("attachments"))})
            elif action["type"] == "channel":
                api_call("POST", "/messages", {"chat_id": action["chat_id"]},
                         message_body(action["text"]))
        except Exception as error:  # noqa: BLE001 — сбой одного действия не должен ронять вебхук
            errors.append("%s: %s" % (action.get("type"), error))
    return errors


# ===== Разовая настройка =====
def run_setup():
    webhook_url = os.environ.get("WEBHOOK_URL", "").strip()
    secret = os.environ.get("MAX_WEBHOOK_SECRET", "").strip()
    if not webhook_url:
        return {"ok": False, "error": "WEBHOOK_URL не задан"}

    result = {}
    status, body = api_call("PATCH", "/me/commands", None, {
        "commands": [
            {"name": "start", "description": "Меню и приветствие"},
            {"name": "menu", "description": "Показать меню"},
        ]
    })
    result["commands"] = {"status": status, "body": body}

    payload = {"url": webhook_url, "update_types": ["message_created", "bot_started", "message_callback"]}
    if secret:
        payload["secret"] = secret
    status, body = api_call("POST", "/subscriptions", None, payload)
    result["subscription"] = {"status": status, "body": body}

    status, body = api_call("GET", "/subscriptions")
    result["current"] = {"status": status, "body": body}
    result["ok"] = True
    return result


# ===== HTTP-обработчик Vercel =====
class handler(BaseHTTPRequestHandler):
    server_version = "MorePowerMaxBot/1.0"

    def _json(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        query = urllib.parse.parse_qs(parsed.query)
        setup_key = os.environ.get("SETUP_KEY", "")

        if query.get("setup", [""])[0] and secret_ok(query["setup"][0], setup_key):
            try:
                self._json(200, run_setup())
            except Exception as error:  # noqa: BLE001
                self._json(500, {"ok": False, "error": str(error)})
            return

        self._json(200, {
            "ok": True,
            "service": "more-power-max-bot",
            "site": SITE_URL,
            "channel_configured": bool(channel_id()),
        })

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""

        if not secret_ok(self.headers.get("X-Max-Bot-Api-Secret"), os.environ.get("MAX_WEBHOOK_SECRET", "")):
            self._json(401, {"ok": False, "error": "bad secret"})
            return

        try:
            update = json.loads(raw.decode("utf-8") or "{}")
        except ValueError:
            self._json(400, {"ok": False, "error": "bad json"})
            return

        try:
            actions = handle_update(update, STATE)
            errors = execute(actions)
            self._json(200, {"ok": True, "actions": len(actions), "errors": errors})
        except Exception as error:  # noqa: BLE001 — всегда 200, чтобы MAX не зациклил повторы
            self._json(200, {"ok": True, "error": str(error)})
