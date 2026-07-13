"""Ежедневные напоминания (алерты) через APScheduler.

Каждый день в заданное время по Москве бот отправляет всем
известным пользователям сообщение-напоминание проверить записи.
"""
from __future__ import annotations

import logging

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from . import db
from .config import config
from .utils import TZ

log = logging.getLogger(__name__)

_scheduler: AsyncIOScheduler | None = None
_bot: Bot | None = None

JOB_ID = "daily_alert"
ALERT_TEXT = (
    "🔔 <b>Напоминание</b>\n\n"
    "Проверьте, пожалуйста, все ли уроки и оплаты за сегодня внесены."
)


async def _send_alert() -> None:
    if _bot is None:
        return
    st = db.get_settings()
    if not bool(st["alert_enabled"]):
        return
    # Напоминания получают только преподаватели
    for chat_id in config.teacher_ids:
        try:
            await _bot.send_message(chat_id, ALERT_TEXT)
        except Exception as e:  # преподаватель не запускал бота / заблокировал и т.п.
            log.warning("Не удалось отправить алерт %s: %s", chat_id, e)


def setup(bot: Bot) -> None:
    """Запускает планировщик и ставит задачу согласно настройкам."""
    global _scheduler, _bot
    _bot = bot
    _scheduler = AsyncIOScheduler(timezone=TZ)
    _scheduler.start()
    reschedule()


def reschedule() -> None:
    """Пересоздаёт задачу по текущим настройкам (время / вкл-выкл)."""
    if _scheduler is None:
        return
    if _scheduler.get_job(JOB_ID):
        _scheduler.remove_job(JOB_ID)

    st = db.get_settings()
    if not bool(st["alert_enabled"]):
        log.info("Алерты отключены — задача не ставится.")
        return

    hh, mm = st["alert_time"].split(":")
    _scheduler.add_job(
        _send_alert,
        trigger="cron",
        hour=int(hh),
        minute=int(mm),
        id=JOB_ID,
        replace_existing=True,
    )
    log.info("Алерт запланирован на %s (%s).", st["alert_time"], TZ)
