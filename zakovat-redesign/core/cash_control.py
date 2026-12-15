"""To'lov nazorati: kunlik kassa xulosasi, shubhali holatlar (takror, ortiqcha, eski oy, g'alati vaqt) va yangi to'lovni tekshirish."""
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, Sum
from django.utils import timezone

from .ledger_dates import month_label, month_start
from .models import CashClose, Payment, PaymentRevision

DUPLICATE_MINUTES = 10
ODD_HOURS = (7, 22)           # 07:00 dan oldin va 22:00 dan keyin qayd etilgan to'lovlar shubhali
BIG_MULTIPLIER = 3            # bir oylik narxdan shuncha marta ko'p to'lov «katta» hisoblanadi


def _money(v) -> str:
    return f"{Decimal(v):,.0f}".replace(",", " ")


# ---------------------------------------------------------------- yangi to'lovni qayd etishdan oldingi tekshiruv

def payment_warnings(items, now=None, for_month=None):
    """items: [(enrollment, amount)] — saqlashdan oldin ogohlantirishlar ro'yxati (bo'sh bo'lsa hammasi joyida)."""
    from .billing.engine import attach_accounts
    from .ledger import monthly_due
    now = now or timezone.now()
    out = []
    enrollments = attach_accounts([e for e, _ in items])
    for e, (_, amount) in zip(enrollments, items):
        who = f"{e.student.full_name} · {e.group.course.name}, {e.group.name}"
        if for_month is not None:
            row = next((r for r in e.account.rows if r["month"] == month_start(for_month)), None)
            if row is not None and row["due"] > 0 and row["paid"] >= row["due"]:
                out.append(f"{who}: {month_label(month_start(for_month))} oyi allaqachon to'liq to'langan "
                           f"({_money(row['paid'])} / {_money(row['due'])}). Yana to'lov qo'shsangiz ortiqcha bo'ladi. "
                           "Xato kiritilayotgan bo'lmasin?")
                continue
        if Payment.objects.valid().filter(enrollment=e, amount=amount,
                                          entered_at__gte=now - timedelta(minutes=DUPLICATE_MINUTES)).exists():
            out.append(f"{who}: {_money(amount)} so'm {DUPLICATE_MINUTES} daqiqa ichida allaqachon kiritilgan. Takror emasmi?")
            continue
        price = monthly_due(e)
        pending = e.account.debt
        if price > 0 and amount > pending + price:
            out.append(f"{who}: {_money(amount)} so'm kutilayotgan to'lovdan ({_money(pending)}) va bir oylik narxdan "
                       f"({_money(price)}) ko'p. Summa to'g'rimi?")
    return out


# ---------------------------------------------------------------- kunlik nazorat

def day_summary(day):
    """Kun bo'yicha: usullar, xodimlar, bekor qilinganlar va shubhali to'lovlar (hammasi bitta joyda)."""
    payments = list(Payment.objects.filter(paid_at__date=day)
                    .select_related("enrollment__student", "enrollment__group__course", "recorded_by", "cancelled_by")
                    .order_by("paid_at"))
    valid = [p for p in payments if not p.is_cancelled]
    cancelled = [p for p in payments if p.is_cancelled]
    by_method = {value: Decimal("0") for value, _ in Payment.Method.choices}
    by_staff = defaultdict(lambda: {"count": 0, "total": Decimal("0")})
    for p in valid:
        by_method[p.method] += p.amount
        key = (p.recorded_by.get_full_name() or p.recorded_by.username) if p.recorded_by else "Noma'lum"
        by_staff[key]["count"] += 1
        by_staff[key]["total"] += p.amount
    edited_ids = set(PaymentRevision.objects.filter(payment__in=[p.id for p in valid]).values_list("payment_id", flat=True))

    flags = defaultdict(list)   # to'lov id -> [sabablar]
    groups = defaultdict(list)
    for p in valid:
        groups[(p.enrollment_id, p.amount, p.for_month)].append(p)   # boshqa oy uchun bir xil summa takror emas
        price = Decimal(p.enrollment.group.price or 0)
        if price > 0 and p.amount > price * BIG_MULTIPLIER:
            flags[p.id].append("Katta summa")
        if p.for_month is None:
            flags[p.id].append("Oy ko'rsatilmagan")
        elif p.for_month < month_start(day):
            flags[p.id].append(f"Eski oy: {month_label(p.for_month)}")
        hour = timezone.localtime(p.paid_at).hour
        if hour < ODD_HOURS[0] or hour >= ODD_HOURS[1]:
            flags[p.id].append("G'alati vaqt")
        if p.id in edited_ids:
            flags[p.id].append("Tahrirlangan")
        entered = timezone.localtime(p.entered_at).date()
        if entered != day:
            flags[p.id].append(f"Keyin kiritilgan: {entered:%d.%m}")
    for same in groups.values():
        if len(same) > 1:
            for p in same:
                flags[p.id].append("Takroriy summa")
    rows = [{"p": p, "flags": flags.get(p.id, [])} for p in valid]
    by_month = defaultdict(lambda: {"count": 0, "total": Decimal("0")})
    for p in valid:
        key = month_label(p.for_month) if p.for_month else "Oy ko'rsatilmagan"
        by_month[key]["count"] += 1
        by_month[key]["total"] += p.amount
    # Shu kuni kiritilgan, lekin boshqa kunlarga tegishli to'lovlar (o'tgan kunlar pulini bugun kiritish)
    backfilled = list(Payment.objects.valid().filter(entered_at__date=day).exclude(paid_at__date=day)
                      .select_related("enrollment__student", "enrollment__group__course").order_by("paid_at"))
    close = CashClose.objects.filter(day=day).select_related("closed_by").first()
    total = sum(by_method.values(), Decimal("0"))
    changed_after_close = None
    if close is not None and close.expected_total != total:
        changed_after_close = total - close.expected_total   # yopilgandan keyin to'lovlar o'zgargan (bekor/tahrir)
    return {
        "day": day, "rows": rows, "cancelled": cancelled, "count": len(valid), "total": total,
        "by_method": [(label, by_method[value]) for value, label in Payment.Method.choices],
        "cash": by_method[Payment.Method.CASH], "card": by_method[Payment.Method.CARD],
        "transfer": by_method[Payment.Method.TRANSFER],
        "by_staff": sorted(by_staff.items(), key=lambda kv: -kv[1]["total"]),
        "by_month": sorted(by_month.items(), key=lambda kv: kv[0]), "backfilled": backfilled,
        "backfilled_total": sum((p.amount for p in backfilled), Decimal("0")),
        "flagged": sum(1 for r in rows if r["flags"]), "close": close, "changed_after_close": changed_after_close,
        "cancelled_total": sum((p.amount for p in cancelled), Decimal("0")),
    }


def close_day(day, user, counted_cash, note=""):
    """Kunni yopadi (bir marta): tizim hisobi va sanalgan naqd saqlanadi. Qaytaradi: CashClose."""
    from django.core.exceptions import ValidationError
    if day > timezone.localdate():
        raise ValidationError("Kelajak kunini yopib bo'lmaydi.")
    if CashClose.objects.filter(day=day).exists():
        raise ValidationError("Bu kun allaqachon yopilgan.")
    try:
        counted = Decimal(str(counted_cash).replace(" ", "").replace(",", ""))
    except Exception:
        raise ValidationError("Sanalgan naqd pul summasini kiriting.")
    if counted < 0:
        raise ValidationError("Summa manfiy bo'lmaydi.")
    s = day_summary(day)
    note = (note or "").strip()[:200]
    if counted != s["cash"] and len(note) < 3:
        raise ValidationError(f"Sanalgan naqd ({_money(counted)}) tizim hisobidan ({_money(s['cash'])}) farq qiladi: farq sababini yozing.")
    close = CashClose.objects.create(day=day, closed_by=user, expected_cash=s["cash"], expected_card=s["card"],
                                     expected_transfer=s["transfer"], counted_cash=counted, payments_count=s["count"],
                                     note=note)
    return close
