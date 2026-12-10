from contextlib import asynccontextmanager

import logging

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import Update
from fastapi import FastAPI, HTTPException, Request

from app.api.routers import accounts, auth, stats, sync, transactions
from app.bot.main import build_dispatcher
from app.core.config import settings
from app.core.db import init_db

log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    # Webhook rejimi: bot shu jarayonning ichida (bitta bepul servis API + bot).
    app.state.bot = None
    if settings.bot_token and settings.public_url:
        bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
        app.state.bot = bot
        app.state.dp = build_dispatcher()
        try:
            await bot.set_webhook(
                f"{settings.public_url.rstrip('/')}/telegram/webhook",
                secret_token=settings.webhook_secret or None,
                drop_pending_updates=False,
            )
        except Exception:  # noqa: BLE001 — webhook xatosi API'ni to'xtatmasin
            log.exception("Webhook o'rnatilmadi")
    yield
    if app.state.bot is not None:
        await app.state.bot.session.close()


app = FastAPI(title="Xarajat tracker API", version="0.1.0", lifespan=lifespan)

app.include_router(auth.router)
app.include_router(transactions.router)
app.include_router(accounts.accounts_router)
app.include_router(accounts.categories_router)
app.include_router(stats.router)
app.include_router(sync.router)


@app.get("/health", tags=["meta"])
async def health():
    return {"status": "ok"}


@app.post("/telegram/webhook", include_in_schema=False)
async def telegram_webhook(request: Request):
    bot: Bot | None = getattr(request.app.state, "bot", None)
    if bot is None:
        raise HTTPException(404)
    if settings.webhook_secret and request.headers.get("X-Telegram-Bot-Api-Secret-Token") != settings.webhook_secret:
        raise HTTPException(403)
    update = Update.model_validate(await request.json(), context={"bot": bot})
    await request.app.state.dp.feed_update(bot, update)
    return {"ok": True}
