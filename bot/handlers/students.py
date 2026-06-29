"""Карточка ученика: отметка занятий и приём оплаты."""
from __future__ import annotations

from aiogram import Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from .. import db, keyboards, render
from ..callbacks import LessonAdd, PayConfirm, PayStart, PaySum, StudentCard
from ..states import ManualPayment
from ..utils import esc, fmt_date, fmt_money, today_iso

router = Router()

MAX_PAYMENT = 1_000_000  # разумный потолок на одну оплату


async def _show_card(call: CallbackQuery, student_id: int, page: int, toast: str | None = None) -> None:
    screen = render.student_card_screen(student_id, page)
    if screen is None:
        text, kb = render.students_screen(page, action="card")
        await call.message.edit_text(text, reply_markup=kb)
        await call.answer("Ученик не найден")
        return
    text, kb = screen
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer(toast or "")


@router.callback_query(StudentCard.filter())
async def open_card(call: CallbackQuery, callback_data: StudentCard, state: FSMContext) -> None:
    await state.clear()
    await _show_card(call, callback_data.id, callback_data.page)


@router.callback_query(LessonAdd.filter())
async def add_lesson(call: CallbackQuery, callback_data: LessonAdd) -> None:
    s = db.get_student(callback_data.id)
    if s is None:
        await _show_card(call, callback_data.id, callback_data.page)
        return
    qty = callback_data.qty
    amount = -(qty * s["rate"])
    db.add_operation(
        student_id=s["id"],
        op_type="lesson",
        quantity=qty,
        amount_rub=amount,
        occurred_on=today_iso(),
    )
    word = "занятие" if qty == 1 else f"{qty} занятия"
    await _show_card(
        call, s["id"], callback_data.page,
        toast=f"✅ Записано {word} за {fmt_date(today_iso())}",
    )


@router.callback_query(PayStart.filter())
async def pay_start(call: CallbackQuery, callback_data: PayStart, state: FSMContext) -> None:
    await state.clear()
    s = db.get_student(callback_data.id)
    if s is None:
        await _show_card(call, callback_data.id, callback_data.page)
        return
    text = (
        f"💰 <b>Оплата · {esc(s['name'])}</b>\n\n"
        "Выберите сумму или введите свою:"
    )
    await call.message.edit_text(
        text, reply_markup=keyboards.payment_amounts(s["id"], callback_data.page)
    )
    await call.answer()


@router.callback_query(PaySum.filter())
async def pay_sum(call: CallbackQuery, callback_data: PaySum, state: FSMContext) -> None:
    s = db.get_student(callback_data.id)
    if s is None:
        await _show_card(call, callback_data.id, callback_data.page)
        return

    if callback_data.amount == 0:
        # ручной ввод суммы
        await state.set_state(ManualPayment.amount)
        await state.update_data(student_id=s["id"], page=callback_data.page)
        await call.message.edit_text(
            f"✏️ Введите сумму оплаты для <b>{esc(s['name'])}</b> числом (в рублях):",
            reply_markup=keyboards.student_back(s["id"], callback_data.page),
        )
        await call.answer()
        return

    await _ask_confirm(call, s, callback_data.amount, callback_data.page)


async def _ask_confirm(call_or_msg, student, amount: int, page: int) -> None:
    text = (
        f"❓ Зачислить <b>{fmt_money(amount)}</b> ученику "
        f"<b>{esc(student['name'])}</b>?"
    )
    kb = keyboards.payment_confirm(student["id"], amount, page)
    if isinstance(call_or_msg, CallbackQuery):
        await call_or_msg.message.edit_text(text, reply_markup=kb)
        await call_or_msg.answer()
    else:
        await call_or_msg.answer(text, reply_markup=kb)


@router.message(ManualPayment.amount)
async def manual_amount(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip().replace(" ", "").replace("₽", "")
    if not raw.isdigit() or int(raw) <= 0:
        await message.answer("⚠️ Введите положительное число, например 1500.")
        return
    amount = int(raw)
    if amount > MAX_PAYMENT:
        await message.answer(f"⚠️ Сумма слишком большая (максимум {fmt_money(MAX_PAYMENT)}).")
        return
    data = await state.get_data()
    student_id = data.get("student_id")
    page = data.get("page", 0)
    await state.clear()
    s = db.get_student(student_id)
    if s is None:
        text, kb = render.main_screen()
        await message.answer(text, reply_markup=kb)
        return
    await _ask_confirm(message, s, amount, page)


@router.callback_query(PayConfirm.filter())
async def pay_confirm(call: CallbackQuery, callback_data: PayConfirm) -> None:
    s = db.get_student(callback_data.id)
    if s is None:
        await _show_card(call, callback_data.id, callback_data.page)
        return
    if callback_data.yes == 1:
        db.add_operation(
            student_id=s["id"],
            op_type="payment",
            quantity=0,
            amount_rub=callback_data.amount,
            occurred_on=today_iso(),
        )
        await _show_card(
            call, s["id"], callback_data.page,
            toast=f"✅ Зачислено {fmt_money(callback_data.amount)}",
        )
    else:
        await _show_card(call, s["id"], callback_data.page, toast="Отменено")
