from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routers import accounts, auth, stats, sync, transactions
from app.core.db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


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
