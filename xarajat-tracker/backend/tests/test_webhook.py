from app.core.db import make_engine


def test_url_normalization():
    e = make_engine("postgresql://u:p@aws-0.pooler.supabase.com:6543/postgres?sslmode=require")
    assert e.url.drivername == "postgresql+asyncpg"
    assert "sslmode" not in str(e.url)


def test_sqlite_untouched():
    assert make_engine("sqlite+aiosqlite:///:memory:").url.drivername == "sqlite+aiosqlite"


async def test_webhook_disabled_without_bot(client):
    r = await client.post("/telegram/webhook", json={})
    assert r.status_code == 404
