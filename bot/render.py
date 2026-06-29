"""Рендер экранов: каждая функция возвращает (текст, клавиатура).

Вынесено отдельно, чтобы один и тот же экран можно было показать
и при навигации, и после действия (например, обновить карточку ученика).
"""
from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup

from . import db, keyboards
from .config import config
from .utils import balance_line, esc, fmt_date, fmt_money

Screen = tuple[str, InlineKeyboardMarkup]


def main_screen() -> Screen:
    text = (
        "👋 <b>Учёт уроков и оплат</b>\n\n"
        "Выберите раздел:"
    )
    return text, keyboards.main_menu()


def students_screen(page: int, *, action: str = "card") -> Screen:
    students = db.list_students()
    if not students:
        text = "Список учеников пуст.\n\nДобавьте ученика в разделе «⚙️ Управление»."
        back = "main" if action == "card" else "manage"
        return text, keyboards.only_back(back)
    if action == "card":
        text = "👤 <b>Выберите ученика</b> — отметить урок или внести оплату:"
    else:
        text = "🗑 <b>Выберите ученика для удаления:</b>"
    return text, keyboards.students_page(students, page, action=action)


def student_card_screen(student_id: int, page: int) -> Screen | None:
    s = db.get_student(student_id)
    if s is None:
        return None
    balance = db.student_balance(student_id)
    text = (
        f"👤 <b>{esc(s['name'])}</b>\n"
        f"Ставка за занятие: {fmt_money(s['rate'])}\n"
        f"Баланс: {balance_line(balance, s['rate'])}\n\n"
        "Выберите действие:"
    )
    return text, keyboards.student_card(student_id, page)


def manage_screen() -> Screen:
    text = "⚙️ <b>Управление</b>\n\nВыберите действие:"
    return text, keyboards.manage_menu()


def alerts_screen() -> Screen:
    st = db.get_settings()
    enabled = bool(st["alert_enabled"])
    status = "включены ✅" if enabled else "отключены 🔕"
    text = (
        "🔔 <b>Ежедневные напоминания</b>\n\n"
        f"Статус: <b>{status}</b>\n"
        f"Время: <b>{st['alert_time']}</b> (по Москве)\n\n"
        "Каждый день в указанное время бот напомнит проверить, "
        "все ли уроки и оплаты внесены."
    )
    return text, keyboards.alerts_menu(enabled)


def _op_line(op) -> str:
    date = fmt_date(op["occurred_on"])
    name = esc(op["student_name"])
    if op["type"] == "lesson":
        qty = op["quantity"]
        word = "занятие" if qty == 1 else f"занятия×{qty}"
        return f"#{op['id']} · {date} · {name} · {word} ({fmt_money(op['amount_rub'])})"
    return f"#{op['id']} · {date} · {name} · оплата (+{fmt_money(op['amount_rub'])})"


def history_screen(page: int) -> Screen:
    total = db.count_operations()
    per = config.history_per_page
    pages = max(1, (total + per - 1) // per)
    page = max(0, min(page, pages - 1))
    ops = db.list_operations(limit=per, offset=page * per)

    if not ops:
        return "История операций пуста.", keyboards.only_back("manage")

    lines = [_op_line(op) for op in ops]
    text = (
        "🕓 <b>История операций</b> "
        f"(последние {config.history_limit})\n\n"
        + "\n".join(lines)
        + "\n\nЧтобы удалить операцию, нажмите «🗑 #номер»."
    )
    return text, keyboards.history_page(ops, page, pages)
