from decimal import Decimal

import pytest

from app.core.parser import parse_text


@pytest.mark.parametrize(
    "text, amount, type_, account, category",
    [
        ("25000 tushlik karta", 25000, "expense", "karta", "oziq-ovqat"),
        ("1200000 oylik karta", 1200000, "income", "karta", "daromad"),
        ("taksi 15k", 15000, "expense", "naqd", "transport"),
        ("1.5 mln ijara", 1500000, "expense", "naqd", "uy-rozgor"),
        ("25 000 non naqd", 25000, "expense", "naqd", "oziq-ovqat"),
        ("1.200.000 maosh", 1200000, "income", "naqd", "daromad"),
        ("50 ming kitob kartadan", 50000, "expense", "karta", "oqish"),
        ("Tushlikka 30000 so'm", 30000, "expense", "naqd", "oziq-ovqat"),
        ("12000 nimadir", 12000, "expense", "naqd", "boshqa"),
        ("kino 80000 karta", 80000, "expense", "karta", "shaxsiy"),
        ("25 ming tushlik", 25000, "expense", "naqd", "oziq-ovqat"),
        ("25000 tushlik", 25000, "expense", "naqd", "oziq-ovqat"),
        ("25 000 ming tushlik", 25000000, "expense", "naqd", "oziq-ovqat"),  # so'zma-so'z: 25 000 ming
        ("500 ming kurs", 500000, "expense", "naqd", "oqish"),
        ("15 min taksi", 15, "expense", "naqd", "transport"),  # "min" = daqiqa, ming emas
    ],
)
def test_parse(text, amount, type_, account, category):
    p = parse_text(text)
    assert p is not None
    assert p.amount == Decimal(amount)
    assert (p.type, p.account, p.category) == (type_, account, category)


def test_note_excludes_amount_and_account():
    p = parse_text("25000 tushlik karta")
    assert p.note == "tushlik"


def test_note_drops_filler_words():
    assert parse_text("25 ming tushlik uchun").note == "tushlik"


def test_category_guessed_flag():
    assert parse_text("25000 tushlik").category_guessed is True
    assert parse_text("25000 abrakadabra").category_guessed is False


@pytest.mark.parametrize("text", ["", "   ", "salom", "tushlik karta", "0 tushlik"])
def test_no_amount(text):
    assert parse_text(text) is None
