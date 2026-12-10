from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user
from app.core.db import get_session
from app.core.models import Account, Category, User
from app.core.schemas import AccountOut, CategoryOut

accounts_router = APIRouter(prefix="/accounts", tags=["accounts"])
categories_router = APIRouter(prefix="/categories", tags=["categories"])


@accounts_router.get("", response_model=list[AccountOut])
async def list_accounts(user: User = Depends(current_user), session: AsyncSession = Depends(get_session)):
    q = select(Account).where(Account.user_id == user.id, Account.deleted_at.is_(None))
    return list((await session.execute(q)).scalars())


@categories_router.get("", response_model=list[CategoryOut])
async def list_categories(user: User = Depends(current_user), session: AsyncSession = Depends(get_session)):
    q = select(Category).where(Category.user_id == user.id, Category.deleted_at.is_(None))
    return list((await session.execute(q)).scalars())
