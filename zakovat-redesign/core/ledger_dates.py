"""Oy sanalari bilan ishlash (modellarga bog'liq emas — hisob dvigateli ham shu yerdan foydalanadi)."""

from datetime import date

MONTHS_UZ = ["Yanvar", "Fevral", "Mart", "Aprel", "May", "Iyun",
             "Iyul", "Avgust", "Sentabr", "Oktabr", "Noyabr", "Dekabr"]


def month_start(d) -> date:
    if isinstance(d, str):
        d = date.fromisoformat(d if len(d) > 7 else d + "-01")
    return d.replace(day=1)


def add_months(d: date, n: int) -> date:
    total = d.year * 12 + (d.month - 1) + n
    return date(total // 12, total % 12 + 1, 1)


def month_label(d: date) -> str:
    return f"{MONTHS_UZ[d.month - 1]} {d.year}"
