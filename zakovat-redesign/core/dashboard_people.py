from .phones import student_matches_query
from datetime import date
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.http import Http404, HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from .ledger_dates import add_months

from .dashboard import FINANCE_ROLES, _can_use_panel, _sees_finance, _teacher_name, _visible_groups
from .attendance_calendar import build as build_att_calendar, parse_month
from .gamification import group_badges, student_badges
from .ledger import current_month_status, enrollment_ledger, month_choices, monthly_due
from .templatetags.zk_ui import subject_color
from .models import Attendance, Enrollment, Group, Student, User
from .rankings import enrollment_results, group_standings, overall_standings

PALETTE = ["#166534", "#1d4ed8", "#b45309", "#9d174d", "#0f766e", "#6d28d9"]
STUDENT_KIND = {Student.Status.ACTIVE: "ok", Student.Status.PAUSED: "warn", Student.Status.LEFT: "muted"}
ATTENDANCE_KIND = {
    Attendance.Status.PRESENT: "ok",
    Attendance.Status.ABSENT: "bad",
    Attendance.Status.LATE: "warn",
    Attendance.Status.EXCUSED: "info",
}


def _initials(name: str) -> str:
    parts = [p for p in name.split() if p]
    return "".join(p[0].upper() for p in parts[:2]) or "?"


def _color(key: int) -> str:
    return PALETTE[key % len(PALETTE)]


def _visible_enrollments(user):
    """Admin va moliya hamma yozilishni ko'radi, o'qituvchi faqat o'z guruhlarinikini."""
    qs = Enrollment.objects.select_related("student", "group__course", "group__teacher")
    if user.is_superuser or user.role in FINANCE_ROLES:
        return qs
    return qs.filter(group__teacher=user)


def _fin_state(enrollments):
    """Joriy oy bo'yicha holat: none (guruhsiz), debt (joriy oy qarzi bor), paid (joriy oy to'langan)."""
    if not enrollments:
        return "none"
    statuses = [current_month_status(e) for e in enrollments]
    statuses = [st for st in statuses if st]
    if not statuses:  # joriy oy yozilish davridan tashqarida: umumiy balansga qaraymiz
        return "debt" if any(e.debt > 0 for e in enrollments) else "paid"
    return "debt" if "debt" in statuses else "paid"


@login_required
def students_list(request):
    if not _can_use_panel(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")

    query = request.GET.get("q", "").strip()
    fan = request.GET.get("fan", "").strip()
    guruh = request.GET.get("guruh", "").strip()
    fan = fan if fan.isdigit() else ""      # «all» = filtrsiz
    guruh = guruh if guruh.isdigit() else ""
    money = _sees_finance(request.user)
    all_groups = _visible_groups(request.user).select_related("course", "teacher")
    groups_qs = all_groups
    if fan.isdigit():
        groups_qs = groups_qs.filter(course_id=int(fan))
    if guruh.isdigit():
        groups_qs = groups_qs.filter(id=int(guruh))

    enrollments = _visible_enrollments(request.user).filter(status=Enrollment.Status.ACTIVE)
    if query:
        matched = [s.id for s in Student.objects.all() if student_matches_query(s, query)]
        matched_ids = set(matched)
        enrollments = enrollments.filter(student_id__in=matched)
    if fan.isdigit():
        enrollments = enrollments.filter(group__course_id=int(fan))
    if guruh.isdigit():
        enrollments = enrollments.filter(group_id=int(guruh))

    from .billing.engine import attach_accounts
    by_student = {}
    for e in attach_accounts(enrollments.order_by("student__full_name")):
        label = f"{e.group.course.name} · {e.group.name}"
        row = by_student.setdefault(e.student_id, {
            "id": e.student_id,
            "name": e.student.full_name,
            "phone": e.student.phone,
            "parent_phone": e.student.parent_phone,
            "initials": _initials(e.student.full_name),
            "color": _color(e.student_id),
            "chips": [],
            "enrollments": [],
        })
        row["chips"].append({"label": label, "color": subject_color(e.group.course.name)})
        row["enrollments"].append(e)

    if money and not fan and not guruh:
        # Hech qaysi faol guruhda yo'q talabalar (yangi qo'shilgan yoki arxivdagilar) ham ko'rinsin
        extra = Student.objects.exclude(id__in=by_student.keys()).order_by("full_name").distinct()
        if query:
            extra = extra.filter(id__in=matched_ids)
        for st in extra:
            by_student[st.id] = {
                "id": st.id, "name": st.full_name, "phone": st.phone, "parent_phone": st.parent_phone,
                "initials": _initials(st.full_name), "color": _color(st.id),
                "chips": [], "enrollments": [], "archived": st.is_archived,
            }

    rows = list(by_student.values())
    from .gamification import badge_context
    ctx = badge_context([e for row in rows for e in row["enrollments"]])
    for row in rows:
        ens = row.pop("enrollments")
        row["badges"] = student_badges(ens, ctx)
        row["fin"] = _fin_state(ens)

    fan_map = {}
    from django.db.models import Count
    active_counts = dict(Enrollment.objects.filter(status=Enrollment.Status.ACTIVE, group__in=all_groups)
                         .values_list("group_id").annotate(n=Count("id")))
    for g in all_groups:
        f = fan_map.setdefault(g.course_id, {"id": g.course_id, "name": g.course.name,
                                            "color": subject_color(g.course.name), "groups": 0, "students": 0})
        f["groups"] += 1
        f["students"] += active_counts.get(g.id, 0)
    fan_rows = sorted(fan_map.values(), key=lambda r: r["name"].lower())
    courses = sorted({g.course.id: g.course for g in all_groups}.values(), key=lambda c: c.name)
    return render(request, "dashboard/students.html", {
        "fan_rows": fan_rows,
        "students": rows,
        "q": query,
        "fan": fan,
        "guruh": guruh,
        "courses": courses,
        "groups_filter": list(all_groups),
        "can_add": money,
        "money": money,
    })


@login_required
def student_profile(request, student_id):
    if not _can_use_panel(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")

    student = get_object_or_404(Student, pk=student_id)
    own_child = bool(request.user.telegram_id) and student.parent_telegram_id == request.user.telegram_id
    if own_child:
        # Ustozning o'z farzandi: profili alohida ko'rinadi (ustoz guruhidan qat'i nazar)
        enrollments = list(student.enrollments.exclude(status=Enrollment.Status.CANCELLED)
                           .select_related("group__course", "group__teacher").order_by("-billing_start_date"))
    else:
        enrollments = list(_visible_enrollments(request.user).filter(student=student)
                           .exclude(status=Enrollment.Status.CANCELLED).order_by("-billing_start_date"))
    if not enrollments and not _sees_finance(request.user) and not own_child:
        raise Http404

    finance = _sees_finance(request.user)
    from .billing.engine import attach_accounts
    attach_accounts(enrollments)
    groups, recent, payments = [], [], []
    standings_cache = {}  # guruh reytingi bir marta hisoblanadi (yozilishlar bo'yicha takrorlanmasin)
    total_due = total_paid = total_debt = Decimal("0")
    present = absent = marks = 0

    for e in enrollments:
        acc = e.account
        due, paid, balance, debt = acc.accrued, acc.paid_total, acc.balance, acc.debt
        total_due += due
        total_paid += paid
        if debt > 0:
            total_debt += debt
        if e.group_id not in standings_cache:
            standings_cache[e.group_id] = group_standings(e.group)
        outcome = enrollment_results(e, standings_cache[e.group_id])
        groups.append({
            "course": e.group.course.name,
            "group": e.group.name,
            "schedule": e.group.schedule,
            "teacher": e.group.teacher.get_full_name() or e.group.teacher.username,
            "joined": e.billing_start_date, "entered": e.entered_at,
            "status": e.get_status_display(),
            "kind": "ok" if e.status == Enrollment.Status.ACTIVE else "muted",
            "due": due,
            "paid": paid,
            "balance": balance,
            "debt": debt,
            "extra": acc.unallocated,
            "prepaid": -balance if balance < 0 else Decimal("0"),
            "enrollment_id": e.id,
            "group_id": e.group_id,
            "is_active": e.status == Enrollment.Status.ACTIVE,
            "monthly_price": monthly_due(e) if finance else None,
            "prices": list(e.price_history.select_related("created_by")) if finance else [],
            "discounts": list(e.discounts.all()) if finance else [],
            "adjustments": list(e.adjustments.all()) if finance else [],
            "average": outcome["average"],
            "rank": outcome["rank"],
            "ranked_total": outcome["ranked_total"],
            "results": outcome["results"],
        })

        # Davomat: butun tarix bo'yicha (kelgan = keldi + kechikdi)
        marks_qs = e.attendances.all()
        total_e = marks_qs.count()
        ok_e = marks_qs.filter(status__in=(Attendance.Status.PRESENT, Attendance.Status.LATE)).count()
        absent_e = marks_qs.filter(status=Attendance.Status.ABSENT).count()
        marks += total_e
        present += ok_e
        absent += absent_e
        groups[-1]["att_percent"] = round(ok_e * 100 / total_e) if total_e else None
        groups[-1]["att_total"] = total_e

        for a in e.attendances.select_related("lesson").order_by("-lesson__date")[:60]:
            recent.append({
                "date": a.lesson.date,
                "group": e.group.name,
                "topic": a.lesson.topic,
                "label": a.get_status_display(),
                "kind": ATTENDANCE_KIND.get(a.status, "muted"),
            })

        if finance:
            payment_qs = (
                e.payments.select_related("cancelled_by")
                .annotate(revision_count=Count("revisions"))
                .order_by("-paid_at")[:20]
            )
            for p in payment_qs:
                payments.append({
                    "id": p.id,
                    "date": timezone.localtime(p.paid_at).date(),
                    "amount": p.amount,
                    "method": p.get_method_display(),
                    "cancelled": p.is_cancelled,
                    "cancel_reason": p.cancel_reason,
                    "cancelled_by": (p.cancelled_by.get_full_name() or p.cancelled_by.username) if p.cancelled_by else "",
                    "edited": p.revision_count > 0,
                })

    recent.sort(key=lambda r: r["date"], reverse=True)
    payments.sort(key=lambda p: p["date"], reverse=True)
    percent = round(present * 100 / marks) if marks else 0

    # Markaz bo'yicha umumiy reyting: talabaning o'rtacha foizi va o'rni
    overall = overall_standings()
    mine = next((row for row in overall if row["student_id"] == student.id), None)
    overall_total = len(overall)

    if total_debt > 0:
        payment_status = {"kind": "bad", "label": "Qarz bor"}
    elif any(e.account.unallocated > 0 for e in enrollments):
        payment_status = {"kind": "info", "label": "Ortiqcha to'lov"}
    elif enrollments:
        payment_status = {"kind": "ok", "label": "To'langan"}
    else:
        payment_status = {"kind": "muted", "label": "Faol guruh yo'q"}

    today = timezone.localdate()
    att_calendar = build_att_calendar(enrollments, parse_month(request.GET.get("oy"), today), today)

    return render(request, "dashboard/profile.html", {
        "att_calendar": att_calendar,
        "ledgers": [{"group": e.group, "rows": e.account.rows} for e in enrollments],
        "student": student,
        "initials": _initials(student.full_name),
        "color": _color(student.id),
        "student_kind": STUDENT_KIND.get(student.status, "muted"),
        "groups": groups,
        "recent": recent[:15],
        "payments": payments[:20],
        "present": present,
        "absent": absent,
        "percent": percent,
        "attendance_total": marks,
        "overall_rank": mine["rank"] if mine else None,
        "overall_average": mine["average"] if mine else None,
        "overall_tests": mine["tests"] if mine else 0,
        "overall_total": overall_total,
        "payment_status": payment_status,
        "total_due": total_due,
        "total_paid": total_paid,
        "total_debt": total_debt,
        "show_finance": finance,
        "leave_reasons": Enrollment.LeftReason.choices,
        "transfer_groups": list(_visible_groups(request.user).select_related("course").order_by("course__name", "name"))
        if finance else [],
        "has_results": any(g["results"] for g in groups),
        "can_edit": request.user.is_superuser or request.user.role == User.Role.ADMIN,
        "this_month": timezone.localdate().strftime("%Y-%m"),
        "past_months": month_choices(),
        "disc_months": [{"value": add_months(timezone.localdate().replace(day=1), 1).strftime("%Y-%m"), "label": "Keyingi oy"}] + month_choices(),
    })


@login_required
def group_detail(request, group_id):
    """Guruh sahifasi: shu guruhdagi faol talabalar ro'yxati. Ustoz faqat o'z guruhini ko'radi."""
    if not _can_use_panel(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")
    group = get_object_or_404(_visible_groups(request.user).select_related("course", "teacher"), pk=group_id)
    money = _sees_finance(request.user)
    rows = []
    enrollments = (
        group.enrollments.filter(status=Enrollment.Status.ACTIVE)
        .select_related("student")
        .order_by("student__full_name")
    )
    from .billing.engine import attach_accounts
    for e in attach_accounts(enrollments):
        rows.append({
            "id": e.student_id,
            "name": e.student.full_name,
            "initials": _initials(e.student.full_name),
            "color": _color(e.student_id),
            "phone": e.student.phone,
            "parent_phone": e.student.parent_phone,
            "joined": e.billing_start_date, "entered": e.entered_at,
            "balance": e.balance,
            "debt": e.debt,
            "cancellable": e.account.paid_total == 0,  # to'lovi bor yozilish bekor qilinmaydi
        })
    return render(request, "dashboard/group_detail.html", {
        "group": group,
        "course": group.course.name,
        "teacher": _teacher_name(group.teacher),
        "color": subject_color(group.course.name),
        "rows": rows,
        "can_edit_members": _sees_finance(request.user),
        "today": timezone.localdate(),
        "leave_reasons": Enrollment.LeftReason.choices,
        "transfer_groups": [g for g in _visible_groups(request.user).select_related("course").order_by("course__name", "name")
                            if g.id != group.id] if money else [],
        "show_finance": money,
        "can_manage": request.user.is_superuser or request.user.role == User.Role.ADMIN,
        "can_add": money,
    })


@login_required
def teachers_list(request):
    if not _sees_finance(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")

    rows = []
    for teacher in User.objects.filter(role__in=[User.Role.TEACHER, User.Role.ADMIN]).order_by("first_name", "username"):
        groups = list(Group.objects.filter(teacher=teacher, is_active=True).select_related("course"))
        students = (
            Enrollment.objects.filter(group__in=groups, status=Enrollment.Status.ACTIVE)
            .values("student_id").distinct().count()
        )
        name = teacher.get_full_name() or teacher.username
        rows.append({
            "id": teacher.id,
            "name": name,
            "phone": teacher.phone,
            "subject": teacher.subject.name if teacher.subject_id else "",
            "initials": _initials(name),
            "color": _color(teacher.id),
            "students": students,
            "groups": [{"name": g.name, "course": g.course.name, "schedule": g.schedule} for g in groups],
        })
    return render(request, "dashboard/teachers.html", {
        "teachers": rows,
        "can_edit": request.user.is_superuser or request.user.role == User.Role.ADMIN,
    })


@login_required
def students_export(request):
    """Barcha faol yozilishlar bo'yicha to'liq ro'yxat (Excel uchun CSV). Faqat moliya rollari: telefon va qarz shaxsiy ma'lumot."""
    import csv
    if not _sees_finance(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")
    from .billing.engine import attach_accounts
    enrollments = (_visible_enrollments(request.user).filter(status=Enrollment.Status.ACTIVE)
                   .select_related("student", "group__course", "group__teacher").order_by("student__full_name"))
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="oquvchilar-{timezone.localdate():%Y-%m-%d}.csv"'
    response.write("\ufeff")
    w = csv.writer(response, delimiter=";")
    w.writerow(["F.I.Sh.", "Telefon", "Ota-ona telefoni", "Telegram", "Fan", "Guruh", "Ustoz", "Hisob boshlangan",
                "Oylik narx", "Hisoblangan", "To'langan", "Qarz", "Ortiqcha to'lov"])
    this_month = timezone.localdate().replace(day=1)
    for e in attach_accounts(enrollments):
        a = e.account
        st = e.student
        current = [r for r in a.rows if r["month"] <= this_month]
        price = int(current[-1]["base_price"]) if current else ""
        w.writerow([st.full_name, st.phone, st.parent_phone, "ulangan" if (st.telegram_id or st.parent_telegram_id) else "yo'q",
                    e.group.course.name, e.group.name, _teacher_name(e.group.teacher) if e.group.teacher else "",
                    e.billing_start_date.strftime("%d.%m.%Y"), price, int(a.accrued), int(a.paid_total),
                    int(a.debt), int(a.unallocated)])
    return response
