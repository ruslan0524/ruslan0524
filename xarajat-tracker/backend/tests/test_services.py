from decimal import Decimal

from app.core.parser import parse_text
from app.core.services import balance, reports
from app.core.services import transactions as svc
from app.core.services.users import consume_link_code, create_link_code, get_or_create_user


async def add(session, user, text):
    p = parse_text(text)
    return await svc.create_transaction(
        session, user.id, type=p.type, amount=p.amount, account_type=p.account,
        category_slug=p.category, note=p.note, raw_text=text, source="bot",
    )


async def test_user_gets_defaults(session, user):
    bal = await balance.get_balances(session, user.id)
    assert {a["type"] for a in bal["accounts"]} == {"naqd", "karta"}
    again = await get_or_create_user(session, 111)
    assert again.id == user.id


async def test_balance_per_account(session, user):
    await add(session, user, "1200000 oylik karta")
    await add(session, user, "25000 tushlik karta")
    await add(session, user, "10000 taksi")
    bal = await balance.get_balances(session, user.id)
    by_type = {a["type"]: a["balance"] for a in bal["accounts"]}
    assert by_type["karta"] == Decimal(1175000)
    assert by_type["naqd"] == Decimal(-10000)
    assert bal["totals"]["UZS"] == Decimal(1165000)


async def test_undo_last_and_balance(session, user):
    await add(session, user, "25000 tushlik")
    await add(session, user, "5000 non")
    undone = await svc.undo_last(session, user.id)
    assert undone.amount == Decimal(5000)
    bal = await balance.get_balances(session, user.id)
    assert bal["totals"]["UZS"] == Decimal(-25000)
    await svc.undo_last(session, user.id)
    assert await svc.undo_last(session, user.id) is None


async def test_change_category(session, user):
    tx = await add(session, user, "25000 abrakadabra")
    cat = await svc.get_category_by_slug(session, user.id, "boshqa")
    assert tx.category_id == cat.id
    tx = await svc.set_category(session, user.id, tx.id, "transport")
    assert tx.category_id == (await svc.get_category_by_slug(session, user.id, "transport")).id


async def test_today_and_month_summary(session, user):
    await add(session, user, "30000 tushlik")
    await add(session, user, "10000 taksi")
    await add(session, user, "500000 maosh karta")
    s = await reports.today_summary(session, user.id)
    assert s["expense"] == Decimal(40000)
    assert s["income"] == Decimal(500000)
    assert s["net"] == Decimal(460000)
    assert [c["slug"] for c in s["by_category"]] == ["oziq-ovqat", "transport"]
    assert round(s["by_category"][0]["share"], 2) == 0.75
    m = await reports.month_summary(session, user.id)
    assert m["expense"] == Decimal(40000)


async def test_link_code_single_use(session, user):
    code = await create_link_code(session, user)
    assert (await consume_link_code(session, code)).id == user.id
    assert await consume_link_code(session, code) is None
    assert await consume_link_code(session, "000000") is None
