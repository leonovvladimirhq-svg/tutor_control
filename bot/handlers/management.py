"""Управление: добавление/удаление учеников и настройка алертов."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from .. import db, keyboards, render, scheduler
from ..callbacks import AlertCB, DelStudentConfirm, DelStudentStart, Nav
from ..states import AddStudent, AlertTime
from ..utils import esc, fmt_money, valid_time

router = Router()

MAX_RATE = 1_000_000


# ---------- добавление ученика ----------

@router.callback_query(Nav.filter(F.to == "add_student"))
async def add_student_start(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AddStudent.name)
    await call.message.edit_text(
        "➕ <b>Новый ученик</b>\n\nВведите имя ученика:",
        reply_markup=keyboards.only_back("manage"),
    )
    await call.answer()


@router.message(AddStudent.name)
async def add_student_name(message: Message, state: FSMContext) -> None:
    name = (message.text or "").strip()
    if not name:
        await message.answer("⚠️ Имя не может быть пустым. Введите имя ученика:")
        return
    if len(name) > 64:
        await message.answer("⚠️ Слишком длинное имя (максимум 64 символа).")
        return
    await state.update_data(name=name)
    await state.set_state(AddStudent.rate)
    await message.answer(
        f"Имя: <b>{esc(name)}</b>\n\nТеперь введите стоимость одного занятия (₽), числом:"
    )


@router.message(AddStudent.rate)
async def add_student_rate(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip().replace(" ", "").replace("₽", "")
    if not raw.isdigit() or int(raw) <= 0:
        await message.answer("⚠️ Введите положительное число, например 1500.")
        return
    rate = int(raw)
    if rate > MAX_RATE:
        await message.answer(f"⚠️ Слишком большая ставка (максимум {fmt_money(MAX_RATE)}).")
        return
    data = await state.get_data()
    name = data["name"]
    await state.clear()
    db.add_student(name, rate)
    text, kb = render.manage_screen()
    await message.answer(
        f"✅ Ученик <b>{esc(name)}</b> добавлен (ставка {fmt_money(rate)})."
    )
    await message.answer(text, reply_markup=kb)


# ---------- удаление ученика ----------

@router.callback_query(DelStudentStart.filter())
async def del_student_start(call: CallbackQuery, callback_data: DelStudentStart) -> None:
    s = db.get_student(callback_data.id)
    if s is None:
        text, kb = render.students_screen(0, action="del")
        await call.message.edit_text(text, reply_markup=kb)
        await call.answer("Ученик не найден")
        return
    balance = db.student_balance(s["id"])
    await call.message.edit_text(
        f"🗑 Удалить ученика <b>{esc(s['name'])}</b>?\n\n"
        f"Текущий баланс: {fmt_money(balance)}\n"
        "⚠️ Вместе с учеником удалятся <b>все его операции</b>. "
        "Действие необратимо.",
        reply_markup=keyboards.del_student_confirm(s["id"]),
    )
    await call.answer()


@router.callback_query(DelStudentConfirm.filter())
async def del_student_confirm(call: CallbackQuery, callback_data: DelStudentConfirm) -> None:
    if callback_data.yes == 1:
        s = db.get_student(callback_data.id)
        name = s["name"] if s else "—"
        db.delete_student(callback_data.id)
        toast = f"🗑 Ученик {name} удалён"
    else:
        toast = "Отменено"
    text, kb = render.students_screen(0, action="del")
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer(toast)


# ---------- алерты ----------

@router.callback_query(AlertCB.filter(F.action == "toggle"))
async def alert_toggle(call: CallbackQuery) -> None:
    st = db.get_settings()
    db.set_alert_enabled(not bool(st["alert_enabled"]))
    scheduler.reschedule()
    text, kb = render.alerts_screen()
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer("Готово")


@router.callback_query(AlertCB.filter(F.action == "time"))
async def alert_time_start(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AlertTime.time)
    await call.message.edit_text(
        "🕘 Введите новое время напоминания в формате <b>ЧЧ:ММ</b> "
        "(например, 21:00):",
        reply_markup=keyboards.only_back("alerts"),
    )
    await call.answer()


@router.message(AlertTime.time)
async def alert_time_set(message: Message, state: FSMContext) -> None:
    normalized = valid_time(message.text or "")
    if normalized is None:
        await message.answer("⚠️ Неверный формат. Введите время как ЧЧ:ММ, например 21:00.")
        return
    await state.clear()
    db.set_alert_time(normalized)
    scheduler.reschedule()
    await message.answer(f"✅ Время напоминания изменено на <b>{normalized}</b>.")
    text, kb = render.alerts_screen()
    await message.answer(text, reply_markup=kb)
