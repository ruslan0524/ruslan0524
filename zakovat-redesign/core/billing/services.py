"""Moliyaviy o'zgarishlarning yagona yo'li. O'tgan oylar tahrirlanmaydi: o'zgarishlar faqat joriy yoki keyingi
oydan kuchga kiradi, o'tmishni tuzatish — FinancialAdjustment orqali. Har amal AuditLog ga yoziladi."""

from datetime import date
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from core.billing.schedule import first_month_lessons, planned_lesson_dates, schedule_problem
from core.ledger_dates import add_months, month_label, month_start


def _today(today=None):
    return today or timezone.localdate()


def _is_admin(user) -> bool:
    return bool(user and (user.is_superuser or getattr(user, "role", "") == "admin"))


def require_admin(user):
    if not _is_admin(user):
        raise ValidationError("Bu amal faqat admin uchun.")


def _reason(reason, message="Sababini yozing (kamida 3 harf)."):
    from core.models import clean_reason
    return clean_reason(reason, message)


def _money(value, *, positive=True, allow_negative=False) -> Decimal:
    try:
        amount = Decimal(str(value).replace(" ", "").replace(",", "."))
    except (InvalidOperation, AttributeError):
        raise ValidationError("Summani to'g'ri kiriting.")
    if not amount.is_finite():
        raise ValidationError("Summani to'g'ri kiriting.")
    amount = amount.quantize(Decimal("1"))
    if allow_negative:
        if amount == 0:
            raise ValidationError("Summa 0 bo'lmasligi kerak.")
    elif positive and amount <= 0:
        raise ValidationError("Summa 0 dan katta bo'lishi kerak.")
    return amount


def _audit(user, action, enrollment, reason):
    from core.models import AuditLog
    AuditLog.objects.create(user=user, action=action, student_id=enrollment.student_id, enrollment=enrollment,
                            reason=str(reason)[:200])


def _open_month(month, today=None, what="O'zgarish"):
    """O'tgan oyga o'zgarish kiritilmaydi."""
    month = month_start(month)
    if month < month_start(_today(today)):
        raise ValidationError(f"{what} o'tgan oyga kiritilmaydi. O'tgan oyni tuzatish — «Moliyaviy tuzatish» orqali.")
    return month


# ---------------------------------------------------------------- guruh va narx

def check_group_billable(group):
    """Narxi yo'q yoki jadvali o'qilmaydigan guruhga o'quvchi yozilmaydi (hisob noto'g'ri chiqmasligi uchun)."""
    if not group.price or Decimal(group.price) <= 0:
        raise ValidationError(f"«{group}» guruhining oylik narxi kiritilmagan. Avval guruh narxini kiriting.")
    problem = schedule_problem(group.schedule)
    if problem:
        raise ValidationError(f"«{group}» guruhining dars jadvali o'qilmadi: {problem}")


def ensure_initial_price(enrollment):
    """Yozilishda narx tarixining birinchi yozuvi — o'sha kungi guruh narxi."""
    from core.models import EnrollmentPrice
    if enrollment.group.price and Decimal(enrollment.group.price) > 0 and not enrollment.price_history.exists():
        EnrollmentPrice.objects.create(
            enrollment=enrollment, monthly_price=enrollment.group.price,
            effective_month=month_start(enrollment.billing_start_date), source=EnrollmentPrice.Source.ENROLL,
        )


def current_price(enrollment, today=None) -> Decimal:
    month = month_start(_today(today))
    row = enrollment.price_history.filter(effective_month__lte=month).order_by("-effective_month").first()
    if row is None:
        row = enrollment.price_history.order_by("effective_month").first()
    return Decimal(row.monthly_price if row else (enrollment.group.price or 0)).quantize(Decimal("1"))


def change_price(enrollment, new_price, effective_month, user, reason, today=None):
    """O'quvchining oylik narxini joriy yoki keyingi oydan o'zgartiradi (faqat admin). Tarix saqlanadi."""
    from core.models import AuditLog, EnrollmentPrice, MonthlyCharge
    require_admin(user)
    reason = _reason(reason)
    price = _money(new_price)
    month = _open_month(effective_month, today, "Narx o'zgarishi")
    if MonthlyCharge.objects.filter(enrollment=enrollment, month=month).exists():
        raise ValidationError(f"{month_label(month)} yopilgan. Narx keyingi oydan o'zgartiriladi.")
    with transaction.atomic():
        old = current_price(enrollment, month)
        row, created = EnrollmentPrice.objects.get_or_create(
            enrollment=enrollment, effective_month=month,
            defaults={"monthly_price": price, "source": EnrollmentPrice.Source.ADMIN, "reason": reason,
                      "created_by": user})
        if not created:
            EnrollmentPrice.objects.filter(pk=row.pk).update(
                monthly_price=price, source=EnrollmentPrice.Source.ADMIN, reason=reason, created_by=user)
        _audit(user, AuditLog.Action.PRICE_CHANGE, enrollment,
               f"{month_label(month)} dan: {old:,.0f} → {price:,.0f}. {reason}".replace(",", " "))


# ---------------------------------------------------------------- chegirma

def add_discount(enrollment, *, kind, value, start_month, user, reason, end_month=None, recurring=True,
                 today=None):
    from core.models import AuditLog, EnrollmentDiscount
    require_admin(user)
    reason = _reason(reason, "Chegirma sababini yozing (kamida 3 harf).")
    if kind not in (EnrollmentDiscount.Kind.FIXED, EnrollmentDiscount.Kind.PERCENT):
        raise ValidationError("Chegirma turi noto'g'ri.")
    value = _money(value)
    if kind == EnrollmentDiscount.Kind.PERCENT and value > 100:
        raise ValidationError("Foiz 100 dan oshmaydi.")
    start = _open_month(start_month, today, "Chegirma")
    end = month_start(end_month) if end_month else None
    if not recurring:
        end = start
    if end and end < start:
        raise ValidationError("Tugash oyi boshlanish oyidan oldin bo'lmasligi kerak.")
    with transaction.atomic():
        discount = EnrollmentDiscount.objects.create(
            enrollment=enrollment, kind=kind, value=value, recurring=recurring, start_month=start, end_month=end,
            reason=reason, created_by=user)
        unit = "%" if kind == EnrollmentDiscount.Kind.PERCENT else " so'm"
        period = f"{month_label(start)}" + (f" – {month_label(end)}" if end and end != start else
                                             ("" if end else " dan muddatsiz"))
        _audit(user, AuditLog.Action.DISCOUNT_ADD, enrollment, f"{value:,.0f}{unit}, {period}. {reason}")
    return discount


def give_discount(enrollment, *, kind, value, start_month, months, user, reason, today=None):
    """Bitta qadamda chegirma: o'tgan oylar uchun avtomatik «Tuzatish», joriy va kelgusi oylar uchun oddiy chegirma.

    months — necha oyga (None yoki 0 — muddatsiz). Hammasi bitta tranzaksiyada: xato bo'lsa hech narsa yozilmaydi."""
    from core.models import EnrollmentDiscount
    from . import engine
    require_admin(user)
    reason = _reason(reason, "Chegirma sababini yozing (kamida 3 harf).")
    if kind not in (EnrollmentDiscount.Kind.FIXED, EnrollmentDiscount.Kind.PERCENT):
        raise ValidationError("Chegirma turi noto'g'ri.")
    value = _money(value)
    if kind == EnrollmentDiscount.Kind.PERCENT and value > 100:
        raise ValidationError("Foiz 100 dan oshmaydi.")
    start = month_start(start_month)
    current = month_start(_today(today))
    try:
        count = int(months) if months not in (None, "") else 0
    except (TypeError, ValueError):
        raise ValidationError("Oylar soni noto'g'ri.")
    if count < 0 or count > 60:
        raise ValidationError("Oylar soni 1 dan 60 gacha bo'lishi kerak (bo'sh — muddatsiz).")
    end = add_months(start, count - 1) if count else None
    if start > add_months(current, 1):
        raise ValidationError("Chegirma faqat keyingi oyga qadar oldindan beriladi.")
    with transaction.atomic():
        past_last = add_months(current, -1)
        stop = min(end, past_last) if end else past_last
        if start <= stop:
            account = engine.account(enrollment, today)
            by_month = {r["month"]: r for r in account.rows}
            month = start
            while month <= stop:
                row = by_month.get(month)
                if row and row["charge"] > 0 and row["due"] > 0:
                    cut = value if kind == EnrollmentDiscount.Kind.FIXED else row["charge"] * value / 100
                    cut = min(engine.rnd(cut), row["due"])
                    if cut > 0:
                        add_adjustment(enrollment, month=month, amount=-cut, user=user,
                                       reason=f"Chegirma: {reason}", today=today)
                month = add_months(month, 1)
        if not end or end >= current:
            add_discount(enrollment, kind=kind, value=value, start_month=max(start, current), user=user,
                         reason=reason, end_month=end, recurring=True, today=today)


def stop_discount(discount, user, reason, today=None):
    """Chegirma joriy oydan to'xtaydi (o'tgan oylar o'zgarmaydi)."""
    from core.models import AuditLog, EnrollmentDiscount
    require_admin(user)
    reason = _reason(reason)
    current = month_start(_today(today))
    with transaction.atomic():
        locked = EnrollmentDiscount.objects.select_for_update().get(pk=discount.pk)
        if locked.stopped_at:
            raise ValidationError("Chegirma allaqachon to'xtatilgan.")
        last = add_months(current, -1)
        end = locked.end_month if locked.recurring else locked.start_month
        if end is None or end > last:
            end = last if last >= locked.start_month else add_months(locked.start_month, -1)
        EnrollmentDiscount.objects.filter(pk=locked.pk).update(
            end_month=end, recurring=True, stopped_at=timezone.now(), stopped_by=user, stop_reason=reason)
        _audit(user, AuditLog.Action.DISCOUNT_STOP, locked.enrollment, f"{month_label(current)} dan. {reason}")


# ---------------------------------------------------------------- tuzatish va oylarni yopish

def add_adjustment(enrollment, *, month, amount, user, reason, today=None):
    """O'tgan yoki joriy oy uchun alohida tuzatish qatori (+ qo'shimcha to'lov, − kamaytirish)."""
    from core.models import AuditLog, FinancialAdjustment
    require_admin(user)
    reason = _reason(reason, "Tuzatish sababini yozing (kamida 3 harf).")
    amount = _money(amount, allow_negative=True)
    month = month_start(month)
    if month > month_start(_today(today)):
        raise ValidationError("Kelgusi oy uchun tuzatish yozilmaydi — narx yoki chegirmadan foydalaning.")
    if month < month_start(enrollment.billing_start_date) and not enrollment.closed_months.filter(month=month).exists():
        raise ValidationError("Bu oy o'quvchining hisob davridan oldin.")
    with transaction.atomic():
        adj = FinancialAdjustment.objects.create(enrollment=enrollment, month=month, amount=amount, reason=reason,
                                                 created_by=user)
        _audit(user, AuditLog.Action.ADJUSTMENT_ADD, enrollment,
               f"{month_label(month)}: {amount:+,.0f}. {reason}".replace(",", " "))
    return adj


def _freeze(enrollment, rows, until):
    from core.models import MonthlyCharge
    created = 0
    for r in rows:
        if r["closed"] or r["rule"] == "adjustment" or r["month"] > until:
            continue
        try:
            with transaction.atomic():
                MonthlyCharge.objects.create(
                    enrollment=enrollment, month=r["month"], base_price=r["base_price"],
                    lessons_billed=r["lessons_billed"], lessons_total=r["lessons_total"],
                    discount_amount=r["discount"], amount=r["charge"], rule=r["rule"])
            created += 1
        except IntegrityError:  # parallel yopilgan
            pass
    return created


def close_months(until, *, enrollments=None, user=None, apply=True, today=None):
    """`until` oyigacha (shu oy ham) ochiq oylarni muzlatadi. Joriy va kelgusi oy yopilmaydi.

    Qaytaradi: (yozilishlar soni, yopiladigan oylar soni).
    """
    from core.billing.engine import accounts
    from core.models import AuditLog, Enrollment
    today = _today(today)
    until = month_start(until)
    if until >= month_start(today):
        raise ValidationError("Faqat o'tgan oylar yopiladi.")
    qs = enrollments if enrollments is not None else Enrollment.objects.exclude(status=Enrollment.Status.CANCELLED)
    accs = accounts(qs, today)
    by_id = {e.id: e for e in (qs if isinstance(qs, list) else qs.select_related("group__course"))}
    touched = months = 0
    for eid, acc in accs.items():
        pending = [r for r in acc.rows if not r["closed"] and r["rule"] != "adjustment" and r["month"] <= until]
        if not pending:
            continue
        touched += 1
        months += len(pending)
        if apply:
            _freeze(by_id[eid], pending, until)
    if apply and months:
        AuditLog.objects.create(user=user, action=AuditLog.Action.MONTHS_CLOSED,
                                reason=f"{month_label(until)} gacha: {touched} yozilish, {months} oy")
    return touched, months


def close_previous_period(enrollment, today=None):
    """Qayta faollashtirishdan oldin: eski davrning barcha oylari (chiqish oyi ham) muzlatiladi,
    shunda yangi hisob boshlanish sanasi eski qarzni o'chirmaydi va chiqish oyi ikki marta hisoblanmaydi."""
    from core.billing.engine import account
    if enrollment.status in ("cancelled", "active"):
        return 0
    acc = account(enrollment, today)
    last = month_start(enrollment.left_at) if enrollment.left_at else month_start(_today(today))
    return _freeze(enrollment, acc.rows, last)


# ---------------------------------------------------------------- yozilish

def enroll(student, group, *, source, billing_start=None, discount=None, user=None, check=True, today=None):
    """Talabani guruhga yozadi yoki chiqqan/bekor qilingan yozilishni qayta faollashtiradi.

    source: Enrollment.Source. billing_start berilmasa: import — oyning 1-kuni, qolganlari — bugun.
    discount — oylik so'm chegirma (faqat admin). Qaytaradi: (enrollment, o'zgardimi).
    """
    from core.models import Enrollment, EnrollmentPrice
    today = _today(today)
    if check:
        check_group_billable(group)
    if billing_start is None:
        billing_start = today.replace(day=1) if source == Enrollment.Source.IMPORT else today
    discount = Decimal(discount or 0)
    if discount < 0:
        raise ValidationError("Chegirma manfiy bo'lmaydi.")
    if discount and not _is_admin(user):
        raise ValidationError("Chegirmani faqat admin belgilaydi.")
    with transaction.atomic():
        enrollment = Enrollment.objects.select_for_update().filter(student=student, group=group).first()
        if enrollment is None:
            enrollment = Enrollment.objects.create(student=student, group=group, billing_start_date=billing_start,
                                                   source=source)
            changed = True
        elif enrollment.status == Enrollment.Status.ACTIVE:
            return enrollment, False
        else:
            close_previous_period(enrollment, today)
            total, billed = first_month_lessons(group, billing_start)
            enrollment.status = Enrollment.Status.ACTIVE
            enrollment.left_at = None
            enrollment.left_reason = ""
            enrollment.left_by_archive = False
            enrollment.cancelled_at = None
            enrollment.cancelled_by = None
            enrollment.cancel_reason = ""
            enrollment.billing_start_date = billing_start
            enrollment.first_month_lessons_total, enrollment.first_month_lessons_billed = total, billed
            enrollment.source = source
            enrollment.save()
            if group.price and Decimal(group.price) > 0:
                EnrollmentPrice.objects.update_or_create(
                    enrollment=enrollment, effective_month=month_start(billing_start),
                    defaults={"monthly_price": group.price, "source": EnrollmentPrice.Source.ENROLL,
                              "reason": "Qayta qo'shildi", "created_by": user})
            changed = True
        if discount:
            add_discount(enrollment, kind="fixed", value=discount, start_month=max(month_start(billing_start),
                                                                                    month_start(today)),
                         user=user, reason="Yozilishda belgilangan oylik chegirma", today=today)
    return enrollment, changed


# ---------------------------------------------------------------- dars bekor qilish

def cancel_lesson(group, lesson_date, new_date, user, reason, today=None):
    """Darsni bekor qilib, boshqa kunga ko'chiradi. Dars o'chirilmaydi; o'rniga o'tiladigan dars asl darsga va
    uning oyiga bog'lanadi. Oylik to'lov o'zgarmaydi (dars ikki marta hisoblanmaydi)."""
    from core.models import AuditLog, Lesson
    if not (_is_admin(user) or getattr(user, "role", "") == "finance"
            or (group.teacher_id and group.teacher_id == getattr(user, "id", None))):
        raise ValidationError("Bu guruh darsini bekor qilishga ruxsat yo'q.")
    reason = _reason(reason, "Bekor qilish sababini yozing (kamida 3 harf).")
    if not new_date:
        raise ValidationError("Dars qaysi kunga ko'chirilishini tanlang (majburiy).")
    if new_date == lesson_date:
        raise ValidationError("Yangi sana asl sanadan farq qilishi kerak.")
    if new_date < _today(today):
        raise ValidationError("Ko'chirilgan dars o'tgan kunga qo'yilmaydi.")
    planned_orig = lesson_date in planned_lesson_dates(group, month_start(lesson_date))
    with transaction.atomic():
        lesson = Lesson.objects.select_for_update().filter(group=group, date=lesson_date).first()
        if lesson is None and not planned_orig:
            raise ValidationError("Bu kunda jadval bo'yicha dars yo'q.")
        if lesson is not None:
            if lesson.status == Lesson.Status.CANCELLED:
                raise ValidationError("Bu dars allaqachon bekor qilingan.")
            if lesson.attendance_submitted_at or lesson.attendances.exists():
                raise ValidationError("Bu darsda davomat belgilangan — bekor qilinmaydi.")
        if Lesson.objects.filter(group=group, date=new_date).exists() or \
                new_date in planned_lesson_dates(group, month_start(new_date)):
            raise ValidationError("Yangi kunda bu guruhning boshqa darsi bor. Bo'sh kunni tanlang.")
        if lesson is None:
            lesson = Lesson.objects.create(group=group, date=lesson_date)
        Lesson.objects.filter(pk=lesson.pk).update(status=Lesson.Status.CANCELLED, cancel_reason=reason,
                                                   cancelled_at=timezone.now(), cancelled_by=user)
        source_month = lesson.billing_month or month_start(lesson_date)
        makeup = Lesson.objects.create(group=group, date=new_date, makeup_for=lesson, billing_month=source_month,
                                       topic=lesson.topic)
        AuditLog.objects.create(user=user, action=AuditLog.Action.LESSON_CANCEL,
                                reason=f"{group}: {lesson_date:%d.%m.%Y} → {new_date:%d.%m.%Y}. {reason}"[:200])
    return makeup


def lesson_override(group, day: date):
    """Shu kun uchun: 'cancelled' (dars bekor), 'makeup' (ko'chirilgan dars) yoki None."""
    from core.models import Lesson
    row = Lesson.objects.filter(group=group, date=day).values("status", "makeup_for_id").first()
    if not row:
        return None
    if row["status"] == Lesson.Status.CANCELLED:
        return "cancelled"
    return "makeup" if row["makeup_for_id"] else None


def redeem_promo(enrollment, code, *, start_month, user, today=None):
    """Promo-kodni yozilishga qo'llaydi: oddiy chegirma + qo'llanish yozuvi (bitta tranzaksiyada). Faqat admin."""
    from core.models import PromoCode, PromoRedemption
    require_admin(user)
    code = (code or "").strip().upper()
    promo = PromoCode.objects.filter(code=code).first() if code else None
    if promo is None:
        raise ValidationError(f"«{code}» promo-kodi topilmadi.")
    with transaction.atomic():
        promo = PromoCode.objects.select_for_update().get(pk=promo.pk)
        problem = promo.problem(_today(today), enrollment)
        if problem:
            raise ValidationError(problem)
        give_discount(enrollment, kind=promo.kind, value=promo.value, start_month=start_month,
                      months=promo.months or None, user=user, reason=f"Promo-kod {promo.code}", today=today)
        PromoRedemption.objects.create(promo=promo, enrollment=enrollment, created_by=user)
    return promo


def leave_group(enrollment, left_on, reason="", *, user=None, today=None):
    """Faol yozilishni «chiqib ketgan» qiladi (o'chirmaydi). Chiqqan oy to'liq hisoblanadi, keyingilari yo'q.

    reason — Enrollment.LeftReason qiymati (bo'sh bo'lishi mumkin). Qaytaradi: haqiqiy chiqish sanasi."""
    from core.models import Enrollment
    if reason and reason not in Enrollment.LeftReason.values:
        raise ValidationError("Chiqish sababi noto'g'ri.")
    if enrollment.status != Enrollment.Status.ACTIVE:
        raise ValidationError("Bu yozilish faol emas.")
    left_on = max(left_on, enrollment.billing_start_date)
    enrollment.status = Enrollment.Status.LEFT
    enrollment.left_at = left_on
    enrollment.left_reason = reason or ""
    enrollment.save(update_fields=["status", "left_at", "left_reason"])
    return left_on


def transfer_student(enrollment, new_group, effective_on, *, user=None, today=None):
    """Bitta amalda: eski guruhdan chiqaradi (sabab — «boshqa guruhga ko'chirildi») va yangisiga yozadi.

    Eski guruh uchun chiqqan oy to'liq hisoblanadi, yangi guruh effective_on dan (qolgan darslar bo'yicha).
    Hammasi bitta tranzaksiyada: xato bo'lsa hech narsa o'zgarmaydi. Qaytaradi: yangi yozilish."""
    from core.models import Enrollment
    today = _today(today)
    if enrollment.group_id == new_group.pk:
        raise ValidationError("Bu o'quvchi allaqachon shu guruhda.")
    if not new_group.is_active:
        raise ValidationError(f"«{new_group}» guruhi faol emas.")
    check_group_billable(new_group)
    with transaction.atomic():
        leave_group(Enrollment.objects.select_for_update().get(pk=enrollment.pk), effective_on,
                    Enrollment.LeftReason.MOVED_GROUP, user=user, today=today)
        new_enrollment, _ = enroll(enrollment.student, new_group, source=Enrollment.Source.PANEL,
                                   billing_start=effective_on, user=user, today=today)
    return new_enrollment
