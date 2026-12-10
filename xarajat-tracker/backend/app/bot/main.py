import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.bot.handlers import add, reports, start
from app.core.config import settings
from app.core.db import init_db


def build_dispatcher() -> Dispatcher:
    dp = Dispatcher()
    # Tartib muhim: buyruqlar va hisobot tugmalari erkin matn handleridan oldin.
    dp.include_router(start.router)
    dp.include_router(reports.router)
    dp.include_router(add.router)
    return dp


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    if not settings.bot_token:
        raise SystemExit("BOT_TOKEN o'rnatilmagan (.env)")
    await init_db()
    bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    await build_dispatcher().start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
