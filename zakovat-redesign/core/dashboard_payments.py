"""Aqlli to'lov qo'shish: talabani telefon yoki ism bilan topish, uning guruhlarini tanlash, narxni avtomatik qo'yish."""

import re
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from .dashboard import _teacher_name
from .dashboard_forms import _deny, _is_finance
from .dashboard_people import _visible_enrollments
from .ledger import month_choices, parse_for_month
from .models import Enrollment, Payment, Student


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
    students = find_students(Student.objects.filter(archived_at__isnull=True).order_by("full_name"), q, limit=8,
                             phone_fields=("phone", "parent_phone"))
    return JsonResponse({"results": [
        {"id": s.id, "name": s.full_name, "phone": s.phone, "parent_phone": s.parent_phone}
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
        }
        for e in enrollments if e.status == Enrollment.Status.ACTIVE or e.account.debt > 0
    ]})


@login_required
def payment_create(request):
    if not _is_finance(request.user):
        return _deny()

    if request.method == "POST":
        student = get_object_or_404(Student, pk=request.POST.get("student_id") or 0, archived_at__isnull=True)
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

        with transaction.atomic():
            for enrollment, amount in items:
                Payment.objects.create(
                    enrollment=enrollment, amount=amount, method=method, note=note, recorded_by=request.user, for_month=for_month,
                )
        total = sum((amount for _, amount in items), Decimal("0"))
        messages.success(
            request,
            f"{len(items)} ta to'lov qayd etildi. Jami: {_money(total):,} so'm".replace(",", " "),
        )
        return redirect("dashboard_payment")

    recent = Payment.objects.select_related("enrollment__student", "enrollment__group").order_by("-paid_at")[:10]
    return render(request, "dashboard/payment_create.html", {
        "months": month_choices(),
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
    current = month_start(today)
    try:
        y, m = (int(x) for x in request.GET.get("oy", "").split("-"))
        month = min(month_start(date(y, m, 1)), current)
    except (ValueError, TypeError):
        month = current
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
    rows = month_rows(month, enrollments, today)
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
        "month_label": month_label(month), "months": months, "fan": fan, "guruh": guruh, "holat": holat,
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
