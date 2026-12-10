import uuid
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models import Account, Transaction


async def get_balances(session: AsyncSession, user_id: uuid.UUID) -> dict:
    """Hisoblar bo'yicha balans: opening_balance + kirim - chiqim.

    Qaytadi: {"accounts": [{id, type, name, currency, balance}], "totals": {"UZS": Decimal}}
    """
    accounts = list((await session.execute(
        select(Account).where(Account.user_id == user_id, Account.deleted_at.is_(None)).order_by(Account.type)
    )).scalars())

    sums = {
        (acc_id, t): total
        for acc_id, t, total in (await session.execute(
            select(Transaction.account_id, Transaction.type, func.sum(Transaction.amount))
            .where(Transaction.user_id == user_id, Transaction.deleted_at.is_(None))
            .group_by(Transaction.account_id, Transaction.type)
        )).all()
    }

    result, totals = [], {}
    for a in accounts:
        income = Decimal(sums.get((a.id, "income"), 0) or 0)
        expense = Decimal(sums.get((a.id, "expense"), 0) or 0)
        bal = Decimal(a.opening_balance) + income - expense
        result.append({"id": a.id, "type": a.type, "name": a.name, "currency": a.currency, "balance": bal})
        totals[a.currency] = totals.get(a.currency, Decimal(0)) + bal
    return {"accounts": result, "totals": totals}
