"""Oylar bo'yicha to'lov hisobi — eski API, endi yagona dvigatelga (core.billing.engine) yo'naltiriladi.

Oy holati: «To'langan» (yashil), o'tgan/joriy oy to'lanmagan bo'lsa «Qarz» (qizil), kelgusi oy «Kutilmoqda».
To'lovda oy ko'rsatilgan bo'lsa — o'sha oyga, aks holda eng eski qarzdan boshlab taqsimlanadi.
"""

from datetime import date
from decimal import Decimal

from django.utils import timezone

from .billing.engine import account, accounts
from .ledger_dates import MONTHS_UZ, add_months, month_label, month_start  # noqa: F401  (eski importlar uchun)


def _acc(enrollment, today=None):
    """Oldindan biriktirilgan hisob (attach_accounts) bo'lsa — o'sha, aks holda hisoblanadi."""
    cached = enrollment.__dict__.get("_account")
    if cached is not None and (today is None or today == timezone.localdate()):
        return cached
    return account(enrollment, today)


def parse_for_month(raw: str):
    """'2026-11' -> date(2026, 11, 1). Yaroqsiz yoki bo'sh bo'lsa None."""
    text = (raw or "").strip()
    if not text:
        return None
    try:
        year, month = (int(x) for x in text.split("-"))
        return date(year, month, 1)
    except (ValueError, TypeError):
        return None


def month_choices(today=None, count: int = 12):
    """Forma uchun oylar ro'yxati: joriy oy va undan oldingi oylar (eng yangisi birinchi)."""
    today = today or timezone.localdate()
    current = month_start(today)
    return [{"value": add_months(current, -i).strftime("%Y-%m"), "label": month_label(add_months(current, -i))}
            for i in range(count)]


def monthly_due(enrollment, today=None) -> Decimal:
    """Joriy oydagi to'liq oylik narx (chegirmasiz). Narx tarixi bo'lmasa — guruh narxi."""
    from .billing.services import current_price
    return current_price(enrollment, today)


def charge_schedule(enrollment, today=None):
    """[(oy, summa)] — tuzatishlar bilan birga."""
    return [(r["month"], r["due"]) for r in _acc(enrollment, today).rows]


def enrollment_ledger(enrollment, today=None, acc=None):
    """Yozilish bo'yicha oylik holatlar ro'yxati."""
    return (acc or _acc(enrollment, today)).rows


def current_month_status(enrollment, today=None, acc=None):
    """Joriy oy holati: paid | debt | None (joriy oy hisob davridan tashqarida bo'lsa)."""
    today = today or timezone.localdate()
    cur = month_start(today)
    for row in enrollment_ledger(enrollment, today, acc):
        if row["month"] == cur:
            return row["status"]
    return None


def portfolio(enrollments, month, today=None, accs=None):
    """Yozilishlar bo'yicha yagona hisob (hisobot, bosh sahifa va bot shu funksiyadan foydalanadi).

    Qaytaradi: due / paid (shu oy kutilgan va tushgan, paid due dan oshmaydi), month_debt, total_debt.
    """
    today = today or timezone.localdate()
    target = month_start(month)
    if accs is None:
        accs = accounts(enrollments, today)
    due = paid = month_debt = total_debt = Decimal("0")
    for acc in accs.values():
        total_debt += acc.debt
        row = next((r for r in acc.rows if r["month"] == target), None)
        if row is None:
            continue
        due += row["due"]
        paid += max(min(row["paid"], row["due"]), Decimal("0"))
        if row["status"] == "debt":
            month_debt += row["due"] - row["paid"]
    return {"due": due, "paid": paid, "month_debt": month_debt, "total_debt": total_debt}
