"""Aqlli to'lov qo'shish: talabani telefon yoki ism bilan topish, uning guruhlarini tanlash, narxni avtomatik qo'yish."""

import re
from decimal import Decimal, InvalidOperation
from datetime import timedelta
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from .dashboard import _teacher_name
from .billing import services
from .dashboard_forms import _deny, _is_admin, _is_finance
from .dashboard_people import _visible_enrollments
from .ledger import month_choices, parse_for_month
from .ledger_dates import focus_month, month_start
from .models import Enrollment, Payment, Student


MAX_BACKDATE_DAYS = 90


def _paid_at(request):
    """To'lov sanasi: formadagi «To'lov sanasi» (standart — bugun, kelajakka yo'q, 90 kundan oldin emas).

    Qaytaradi: (datetime yoki xato matni). Bugun — hozirgi vaqt; boshqa kun — shu kunning 12:00 (Toshkent vaqti).
    Yopilgan kassa kuniga faqat administrator kirita oladi."""
    from datetime import datetime, time, timedelta
    from .models import CashClose
    today = timezone.localdate()
    raw = (request.POST.get("paid_on") or "").strip()
    if not raw:
        return timezone.now()
    try:
        from datetime import date
        day = date.fromisoformat(raw)
    except ValueError:
        return "To'lov sanasi noto'g'ri."
    if day > today:
        return "To'lov sanasi kelajakda bo'lmaydi."
    if day < today - timedelta(days=MAX_BACKDATE_DAYS):
        return f"To'lov sanasi {MAX_BACKDATE_DAYS} kundan oldin bo'lmasin."
    if day == today:
        return timezone.now()
    if CashClose.objects.filter(day=day).exists() and not _is_admin(request.user):
        return f"{day:%d.%m.%Y} kassasi yopilgan: boshqa sanani tanlang yoki administratorga murojaat qiling."
    return timezone.make_aware(datetime.combine(day, time(12, 0)))


DISCOUNT_TERMS = {"1", "3", "6", "12", ""}  # necha oyga; bo'sh — muddatsiz


def _read_discounts(request, items):
    """Formadagi chegirmalar: [(yozilish, tur, qiymat, oylar, sabab)] yoki xato matni.

    Chegirmani faqat admin beradi (billing.services.give_discount ham tekshiradi)."""
    out = []
    for enrollment, _ in items:
        raw = (request.POST.get(f"discount_{enrollment.id}") or "").replace(" ", "").replace(",", "")
        promo = (request.POST.get(f"promo_{enrollment.id}") or "").strip()
        if promo and raw:
            return f"{enrollment.group.name}: promo-kod yoki qo'lda chegirmadan faqat bittasini tanlang."
        if promo:
            if not _is_admin(request.user):
                return "Promo-kodni faqat administrator qo'llay oladi."
            out.append((enrollment, "promo", promo, None, ""))
            continue
        if not raw:
            continue
        if not _is_admin(request.user):
            return "Chegirmani faqat administrator bera oladi."
        try:
            value = Decimal(raw)
        except InvalidOperation:
            return f"{enrollment.group.name}: chegirma summasi noto'g'ri."
        if value <= 0:
            continue
        kind = request.POST.get(f"discount_kind_{enrollment.id}", "fixed")
        months = request.POST.get(f"discount_months_{enrollment.id}", "1")
        if months not in DISCOUNT_TERMS:
            return f"{enrollment.group.name}: chegirma muddati noto'g'ri."
        reason = (request.POST.get(f"discount_reason_{enrollment.id}") or "").strip() or "To'lov qabul qilinganda berildi"
        out.append((enrollment, kind, value, months, reason))
    return out


def _default_month() -> str:
    """Forma oyi: keyingi oyning 10-sanasigacha o'tgan oy (kurs pullari shu paytgacha yig'iladi)."""
    from django.conf import settings
    return focus_month(timezone.localdate(), settings.MONTH_CLOSE_DAY).strftime("%Y-%m")


def _money(value) -> int:
    return int(Decimal(value).to_integral_value())


@login_required
def payment_search(request):
    """GET ?q=... — telefon (qisman) yoki ism-familiya bo'yicha talabalar (JSON)."""
    if not _is_finance(request.user):
        return JsonResponse({"results": []}, status=403)
    q = (request.GET.get("q") or "").strip()
    if len(q) < 2:
        return JsonResponse({"results": []})
    from .student_search import find_students
    # Arxivdagi o'quvchi ham topiladi: guruhdan chiqqan o'quvchining qolgan qarzini to'lashi mumkin.
    students = find_students(Student.objects.order_by("archived_at", "full_name"), q, limit=15,
                             phone_fields=("phone", "parent_phone"))
    return JsonResponse({"results": [
        {"id": s.id, "name": s.full_name, "phone": s.phone, "parent_phone": s.parent_phone,
         "archived": s.archived_at is not None}
        for s in students
    ]})


@login_required
def payment_student_groups(request, student_id):
    """Talabaning faol yozilishlari va qarzi qolgan yopilgan yozilishlari (fan, guruh, narx, qarz) — JSON."""
    if not _is_finance(request.user):
        return JsonResponse({"groups": []}, status=403)
    from .billing.engine import attach_accounts
    from .ledger import monthly_due
    enrollments = attach_accounts(
        _visible_enrollments(request.user)
        .filter(student_id=student_id).exclude(status=Enrollment.Status.CANCELLED)
        .order_by("group__course__name", "group__name")
    )
    return JsonResponse({"groups": [
        {
            "id": e.id,
            "course": e.group.course.name,
            "group": e.group.name + ("" if e.status == Enrollment.Status.ACTIVE else f" ({e.get_status_display()})"),
            "teacher": _teacher_name(e.group.teacher),
            "price": _money(monthly_due(e)),
            "balance": _money(e.account.balance),
            "debt": _money(e.account.debt),
            "extra": _money(e.account.unallocated),
            "paid_months": [r["month"].strftime("%Y-%m") for r in e.account.rows if r["due"] > 0 and r["paid"] >= r["due"]],
        }
        for e in enrollments if e.status == Enrollment.Status.ACTIVE or e.account.debt > 0
    ]})


@login_required
def payment_create(request):
    if not _is_finance(request.user):
        return _deny()

    if request.method == "POST":
        student = get_object_or_404(Student, pk=request.POST.get("student_id") or 0)
        method = request.POST.get("method", "")
        for_month = parse_for_month(request.POST.get("for_month", ""))
        note = (request.POST.get("note") or "").strip()[:200]
        if method not in Payment.Method.values:
            messages.error(request, "To'lov usulini tanlang.")
            return redirect("dashboard_payment")

        items = []
        for raw_id in request.POST.getlist("enrollment"):
            try:
                enrollment_id = int(raw_id)
            except ValueError:
                continue
            enrollment = (
                _visible_enrollments(request.user)
                .filter(pk=enrollment_id, student=student).exclude(status=Enrollment.Status.CANCELLED)
                .first()
            )
            if enrollment is None:
                messages.error(request, "Tanlangan guruh topilmadi yoki bekor qilingan.")
                return redirect("dashboard_payment")
            raw_amount = (request.POST.get(f"amount_{enrollment_id}") or "").replace(" ", "").replace(",", "")
            try:
                amount = Decimal(raw_amount)
            except InvalidOperation:
                amount = Decimal("0")
            if amount <= 0:
                messages.error(request, f"{enrollment.group.name}: summa noto'g'ri.")
                return redirect("dashboard_payment")
            items.append((enrollment, amount))

        if not items:
            messages.error(request, "Kamida bitta guruh tanlang.")
            return redirect("dashboard_payment")

        discounts = _read_discounts(request, items)
        if isinstance(discounts, str):
            messages.error(request, discounts)
            return redirect("dashboard_payment")
        paid_at = _paid_at(request)
        if isinstance(paid_at, str):
            messages.error(request, paid_at)
            return redirect("dashboard_payment")

        # Nazorat: takroriy kiritish va ortiqcha summa. Xodim ishonch hosil qilsa, «Baribir saqlash» bilan davom etadi.
        if not request.POST.get("confirm_warnings"):
            from .cash_control import payment_warnings
            warnings = payment_warnings(items, for_month=for_month)
            if warnings:
                repost = [(k, v) for k in request.POST for v in request.POST.getlist(k) if k not in ("csrfmiddlewaretoken", "confirm_warnings")]
                return render(request, "dashboard/payment_create.html", {
                    "can_discount": _is_admin(request.user), "months": month_choices(), "default_month": _default_month(),
                    "today": timezone.localdate(), "min_date": timezone.localdate() - timedelta(days=MAX_BACKDATE_DAYS),
                    "recent": Payment.objects.select_related("enrollment__student", "enrollment__group__course").order_by("-entered_at")[:10],
                    "method_choices": Payment.Method.choices, "warnings": warnings, "repost": repost,
                })

        try:
            with transaction.atomic():
                # Avval chegirma (o'sha oydan boshlab), keyin to'lov: ikkalasi bitta tranzaksiyada.
                for enrollment, kind, value, months, reason in discounts:
                    if kind == "promo":
                        services.redeem_promo(enrollment, value, start_month=for_month or month_start(timezone.localdate()),
                                              user=request.user)
                        continue
                    services.give_discount(enrollment, kind=kind, value=value, start_month=for_month or month_start(timezone.localdate()),
                                           months=months, user=request.user, reason=reason)
                created = [
                    Payment.objects.create(
                        enrollment=enrollment, amount=amount, method=method, note=note, recorded_by=request.user,
                        for_month=for_month, paid_at=paid_at,
                    )
                    for enrollment, amount in items
                ]
        except ValidationError as exc:
            messages.error(request, " ".join(exc.messages))
            return redirect("dashboard_payment")
        total = sum((amount for _, amount in items), Decimal("0"))
        extra = f" Chegirma berildi: {len(discounts)} ta." if discounts else ""
        messages.success(
            request,
            f"{len(items)} ta to'lov qayd etildi. Jami: {_money(total):,} so'm.{extra}".replace(",", " "),
        )
        # To'lovdan keyin kvitansiya ochiladi: chop etish yoki Telegramga yuborish mumkin.
        return redirect(f"{reverse('dashboard_receipt')}?{urlencode([('id', p.id) for p in created])}")

    recent = Payment.objects.select_related("enrollment__student", "enrollment__group__course").order_by("-entered_at")[:10]
    return render(request, "dashboard/payment_create.html", {
        "can_discount": _is_admin(request.user),
        "months": month_choices(), "default_month": _default_month(),
        "today": timezone.localdate(), "min_date": timezone.localdate() - timedelta(days=MAX_BACKDATE_DAYS),
        "recent": recent,
        "method_choices": Payment.Method.choices,
    })


@login_required
def payment_status(request):
    """To'lov holati: oy bo'yicha har bir o'quvchi to'lagan/to'lamagan; filtr, qidiruv, CSV."""
    import csv
    from datetime import date
    from django.http import HttpResponse
    from django.utils import timezone
    from .finance_overview import STATUS_LABEL, month_rows, received, totals
    from .ledger_dates import add_months, month_label, month_start
    from .models import Course, Group
    if not _is_finance(request.user):
        return _deny()
    today = timezone.localdate()
    from django.conf import settings
    current = month_start(today)
    try:
        y, m = (int(x) for x in request.GET.get("oy", "").split("-"))
        month = min(month_start(date(y, m, 1)), current)
    except (ValueError, TypeError):
        month = focus_month(today, settings.MONTH_CLOSE_DAY)
    fan = request.GET.get("fan", "")
    guruh = request.GET.get("guruh", "")
    fan = fan if fan.isdigit() else ""
    guruh = guruh if guruh.isdigit() else ""
    holat = request.GET.get("holat", "")
    enrollments = _visible_enrollments(request.user).exclude(status=Enrollment.Status.CANCELLED)
    if fan.isdigit():
        enrollments = enrollments.filter(group__course_id=int(fan))
    if guruh.isdigit():
        enrollments = enrollments.filter(group_id=int(guruh))
    q = (request.GET.get("q") or "").strip()[:60]
    rows = month_rows(month, enrollments, today)
    if q:
        from .student_search import student_matches
        rows = [r for r in rows if student_matches(r["student"], q, phone_fields=("phone", "parent_phone"))]
    total = totals(rows)
    shown = [r for r in rows if r["status"] == holat] if holat in STATUS_LABEL_KEYS else rows
    if request.GET.get("csv"):
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="tolov-holati-{month:%Y-%m}.csv"'
        response.write("\ufeff")
        w = csv.writer(response, delimiter=";")
        w.writerow(["Oy", "F.I.Sh.", "Telefon", "Fan", "Guruh", "Hisoblangan", "To'langan", "Qarz", "Holat"])
        for r in shown:
            w.writerow([month_label(month), r["student"].full_name, r["phone"], r["course"], r["group"],
                        int(r["due"]), int(r["paid"]), int(r["left"]), STATUS_LABEL[r["status"]]])
        return response
    months = [{"value": add_months(current, -i).strftime("%Y-%m"), "label": month_label(add_months(current, -i))}
              for i in range(12)]
    visible_groups = Group.objects.filter(is_active=True).select_related("course").order_by("course__name", "name")
    return render(request, "dashboard/payment_status.html", {
        "rows": shown, "total": total, "month": month, "month_value": month.strftime("%Y-%m"),
        "month_label": month_label(month), "months": months, "fan": fan, "guruh": guruh, "holat": holat, "q": q,
        "courses": Course.objects.order_by("name"), "groups": visible_groups,
        "cash_month": received(month, add_months(month, 1)),
        "cash_today": received(today, today + __import__("datetime").timedelta(days=1)),
        "qs": request.GET.urlencode(),
    })


STATUS_LABEL_KEYS = ("paid", "partial", "unpaid")


@login_required
def payment_remind(request):
    """Qarzdorlarga eslatma yuborish (POST): bitta o'quvchiga yoki hamma qarzdorga."""
    from .reminders import send_reminders
    if request.method != "POST" or not _is_finance(request.user):
        return _deny()
    sid = request.POST.get("student", "")
    ids = [int(sid)] if sid.isdigit() else None
    r = send_reminders(once_per_month=False, student_ids=ids)
    parts = [f"Eslatma yuborildi: {len(r['sent']) + len(r['sms'])} ta" + (f" (shundan SMS: {len(r['sms'])})" if r["sms"] else "")]
    if r["no_telegram"]:
        parts.append(f"Telegram ulanmagan: {', '.join(r['no_telegram'][:8])}" + (" …" if len(r["no_telegram"]) > 8 else ""))
    (messages.success if (r["sent"] or r["sms"]) else messages.warning)(request, ". ".join(parts))
    return redirect(request.POST.get("next") or "dashboard_payment_status")


@login_required
def promo_check(request):
    """GET ?code=... — promo-kod qiymatini qaytaradi (to'lov formasida summa avtomatik kamayishi uchun). Faqat admin."""
    from .models import PromoCode
    if not _is_admin(request.user):
        return JsonResponse({"ok": False, "message": "Faqat administrator uchun."}, status=403)
    code = (request.GET.get("code") or "").strip().upper()
    promo = PromoCode.objects.filter(code=code).first() if code else None
    if promo is None:
        return JsonResponse({"ok": False, "message": f"«{code}» promo-kodi topilmadi."})
    problem = promo.problem()
    if problem:
        return JsonResponse({"ok": False, "message": problem})
    label = f"{promo.value:,.0f}".replace(",", " ") + (" %" if promo.kind == "percent" else " so'm")
    term = "muddatsiz" if not promo.months else (f"{promo.months} oyga" if promo.months > 1 else "bir oyga")
    return JsonResponse({"ok": True, "kind": promo.kind, "value": float(promo.value), "message": f"Chegirma {label}, {term}."})
