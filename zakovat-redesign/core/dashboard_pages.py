"""Boshqaruv panelining yangi bo'limlari: davomat ro'yxati, boshqa (menyu) va reyting."""

from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import render
from django.urls import reverse

from .attendance_rules import local_today, schedule_days_full, schedule_state
from .dashboard import _can_use_panel, _sees_finance, _teacher_name, _visible_groups
from .models import Attendance, Enrollment, Lesson
from django.db.models import Count, Q

from .gamification import PRESENT_STATUSES, percent
from .rankings import group_standings, overall_standings


def _is_admin_user(user):
    from .dashboard_forms import _is_admin
    return _is_admin(user)


def _deny():
    return HttpResponseForbidden("Ruxsat yo'q.")


@login_required
def attendance_index(request):
    """Davomat bo'limi: faqat guruhlar va ularning bugungi holati. Belgilash alohida oynada."""
    if not _can_use_panel(request.user):
        return _deny()
    money = _sees_finance(request.user)
    today = local_today()
    rows = []
    groups = list(_visible_groups(request.user).select_related("course", "teacher"))
    ids = [g.id for g in groups]
    lessons = {l.group_id: l for l in Lesson.objects.filter(group_id__in=ids, date=today).annotate(n_marked=Count("attendances"))}
    active = dict(Enrollment.objects.filter(group_id__in=ids, status=Enrollment.Status.ACTIVE)
                  .values_list("group_id").annotate(n=Count("id")))
    att = {r["lesson__group"]: r for r in Attendance.objects.filter(lesson__group_id__in=ids).values("lesson__group")
           .annotate(total=Count("id"), good=Count("id", filter=Q(status__in=PRESENT_STATUSES)))}
    for group in groups:
        sched = schedule_state(group)
        lesson = lessons.get(group.id)
        submitted = bool(lesson and lesson.attendance_submitted_at)
        if submitted:
            status, kind = "Yuborilgan", "ok"
        elif sched["state"] == "open":
            status, kind = "Ochiq — belgilang", "info"
        else:
            status, kind = sched["text"], "muted"
        a = att.get(group.id)
        rows.append({
            "id": group.id,
            "course": group.course.name,
            "name": group.name,
            "schedule": group.schedule,
            "teacher": _teacher_name(group.teacher),
            "total": active.get(group.id, 0),
            "marked": lesson.n_marked if lesson else 0,
            "status": status,
            "kind": kind,
            "can_open": money or (sched["state"] == "open" and not submitted),
            "pct": percent(a["good"], a["total"]) if a else None,
            "days": schedule_days_full(group.schedule),
        })
    rows.sort(key=lambda r: (r["course"].lower(), r["name"].lower()))
    return render(request, "dashboard/davomat_index.html", {"rows": rows, "today": today})


@login_required
def menu_page(request):
    """Boshqa: to'lovlar, hisobot, reyting, testlar va boshqa bo'limlar shu yerda."""
    if not _can_use_panel(request.user):
        return _deny()
    money = _sees_finance(request.user)
    items = [
        {"title": "Uy vazifalari", "url": reverse("dashboard_homework"), "icon": "clipboard", "desc": "Vazifa berish va tekshirish"},
        {"title": "Kalendar", "url": reverse("dashboard_calendar"), "icon": "calendar", "desc": "Oylik darslar va davomat"},
        {"title": "Reyting", "url": reverse("dashboard_rankings"), "icon": "trophy", "desc": "Guruh va markaz natijalari"},
        {"title": "Testlar", "url": reverse("dashboard_tests"), "icon": "clipboard", "desc": "Testlar va ballar"},
        {"title": "Fanlar", "url": reverse("dashboard_courses"), "icon": "book", "desc": "Fanlar va guruhlar"},
    ]
    if money:
        items += [
            {"title": "Lidlar", "url": reverse("dashboard_leads"), "icon": "inbox", "desc": "Potensial o'quvchilar voronkasi"},
            {"title": "Analitika", "url": reverse("dashboard_analytics"), "icon": "chart", "desc": "Tushum, foyda, oqim, guruhlar"},
            {"title": "To'lov holati", "url": reverse("dashboard_payment_status"), "icon": "chart", "desc": "Kim to'lagan, kim to'lamagan"},
            {"title": "To'lovlar", "url": reverse("dashboard_payment"), "icon": "wallet", "desc": "To'lov qo'shish va tuzatish"},
            {"title": "Telegram ulanishi", "url": reverse("dashboard_tg_unlinked"), "icon": "inbox", "desc": "Kim ulanmagan, taklif yuborish"},
            {"title": "Hisobot", "url": reverse("dashboard_report"), "icon": "chart", "desc": "Oy va fanlar bo'yicha hisobot"},
            {"title": "Ustozlar", "url": reverse("dashboard_teachers"), "icon": "teacher", "desc": "Ustozlar ro'yxati"},
        ]
    if _is_admin_user(request.user):
        items.append({"title": "Tasdiqlar", "url": reverse("dashboard_requests"), "icon": "inbox", "desc": "Yangi o'quvchilar va kunlik kod"})
        items.append({"title": "Amallar jurnali", "url": reverse("dashboard_audit"), "icon": "inbox", "desc": "Kim nimani o'zgartirdi"})
        items.append({"title": "Import", "url": reverse("dashboard_import"), "icon": "upload", "desc": "CSV orqali ommaviy qo'shish"})
    items.append({"title": "Oylik" if not money else "Ustozlar oyligi", "url": reverse("dashboard_salary"), "icon": "wallet", "desc": "Hisoblash va to'lash" if money else "Mening oyligim"})
    items.append({"title": "Jadval", "url": reverse("dashboard_schedule"), "icon": "calendar", "desc": "Hafta kunlari va dars vaqtlari"})
    if money:
        items.append({"title": "Chiqimlar", "url": reverse("dashboard_expenses"), "icon": "expense", "desc": "Ijara, kommunal, oylik"})
    items.append({"title": "Profil", "url": reverse("dashboard_me"), "icon": "user", "desc": "Ism, telefon, parol"})
    return render(request, "dashboard/menu.html", {"items": items})


@login_required
def rankings_page(request):
    """Reyting: tanlangan guruh bo'yicha va markaz bo'yicha TOP 10. Ustoz faqat o'z o'quvchilarini ko'radi."""
    if not _can_use_panel(request.user):
        return _deny()
    money = _sees_finance(request.user)
    groups = list(_visible_groups(request.user).select_related("course"))
    selected = next((g for g in groups if str(g.id) == request.GET.get("guruh", "")), None)
    return render(request, "dashboard/reyting.html", {
        "groups": groups,
        "selected": selected,
        "group_ranking": group_standings(selected)[:20] if selected else [],
        "overall_top": overall_standings(teacher=None if money else request.user, limit=10),
    })


@login_required
def course_detail(request, course_id):
    """Fan sahifasi: shu fanga tegishli guruhlar (ustoz, jadval, talabalar soni)."""
    from django.shortcuts import get_object_or_404
    from .models import Course
    if not _can_use_panel(request.user):
        return _deny()
    course = get_object_or_404(Course, pk=course_id)
    groups = [
        {
            "id": g.id, "name": g.name, "schedule": g.schedule,
            "teacher": _teacher_name(g.teacher),
            "students": g.enrollments.filter(status=Enrollment.Status.ACTIVE).count(),
            "color": course.name,
        }
        for g in _visible_groups(request.user).filter(course=course).select_related("teacher")
    ]
    return render(request, "dashboard/fan_detail.html", {"course": course, "groups": groups})
