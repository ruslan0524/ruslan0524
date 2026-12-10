import os
import tempfile

# Importlardan OLDIN: testlar alohida vaqtinchalik SQLite bazadan foydalanadi.
_tmp = tempfile.mkdtemp()
# TEST_DATABASE_URL berilsa (masalan, PostgreSQL), testlar o'shanga qarshi ishlaydi.
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL") or f"sqlite+aiosqlite:///{_tmp}/test.db"
os.environ["JWT_SECRET"] = "test-secret-test-secret-test-secret-0123456789"

import pytest  # noqa: E402
import pytest_asyncio  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402

from app.api.main import app  # noqa: E402
from app.core.db import SessionLocal, engine  # noqa: E402
from app.core.models import Base  # noqa: E402
from app.core.services.users import create_link_code, get_or_create_user  # noqa: E402


@pytest_asyncio.fixture(autouse=True)
async def clean_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Har test o'z event loop'ida ishlaydi: pool'dagi ulanishlar keyingisiga o'tib qolmasin (asyncpg).
    await engine.dispose()


@pytest_asyncio.fixture
async def session():
    async with SessionLocal() as s:
        yield s


@pytest_asyncio.fixture
async def user(session):
    return await get_or_create_user(session, telegram_id=111, full_name="Test")


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture
async def auth(client, session, user):
    """Bot /link kodi -> ilova tokeni (to'liq oqim)."""
    code = await create_link_code(session, user)
    r = await client.post("/auth/link", json={"code": code, "device_name": "pytest"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
