from datetime import date, timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.utils import timezone

from .attendance_rules import local_today, schedule_state
from .models import Attendance, AuditLog, Course, Enrollment, Group, Lesson, Notification, Payment, Student, User
from .notifications import notify_absent_parents
from .rankings import group_standings, overall_standings

FINANCE_ROLES = (User.Role.ADMIN, User.Role.FINANCE)
ATTENDANCE_BACK_DAYS = 60  # davomatni necha kun oldingi sanaga belgilash mumkin


def _can_use_panel(user) -> bool:
    return user.is_superuser or user.role in (User.Role.ADMIN, User.Role.FINANCE, User.Role.TEACHER)


def _sees_finance(user) -> bool:
    return user.is_superuser or user.role in FINANCE_ROLES


def _visible_groups(user):
    """Admin va moliya hamma guruhni ko'radi, o'qituvchi faqat o'zinikini."""
    qs = Group.objects.filter(is_active=True).select_related("course", "teacher")
    if user.is_superuser or user.role in FINANCE_ROLES:
        return qs
    return qs.filter(teacher=user)


def _teacher_name(user):
    return user.get_full_name() or user.username


def _recent_actions(user, groups, money):
    """Oxirgi amallar: moliya uchun audit tarixi, hammasi uchun yuborilgan davomatlar."""
    items = []
    if money:
        for a in AuditLog.objects.select_related("user", "student").order_by("-created_at")[:10]:
            items.append({
                "when": a.created_at,
                "who": (a.user.get_full_name() or a.user.username) if a.user else "-",
                "what": a.get_action_display(),
                "detail": a.student.full_name if a.student else a.reason,
            })
    lessons = (Lesson.objects.filter(group__in=groups, attendance_submitted_at__isnull=False)
               .select_related("group__course", "group__teacher").order_by("-attendance_submitted_at")[:10])
    for lesson in lessons:
        items.append({
            "when": lesson.attendance_submitted_at,
            "who": _teacher_name(lesson.group.teacher),
            "what": "Davomat yuborildi",
            "detail": f"{lesson.group.course.name} · {lesson.group.name}",
        })
    items.sort(key=lambda x: x["when"], reverse=True)
    return items[:10]


@login_required
def dashboard_home(request):
    """Boshqaruv paneli: faqat statistika, kurslar va oxirgi amallar. Davomat bu yerda yo'q."""
    if not _can_use_panel(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")
    money = _sees_finance(request.user)
    today = local_today()
    groups = _visible_groups(request.user)

    course_map = {}
    for group in groups.select_related("course"):
        item = course_map.setdefault(group.course_id, {"id": group.course_id, "name": group.course.name, "groups": 0, "students": 0})
        item["groups"] += 1
        item["students"] += group.enrollments.filter(status=Enrollment.Status.ACTIVE).count()

    # Ustozning o'z farzandlari (alohida bo'lim: ustoz paneli bilan aralashmaydi)
    own_children = []
    if request.user.telegram_id:
        own_children = list(Student.objects.filter(parent_telegram_id=request.user.telegram_id).order_by("full_name"))
    context = {
        "today": today,
        "own_children": own_children,
        "show_finance": money,
        "courses": sorted(course_map.values(), key=lambda c: c["name"]),
        "group_count": groups.count(),
        "recent": _recent_actions(request.user, groups, money),
    }
    from . import dashboard_teacher
    if money:
        context["open_requests"] = dashboard_teacher.staff_requests()
        from .models import OutboxMessage
        context["failed_messages"] = OutboxMessage.objects.filter(status="failed").count()
    else:
        context.update(dashboard_teacher.teacher_context(request.user, today))
        from django.urls import reverse
        context["quick"] = [(reverse("dashboard_attendance_index"), "check", "Davomat"),
                            (reverse("dashboard_homework_create"), "clipboard", "Vazifa"),
                            (reverse("dashboard_test_create"), "trophy", "Test"),
                            (reverse("dashboard_calendar"), "calendar", "Kalendar")]
    if money:
        month_start = today.replace(day=1)
        context["month_revenue"] = (
            Payment.objects.valid().filter(paid_at__date__gte=month_start).aggregate(total=Sum("amount"))["total"]
            or Decimal("0")
        )
        active_students = Student.objects.filter(status=Student.Status.ACTIVE).count()
        total_students = Student.objects.count()
        # Qarz — barcha bekor qilinmagan yozilishlar (guruhdan chiqqan yoki tugatganning to'lanmagan qarzi ham);
        # yig'im foizi — joriy oy bo'yicha. Hisob bitta so'rovlar to'plamida (N+1 yo'q).
        from .billing.engine import accounts
        from .ledger import month_start
        current = month_start(today)
        active_enrollments = list(
            Enrollment.objects.exclude(status=Enrollment.Status.CANCELLED).select_related("group__course", "student")
        )
        accs = accounts(active_enrollments, today)
        debtor_students, debt_total = set(), Decimal("0")
        due_total = paid_total = Decimal("0")
        for enrollment in active_enrollments:
            acc = accs[enrollment.id]
            if acc.debt > 0:  # qarzdor — noyob talaba, nechta guruhda bo'lishidan qat'i nazar bir marta
                debt_total += acc.debt
                debtor_students.add(enrollment.student_id)
            row = next((r for r in acc.rows if r["month"] == current), None)
            if row is None:
                continue
            due_total += row["due"]
            paid_total += max(min(row["paid"], row["due"]), Decimal("0"))
        debtor_count = len(debtor_students)
        from .models import Expense
        month_expenses = Expense.objects.filter(spent_on__gte=today.replace(day=1), spent_on__lte=today).aggregate(
            t=Sum("amount"))["t"] or Decimal("0")
        context["month_expenses"] = month_expenses
        context["net_profit"] = (context.get("month_revenue") or Decimal("0")) - month_expenses
        # Sof foyda faqat to'langan chiqimlarni ayiradi. «Kutilmoqda» (hali to'lanmagan) ustoz oyliklari alohida ko'rsatiladi
        # va «taxminiy sof foyda»ga ayriladi; to'langan oylik (Expense) ikki marta sanalmaydi (core.salary.pending).
        from . import salary
        from .ledger_dates import add_months
        pend = salary.pending(today.replace(day=1))
        prev_pend = salary.pending(add_months(today.replace(day=1), -1), deduct_manual=False)
        context["pending_salary"] = pend["total"]
        context["pending_salary_count"] = pend["count"]
        context["pending_salary_deducted"] = pend["deducted"]
        context["prev_salary_unpaid"] = prev_pend["total"]
        context["estimated_profit"] = context["net_profit"] - pend["total"]
        context["profit_bar"] = (round(float(month_expenses) * 100 / float(context["month_revenue"]))
                                 if context.get("month_revenue") else 0)
        context.update({
            "active_students": active_students,
            "active_percent": round(active_students * 100 / total_students) if total_students else 0,
            "debtor_count": debtor_count,
            "debt_total": debt_total,
            "debtor_percent": round(debtor_count * 100 / len({e.student_id for e in active_enrollments})) if active_enrollments else 0,
            "collected_percent": min(100, round(paid_total * 100 / due_total)) if due_total else 0,
        })
    since = today - timedelta(days=30)
    marks = Attendance.objects.filter(lesson__group__in=groups.values("id"), lesson__date__gte=since)
    total_marks = marks.count()
    present_marks = marks.filter(status__in=(Attendance.Status.PRESENT, Attendance.Status.LATE)).count()
    context["attendance_percent"] = round(present_marks * 100 / total_marks) if total_marks else None
    context["notifications"] = Notification.objects.filter(recipient=request.user).select_related("attendance")[:8]
    context["unread_notifications"] = Notification.objects.filter(recipient=request.user, is_read=False).count()
    return render(request, "dashboard/home.html", context)


@login_required
def notifications_read(request):
    """Barcha bildirishnomalarni o'qilgan deb belgilaydi."""
    if request.method == "POST":
        Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    return redirect("dashboard_home")


@login_required
@require_POST
def lesson_cancel(request, group_id):
    """Darsni bekor qilib boshqa kunga ko'chirish (majburiy). Dars o'chirilmaydi, to'lov o'zgarmaydi."""
    from django.core.exceptions import ValidationError

    from .billing.services import cancel_lesson
    if not _can_use_panel(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")
    group = get_object_or_404(_visible_groups(request.user), pk=group_id)
    try:
        original = date.fromisoformat(request.POST.get("sana", ""))
        new_date = date.fromisoformat(request.POST.get("new_date", ""))
    except ValueError:
        messages.error(request, "Asl va yangi sanani tanlang.")
        return redirect("attendance", group_id=group.id)
    try:
        cancel_lesson(group, original, new_date, request.user, request.POST.get("reason", ""))
    except ValidationError as exc:
        messages.error(request, " ".join(exc.messages))
    else:
        messages.success(request, f"{original:%d.%m.%Y} darsi bekor qilindi va {new_date:%d.%m.%Y} ga ko'chirildi.")
    return redirect(f"{reverse('attendance', args=[group.id])}?sana={original.isoformat()}")


@login_required
def attendance_view(request, group_id):
    if not _can_use_panel(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")

    group = get_object_or_404(_visible_groups(request.user), pk=group_id)
    money = _sees_finance(request.user)
    today = local_today()
    sched = schedule_state(group)
    earliest = today - timedelta(days=ATTENDANCE_BACK_DAYS)

    if money:
        raw = request.GET.get("sana", "")
        try:
            day = date.fromisoformat(raw) if raw else today
        except ValueError:
            day = today
        day = min(max(day, earliest), today)
    else:
        day = today

    lesson = Lesson.objects.filter(group=group, date=day).select_related("makeup").first()
    cancelled = lesson is not None and lesson.status == Lesson.Status.CANCELLED
    from .billing.schedule import schedule_weekdays
    on_schedule = day.weekday() in schedule_weekdays(group.schedule)[0]
    # Sahifani shunchaki ochish jadvalda yo'q kunga bo'sh dars yozuvi yaratmasin (kalendarda «sharpa» dars paydo bo'lardi).
    # Jadvaldan tashqari kunda yozuv davomat SAQLANGANDA yaratiladi.
    if lesson is None and ((money and on_schedule) or (day == today and sched["state"] == "open")):
        lesson = Lesson.objects.create(group=group, date=day, topic="")
    submitted = bool(lesson and lesson.attendance_submitted_at)
    editable = not cancelled and (
        money or (lesson is not None and day == today and sched["state"] == "open" and not submitted))
    can_cancel = (lesson is None or (not cancelled and not submitted and not lesson.attendances.exists())) and (
        money or group.teacher_id == request.user.id)

    enrollments = list(
        group.enrollments.filter(status=Enrollment.Status.ACTIVE)
        .select_related("student")
        .order_by("student__full_name")
    )

    if request.method == "POST":
        if not editable:
            messages.error(request, "Hozir davomatni tahrirlash mumkin emas.")
            return redirect("attendance", group_id=group.id)
        if lesson is None:
            lesson = Lesson.objects.create(group=group, date=day, topic="")
        for enrollment in enrollments:
            status = request.POST.get(f"status_{enrollment.id}")
            if status in Attendance.Status.values:
                defaults = {"status": status, "marked_by": request.user}
                if status != Attendance.Status.ABSENT:
                    defaults["parent_notified_at"] = None  # keyingi «Kelmadi» uchun yangi xabar ketadi
                Attendance.objects.update_or_create(lesson=lesson, enrollment=enrollment, defaults=defaults)
        # «Kelmadi» belgilangan talabalarning ota-onalariga Telegram orqali xabar (faqat bir marta)
        notify_absent_parents(lesson)
        if request.POST.get("action") == "submit" and not money:
            marked = set(Attendance.objects.filter(lesson=lesson).values_list("enrollment_id", flat=True))
            missing = [e for e in enrollments if e.id not in marked]
            if missing:
                messages.error(request, f"Hammasini belgilang. Belgilanmagan: {len(missing)} ta.")
                return redirect("attendance", group_id=group.id)
            lesson.attendance_submitted_at = timezone.now()
            lesson.save(update_fields=["attendance_submitted_at"])
            messages.success(request, "Davomat yuborildi. Endi faqat admin tahrirlaydi.")
            return redirect("dashboard_home")
        messages.success(request, "Davomat saqlandi.")
        return redirect("attendance", group_id=group.id)

    kinds = {
        Attendance.Status.PRESENT: "ok",
        Attendance.Status.ABSENT: "bad",
        Attendance.Status.LATE: "warn",
        Attendance.Status.EXCUSED: "info",
    }
    labels = dict(Attendance.Status.choices)
    marks = {a.enrollment_id: a.status for a in lesson.attendances.all()} if lesson else {}
    rows = []
    for e in enrollments:
        st = marks.get(e.id)
        rows.append({
            "enrollment": e,
            "status": st,
            "label": labels.get(st, "Belgilanmagan") if st else "Belgilanmagan",
            "kind": kinds.get(st, "muted"),
        })
    return render(
        request,
        "dashboard/attendance.html",
        {
            "group": group,
            "today": day,
            "sana_value": day.isoformat(),
            "min_date": earliest.isoformat(),
            "max_date": today.isoformat(),
            "rows": rows,
            "statuses": Attendance.Status.choices,
            "sched": sched,
            "submitted": submitted,
            "editable": editable,
            "money": money,
            "cancelled": cancelled,
            "moved_to": getattr(getattr(lesson, "makeup", None), "date", None) if cancelled else None,
            "makeup_of": lesson.makeup_for.date if lesson is not None and lesson.makeup_for_id else None,
            "can_cancel": can_cancel,
            "can_request": (not money) and group.teacher_id == request.user.id and not editable,
            "recent_lessons": Lesson.objects.filter(group=group).order_by("-date")[:10],
        },
    )
