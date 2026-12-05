"""Ustoz paneli: bugungi darslar, davomati qoldirilgan darslar va davomat so'rovlari (tuzatish / qoldirilgan)."""

from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views.decorators.http import require_POST

from .attendance_rules import local_today, parse_schedule, schedule_state
from .billing.schedule import planned_lesson_dates
from .dashboard import FINANCE_ROLES, _can_use_panel, _sees_finance, _visible_groups
from .models import AttendanceRequest, Group, Lesson, Notification, User

MISSED_DAYS = 14          # necha kun orqaga qoldirilgan davomat qidiriladi
REQUEST_DAYS = 30         # necha kun oldingi dars uchun so'rov berish mumkin


def _is_planned(group, day):
    if Lesson.objects.filter(group=group, date=day).exclude(status=Lesson.Status.CANCELLED).exists():
        return True
    return day in planned_lesson_dates(group, day.replace(day=1))


def today_lessons(groups, today):
    """Bugun darsi bor guruhlar: holat (ochiladi / ochiq / yuborilgan)."""
    out = []
    for group in groups:
        state = schedule_state(group)
        lesson = Lesson.objects.filter(group=group, date=today).first()
        submitted = bool(lesson and lesson.attendance_submitted_at)
        if state["state"] in ("open", "upcoming") or submitted:
            out.append({"group": group, "time": parse_schedule(group.schedule)[1], "state": state["state"],
                        "text": state["text"], "submitted": submitted})
    out.sort(key=lambda x: x["time"] or "")
    return out


def missed_lessons(groups, today, limit=10):
    """Oxirgi 14 kunda jadval bo'yicha dars bo'lgan, lekin davomat yuborilmagan va so'rov berilmagan darslar."""
    groups = list(groups)
    since = today - timedelta(days=MISSED_DAYS)
    lessons = {(l.group_id, l.date): l for l in Lesson.objects.filter(group__in=groups, date__gte=since, date__lt=today)}
    open_requests = set(AttendanceRequest.objects.filter(group__in=groups, status="open", lesson_date__gte=since)
                        .values_list("group_id", "lesson_date"))
    out = []
    for group in groups:
        months = {since.replace(day=1), (today - timedelta(days=1)).replace(day=1)}
        planned = {d for m in months for d in planned_lesson_dates(group, m)}
        planned |= {d for (gid, d), l in lessons.items() if gid == group.id and l.status != Lesson.Status.CANCELLED}
        for day in sorted(planned, reverse=True):
            if not (since <= day < today):
                continue
            lesson = lessons.get((group.id, day))
            if lesson and (lesson.attendance_submitted_at or lesson.status == Lesson.Status.CANCELLED):
                continue
            if (group.id, day) in open_requests:
                continue
            out.append({"group": group, "date": day})
    out.sort(key=lambda x: x["date"], reverse=True)
    return out[:limit]


def homework_overview(groups, today):
    """Yaqin muddatli va tekshirilmagan vazifalar: [{hw, total, marked, overdue}]."""
    from django.db.models import Count, Q
    from .models import Enrollment, Homework
    totals = dict(Enrollment.objects.filter(group__in=groups, status=Enrollment.Status.ACTIVE)
                  .values_list("group_id").annotate(n=Count("id")))
    out = []
    qs = (Homework.objects.filter(group__in=groups, due_date__gte=today - timedelta(days=14))
          .select_related("group__course").annotate(marked=Count("results")).order_by("due_date"))
    for hw in qs:
        total = totals.get(hw.group_id, 0)
        overdue = hw.due_date < today
        if overdue and hw.marked >= total:
            continue  # hammasi tekshirilgan
        out.append({"hw": hw, "total": total, "marked": hw.marked, "overdue": overdue})
    out.sort(key=lambda x: (not x["overdue"], x["hw"].due_date))
    return out


def teacher_context(user, today):
    groups = list(_visible_groups(user))
    missed = missed_lessons(groups, today)
    hw = homework_overview(groups, today)
    return {
        "today_lessons": today_lessons(groups, today),
        "missed_lessons": missed,
        "my_requests": list(AttendanceRequest.objects.filter(requested_by=user).select_related("group")[:5]),
        "hw_items": hw[:4],
        "hw_to_check": sum(1 for x in hw if x["overdue"]),
        "students_total": sum(1 for _ in __import__("core.models", fromlist=["Enrollment"]).Enrollment.objects
                              .filter(group__in=groups, status="active").values("student").distinct()),
    }


def staff_requests():
    return list(AttendanceRequest.objects.filter(status="open").select_related("group__course", "requested_by")
                .order_by("created_at"))


def _staff_users():
    return User.objects.filter(role__in=FINANCE_ROLES, is_active=True)


@login_required
@require_POST
def attendance_request_create(request, group_id):
    if not _can_use_panel(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")
    group = get_object_or_404(_visible_groups(request.user), pk=group_id)
    back = redirect(request.POST.get("next") if (request.POST.get("next") or "").startswith("/dashboard/") else "dashboard_home")
    if _sees_finance(request.user):
        messages.error(request, "Admin va moliya xodimi davomatni to'g'ridan-to'g'ri tahrirlaydi.")
        return back
    today = local_today()
    try:
        day = date.fromisoformat(request.POST.get("sana", ""))
    except ValueError:
        messages.error(request, "Dars sanasini tanlang.")
        return back
    reason = (request.POST.get("reason") or "").strip()
    if len(reason) < 3:
        messages.error(request, "Sababni yozing (kamida 3 ta belgi).")
        return back
    if day > today or day < today - timedelta(days=REQUEST_DAYS):
        messages.error(request, f"Faqat oxirgi {REQUEST_DAYS} kundagi dars uchun so'rov berish mumkin.")
        return back
    if day == today and schedule_state(group)["state"] == "open":
        messages.error(request, "Bugungi davomatni o'zingiz belgilay olasiz.")
        return back
    if not _is_planned(group, day):
        messages.error(request, "Bu kunda guruhning darsi rejalashtirilmagan.")
        return back
    lesson = Lesson.objects.filter(group=group, date=day).first()
    if lesson and lesson.status == Lesson.Status.CANCELLED:
        messages.error(request, "Bu dars bekor qilingan.")
        return back
    if AttendanceRequest.objects.filter(group=group, lesson_date=day, status="open").exists():
        messages.warning(request, "Bu dars uchun so'rov allaqachon yuborilgan.")
        return back
    kind = "fix" if lesson and lesson.attendance_submitted_at else "missed"
    AttendanceRequest.objects.create(group=group, lesson_date=day, kind=kind, reason=reason[:300],
                                     requested_by=request.user)
    text = (f"{request.user.get_full_name() or request.user.username}: {group.name}, {day:%d.%m.%Y} — "
            f"{'davomatni tuzatish' if kind == 'fix' else 'qoldirilgan davomatni kiritish'} so'rovi. Sabab: {reason[:120]}")
    Notification.objects.bulk_create([Notification(recipient=u, message=text) for u in _staff_users()])
    messages.success(request, "So'rov yuborildi. Admin ko'rib chiqadi.")
    return back


@login_required
@require_POST
def attendance_request_resolve(request, request_id):
    if not _sees_finance(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")
    req = get_object_or_404(AttendanceRequest, pk=request_id)
    action = request.POST.get("action")
    if req.status != "open" or action not in ("done", "rejected"):
        messages.error(request, "So'rovni hal qilib bo'lmadi.")
        return redirect("dashboard_home")
    req.status, req.resolved_by, req.resolved_at = action, request.user, timezone.now()
    req.resolution_note = (request.POST.get("note") or "").strip()[:300]
    req.save(update_fields=["status", "resolved_by", "resolved_at", "resolution_note"])
    verdict = "bajarildi" if action == "done" else "rad etildi"
    Notification.objects.create(recipient=req.requested_by,
                                message=f"{req.group.name}, {req.lesson_date:%d.%m.%Y} davomat so'rovingiz {verdict}."
                                        + (f" Izoh: {req.resolution_note}" if req.resolution_note else ""))
    messages.success(request, "So'rov yopildi.")
    return redirect("dashboard_home")
