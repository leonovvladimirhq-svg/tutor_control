"""История операций и удаление операции (с пересчётом баланса)."""
from __future__ import annotations

from aiogram import Router
from aiogram.types import CallbackQuery

from .. import db, keyboards, render
from ..callbacks import OpDel, OpDelConfirm
from ..render import _op_line

router = Router()


@router.callback_query(OpDel.filter())
async def op_del_start(call: CallbackQuery, callback_data: OpDel) -> None:
    op = db.get_operation(callback_data.id)
    if op is None:
        text, kb = render.history_screen(callback_data.page)
        await call.message.edit_text(text, reply_markup=kb)
        await call.answer("Операция уже удалена")
        return
    await call.message.edit_text(
        "🗑 Удалить операцию?\n\n"
        f"<code>{_op_line(op)}</code>\n\n"
        "Баланс ученика будет пересчитан автоматически.",
        reply_markup=keyboards.op_del_confirm(op["id"], callback_data.page),
    )
    await call.answer()


@router.callback_query(OpDelConfirm.filter())
async def op_del_confirm(call: CallbackQuery, callback_data: OpDelConfirm) -> None:
    if callback_data.yes == 1:
        db.delete_operation(callback_data.id)
        toast = "🗑 Операция удалена"
    else:
        toast = "Отменено"
    text, kb = render.history_screen(callback_data.page)
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer(toast)
