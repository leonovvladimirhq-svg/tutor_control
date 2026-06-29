"""Вспомогательные функции: время по Москве, форматирование денег и дат."""
from __future__ import annotations

import html
from datetime import datetime
from zoneinfo import ZoneInfo

from .config import config

TZ = ZoneInfo(config.tz)


def now() -> datetime:
    """Текущее время в настроенном часовом поясе (по умолчанию Москва)."""
    return datetime.now(TZ)


def today_iso() -> str:
    """Сегодняшняя дата в формате YYYY-MM-DD (по Москве)."""
    return now().strftime("%Y-%m-%d")


def now_iso() -> str:
    """Текущая метка времени ISO (по Москве)."""
    return now().strftime("%Y-%m-%d %H:%M:%S")


def fmt_date(iso: str) -> str:
    """YYYY-MM-DD -> DD.MM.YYYY."""
    try:
        return datetime.strptime(iso[:10], "%Y-%m-%d").strftime("%d.%m.%Y")
    except ValueError:
        return iso


def fmt_money(amount: int) -> str:
    """Сумма с разделителями тысяч и знаком рубля: 12000 -> '12 000 ₽'."""
    sign = "−" if amount < 0 else ""
    body = f"{abs(int(amount)):,}".replace(",", " ")
    return f"{sign}{body} ₽"


def balance_line(balance: int, rate: int) -> str:
    """Строка баланса для карточки ученика с цветовым индикатором."""
    if balance < 0:
        info = "🔴 <b>{}</b>".format(fmt_money(balance))
        info += "  (задолженность)"
    elif balance == 0:
        info = "⚪️ <b>0 ₽</b>"
    else:
        lessons_left = balance // rate if rate > 0 else 0
        info = "🟢 <b>{}</b>".format(fmt_money(balance))
        if rate > 0:
            info += f"  (~{lessons_left} зан.)"
    return info


def esc(text: str) -> str:
    """Экранирование текста для HTML-режима Telegram."""
    return html.escape(text, quote=False)


def valid_time(text: str) -> str | None:
    """Проверяет строку 'ЧЧ:ММ' и возвращает нормализованный вид или None."""
    text = text.strip().replace(".", ":").replace(" ", "")
    parts = text.split(":")
    if len(parts) != 2:
        return None
    try:
        h, m = int(parts[0]), int(parts[1])
    except ValueError:
        return None
    if 0 <= h <= 23 and 0 <= m <= 59:
        return f"{h:02d}:{m:02d}"
    return None
