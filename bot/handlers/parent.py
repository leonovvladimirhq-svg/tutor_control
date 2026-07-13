"""Родительская роль: приветствие и просмотр информации по своим детям (только чтение)."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from .. import render
from ..callbacks import Nav, ParentChild

router = Router()


@router.message(Command("start"))
@router.message(Command("menu"))
async def parent_start(message: Message) -> None:
    text, kb = render.parent_home_screen(message.from_user.id)
    await message.answer(text, reply_markup=kb)


@router.callback_query(Nav.filter(F.to == "parent_home"))
async def parent_home(call: CallbackQuery) -> None:
    text, kb = render.parent_home_screen(call.from_user.id)
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer()


@router.callback_query(ParentChild.filter())
async def parent_child(call: CallbackQuery, callback_data: ParentChild) -> None:
    screen = render.parent_child_screen(callback_data.id, call.from_user.id)
    if screen is None:
        # ученик не принадлежит этому родителю или удалён — вернуть домой
        text, kb = render.parent_home_screen(call.from_user.id)
        await call.message.edit_text(text, reply_markup=kb)
        await call.answer("Нет доступа к этому ученику", show_alert=True)
        return
    text, kb = screen
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer()
