"""Yagona hisob dvigateli.

Qoidalar (v78):
  * Oy summasi = narx (o'sha oyda amalda bo'lgan EnrollmentPrice) × birinchi oy proporsiyasi − chegirmalar.
    Tuzatishlar (FinancialAdjustment) oy summasini o'zgartirmaydi, alohida qo'shiladi.
  * Yopilgan oy (MonthlyCharge) — muzlatilgan, qayta hisoblanmaydi.
  * BILLING_V2_FROM dan oldingi ochiq oylar — eski qoida («legacy»): kurs davomiyligi chegarasi,
    birinchi oy kalendar kunlari bo'yicha. BILLING_V2_FROM va undan keyingi oylar — «v2»: muddatsiz obuna,
    birinchi oy qolgan rejalashtirilgan darslar bo'yicha.
  * Chiqish/arxiv/«Tugatgan» oyi to'liq, keyingi oylar yo'q. Bekor qilingan yozilish — hech qanday oy yo'q.
  * Davomat hisobga olinmaydi: kelmaslik to'lovni kamaytirmaydi.
  * To'lov: oy ko'rsatilgan bo'lsa — o'sha oyga; aks holda eng eski qarzdan. Hisob oynasidan tashqaridagi oy
    uchun to'lov — ortiqcha to'lov (avtomatik boshqa qarzga yozilmaydi).

BILLING_ENGINE=v1 — tez rollback: v77.1 hisobi (guruhning joriy narxi, chegirma/tuzatish/yopilgan oylarsiz).
"""

import calendar
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.utils import timezone

from core.ledger_dates import add_months, month_label, month_start

ZERO = Decimal("0")
ONE = Decimal("1")
HUNDRED = Decimal("100")


def rnd(value) -> Decimal:
    """Butun so'mgacha, 0,5 yuqoriga."""
    return Decimal(value).quantize(ONE, rounding=ROUND_HALF_UP)


def engine_name() -> str:
    return getattr(settings, "BILLING_ENGINE", "v2")


def v2_from():
    value = getattr(settings, "BILLING_V2_FROM", None)
    return month_start(value) if value else None


@dataclass
class EnrollmentData:
    payments: list = field(default_factory=list)      # [(amount, for_month | None)]
    prices: list = field(default_factory=list)        # [(effective_month, price)] oy bo'yicha tartiblangan
    discounts: list = field(default_factory=list)     # [dict]
    adjustments: dict = field(default_factory=dict)   # {month: summa}
    closed: dict = field(default_factory=dict)        # {month: dict}


@dataclass
class Account:
    rows: list
    accrued: Decimal          # bugungacha hisoblangan (o'tgan va joriy oylar + tuzatishlar)
    paid_total: Decimal       # barcha amaldagi to'lovlar
    debt: Decimal             # muddati kelgan to'lanmagan
    unallocated: Decimal      # ortiqcha to'lov (hech bir oyga taqsimlanmagan)
    out_of_window: list       # [{"month", "amount"}] hisob oynasidan tashqaridagi oylar uchun to'lovlar

    @property
    def balance(self) -> Decimal:
        return self.accrued - self.paid_total


def load(enrollments):
    """Bir nechta yozilish uchun barcha moliyaviy ma'lumot — 5 ta so'rovda (N+1 yo'q)."""
    from core.models import EnrollmentDiscount, EnrollmentPrice, FinancialAdjustment, MonthlyCharge, Payment

    ids = [e.id for e in enrollments]
    data = {i: EnrollmentData() for i in ids}
    if not ids:
        return data
    for eid, amount, for_month in (Payment.objects.valid().filter(enrollment_id__in=ids)
                                   .values_list("enrollment_id", "amount", "for_month")):
        data[eid].payments.append((Decimal(amount), for_month))
    if engine_name() == "v1":
        return data
    for eid, month, price in (EnrollmentPrice.objects.filter(enrollment_id__in=ids)
                              .order_by("effective_month").values_list("enrollment_id", "effective_month",
                                                                        "monthly_price")):
        data[eid].prices.append((month, Decimal(price)))
    for row in (EnrollmentDiscount.objects.filter(enrollment_id__in=ids)
                .values("enrollment_id", "kind", "value", "recurring", "start_month", "end_month")):
        data[row["enrollment_id"]].discounts.append(row)
    for eid, month, amount in (FinancialAdjustment.objects.filter(enrollment_id__in=ids)
                               .values_list("enrollment_id", "month", "amount")):
        adj = data[eid].adjustments
        adj[month] = adj.get(month, ZERO) + Decimal(amount)
    for row in (MonthlyCharge.objects.filter(enrollment_id__in=ids)
                .values("enrollment_id", "month", "base_price", "lessons_billed", "lessons_total",
                        "discount_amount", "amount", "rule")):
        data[row["enrollment_id"]].closed[row["month"]] = row
    return data


def _price_for(enrollment, data, month, engine):
    if engine == "v1" or not data.prices:
        return Decimal(enrollment.group.price or 0)  # tarix yo'q — guruhning joriy narxi (v77.1 bilan bir xil)
    price = None
    for effective, value in data.prices:
        if effective <= month:
            price = value
        else:
            break
    return price if price is not None else data.prices[0][1]


def _months(enrollment, today, engine, cutover):
    """Hisob oynasidagi oylar: [(oy, qoida)]."""
    if enrollment.status == "cancelled":
        return []
    start = month_start(enrollment.billing_start_date)
    end = month_start(enrollment.left_at) if enrollment.left_at else None
    if end and end < start:
        return []  # hisob boshlanishidan oldingi oyda chiqqan — hisoblanadigan oy yo'q
    stopped_no_date = end is None and enrollment.status in ("left", "completed")  # sanasiz: yangi qoidada oy yo'q
    duration = max(enrollment.group.course.duration_months or 1, 1)
    last_upcoming = add_months(month_start(today), 1)
    out, m, index = [], start, 0
    while index < 1200:
        if end and m > end:
            break
        rule = "v1" if engine == "v1" else ("v2" if cutover and m >= cutover else "legacy")
        if rule in ("v1", "legacy") and index >= duration:
            if rule == "legacy" and cutover:  # eski qoida bo'yicha kurs tugagan — yangi qoida oyidan davom etadi
                index += (cutover.year - m.year) * 12 + cutover.month - m.month
                m = cutover
                continue
            break
        if rule == "v2" and (stopped_no_date or (not end and m > last_upcoming)):
            break
        out.append((m, rule))
        m, index = add_months(m, 1), index + 1
    return out


def _charge(enrollment, data, month, rule, price):
    start = month_start(enrollment.billing_start_date)
    ratio_num = ratio_den = None
    if month == start and rule in ("v1", "legacy") and enrollment.billing_start_date.day > 1:
        days_in = calendar.monthrange(month.year, month.month)[1]
        ratio_num, ratio_den = days_in - enrollment.billing_start_date.day + 1, days_in
    elif month == start and rule == "v2" and enrollment.billing_start_date.day > 1:
        if enrollment.first_month_lessons_total is not None:
            ratio_num, ratio_den = enrollment.first_month_lessons_billed or 0, enrollment.first_month_lessons_total
        else:  # surat yo'q (masalan, bulk_create) — jadvaldan hisoblanadi
            from core.billing.schedule import first_month_lessons
            ratio_den, ratio_num = first_month_lessons(enrollment.group, enrollment.billing_start_date)
    if ratio_den is None:
        base = rnd(price)
    elif ratio_den == 0:
        base = ZERO
    else:
        base = rnd(price * ratio_num / ratio_den)
    discount = ZERO
    if rule != "v1":
        percent = fixed = ZERO
        for d in data.discounts:
            last = d["end_month"] if d["recurring"] else d["start_month"]
            if d["start_month"] <= month and (last is None or month <= last):
                if d["kind"] == "percent":
                    percent += rnd(base * Decimal(d["value"]) / HUNDRED)
                else:
                    value = Decimal(d["value"])
                    fixed += rnd(value * ratio_num / ratio_den) if ratio_den else (ZERO if ratio_den == 0 else value)
        discount = min(base, percent + fixed)
    return {
        "base_price": rnd(price), "base": base, "lessons_billed": ratio_num if rule == "v2" else None,
        "lessons_total": ratio_den if rule == "v2" else None, "discount": discount, "charge": base - discount,
    }


def account(enrollment, today=None, data=None) -> Account:
    today = today or timezone.localdate()
    engine = engine_name()
    cutover = v2_from()
    if data is None:
        data = load([enrollment])[enrollment.id]
    closed = data.closed if engine != "v1" else {}

    rows = {}
    for month, rule in _months(enrollment, today, engine, cutover):
        if month in closed:
            continue
        price = _price_for(enrollment, data, month, engine)
        if price <= 0:
            continue
        rows[month] = dict(_charge(enrollment, data, month, rule, price), rule=rule, closed=False)
    for month, c in closed.items():  # yopilgan oylar hisob oynasidan tashqarida bo'lsa ham saqlanadi (tarix)
        rows[month] = {"base_price": Decimal(c["base_price"]), "base": Decimal(c["amount"]) + Decimal(c["discount_amount"]),
                       "lessons_billed": c["lessons_billed"], "lessons_total": c["lessons_total"],
                       "discount": Decimal(c["discount_amount"]), "charge": Decimal(c["amount"]),
                       "rule": c["rule"], "closed": True}
    if engine != "v1":
        for month, amount in data.adjustments.items():
            rows.setdefault(month, {"base_price": ZERO, "base": ZERO, "lessons_billed": None, "lessons_total": None,
                                    "discount": ZERO, "charge": ZERO, "rule": "adjustment", "closed": False})

    tagged, pool, paid_total = {}, ZERO, ZERO
    for amount, for_month in data.payments:
        paid_total += amount
        if for_month is None:
            pool += amount
        else:
            tagged[for_month] = tagged.get(for_month, ZERO) + amount
    out_of_window = [{"month": m, "amount": a} for m, a in sorted(tagged.items()) if m not in rows]

    current = month_start(today)
    result, allocated, accrued, debt = [], ZERO, ZERO, ZERO
    for month in sorted(rows):
        row = rows[month]
        adjustment = data.adjustments.get(month, ZERO) if engine != "v1" else ZERO
        due = row["charge"] + adjustment
        paid = tagged.get(month, ZERO)
        take = min(pool, max(due - paid, ZERO))
        paid += take
        pool -= take
        if month > current:
            status = "upcoming"
        elif paid >= due:
            status = "paid"
        else:
            status = "debt"
        if month <= current:
            accrued += due
        if status == "debt":
            debt += due - paid
        allocated += min(paid, max(due, ZERO))
        result.append(dict(row, month=month, label=month_label(month), adjustment=adjustment, due=due, paid=paid,
                           status=status, partial=row["base"] < row["base_price"]))
    if engine == "v1":  # v77.1 bilan bir xil: butun jadval − eski jami chegirma
        accrued = sum((r["due"] for r in result), ZERO) - (Decimal(enrollment.discount or 0) if result else ZERO)
    return Account(rows=result, accrued=accrued, paid_total=paid_total, debt=debt,
                   unallocated=paid_total - allocated, out_of_window=out_of_window)


def accounts(enrollments, today=None) -> dict:
    """{enrollment_id: Account} — ro'yxatlar, hisobotlar va admin uchun (so'rovlar soni yozilishlar soniga bog'liq emas)."""
    if hasattr(enrollments, "select_related"):
        enrollments = enrollments.select_related("group__course")
    enrollments = list(enrollments)
    data = load(enrollments)
    return {e.id: account(e, today, data[e.id]) for e in enrollments}


def attach_accounts(enrollments, today=None):
    """Har bir yozilishga hisobni biriktiradi (e.account, e.debt, e.balance qayta so'rov qilmaydi)."""
    enrollments = list(enrollments)
    data = load(enrollments)
    for e in enrollments:
        e._account = account(e, today, data[e.id])
    return enrollments
