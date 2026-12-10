import uuid
from datetime import datetime, timedelta, timezone


async def meta(client, auth):
    accs = {a["type"]: a["id"] for a in (await client.get("/accounts", headers=auth)).json()}
    cats = {c["slug"]: c["id"] for c in (await client.get("/categories", headers=auth)).json()}
    return accs, cats


async def test_requires_auth(client):
    assert (await client.get("/transactions")).status_code == 401
    assert (await client.get("/summary", headers={"Authorization": "Bearer junk"})).status_code == 401


async def test_bad_link_code(client):
    r = await client.post("/auth/link", json={"code": "123456"})
    assert r.status_code == 400


async def test_refresh(client, session, user):
    from app.core.services.users import create_link_code

    r = await client.post("/auth/link", json={"code": await create_link_code(session, user)})
    r2 = await client.post("/auth/refresh", json={"refresh_token": r.json()["refresh_token"]})
    assert r2.status_code == 200 and r2.json()["access_token"]
    assert (await client.post("/auth/refresh", json={"refresh_token": "nope"})).status_code == 401


async def test_crud_and_filters(client, auth):
    accs, cats = await meta(client, auth)
    assert set(cats) == {"oziq-ovqat", "transport", "oqish", "uy-rozgor", "shaxsiy", "daromad", "boshqa"}

    r = await client.post("/transactions", headers=auth, json={
        "account_id": accs["karta"], "category_id": cats["oziq-ovqat"],
        "type": "expense", "amount": "25000", "note": "tushlik"})
    assert r.status_code == 201, r.text
    tx_id = r.json()["id"]
    await client.post("/transactions", headers=auth, json={
        "account_id": accs["naqd"], "category_id": cats["daromad"], "type": "income", "amount": "100000"})

    all_ = (await client.get("/transactions", headers=auth)).json()
    assert len(all_) == 2
    by_cat = (await client.get("/transactions", headers=auth, params={"category_id": cats["daromad"]})).json()
    assert len(by_cat) == 1 and by_cat[0]["type"] == "income"
    by_acc = (await client.get("/transactions", headers=auth, params={"account_id": accs["karta"]})).json()
    assert [t["id"] for t in by_acc] == [tx_id]

    r = await client.patch(f"/transactions/{tx_id}", headers=auth,
                           json={"amount": "30000", "category_id": cats["transport"]})
    assert r.status_code == 200 and r.json()["category_id"] == cats["transport"]
    assert float(r.json()["amount"]) == 30000

    assert (await client.delete(f"/transactions/{tx_id}", headers=auth)).status_code == 204
    assert (await client.delete(f"/transactions/{tx_id}", headers=auth)).status_code == 404
    assert len((await client.get("/transactions", headers=auth)).json()) == 1


async def test_foreign_ids_rejected(client, auth):
    accs, cats = await meta(client, auth)
    r = await client.post("/transactions", headers=auth, json={
        "account_id": str(uuid.uuid4()), "category_id": cats["boshqa"], "type": "expense", "amount": "1"})
    assert r.status_code == 400


async def test_invalid_amount(client, auth):
    accs, cats = await meta(client, auth)
    r = await client.post("/transactions", headers=auth, json={
        "account_id": accs["naqd"], "category_id": cats["boshqa"], "type": "expense", "amount": "-5"})
    assert r.status_code == 422


async def test_home_summary_and_monthly(client, auth):
    accs, cats = await meta(client, auth)
    for acc, cat, typ, amt in [("karta", "daromad", "income", "1000000"),
                               ("naqd", "oziq-ovqat", "expense", "40000"),
                               ("karta", "transport", "expense", "10000")]:
        await client.post("/transactions", headers=auth, json={
            "account_id": accs[acc], "category_id": cats[cat], "type": typ, "amount": amt})
    s = (await client.get("/summary", headers=auth)).json()
    bal = {a["type"]: float(a["balance"]) for a in s["accounts"]}
    assert bal == {"karta": 990000.0, "naqd": -40000.0}
    assert float(s["today"]["expense"]) == 50000
    assert float(s["month"]["income"]) == 1000000
    m = (await client.get("/stats/monthly", headers=auth)).json()
    assert [c["slug"] for c in m["by_category"]] == ["oziq-ovqat", "transport"]
    assert abs(sum(c["share"] for c in m["by_category"]) - 1) < 1e-9


async def test_sync_roundtrip_and_conflict(client, auth):
    accs, cats = await meta(client, auth)
    t0 = (await client.get("/sync", headers=auth)).json()["server_time"]

    tx_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    item = {"id": tx_id, "account_id": accs["naqd"], "category_id": cats["oziq-ovqat"], "type": "expense",
            "amount": "15000", "currency": "UZS", "note": "oflayn", "occurred_at": now.isoformat(),
            "updated_at": now.isoformat()}
    r = await client.post("/sync", headers=auth, json={"transactions": [item]})
    assert r.json()["applied"] == [tx_id]

    pulled = (await client.get("/sync", headers=auth, params={"since": t0})).json()
    assert [t["id"] for t in pulled["transactions"]] == [tx_id]

    # eski updated_at bilan yuborilgan o'zgarish serverdagi yangi versiyani buzmasligi kerak
    stale = {**item, "amount": "99999", "updated_at": (now - timedelta(days=1)).isoformat()}
    r = await client.post("/sync", headers=auth, json={"transactions": [stale]})
    assert r.json()["skipped"] == [tx_id]

    # soft delete sync orqali
    gone = {**item, "updated_at": (datetime.now(timezone.utc) + timedelta(seconds=5)).isoformat(),
            "deleted_at": datetime.now(timezone.utc).isoformat()}
    r = await client.post("/sync", headers=auth, json={"transactions": [gone]})
    assert r.json()["applied"] == [tx_id]
    assert (await client.get("/transactions", headers=auth)).json() == []
