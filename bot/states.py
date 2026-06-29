"""FSM-состояния для пошагового ввода."""
from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class AddStudent(StatesGroup):
    name = State()
    rate = State()


class ManualPayment(StatesGroup):
    amount = State()


class AlertTime(StatesGroup):
    time = State()
