import uuid

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select

from app.bot.formatting import tx_text
from app.bot.keyboards import tx_keyboard
from app.core.db import SessionLocal
from app.core.models import Account, Category
from app.core.parser import parse_text
from app.core.services import transactions as tx_svc
from app.core.services.users import get_or_create_user

router = Router()


async def _render(session, tx) -> tuple[str, object]:
    acc = await session.get(Account, tx.account_id)
    cat = await session.get(Category, tx.category_id)
    return tx_text(tx.type, tx.amount, tx.currency, acc.name, cat.name, tx.note), tx_keyboard(tx.id, tx.type, cat.slug)


@router.message(F.text & ~F.text.startswith("/"))
async def add_from_text(message: Message):
    parsed = parse_text(message.text)
    if parsed is None:
        await message.answer("Summani topa olmadim. Masalan: <code>25000 tushlik karta</code>")
        return
    async with SessionLocal() as session:
        user = await get_or_create_user(session, message.from_user.id, message.from_user.full_name)
        tx = await tx_svc.create_transaction(
            session, user.id, type=parsed.type, amount=parsed.amount, account_type=parsed.account,
            category_slug=parsed.category, currency=user.base_currency, note=parsed.note,
            raw_text=message.text, source="bot",
        )
        text, kb = await _render(session, tx)
    hint = "" if parsed.category_guessed else "\n\n<i>Kategoriyani aniqlay olmadim — tugmalardan tanlang.</i>"
    await message.answer(text + hint, reply_markup=kb)


@router.callback_query(F.data.startswith("cat:"))
async def change_category(call: CallbackQuery):
    _, tx_id, slug = call.data.split(":", 2)
    async with SessionLocal() as session:
        user = await get_or_create_user(session, call.from_user.id, call.from_user.full_name)
        try:
            tx = await tx_svc.set_category(session, user.id, uuid.UUID(tx_id), slug)
        except tx_svc.NotFound:
            await call.answer("Amal topilmadi (bekor qilingan bo'lishi mumkin).", show_alert=True)
            return
        text, kb = await _render(session, tx)
    await call.message.edit_text(text, reply_markup=kb)
    await call.answer("Kategoriya o'zgartirildi")


@router.callback_query(F.data.startswith("del:"))
async def cancel_tx(call: CallbackQuery):
    tx_id = uuid.UUID(call.data.split(":", 1)[1])
    async with SessionLocal() as session:
        user = await get_or_create_user(session, call.from_user.id, call.from_user.full_name)
        try:
            await tx_svc.delete_transaction(session, user.id, tx_id)
        except tx_svc.NotFound:
            await call.answer("Allaqachon bekor qilingan.", show_alert=True)
            return
    await call.message.edit_text("❌ Amal bekor qilindi.")
    await call.answer()
