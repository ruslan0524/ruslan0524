"""Erkin matndan tranzaksiyani ajratib olish (qoidalarga asoslangan).

Misollar:
    "25000 tushlik karta"   -> expense, 25000, karta, oziq-ovqat
    "1200000 oylik karta"   -> income, 1200000, karta, daromad
    "taksi 15k"             -> expense, 15000, naqd, transport
    "1.5 mln ijara"         -> expense, 1500000, naqd, uy-rozgor
"""

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

# ʻ ʼ ' ’ ‘ ` belgilarini olib tashlaymiz: o'qish -> oqish, so'm -> som
_APOSTROPHES = "'`ʻʼ’‘´"

# 25 000 | 1.200.000 | 1,5 | 25000   (+ ixtiyoriy qo'shimcha: k, ming, mln ...)
_NUMBER_RE = re.compile(
    r"(?P<num>\d{1,3}(?:[  ]\d{3})+(?:[.,]\d+)?|\d{1,3}(?:[.,]\d{3})+(?![\d])|\d+(?:[.,]\d+)?)"
    r"\s*(?P<suf>mlrd|milliard|mln|million|millon|ming|k|m)?(?![a-z])",
)
_MULT = {
    "k": 10**3, "ming": 10**3,
    "m": 10**6, "mln": 10**6, "million": 10**6, "millon": 10**6,
    "mlrd": 10**9, "milliard": 10**9,
}

CARD_WORDS = ("karta", "card", "plastik", "uzcard", "humo", "click", "payme")
CASH_WORDS = ("naqd", "cash", "qolda")
CURRENCY_WORDS = ("som", "sum", "uzs")
FILLER_WORDS = ("uchun", "ucun", "ga", "dan")  # izohga kirmaydigan bog'lovchilar

INCOME_WORDS = (
    "oylik", "maosh", "daromad", "kirim", "stipendiya", "avans", "bonus",
    "premiya", "tushdi", "keldi", "qaytardi", "foyda", "sotdim", "kirdi",
)

# slug -> kalit so'zlar (so'z boshi bo'yicha moslashadi: "tushlikka" ~ "tushlik")
CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "oziq-ovqat": (
        "tushlik", "kechki", "nonushta", "ovqat", "non", "gosht", "restoran", "kafe",
        "choy", "kofe", "coffee", "market", "bozor", "meva", "sabzavot", "ichimlik",
        "pitsa", "pizza", "lavash", "osh", "somsa", "burger", "fastfood", "shirinlik",
        "suv", "sut", "tuxum", "korzinka", "makro", "oziq",
    ),
    "transport": (
        "taksi", "taxi", "yandex", "bolt", "benzin", "metro", "avtobus", "yol",
        "mashina", "parkovka", "yoqilgi", "propan", "transport", "samolyot", "poyezd",
    ),
    "oqish": (
        "kurs", "kitob", "oqish", "dars", "repetitor", "universitet", "kontrakt",
        "daftar", "ruchka", "imtihon", "ielts", "talim", "maktab",
    ),
    "uy-rozgor": (
        "ijara", "kommunal", "svet", "elektr", "tok", "internet", "uy", "remont",
        "gaz", "mebel", "tozalik", "sovun", "poroshok","rozgor", "kvartira",
    ),
    "shaxsiy": (
        "kiyim", "koylak", "shim", "krossovka", "oyoq", "soch", "salon", "dori",
        "dorixona", "telefon", "sport", "zal", "kino", "parfyum", "sovga", "tugilgan",
        "shaxsiy", "obuna", "netflix", "spotify",
    ),
    "daromad": INCOME_WORDS,
}


@dataclass
class ParsedTransaction:
    amount: Decimal
    type: str  # 'expense' | 'income'
    account: str  # 'naqd' | 'karta'
    category: str  # slug
    note: str
    category_guessed: bool  # False bo'lsa "boshqa" qo'yilgan


def _normalize(text: str) -> str:
    text = text.lower()
    for ch in _APOSTROPHES:
        text = text.replace(ch, "")
    return text


def _to_decimal(num: str, suffix: str | None) -> Decimal | None:
    s = num.replace(" ", " ").strip()
    if re.fullmatch(r"\d{1,3}(?:[ ]\d{3})+(?:[.,]\d+)?", s):
        s = s.replace(" ", "")
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", s):  # 1.200.000 yoki 1,200,000
        s = re.sub(r"[.,]", "", s)
    s = s.replace(",", ".")
    try:
        value = Decimal(s)
    except InvalidOperation:
        return None
    # "25 000 ming" / "25000k": son allaqachon minglikda yozilgan — qo'shimcha ortiqcha, e'tiborsiz.
    if suffix in ("k", "ming") and value >= 1000:
        suffix = None
    if suffix:
        value *= _MULT[suffix]
    return value


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z]+(?:-[a-z]+)*", text)


def _guess_category(tokens: list[str], tx_type: str) -> tuple[str, bool]:
    if tx_type == "income":
        return "daromad", True
    for slug, words in CATEGORY_KEYWORDS.items():
        if slug == "daromad":
            continue
        for tok in tokens:
            for w in words:
                if tok == w or (len(w) >= 4 and tok.startswith(w)):
                    return slug, True
    return "boshqa", False


def parse_text(text: str) -> ParsedTransaction | None:
    """Matndan tranzaksiya ajratadi. Summa topilmasa None qaytaradi."""
    if not text or not text.strip():
        return None
    norm = _normalize(text)

    match = None
    amount = None
    for m in _NUMBER_RE.finditer(norm):
        value = _to_decimal(m.group("num"), m.group("suf"))
        if value is not None and value > 0:
            match, amount = m, value
            break
    if match is None or amount is None:
        return None

    rest = (norm[: match.start()] + " " + norm[match.end():]).strip()
    tokens = _tokens(rest)

    if any(t.startswith(w) for t in tokens for w in CARD_WORDS):
        account = "karta"
    elif any(t.startswith(w) for t in tokens for w in CASH_WORDS):
        account = "naqd"
    else:
        account = "naqd"

    is_income = any(t == w or (len(w) >= 4 and t.startswith(w)) for t in tokens for w in INCOME_WORDS)
    tx_type = "income" if is_income else "expense"

    category, guessed = _guess_category(tokens, tx_type)

    skip = set(CARD_WORDS) | set(CASH_WORDS) | set(CURRENCY_WORDS)
    note_tokens = [
        t for t in tokens
        if t not in FILLER_WORDS and not any(t == w or (len(w) >= 4 and t.startswith(w)) for w in skip)
    ]
    note = " ".join(note_tokens).strip()

    return ParsedTransaction(
        amount=amount, type=tx_type, account=account,
        category=category, note=note, category_guessed=guessed,
    )
