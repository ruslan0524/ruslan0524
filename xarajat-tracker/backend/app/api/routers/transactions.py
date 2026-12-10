import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user
from app.core.db import get_session
from app.core.models import Account, Category, Transaction, User
from app.core.schemas import TransactionIn, TransactionOut, TransactionPatch
from app.core.services import transactions as svc

router = APIRouter(prefix="/transactions", tags=["transactions"])


async def _check_owned(session: AsyncSession, user: User, account_id=None, category_id=None) -> None:
    if account_id is not None:
        acc = await session.get(Account, account_id)
        if acc is None or acc.user_id != user.id or acc.deleted_at is not None:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Hisob topilmadi")
    if category_id is not None:
        cat = await session.get(Category, category_id)
        if cat is None or cat.user_id != user.id or cat.deleted_at is not None:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Kategoriya topilmadi")


@router.get("", response_model=list[TransactionOut])
async def list_transactions(
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    category_id: uuid.UUID | None = None,
    account_id: uuid.UUID | None = None,
    type: str | None = Query(default=None, pattern="^(expense|income)$"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    return await svc.list_transactions(
        session, user.id, date_from=date_from, date_to=date_to, category_id=category_id,
        account_id=account_id, type=type, limit=limit, offset=offset,
    )


@router.post("", response_model=TransactionOut, status_code=status.HTTP_201_CREATED)
async def create_transaction(
    body: TransactionIn, user: User = Depends(current_user), session: AsyncSession = Depends(get_session)
):
    await _check_owned(session, user, body.account_id, body.category_id)
    if body.id and await session.get(Transaction, body.id):
        raise HTTPException(status.HTTP_409_CONFLICT, "Bunday id mavjud")
    tx = Transaction(
        **body.model_dump(exclude_none=True, exclude={"id"}), user_id=user.id, source="app",
        **({"id": body.id} if body.id else {}),
    )
    session.add(tx)
    await session.commit()
    return tx


@router.patch("/{tx_id}", response_model=TransactionOut)
async def update_transaction(
    tx_id: uuid.UUID, body: TransactionPatch,
    user: User = Depends(current_user), session: AsyncSession = Depends(get_session),
):
    try:
        tx = await svc.get_transaction(session, user.id, tx_id)
    except svc.NotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Amal topilmadi")
    data = body.model_dump(exclude_unset=True)
    await _check_owned(session, user, data.get("account_id"), data.get("category_id"))
    for k, v in data.items():
        setattr(tx, k, v)
    await session.commit()
    return tx


@router.delete("/{tx_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_transaction(
    tx_id: uuid.UUID, user: User = Depends(current_user), session: AsyncSession = Depends(get_session)
):
    try:
        await svc.delete_transaction(session, user.id, tx_id)
    except svc.NotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Amal topilmadi")
