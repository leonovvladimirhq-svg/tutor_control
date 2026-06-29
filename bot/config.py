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

    # Сколько учеников показывать на одной странице списка
    students_per_page: int = 6
    # Сколько операций показывать на одной странице истории
    history_per_page: int = 8
    # Сколько последних операций хранить в истории (для отображения)
    history_limit: int = 50
    # Быстрые суммы оплаты (₽)
    quick_amounts: tuple[int, ...] = (1200, 1500, 5000, 6000)


def load_config() -> Config:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            "Не задан BOT_TOKEN. Создайте файл .env (по образцу .env.example) "
            "и пропишите токен бота."
        )
    return Config(
        bot_token=token,
        tz=os.getenv("TZ", "Europe/Moscow").strip() or "Europe/Moscow",
        db_path=os.getenv("DB_PATH", "tutor.db").strip() or "tutor.db",
        default_alert_time=os.getenv("DEFAULT_ALERT_TIME", "21:00").strip() or "21:00",
    )


config = load_config()
