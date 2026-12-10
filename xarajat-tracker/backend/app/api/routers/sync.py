from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user
from app.core.db import get_session
from app.core.models import Account, Category, Transaction, User, utcnow
from app.core.schemas import SyncPull, SyncPush, SyncResult

router = APIRouter(prefix="/sync", tags=["sync"])


@router.get("", response_model=SyncPull)
async def pull(
    since: datetime | None = None,
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    """`since` dan keyin o'zgargan hamma narsa (o'chirilganlar ham: deleted_at bilan)."""
    server_time = utcnow()

    async def changed(model):
        q = select(model).where(model.user_id == user.id)
        if since:
            q = q.where(model.updated_at > since)
        return list((await session.execute(q)).scalars())

    return SyncPull(
        server_time=server_time,
        accounts=await changed(Account),
        categories=await changed(Category),
        transactions=await changed(Transaction),
    )


@router.post("", response_model=SyncResult)
async def push(
    body: SyncPush, user: User = Depends(current_user), session: AsyncSession = Depends(get_session)
):
    """Oflayn o'zgarishlarni yuborish. Konfliktda oxirgi o'zgartirgan (updated_at) yutadi."""
    applied, skipped = [], []
    for item in body.transactions:
        acc = await session.get(Account, item.account_id)
        cat = await session.get(Category, item.category_id)
        if not acc or acc.user_id != user.id or not cat or cat.user_id != user.id:
            skipped.append(item.id)
            continue
        tx = await session.get(Transaction, item.id)
        if tx is not None and tx.user_id != user.id:
            skipped.append(item.id)
            continue
        if tx is not None and tx.updated_at > item.updated_at:
            skipped.append(item.id)  # serverdagi yangiroq
            continue
        if tx is None:
            tx = Transaction(id=item.id, user_id=user.id, source="app")
            session.add(tx)
        tx.account_id, tx.category_id = item.account_id, item.category_id
        tx.type, tx.amount, tx.currency, tx.note = item.type, item.amount, item.currency, item.note
        tx.occurred_at = item.occurred_at or tx.occurred_at or utcnow()
        tx.deleted_at = item.deleted_at
        applied.append(item.id)
    await session.commit()
    return SyncResult(applied=applied, skipped=skipped, server_time=utcnow())
