"""Команда /start и общая навигация между экранами."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from .. import db, render
from ..callbacks import Nav

router = Router()


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    db.add_user(message.chat.id)
    text, kb = render.main_screen()
    await message.answer(text, reply_markup=kb)


@router.message(Command("menu"))
async def cmd_menu(message: Message, state: FSMContext) -> None:
    await state.clear()
    db.add_user(message.chat.id)
    text, kb = render.main_screen()
    await message.answer(text, reply_markup=kb)


# Пустое нажатие (индикатор страницы) — просто закрываем «часики»
@router.callback_query(Nav.filter(F.to == "noop"))
async def nav_noop(call: CallbackQuery) -> None:
    await call.answer()


@router.callback_query(Nav.filter(F.to == "main"))
async def nav_main(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    text, kb = render.main_screen()
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer()


@router.callback_query(Nav.filter(F.to == "students"))
async def nav_students(call: CallbackQuery, callback_data: Nav, state: FSMContext) -> None:
    await state.clear()
    text, kb = render.students_screen(callback_data.page, action="card")
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer()


@router.callback_query(Nav.filter(F.to == "manage"))
async def nav_manage(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    text, kb = render.manage_screen()
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer()


@router.callback_query(Nav.filter(F.to == "manage_edit"))
async def nav_manage_edit(call: CallbackQuery, callback_data: Nav, state: FSMContext) -> None:
    await state.clear()
    text, kb = render.students_screen(callback_data.page, action="edit")
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer()


@router.callback_query(Nav.filter(F.to == "alerts"))
async def nav_alerts(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    text, kb = render.alerts_screen()
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer()


@router.callback_query(Nav.filter(F.to == "history"))
async def nav_history(call: CallbackQuery, callback_data: Nav, state: FSMContext) -> None:
    await state.clear()
    text, kb = render.history_screen(callback_data.page)
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer()
