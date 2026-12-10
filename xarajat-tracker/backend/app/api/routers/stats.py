from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import current_user
from app.core.db import get_session
from app.core.models import User
from app.core.schemas import HomeSummary, PeriodSummary
from app.core.services import balance, reports

router = APIRouter(tags=["stats"])


@router.get("/summary", response_model=HomeSummary)
async def home_summary(user: User = Depends(current_user), session: AsyncSession = Depends(get_session)):
    """Asosiy ekran: balans (naqd/karta), bugungi va joriy oy yig'indisi."""
    bal = await balance.get_balances(session, user.id)
    return HomeSummary(
        accounts=bal["accounts"], totals=bal["totals"],
        today=await reports.today_summary(session, user.id, user.base_currency),
        month=await reports.month_summary(session, user.id, currency=user.base_currency),
    )


@router.get("/stats/monthly", response_model=PeriodSummary)
async def monthly(
    year: int | None = Query(default=None, ge=2000, le=2100),
    month: int | None = Query(default=None, ge=1, le=12),
    user: User = Depends(current_user),
    session: AsyncSession = Depends(get_session),
):
    """Statistika ekrani: oylik kirim/chiqim va kategoriyalar ulushi."""
    return await reports.month_summary(session, user.id, year, month, user.base_currency)
