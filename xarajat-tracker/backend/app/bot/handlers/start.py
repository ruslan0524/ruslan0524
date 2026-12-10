from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from app.bot.keyboards import main_menu
from app.core.config import settings
from app.core.db import SessionLocal
from app.core.services.users import create_link_code, get_or_create_user

router = Router()

HELP = (
    "Salom! Xarajat va daromadni oddiy matn bilan yozing:\n\n"
    "<code>25000 tushlik karta</code>\n"
    "<code>1200000 oylik karta</code>\n"
    "<code>taksi 15k</code>\n\n"
    "Hisob ko'rsatilmasa — naqd. Kategoriyani tugmalar orqali o'zgartirishingiz mumkin.\n"
    "Mobil ilovani ulash: /link"
)


@router.message(CommandStart())
async def start(message: Message):
    async with SessionLocal() as session:
        await get_or_create_user(session, message.from_user.id, message.from_user.full_name)
    await message.answer(HELP, reply_markup=main_menu())


@router.message(Command("help"))
async def help_(message: Message):
    await message.answer(HELP, reply_markup=main_menu())


@router.message(Command("link"))
async def link(message: Message):
    async with SessionLocal() as session:
        user = await get_or_create_user(session, message.from_user.id, message.from_user.full_name)
        code = await create_link_code(session, user)
    await message.answer(
        f"📱 Mobil ilova uchun kod: <code>{code}</code>\n"
        f"{settings.link_code_ttl_min} daqiqa ichida ilovada kiriting."
    )
