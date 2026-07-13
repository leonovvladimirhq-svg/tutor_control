"""Конфигурация бота: читается из переменных окружения / файла .env."""
from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    bot_token: str
    tz: str
    db_path: str
    default_alert_time: str  # "ЧЧ:ММ"

    # Telegram ID преподавателей — полный доступ к функционалу
    teacher_ids: tuple[int, ...] = ()

    # Сколько учеников показывать на одной странице списка
    students_per_page: int = 6
    # Сколько операций показывать на одной странице истории
    history_per_page: int = 8
    # Сколько последних операций хранить в истории (для отображения)
    history_limit: int = 50
    # Быстрые суммы оплаты (₽)
    quick_amounts: tuple[int, ...] = (1200, 1500, 5000, 6000)


# ID преподавателей по умолчанию, если TEACHER_IDS не задан в окружении.
# Это не секрет — просто числовые Telegram ID, кому открыт полный функционал.
DEFAULT_TEACHER_IDS: tuple[int, ...] = (1207677014, 495081235, 6582798834)


def _parse_ids(raw: str) -> tuple[int, ...]:
    ids: list[int] = []
    for part in raw.replace(";", ",").split(","):
        part = part.strip()
        if part.isdigit():
            ids.append(int(part))
    return tuple(ids)


def load_config() -> Config:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            "Не задан BOT_TOKEN. Создайте файл .env (по образцу .env.example) "
            "и пропишите токен бота."
        )
    teacher_ids = _parse_ids(os.getenv("TEACHER_IDS", "")) or DEFAULT_TEACHER_IDS
    return Config(
        bot_token=token,
        tz=os.getenv("TZ", "Europe/Moscow").strip() or "Europe/Moscow",
        db_path=os.getenv("DB_PATH", "tutor.db").strip() or "tutor.db",
        default_alert_time=os.getenv("DEFAULT_ALERT_TIME", "21:00").strip() or "21:00",
        teacher_ids=teacher_ids,
    )


config = load_config()
