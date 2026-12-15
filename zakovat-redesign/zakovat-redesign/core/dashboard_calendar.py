"""Davomat kalendari: oy bo'yicha darslar (o'tgan, yuborilgan, qoldirilgan, bekor) va uy vazifalari muddati."""
import calendar
from datetime import date

from django.db.models import Q
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import render

from .attendance_rules import local_today, parse_schedule
from .billing.schedule import planned_lesson_dates
from .dashboard import _can_use_panel, _visible_groups
from .ledger_dates import add_months, month_label, month_start
from .models import Homework, Lesson

WEEK = ["Du", "Se", "Chor", "Pay", "Ju", "Sha", "Yak"]


def build(user, month, group_id=None, today=None):
    today = today or local_today()
    groups = list(_visible_groups(user))
    shown = [g for g in groups if not group_id or g.id == group_id]
    first = month_start(month)
    last = date(first.year, first.month, calendar.monthrange(first.year, first.month)[1])
    lessons = {(l.group_id, l.date): l for l in Lesson.objects.filter(group__in=shown, date__gte=first, date__lte=last)}
    real = set(Lesson.objects.filter(group__in=shown, date__gte=first, date__lte=last).filter(
        Q(attendance_submitted_at__isnull=False) | Q(makeup_for__isnull=False) | Q(attendances__isnull=False)
    ).values_list("id", flat=True))
    hws = Homework.objects.filter(group__in=shown, due_date__gte=first, due_date__lte=last).select_related("group")
    days = {}
    def day(d):
        return days.setdefault(d, {"events": [], "hw": []})
    for g in shown:
        planned = set(planned_lesson_dates(g, first))
        # Jadvaldan tashqari kunlar: faqat haqiqiy dars (davomat belgilangan, yuborilgan yoki ko'chirilgan) ko'rsatiladi
        planned |= {d for (gid, d), l in lessons.items()
                    if gid == g.id and l.status != Lesson.Status.CANCELLED and (d in planned or l.id in real)}
        time = parse_schedule(g.schedule)[1] or ""
        for d in sorted(planned):
            l = lessons.get((g.id, d))
            if l and l.status == Lesson.Status.CANCELLED:
                kind = "cancel"
            elif l and l.attendance_submitted_at:
                kind = "ok"
            elif d < today:
                kind = "missed"
            elif d == today:
                kind = "today"
            else:
                kind = "plan"
            day(d)["events"].append({"label": f"{time} {g.name}".strip(), "kind": kind, "group_id": g.id})
        for d, l in lessons.items():
            if d[0] == g.id and l.status == Lesson.Status.CANCELLED and d[1] not in planned:
                day(d[1])["events"].append({"label": g.name, "kind": "cancel", "group_id": g.id})
    for hw in hws:
        day(hw.due_date)["hw"].append({"title": hw.title, "group": hw.group.name, "id": hw.id})
    weeks = []
    for wk in calendar.Calendar(firstweekday=0).monthdatescalendar(first.year, first.month):
        weeks.append([{"date": d, "in": d.month == first.month, "today": d == today,
                       **days.get(d, {"events": [], "hw": []})} for d in wk])
    stats = {k: sum(1 for v in days.values() for e in v["events"] if e["kind"] == k) for k in ("ok", "missed", "cancel", "plan", "today")}
    return {"weeks": weeks, "label": month_label(first), "prev": add_months(first, -1).strftime("%Y-%m"),
            "next": add_months(first, 1).strftime("%Y-%m"), "weekdays": WEEK, "groups": groups, "group_id": group_id,
            "stats": stats, "month": first.strftime("%Y-%m")}


@login_required
def calendar_page(request):
    if not _can_use_panel(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")
    try:
        month = month_start(request.GET.get("oy") or local_today())
    except ValueError:
        month = month_start(local_today())
    gid = request.GET.get("guruh", "")
    return render(request, "dashboard/calendar.html", build(request.user, month, int(gid) if gid.isdigit() else None))
