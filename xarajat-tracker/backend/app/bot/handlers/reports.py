from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import Message

from app.bot.formatting import balance_text, summary_text
from app.bot.keyboards import BTN_MONTH, BTN_TODAY, BTN_UNDO
from app.core.db import SessionLocal
from app.core.models import Category
from app.core.services import balance, reports
from app.core.services import transactions as tx_svc
from app.core.services.users import get_or_create_user
from app.bot.formatting import tx_text

router = Router()


@router.message(F.text == BTN_TODAY)
@router.message(Command("today"))
async def today(message: Message):
    async with SessionLocal() as session:
        user = await get_or_create_user(session, message.from_user.id, message.from_user.full_name)
        s = await reports.today_summary(session, user.id, user.base_currency)
        bal = await balance.get_balances(session, user.id)
    await message.answer(summary_text("Bugungi hisobot", s) + "\n\n" + balance_text(bal))


@router.message(F.text == BTN_MONTH)
@router.message(Command("month"))
async def month(message: Message):
    async with SessionLocal() as session:
        user = await get_or_create_user(session, message.from_user.id, message.from_user.full_name)
        s = await reports.month_summary(session, user.id, currency=user.base_currency)
        bal = await balance.get_balances(session, user.id)
    await message.answer(summary_text("Oylik hisobot", s) + "\n\n" + balance_text(bal))


@router.message(F.text == BTN_UNDO)
@router.message(Command("undo"))
async def undo(message: Message):
    async with SessionLocal() as session:
        user = await get_or_create_user(session, message.from_user.id, message.from_user.full_name)
        tx = await tx_svc.undo_last(session, user.id)
        if tx is None:
            await message.answer("Bekor qilinadigan amal yo'q.")
            return
        cat = await session.get(Category, tx.category_id)
    await message.answer("↩️ Bekor qilindi:\n" + tx_text(tx.type, tx.amount, tx.currency, "—", cat.name, tx.note))
