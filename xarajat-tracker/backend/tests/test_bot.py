"""Bot handlerlarini Telegramsiz sinash: Message/Callback o'rnida oddiy soxta obyektlar."""

from types import SimpleNamespace

from app.bot.handlers import add, reports, start
from app.bot.keyboards import tx_keyboard
from app.bot.main import build_dispatcher
from app.core.services import balance


class FakeMsg:
    def __init__(self, text, uid=111):
        self.text = text
        self.from_user = SimpleNamespace(id=uid, full_name="Test")
        self.sent: list[tuple[str, object]] = []

    async def answer(self, text, reply_markup=None):
        self.sent.append((text, reply_markup))

    async def edit_text(self, text, reply_markup=None):
        self.sent.append((text, reply_markup))


class FakeCall:
    def __init__(self, data, msg, uid=111):
        self.data = data
        self.message = msg
        self.from_user = SimpleNamespace(id=uid, full_name="Test")
        self.answers = []

    async def answer(self, text=None, show_alert=False):
        self.answers.append(text)


def test_dispatcher_builds():
    assert build_dispatcher() is not None


async def test_add_expense_then_change_category_and_cancel(session):
    m = FakeMsg("25000 tushlik karta")
    await add.add_from_text(m)
    text, kb = m.sent[0]
    assert "Chiqim" in text and "25 000 UZS" in text and "Karta" in text and "Oziq-ovqat" in text
    buttons = [b for row in kb.inline_keyboard for b in row]
    assert all(len(b.callback_data.encode()) <= 64 for b in buttons)

    cat_btn = next(b for b in buttons if b.callback_data.endswith(":transport"))
    call = FakeCall(cat_btn.callback_data, m)
    await add.change_category(call)
    assert "Transport" in m.sent[-1][0]

    del_btn = next(b for b in buttons if b.callback_data.startswith("del:"))
    await add.cancel_tx(FakeCall(del_btn.callback_data, m))
    assert "bekor" in m.sent[-1][0].lower()

    from app.core.services.users import get_or_create_user
    user = await get_or_create_user(session, 111)
    assert (await balance.get_balances(session, user.id))["totals"]["UZS"] == 0


async def test_income_and_reports():
    m = FakeMsg("1200000 oylik karta")
    await add.add_from_text(m)
    assert "Kirim" in m.sent[0][0] and "Daromad" in m.sent[0][0]

    await add.add_from_text(FakeMsg("30000 taksi"))

    t = FakeMsg("Bugungi hisobot")
    await reports.today(t)
    assert "Bugungi hisobot" in t.sent[0][0] and "1 200 000" in t.sent[0][0] and "Transport" in t.sent[0][0]

    mo = FakeMsg("Oylik hisobot")
    await reports.month(mo)
    assert "Oylik hisobot" in mo.sent[0][0]


async def test_undo_button():
    await add.add_from_text(FakeMsg("5000 non"))
    u = FakeMsg("Oxirgi amalni bekor qilish")
    await reports.undo(u)
    assert "Bekor qilindi" in u.sent[0][0]
    u2 = FakeMsg("Oxirgi amalni bekor qilish")
    await reports.undo(u2)
    assert "yo'q" in u2.sent[0][0]


async def test_unparsable_text():
    m = FakeMsg("salom")
    await add.add_from_text(m)
    assert "Summani topa olmadim" in m.sent[0][0]


async def test_link_command_gives_code():
    m = FakeMsg("/link")
    await start.link(m)
    assert "<code>" in m.sent[0][0]


def test_keyboard_for_income_only_has_income_categories():
    import uuid
    kb = tx_keyboard(uuid.uuid4(), "income")
    texts = " ".join(b.text for row in kb.inline_keyboard for b in row)
    assert "Daromad" in texts and "Transport" not in texts
