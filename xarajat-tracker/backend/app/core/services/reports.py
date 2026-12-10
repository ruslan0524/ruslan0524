import uuid
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models import Category, Transaction

# O'zbekiston: UTC+5, yozgi vaqt yo'q
TZ = timezone(timedelta(hours=5))


def local_now() -> datetime:
    return datetime.now(TZ)


def day_range(d: datetime | None = None) -> tuple[datetime, datetime]:
    d = d or local_now()
    start = datetime.combine(d.date(), time.min, tzinfo=TZ)
    return start, start + timedelta(days=1)


def month_range(year: int | None = None, month: int | None = None) -> tuple[datetime, datetime]:
    now = local_now()
    year, month = year or now.year, month or now.month
    start = datetime(year, month, 1, tzinfo=TZ)
    end = datetime(year + (month == 12), (month % 12) + 1, 1, tzinfo=TZ)
    return start, end


async def period_summary(
    session: AsyncSession, user_id: uuid.UUID, start: datetime, end: datetime, currency: str = "UZS"
) -> dict:
    """Davr bo'yicha kirim, chiqim va kategoriyalar ulushi (chiqim bo'yicha)."""
    rows = (await session.execute(
        select(Category.slug, Category.name, Category.icon, Transaction.type, func.sum(Transaction.amount))
        .join(Category, Category.id == Transaction.category_id)
        .where(
            Transaction.user_id == user_id, Transaction.deleted_at.is_(None),
            Transaction.currency == currency,
            Transaction.occurred_at >= start, Transaction.occurred_at < end,
        )
        .group_by(Category.slug, Category.name, Category.icon, Transaction.type)
    )).all()

    income = Decimal(0)
    expense = Decimal(0)
    cats: list[dict] = []
    for slug, name, icon, t, total in rows:
        total = Decimal(total or 0)
        if t == "income":
            income += total
        else:
            expense += total
            cats.append({"slug": slug, "name": name, "icon": icon, "amount": total})
    cats.sort(key=lambda c: c["amount"], reverse=True)
    for c in cats:
        c["share"] = float(c["amount"] / expense) if expense else 0.0
    return {
        "currency": currency, "start": start, "end": end,
        "income": income, "expense": expense, "net": income - expense, "by_category": cats,
    }


async def today_summary(session: AsyncSession, user_id: uuid.UUID, currency: str = "UZS") -> dict:
    return await period_summary(session, user_id, *day_range(), currency=currency)


async def month_summary(
    session: AsyncSession, user_id: uuid.UUID, year: int | None = None, month: int | None = None,
    currency: str = "UZS",
) -> dict:
    return await period_summary(session, user_id, *month_range(year, month), currency=currency)
