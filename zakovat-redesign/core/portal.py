from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_GET

from .attendance_calendar import build as build_att_calendar
from .models import Attendance, Enrollment, Student, ThemeSettings
from .ledger import monthly_due
from .ledger_dates import add_months, month_start
from .rankings import enrollment_results
from .telegram_auth import verify_init_data


def _allowed_students(request):
    """Kirgan odamga ko'rinadigan talabalar: [(student, role)]. Ota-onaning bir nechta farzandi bo'lishi mumkin."""
    user = verify_init_data(request.headers.get("X-Telegram-Init-Data", ""))
    if user is None:
        # Bot havolasi orqali kirgan talaba/ota-ona (sessiya)
        ids = request.session.get("portal_student_ids") or []
        found = list(Student.objects.filter(id__in=ids).order_by("full_name")) if ids else []
        return [(s, "parent" if s.parent_telegram_id else "student") for s in found]
    own = list(Student.objects.filter(telegram_id=user["id"]).order_by("full_name"))
    kids = list(Student.objects.filter(parent_telegram_id=user["id"]).order_by("full_name"))
    return [(s, "student") for s in own] + [(s, "parent") for s in kids if s not in own]


def _student_from_request(request):
    """Qaytaradi: (student, role, children). `?student=<id>` faqat o'zining ruxsat etilgan talabasi bo'lsa ishlaydi.

    role = "student" yoki "parent". Topilmasa (None, None, [])."""
    allowed = _allowed_students(request)
    if not allowed:
        return None, None, []
    chosen = allowed[0]
    raw = request.GET.get("student", "")
    if raw.isdigit():
        chosen = next((pair for pair in allowed if pair[0].id == int(raw)), chosen)
    return chosen[0], chosen[1], [{"id": s.id, "name": s.full_name} for s, _ in allowed]


MONTH_LIMIT = 12


def _months_payload(acc):
    """Oylik holat (yangi dvigatel): oxirgi 12 oy va keyingi oy; yangisi birinchi."""
    horizon = add_months(month_start(timezone.localdate()), 1)  # joriy va keyingi oy; undan keyingilar ko'rsatilmaydi
    rows = [r for r in acc.rows if r["month"] <= horizon and (r["rule"] != "adjustment" or r["due"])][-(MONTH_LIMIT + 1):]
    out = []
    for r in reversed(rows):
        partial = r["lessons_total"] and r["lessons_billed"] is not None and r["lessons_billed"] < r["lessons_total"]
        out.append({
            "month": r["month"].strftime("%Y-%m"),
            "label": r["label"],
            "status": r["status"],                       # paid | debt | upcoming
            "due": float(r["due"]),
            "paid": float(min(r["paid"], r["due"])) if r["due"] > 0 else float(r["paid"]),
            "left": float(max(r["due"] - r["paid"], 0)),
            "price": float(r["base_price"]),
            "discount": float(r["discount"]),
            "adjustment": float(r["adjustment"]),
            "partial": bool(partial) or (r["rule"] in ("v1", "legacy") and r["base"] < r["base_price"]),
            "lessons_billed": r["lessons_billed"],
            "lessons_total": r["lessons_total"],
        })
    return out


def _next_lesson(group, today=None):
    """Guruhning keyingi rejalashtirilgan darsi: {date, time} yoki None."""
    from .attendance_rules import local_today, parse_schedule
    from .billing.schedule import planned_lesson_dates
    from .models import Lesson
    today = today or local_today()
    cancelled = set(Lesson.objects.filter(group=group, date__gte=today, status=Lesson.Status.CANCELLED).values_list("date", flat=True))
    month = month_start(today)
    for _ in range(2):
        for d in planned_lesson_dates(group, month):
            if d >= today and d not in cancelled:
                return {"date": d.isoformat(), "time": parse_schedule(group.schedule)[1] or ""}
        month = add_months(month, 1)
    return None


CALENDAR_MONTHS = 6  # joriy oy va undan oldingi 5 oy


def _calendar_payload(enrollment, today=None):
    """Davomat kalendari: oxirgi oylar, eng yangisi birinchi. Telegram ichida oylar o'rtasida qayta so'rovsiz almashadi."""
    today = today or timezone.localdate()
    this = month_start(today)
    out = []
    for i in range(CALENDAR_MONTHS):
        month = add_months(this, -i)
        c = build_att_calendar([enrollment], month, today)
        days = {d["date"].day: d for week in c["weeks"] for d in week if d["in"]}
        out.append({
            "month": c["month"], "label": c["label"], "lead": month.weekday(),
            "days": [{"d": n, "k": days[n]["kind"], "today": days[n]["today"],
                      "t": "; ".join(x["label"] for x in days[n]["items"])} for n in sorted(days)],
            "counts": c["counts"], "percent": c["percent"], "held": c["held"],
            "lessons": [{"date": l["date"].isoformat(), "label": l["label"], "kind": l["kind"], "topic": l["topic"]}
                        for l in c["lessons"]],
        })
    return out


def _group_payload(enrollment: Enrollment) -> dict:
    group = enrollment.group
    attendances = list(
        enrollment.attendances.select_related("lesson").order_by("-lesson__date")[:40]
    )
    present = sum(1 for a in attendances if a.status in (Attendance.Status.PRESENT, Attendance.Status.LATE))
    payments = enrollment.payments.valid().order_by("-paid_at")[:20]
    outcome = enrollment_results(enrollment)
    acc = enrollment.account

    return {
        "course": group.course.name,
        "group": group.name,
        "schedule": group.schedule,
        "teacher": group.teacher.get_full_name() or group.teacher.username,
        "next_lesson": _next_lesson(group),
        "monthly_price": float(monthly_due(enrollment)),
        "amount_due": float(acc.accrued),
        "amount_paid": float(acc.paid_total),
        "balance": float(acc.balance),
        "debt": float(acc.debt),
        "extra": float(acc.unallocated),
        "months": _months_payload(acc),
        "homework": [
            {"title": h.title, "description": h.description, "link": h.link, "due": h.due_date.isoformat(),
             "status": (results.get(h.id).get_status_display() if results.get(h.id) else "")}
            for h in (list(group.homeworks.order_by("-due_date")[:15]))
            for results in [{r.homework_id: r for r in enrollment.homework_results.all()}]
        ],
        "calendar": _calendar_payload(enrollment),
        "attendance_total": len(attendances),
        "attendance_present": present,
        "attendance": [
            {
                "date": a.lesson.date.isoformat(),
                "topic": a.lesson.topic,
                "status": a.get_status_display(),
            }
            for a in attendances
        ],
        "payments": [
            {
                "date": timezone.localtime(p.paid_at).date().isoformat(),
                "amount": float(p.amount),
                "method": p.get_method_display(),
                "for_month": p.for_month.strftime("%Y-%m") if p.for_month else None,
            }
            for p in payments
        ],
        # Faqat o'quvchining o'z o'rni ko'rsatiladi; boshqa talabalar ismi berilmaydi
        "average": float(outcome["average"]) if outcome["average"] is not None else None,
        "rank": outcome["rank"],
        "ranked_total": outcome["ranked_total"],
        "results": [
            {
                "date": r["date"].isoformat(),
                "title": r["title"],
                "score": float(r["score"]),
                "max_score": r["max_score"],
                "percent": float(r["percent"]),
            }
            for r in outcome["results"]
        ],
    }


@require_GET
def portal_page(request):
    return render(request, "portal/index.html")


@require_GET
def portal_me(request):
    student, role, children = _student_from_request(request)
    if student is None:
        return JsonResponse({"error": "unauthorized"}, status=401)

    enrollments = (
        student.enrollments.filter(status=Enrollment.Status.ACTIVE)
        .select_related("group__course", "group__teacher")
        .order_by("group__start_date")
    )
    settings_obj = ThemeSettings.load()
    card = None
    if settings_obj.payment_card:
        card = {"number": settings_obj.card_display, "holder": settings_obj.card_holder}
    return JsonResponse(
        {
            "name": student.full_name,
            "student_id": student.id,
            "children": children if len(children) > 1 else [],
            "role": role,
            "card": card,
            "groups": [_group_payload(e) for e in enrollments],
        }
    )
