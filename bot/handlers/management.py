"""Управление: добавление/редактирование/удаление учеников, родители, алерты."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from .. import db, keyboards, render, scheduler
from ..callbacks import (
    AddStudentSkip,
    AlertCB,
    DelStudentConfirm,
    DelStudentStart,
    EditField,
    Nav,
    ParentAdd,
    ParentDel,
    ParentsMenu,
    StudentEdit,
)
from ..states import AddParent, AddStudent, AlertTime, EditStudentName, EditStudentRate
from ..utils import esc, fmt_money, valid_time

router = Router()

MAX_RATE = 1_000_000


def _parse_ids(text: str) -> list[int]:
    """Разбирает строку с одним или несколькими Telegram ID (запятые/пробелы)."""
    ids: list[int] = []
    for part in text.replace(";", ",").replace(" ", ",").split(","):
        part = part.strip()
        if part.isdigit():
            ids.append(int(part))
    return ids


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
    await state.update_data(rate=rate)
    await state.set_state(AddStudent.parents)
    await message.answer(
        "Укажите <b>Telegram ID родителя</b> (можно несколько через запятую), "
        "чтобы он видел информацию по этому ученику.\n\n"
        "Или нажмите «Пропустить» — добавить родителей можно позже.",
        reply_markup=keyboards.add_student_skip(),
    )


async def _create_student(name: str, rate: int, parent_ids: list[int]) -> str:
    sid = db.add_student(name, rate)
    for pid in parent_ids:
        db.add_parent(sid, pid)
    msg = f"✅ Ученик <b>{esc(name)}</b> добавлен (ставка {fmt_money(rate)})."
    if parent_ids:
        msg += "\nРодители: " + ", ".join(str(p) for p in parent_ids)
    return msg


@router.message(AddStudent.parents)
async def add_student_parents(message: Message, state: FSMContext) -> None:
    ids = _parse_ids(message.text or "")
    if not ids:
        await message.answer(
            "⚠️ Не вижу корректных ID. Введите числовой Telegram ID "
            "(можно несколько через запятую) или нажмите «Пропустить».",
            reply_markup=keyboards.add_student_skip(),
        )
        return
    data = await state.get_data()
    await state.clear()
    msg = await _create_student(data["name"], data["rate"], ids)
    await message.answer(msg)
    text, kb = render.manage_screen()
    await message.answer(text, reply_markup=kb)


@router.callback_query(AddStudentSkip.filter(), AddStudent.parents)
async def add_student_skip(call: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    await state.clear()
    msg = await _create_student(data["name"], data["rate"], [])
    text, kb = render.manage_screen()
    await call.message.edit_text(msg)
    await call.message.answer(text, reply_markup=kb)
    await call.answer()


# ---------- управление учеником ----------

@router.callback_query(StudentEdit.filter())
async def student_edit(call: CallbackQuery, callback_data: StudentEdit, state: FSMContext) -> None:
    await state.clear()
    screen = render.student_edit_screen(callback_data.id, callback_data.page)
    if screen is None:
        text, kb = render.students_screen(callback_data.page, action="edit")
        await call.message.edit_text(text, reply_markup=kb)
        await call.answer("Ученик не найден")
        return
    text, kb = screen
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer()


@router.callback_query(EditField.filter())
async def edit_field_start(call: CallbackQuery, callback_data: EditField, state: FSMContext) -> None:
    s = db.get_student(callback_data.id)
    if s is None:
        await call.answer("Ученик не найден", show_alert=True)
        return
    await state.update_data(student_id=callback_data.id, page=callback_data.page)
    if callback_data.field == "name":
        await state.set_state(EditStudentName.value)
        prompt = f"Введите новое имя для <b>{esc(s['name'])}</b>:"
    else:
        await state.set_state(EditStudentRate.value)
        prompt = f"Введите новую ставку (₽) для <b>{esc(s['name'])}</b>:"
    await call.message.edit_text(
        prompt, reply_markup=keyboards.back_to_edit(callback_data.id, callback_data.page)
    )
    await call.answer()


async def _show_edit_after_message(message: Message, student_id: int, page: int) -> None:
    screen = render.student_edit_screen(student_id, page)
    if screen is None:
        text, kb = render.students_screen(page, action="edit")
    else:
        text, kb = screen
    await message.answer(text, reply_markup=kb)


@router.message(EditStudentName.value)
async def edit_name_set(message: Message, state: FSMContext) -> None:
    name = (message.text or "").strip()
    if not name:
        await message.answer("⚠️ Имя не может быть пустым. Введите имя:")
        return
    if len(name) > 64:
        await message.answer("⚠️ Слишком длинное имя (максимум 64 символа).")
        return
    data = await state.get_data()
    await state.clear()
    db.update_student_name(data["student_id"], name)
    await message.answer(f"✅ Имя изменено на <b>{esc(name)}</b>.")
    await _show_edit_after_message(message, data["student_id"], data.get("page", 0))


@router.message(EditStudentRate.value)
async def edit_rate_set(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip().replace(" ", "").replace("₽", "")
    if not raw.isdigit() or int(raw) <= 0:
        await message.answer("⚠️ Введите положительное число, например 1500.")
        return
    rate = int(raw)
    if rate > MAX_RATE:
        await message.answer(f"⚠️ Слишком большая ставка (максимум {fmt_money(MAX_RATE)}).")
        return
    data = await state.get_data()
    await state.clear()
    db.update_student_rate(data["student_id"], rate)
    await message.answer(f"✅ Ставка изменена на {fmt_money(rate)}.")
    await _show_edit_after_message(message, data["student_id"], data.get("page", 0))


# ---------- родители ----------

@router.callback_query(ParentsMenu.filter())
async def parents_menu(call: CallbackQuery, callback_data: ParentsMenu, state: FSMContext) -> None:
    await state.clear()
    screen = render.parents_screen(callback_data.id, callback_data.page)
    if screen is None:
        text, kb = render.students_screen(callback_data.page, action="edit")
        await call.message.edit_text(text, reply_markup=kb)
        await call.answer("Ученик не найден")
        return
    text, kb = screen
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer()


@router.callback_query(ParentAdd.filter())
async def parent_add_start(call: CallbackQuery, callback_data: ParentAdd, state: FSMContext) -> None:
    await state.set_state(AddParent.value)
    await state.update_data(student_id=callback_data.id, page=callback_data.page)
    await call.message.edit_text(
        "Введите <b>Telegram ID родителя</b> (можно несколько через запятую):",
        reply_markup=keyboards.back_to_parents(callback_data.id, callback_data.page),
    )
    await call.answer()


@router.message(AddParent.value)
async def parent_add_set(message: Message, state: FSMContext) -> None:
    ids = _parse_ids(message.text or "")
    if not ids:
        await message.answer("⚠️ Введите числовой Telegram ID (можно несколько через запятую).")
        return
    data = await state.get_data()
    student_id, page = data["student_id"], data.get("page", 0)
    await state.clear()
    for pid in ids:
        db.add_parent(student_id, pid)
    await message.answer("✅ Родитель(и) добавлен(ы): " + ", ".join(str(p) for p in ids))
    screen = render.parents_screen(student_id, page)
    if screen is None:
        text, kb = render.students_screen(page, action="edit")
    else:
        text, kb = screen
    await message.answer(text, reply_markup=kb)


@router.callback_query(ParentDel.filter())
async def parent_del(call: CallbackQuery, callback_data: ParentDel) -> None:
    db.remove_parent(callback_data.id, callback_data.tg_id)
    screen = render.parents_screen(callback_data.id, callback_data.page)
    if screen is None:
        text, kb = render.students_screen(callback_data.page, action="edit")
        await call.message.edit_text(text, reply_markup=kb)
        await call.answer("Ученик не найден")
        return
    text, kb = screen
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer(f"Родитель {callback_data.tg_id} удалён")


# ---------- удаление ученика ----------

@router.callback_query(DelStudentStart.filter())
async def del_student_start(call: CallbackQuery, callback_data: DelStudentStart) -> None:
    s = db.get_student(callback_data.id)
    if s is None:
        text, kb = render.students_screen(callback_data.page, action="edit")
        await call.message.edit_text(text, reply_markup=kb)
        await call.answer("Ученик не найден")
        return
    balance = db.student_balance(s["id"])
    await call.message.edit_text(
        f"🗑 Удалить ученика <b>{esc(s['name'])}</b>?\n\n"
        f"Текущий баланс: {fmt_money(balance)}\n"
        "⚠️ Вместе с учеником удалятся <b>все его операции и привязки родителей</b>. "
        "Действие необратимо.",
        reply_markup=keyboards.del_student_confirm(s["id"], callback_data.page),
    )
    await call.answer()


@router.callback_query(DelStudentConfirm.filter())
async def del_student_confirm(call: CallbackQuery, callback_data: DelStudentConfirm) -> None:
    if callback_data.yes == 1:
        s = db.get_student(callback_data.id)
        name = s["name"] if s else "—"
        db.delete_student(callback_data.id)
        text, kb = render.students_screen(callback_data.page, action="edit")
        await call.message.edit_text(text, reply_markup=kb)
        await call.answer(f"🗑 Ученик {name} удалён")
        return
    # отмена — вернуться в карточку ученика
    screen = render.student_edit_screen(callback_data.id, callback_data.page)
    if screen is None:
        text, kb = render.students_screen(callback_data.page, action="edit")
    else:
        text, kb = screen
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer("Отменено")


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
