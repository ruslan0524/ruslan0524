import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models import Account, Category, Transaction, utcnow


class NotFound(Exception):
    pass


async def get_account_by_type(session: AsyncSession, user_id: uuid.UUID, acc_type: str, currency: str) -> Account:
    acc = (await session.execute(
        select(Account).where(
            Account.user_id == user_id, Account.type == acc_type,
            Account.currency == currency, Account.deleted_at.is_(None),
        )
    )).scalar_one_or_none()
    if acc is None:
        raise NotFound(f"Hisob topilmadi: {acc_type}/{currency}")
    return acc


async def get_category_by_slug(session: AsyncSession, user_id: uuid.UUID, slug: str) -> Category:
    cat = (await session.execute(
        select(Category).where(Category.user_id == user_id, Category.slug == slug, Category.deleted_at.is_(None))
    )).scalar_one_or_none()
    if cat is None:
        raise NotFound(f"Kategoriya topilmadi: {slug}")
    return cat


async def create_transaction(
    session: AsyncSession,
    user_id: uuid.UUID,
    *,
    type: str,
    amount: Decimal,
    account_type: str,
    category_slug: str,
    currency: str = "UZS",
    note: str | None = None,
    raw_text: str | None = None,
    source: str = "app",
    occurred_at: datetime | None = None,
) -> Transaction:
    acc = await get_account_by_type(session, user_id, account_type, currency)
    cat = await get_category_by_slug(session, user_id, category_slug)
    tx = Transaction(
        user_id=user_id, account_id=acc.id, category_id=cat.id, type=type, amount=amount,
        currency=currency, note=note or None, raw_text=raw_text, source=source,
        occurred_at=occurred_at or utcnow(),
    )
    session.add(tx)
    await session.commit()
    return tx


async def get_transaction(session: AsyncSession, user_id: uuid.UUID, tx_id: uuid.UUID) -> Transaction:
    tx = await session.get(Transaction, tx_id)
    if tx is None or tx.user_id != user_id or tx.deleted_at is not None:
        raise NotFound("Amal topilmadi")
    return tx


async def set_category(session: AsyncSession, user_id: uuid.UUID, tx_id: uuid.UUID, slug: str) -> Transaction:
    tx = await get_transaction(session, user_id, tx_id)
    cat = await get_category_by_slug(session, user_id, slug)
    tx.category_id = cat.id
    await session.commit()
    return tx


async def delete_transaction(session: AsyncSession, user_id: uuid.UUID, tx_id: uuid.UUID) -> Transaction:
    tx = await get_transaction(session, user_id, tx_id)
    tx.deleted_at = utcnow()
    await session.commit()
    return tx


async def undo_last(session: AsyncSession, user_id: uuid.UUID) -> Transaction | None:
    """Oxirgi kiritilgan amalni (soft delete) bekor qiladi."""
    tx = (await session.execute(
        select(Transaction)
        .where(Transaction.user_id == user_id, Transaction.deleted_at.is_(None))
        .order_by(Transaction.created_at.desc()).limit(1)
    )).scalar_one_or_none()
    if tx is None:
        return None
    tx.deleted_at = utcnow()
    await session.commit()
    return tx


async def list_transactions(
    session: AsyncSession,
    user_id: uuid.UUID,
    *,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    category_id: uuid.UUID | None = None,
    account_id: uuid.UUID | None = None,
    type: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[Transaction]:
    q = select(Transaction).where(Transaction.user_id == user_id, Transaction.deleted_at.is_(None))
    if date_from:
        q = q.where(Transaction.occurred_at >= date_from)
    if date_to:
        q = q.where(Transaction.occurred_at < date_to)
    if category_id:
        q = q.where(Transaction.category_id == category_id)
    if account_id:
        q = q.where(Transaction.account_id == account_id)
    if type:
        q = q.where(Transaction.type == type)
    q = q.order_by(Transaction.occurred_at.desc(), Transaction.created_at.desc()).limit(limit).offset(offset)
    return list((await session.execute(q)).scalars())
