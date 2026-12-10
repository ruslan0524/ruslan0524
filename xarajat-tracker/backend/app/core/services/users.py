import random
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.models import Account, Category, LinkCode, User, utcnow

# slug, ko'rinadigan nom, kind, icon
DEFAULT_CATEGORIES = [
    ("oziq-ovqat", "Oziq-ovqat", "expense", "🍽"),
    ("transport", "Transport", "expense", "🚕"),
    ("oqish", "O'qish", "expense", "📚"),
    ("uy-rozgor", "Uy-ro'zg'or", "expense", "🏠"),
    ("shaxsiy", "Shaxsiy", "expense", "👤"),
    ("daromad", "Daromad", "income", "💰"),
    ("boshqa", "Boshqa", "both", "📦"),
]

DEFAULT_ACCOUNTS = [("naqd", "Naqd"), ("karta", "Karta")]


async def get_or_create_user(session: AsyncSession, telegram_id: int, full_name: str | None = None) -> User:
    user = (await session.execute(select(User).where(User.telegram_id == telegram_id))).scalar_one_or_none()
    if user:
        return user
    user = User(telegram_id=telegram_id, full_name=full_name, base_currency=settings.base_currency)
    session.add(user)
    await session.flush()
    for acc_type, name in DEFAULT_ACCOUNTS:
        session.add(Account(user_id=user.id, type=acc_type, name=name, currency=user.base_currency))
    for slug, name, kind, icon in DEFAULT_CATEGORIES:
        session.add(Category(user_id=user.id, slug=slug, name=name, kind=kind, icon=icon, is_default=True))
    await session.commit()
    return user


async def create_link_code(session: AsyncSession, user: User) -> str:
    """Mobil ilovani ulash uchun 6 xonali bir martalik kod."""
    for _ in range(10):
        code = f"{random.SystemRandom().randrange(10**6):06d}"
        if await session.get(LinkCode, code) is None:
            session.add(LinkCode(
                code=code, user_id=user.id,
                expires_at=utcnow() + timedelta(minutes=settings.link_code_ttl_min),
            ))
            await session.commit()
            return code
    raise RuntimeError("Kod yaratib bo'lmadi")


async def consume_link_code(session: AsyncSession, code: str) -> User | None:
    lc = await session.get(LinkCode, code)
    if lc is None or lc.used_at is not None or lc.expires_at < utcnow():
        return None
    lc.used_at = utcnow()
    user = await session.get(User, lc.user_id)
    await session.commit()
    return user
