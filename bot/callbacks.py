"""Структуры callback_data для inline-кнопок (aiogram CallbackData)."""
from __future__ import annotations

from aiogram.filters.callback_data import CallbackData


class Nav(CallbackData, prefix="nav"):
    """Навигация между экранами. to: main|students|manage|history|alerts."""
    to: str
    page: int = 0


class StudentCard(CallbackData, prefix="stu"):
    """Открыть карточку ученика. page — страница списка, чтобы вернуться."""
    id: int
    page: int = 0


class LessonAdd(CallbackData, prefix="les"):
    """Отметить занятие(я). qty: 1 или 2."""
    id: int
    qty: int
    page: int = 0


class PayStart(CallbackData, prefix="payst"):
    """Перейти к выбору суммы оплаты."""
    id: int
    page: int = 0


class PaySum(CallbackData, prefix="paysum"):
    """Выбрана быстрая сумма (amount > 0) или ручной ввод (amount == 0)."""
    id: int
    amount: int
    page: int = 0


class PayConfirm(CallbackData, prefix="payok"):
    """Подтверждение зачисления. yes: 1|0."""
    id: int
    amount: int
    yes: int
    page: int = 0


class DelStudentStart(CallbackData, prefix="delstu"):
    """Запрос на удаление ученика."""
    id: int


class DelStudentConfirm(CallbackData, prefix="delstuok"):
    """Подтверждение удаления ученика. yes: 1|0."""
    id: int
    yes: int


class OpDel(CallbackData, prefix="opdel"):
    """Запрос на удаление операции из истории."""
    id: int
    page: int = 0


class OpDelConfirm(CallbackData, prefix="opdelok"):
    """Подтверждение удаления операции. yes: 1|0."""
    id: int
    yes: int
    page: int = 0


class AlertCB(CallbackData, prefix="alert"):
    """Действия с алертами. action: toggle|time."""
    action: str
