"""Определение роли пользователя и фильтры доступа.

Роли:
  teacher — Telegram ID в config.teacher_ids (полный функционал)
  parent  — есть хотя бы один привязанный ученик (только просмотр своих детей)
  None    — посторонний (доступ закрыт)

Преподаватель имеет приоритет над ролью родителя.
"""
from __future__ import annotations

from typing import Optional, Union

from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, Message

from . import db
from .config import config


def is_teacher(uid: int) -> bool:
    return uid in config.teacher_ids


def is_parent(uid: int) -> bool:
    return not is_teacher(uid) and bool(db.students_for_parent(uid))


def role_of(uid: int) -> Optional[str]:
    if is_teacher(uid):
        return "teacher"
    if db.students_for_parent(uid):
        return "parent"
    return None


class IsTeacher(BaseFilter):
    async def __call__(self, event: Union[Message, CallbackQuery]) -> bool:
        return event.from_user is not None and is_teacher(event.from_user.id)


class IsParent(BaseFilter):
    async def __call__(self, event: Union[Message, CallbackQuery]) -> bool:
        return event.from_user is not None and is_parent(event.from_user.id)
