"""Middleware контроля доступа: отсекает посторонних, прокидывает роль."""
from __future__ import annotations

from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from .access import role_of

DENY_TEXT = (
    "🔒 Доступ ограничен.\n\n"
    "Этот бот доступен только преподавателям и родителям учеников. "
    "Если вы родитель — попросите преподавателя добавить ваш Telegram ID."
)


class AccessMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user") or getattr(event, "from_user", None)
        role = role_of(user.id) if user is not None else None
        if role is None:
            # Посторонний — вежливо отказываем и не пускаем дальше
            if isinstance(event, Message):
                await event.answer(DENY_TEXT)
            elif isinstance(event, CallbackQuery):
                await event.answer("Доступ ограничен", show_alert=True)
            return None
        data["role"] = role
        return await handler(event, data)
