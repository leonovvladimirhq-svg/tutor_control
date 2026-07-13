"""Рендер экранов: каждая функция возвращает (текст, клавиатура).

Вынесено отдельно, чтобы один и тот же экран можно было показать
и при навигации, и после действия (например, обновить карточку ученика).
"""
from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup

from . import db, keyboards
from .config import config
from .utils import balance_line, esc, fmt_date, fmt_money, now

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
    else:  # edit
        text = "👤 <b>Управление учеником</b>\n\nВыберите ученика для редактирования:"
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


MONTHS_RU_NOM = [
    "", "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь",
]


def student_edit_screen(student_id: int, page: int) -> Screen | None:
    s = db.get_student(student_id)
    if s is None:
        return None
    parents = db.list_parents(student_id)
    if parents:
        parents_str = ", ".join(str(p) for p in parents)
    else:
        parents_str = "— не заданы"
    balance = db.student_balance(student_id)
    text = (
        f"👤 <b>{esc(s['name'])}</b>\n"
        f"Ставка: {fmt_money(s['rate'])}\n"
        f"Баланс: {balance_line(balance, s['rate'])}\n"
        f"Родители (Telegram ID): {esc(parents_str)}\n\n"
        "Что изменить?"
    )
    return text, keyboards.student_edit_card(student_id, page)


def parents_screen(student_id: int, page: int) -> Screen | None:
    s = db.get_student(student_id)
    if s is None:
        return None
    parents = db.list_parents(student_id)
    if parents:
        lines = "\n".join(f"• <code>{p}</code>" for p in parents)
    else:
        lines = "— пока не добавлены"
    text = (
        f"👨‍👩‍👦 <b>Родители · {esc(s['name'])}</b>\n\n"
        f"{lines}\n\n"
        "Родитель по своему Telegram ID сможет видеть информацию только "
        "по этому ученику."
    )
    return text, keyboards.parents_menu(student_id, parents, page)


def parent_home_screen(parent_uid: int) -> Screen:
    children = db.students_for_parent(parent_uid)
    text = (
        "👋 Добрый день! Вас приветствует бот репетитора Аделины.\n"
        "Он создан для удобного контроля оплат и занятий.\n\n"
    )
    if not children:
        text += "Пока к вашему аккаунту не привязан ни один ученик."
        return text, keyboards.only_back("noop")
    text += "Выберите ученика, чтобы посмотреть информацию об оплатах:"
    return text, keyboards.parent_children(children)


def parent_child_screen(student_id: int, parent_uid: int) -> Screen | None:
    # Проверка принадлежности: ученик обязан быть привязан к этому родителю
    if not db.is_parent_of(parent_uid, student_id):
        return None
    s = db.get_student(student_id)
    if s is None:
        return None

    balance = db.student_balance(student_id)
    paid_sum, paid_count = db.payments_total(student_id)
    n = now()
    lessons = db.lessons_in_month(student_id, n.year, n.month)
    lessons_count = sum(op["quantity"] for op in lessons)

    lines = [
        f"👤 <b>{esc(s['name'])}</b>",
        f"Баланс: {balance_line(balance, s['rate'])}",
        f"Всего внесено оплат: <b>{fmt_money(paid_sum)}</b> ({paid_count} шт.)",
        "",
        f"📅 Занятия в {MONTHS_RU_NOM[n.month]} {n.year}: <b>{lessons_count}</b>",
    ]
    if lessons:
        dates = []
        for op in lessons:
            mark = fmt_date(op["occurred_on"])
            if op["quantity"] > 1:
                mark += f" (×{op['quantity']})"
            dates.append("• " + mark)
        lines.append("\n".join(dates))
    text = "\n".join(lines)
    return text, keyboards.parent_back()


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
