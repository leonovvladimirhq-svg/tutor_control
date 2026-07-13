"""FSM-состояния для пошагового ввода."""
from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class AddStudent(StatesGroup):
    name = State()
    rate = State()
    parents = State()


class EditStudentName(StatesGroup):
    value = State()


class EditStudentRate(StatesGroup):
    value = State()


class AddParent(StatesGroup):
    value = State()


class ManualPayment(StatesGroup):
    amount = State()


class AlertTime(StatesGroup):
    time = State()
