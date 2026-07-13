"""Сбор роутеров с разделением по ролям.

teacher-роутеры отвечают только преподавателям (фильтр IsTeacher),
parent-роутер — только родителям (фильтр IsParent).
Посторонних отсекает AccessMiddleware ещё до роутеров.
"""
from __future__ import annotations

from aiogram import Router

from ..access import IsParent, IsTeacher
from . import common, history, management, parent, students


def setup_routers() -> Router:
    root = Router()

    teacher = Router(name="teacher")
    teacher.message.filter(IsTeacher())
    teacher.callback_query.filter(IsTeacher())
    teacher.include_router(common.router)
    teacher.include_router(students.router)
    teacher.include_router(management.router)
    teacher.include_router(history.router)

    parent_router = Router(name="parent")
    parent_router.message.filter(IsParent())
    parent_router.callback_query.filter(IsParent())
    parent_router.include_router(parent.router)

    root.include_router(teacher)
    root.include_router(parent_router)
    return root
