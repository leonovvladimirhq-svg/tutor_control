"""Сборка inline-клавиатур."""
from __future__ import annotations

import sqlite3

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from .callbacks import (
    AddStudentSkip,
    AlertCB,
    DelStudentConfirm,
    DelStudentStart,
    EditField,
    LessonAdd,
    Nav,
    OpDel,
    OpDelConfirm,
    ParentAdd,
    ParentChild,
    ParentDel,
    ParentsMenu,
    PayConfirm,
    PayStart,
    PaySum,
    StudentCard,
    StudentEdit,
)
from .config import config
from .utils import fmt_money


def main_menu() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="📚 Урок / Оплата", callback_data=Nav(to="students", page=0))
    kb.button(text="⚙️ Управление", callback_data=Nav(to="manage"))
    kb.adjust(1)
    return kb.as_markup()


def back_button(to: str, page: int = 0, text: str = "⬅️ Назад") -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, callback_data=Nav(to=to, page=page).pack())


def students_page(
    students: list[sqlite3.Row], page: int, *, action: str
) -> InlineKeyboardMarkup:
    """Постраничный список учеников.

    action='card' -> открыть карточку (Урок/Оплата)
    action='edit' -> открыть управление учеником (редактирование)
    """
    # действие -> (фабрика callback ученика, куда листать, куда «Назад»)
    if action == "edit":
        nav_to, back_to = "manage_edit", "manage"

        def make_cb(sid: int) -> str:
            return StudentEdit(id=sid, page=page).pack()
    else:  # card
        nav_to, back_to = "students", "main"

        def make_cb(sid: int) -> str:
            return StudentCard(id=sid, page=page).pack()

    per = config.students_per_page
    total = len(students)
    pages = max(1, (total + per - 1) // per)
    page = max(0, min(page, pages - 1))
    chunk = students[page * per : page * per + per]

    kb = InlineKeyboardBuilder()
    for s in chunk:
        kb.button(text=s["name"], callback_data=make_cb(s["id"]))
    kb.adjust(2)  # по 2 ученика в ряд

    # строка навигации
    if pages > 1:
        prev_page = (page - 1) % pages
        next_page = (page + 1) % pages
        kb.row(
            InlineKeyboardButton(text="◀️", callback_data=Nav(to=nav_to, page=prev_page).pack()),
            InlineKeyboardButton(text=f"{page + 1}/{pages}", callback_data=Nav(to="noop").pack()),
            InlineKeyboardButton(text="▶️", callback_data=Nav(to=nav_to, page=next_page).pack()),
        )

    kb.row(back_button(back_to))
    return kb.as_markup()


def student_card(student_id: int, page: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Урок проведён", callback_data=LessonAdd(id=student_id, qty=1, page=page))
    kb.button(text="✅✅ Два урока", callback_data=LessonAdd(id=student_id, qty=2, page=page))
    kb.button(text="💰 Оплата", callback_data=PayStart(id=student_id, page=page))
    kb.adjust(2, 1)
    kb.row(back_button("students", page))
    return kb.as_markup()


def payment_amounts(student_id: int, page: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for amount in config.quick_amounts:
        kb.button(
            text=fmt_money(amount),
            callback_data=PaySum(id=student_id, amount=amount, page=page),
        )
    kb.button(text="✏️ Другая сумма", callback_data=PaySum(id=student_id, amount=0, page=page))
    # 4 быстрых суммы по 2 в ряд, затем «другая сумма» отдельной строкой
    kb.adjust(2, 2, 1)
    kb.row(
        InlineKeyboardButton(
            text="⬅️ К ученику",
            callback_data=StudentCard(id=student_id, page=page).pack(),
        )
    )
    return kb.as_markup()


def student_back(student_id: int, page: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(
            text="⬅️ К ученику",
            callback_data=StudentCard(id=student_id, page=page).pack(),
        )
    )
    return kb.as_markup()


def payment_confirm(student_id: int, amount: int, page: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Да", callback_data=PayConfirm(id=student_id, amount=amount, yes=1, page=page))
    kb.button(text="❌ Нет", callback_data=PayConfirm(id=student_id, amount=amount, yes=0, page=page))
    kb.adjust(2)
    return kb.as_markup()


def manage_menu() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="➕ Добавить ученика", callback_data=Nav(to="add_student"))
    kb.button(text="👤 Управление учеником", callback_data=Nav(to="manage_edit", page=0))
    kb.button(text="🔔 Алерты", callback_data=Nav(to="alerts"))
    kb.button(text="🕓 История", callback_data=Nav(to="history", page=0))
    kb.adjust(1)
    kb.row(back_button("main"))
    return kb.as_markup()


def add_student_skip() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="⏭ Пропустить", callback_data=AddStudentSkip())
    return kb.as_markup()


def student_edit_card(student_id: int, page: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✏️ Изменить имя", callback_data=EditField(id=student_id, field="name", page=page))
    kb.button(text="💵 Изменить ставку", callback_data=EditField(id=student_id, field="rate", page=page))
    kb.button(text="👨‍👩‍👦 Родители", callback_data=ParentsMenu(id=student_id, page=page))
    kb.button(text="🗑 Удалить ученика", callback_data=DelStudentStart(id=student_id, page=page))
    kb.adjust(2, 1, 1)
    kb.row(back_button("manage_edit", page))
    return kb.as_markup()


def parents_menu(student_id: int, parent_ids: list[int], page: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="➕ Добавить родителя", callback_data=ParentAdd(id=student_id, page=page))
    kb.adjust(1)
    for pid in parent_ids:
        kb.row(
            InlineKeyboardButton(
                text=f"➖ Удалить {pid}",
                callback_data=ParentDel(id=student_id, tg_id=pid, page=page).pack(),
            )
        )
    kb.row(
        InlineKeyboardButton(
            text="⬅️ К ученику",
            callback_data=StudentEdit(id=student_id, page=page).pack(),
        )
    )
    return kb.as_markup()


def del_student_confirm(student_id: int, page: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🗑 Да, удалить", callback_data=DelStudentConfirm(id=student_id, yes=1, page=page))
    kb.button(text="❌ Нет", callback_data=DelStudentConfirm(id=student_id, yes=0, page=page))
    kb.adjust(2)
    return kb.as_markup()


def parent_children(students: list[sqlite3.Row]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for s in students:
        kb.button(text=f"📘 {s['name']}", callback_data=ParentChild(id=s["id"]))
    kb.adjust(1)
    return kb.as_markup()


def parent_back() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="⬅️ Назад", callback_data=Nav(to="parent_home"))
    return kb.as_markup()


def back_to_edit(student_id: int, page: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="⬅️ Отмена", callback_data=StudentEdit(id=student_id, page=page))
    return kb.as_markup()


def back_to_parents(student_id: int, page: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="⬅️ Отмена", callback_data=ParentsMenu(id=student_id, page=page))
    return kb.as_markup()


def alerts_menu(enabled: bool) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🕘 Изменить время", callback_data=AlertCB(action="time"))
    if enabled:
        kb.button(text="🔕 Отключить алерты", callback_data=AlertCB(action="toggle"))
    else:
        kb.button(text="🔔 Включить алерты", callback_data=AlertCB(action="toggle"))
    kb.adjust(1)
    kb.row(back_button("manage"))
    return kb.as_markup()


def history_page(
    operations: list[sqlite3.Row], page: int, pages: int
) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for op in operations:
        kb.button(text=f"🗑 #{op['id']}", callback_data=OpDel(id=op["id"], page=page))
    kb.adjust(3)

    nav: list[InlineKeyboardButton] = []
    if pages > 1:
        prev_page = (page - 1) % pages
        next_page = (page + 1) % pages
        nav.append(InlineKeyboardButton(text="◀️", callback_data=Nav(to="history", page=prev_page).pack()))
        nav.append(InlineKeyboardButton(text=f"{page + 1}/{pages}", callback_data=Nav(to="noop").pack()))
        nav.append(InlineKeyboardButton(text="▶️", callback_data=Nav(to="history", page=next_page).pack()))
    if nav:
        kb.row(*nav)
    kb.row(back_button("manage"))
    return kb.as_markup()


def op_del_confirm(op_id: int, page: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🗑 Да, удалить", callback_data=OpDelConfirm(id=op_id, yes=1, page=page))
    kb.button(text="❌ Нет", callback_data=OpDelConfirm(id=op_id, yes=0, page=page))
    kb.adjust(2)
    return kb.as_markup()


def only_back(to: str, page: int = 0) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(back_button(to, page))
    return kb.as_markup()
