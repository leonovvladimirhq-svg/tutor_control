"""Сбор всех роутеров приложения."""
from __future__ import annotations

from aiogram import Router

from . import common, history, management, students


def setup_routers() -> Router:
    root = Router()
    root.include_router(common.router)
    root.include_router(students.router)
    root.include_router(management.router)
    root.include_router(history.router)
    return root
