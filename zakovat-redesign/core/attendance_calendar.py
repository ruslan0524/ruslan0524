"""O'quvchining oylik davomat kalendari (haftalar x kunlar). Faqat o'qiydi, hech narsani o'zgartirmaydi."""
import calendar
from datetime import date

from .billing.schedule import planned_lesson_dates
from .ledger_dates import add_months, month_label, month_start
from .models import Attendance, Enrollment, Lesson

WEEKDAYS = ["Du", "Se", "Ch", "Pa", "Ju", "Sh", "Ya"]
# Bir kunda bir nechta dars bo'lsa, eng muhimi ko'rsatiladi
_PRIORITY = {"bad": 4, "warn": 3, "info": 2, "ok": 1}
_KIND = {Attendance.Status.PRESENT: "ok", Attendance.Status.ABSENT: "bad",
         Attendance.Status.LATE: "warn", Attendance.Status.EXCUSED: "info"}
_WEAK = ["none", "plan", "cancel"]


def parse_month(raw, today):
    """`YYYY-MM` -> oy boshi. Noto'g'ri yoki juda uzoq bo'lsa joriy oy."""
    try:
        y, m = (int(x) for x in str(raw).split("-"))
        value = date(y, m, 1)
    except (ValueError, TypeError):
        return month_start(today)
    low, high = add_months(month_start(today), -36), add_months(month_start(today), 1)
    return value if low <= value <= high else month_start(today)


def _day_kind(items):
    real = [x for x in items if x["kind"] in _PRIORITY]
    if real:
        return max(real, key=lambda x: _PRIORITY[x["kind"]])["kind"]
    return min((x["kind"] for x in items), key=_WEAK.index)


def build(enrollments, month, today):
    """enrollments: o'quvchining yozilishlari ro'yxati. Qaytaradi: haftalar, hisob, ro'yxat, oy havolalari."""
    last = date(month.year, month.month, calendar.monthrange(month.year, month.month)[1])
    by_day = {}
    group_name = {e.group_id: e.group.name for e in enrollments}

    marks = list(Attendance.objects.filter(enrollment__in=enrollments, lesson__date__range=(month, last))
                 .select_related("lesson", "enrollment"))
    marked = set()
    for a in marks:
        marked.add((a.enrollment.group_id, a.lesson.date))
        by_day.setdefault(a.lesson.date, []).append({
            "kind": _KIND.get(a.status, "none"), "label": a.get_status_display(),
            "group": group_name.get(a.enrollment.group_id, ""), "topic": a.lesson.topic})

    cancelled = list(Lesson.objects.filter(group_id__in=list(group_name), date__range=(month, last),
                                           status=Lesson.Status.CANCELLED))
    cancelled_days = {(l.group_id, l.date) for l in cancelled}
    for l in cancelled:
        by_day.setdefault(l.date, []).append({"kind": "cancel", "label": "Dars bekor qilingan",
                                               "group": group_name.get(l.group_id, ""), "topic": ""})

    # Belgilanmagan kunlar: rejadagi darslar (o'tgan bo'lsa "belgilanmagan", kelgusi bo'lsa "rejada")
    for e in enrollments:
        if e.status == Enrollment.Status.CANCELLED:
            continue
        for d in planned_lesson_dates(e.group, month):
            if d < e.billing_start_date or (e.group_id, d) in cancelled_days or (e.group_id, d) in marked:
                continue
            by_day.setdefault(d, []).append({
                "kind": "plan" if d >= today else "none",
                "label": "Rejada" if d >= today else "Belgilanmagan",
                "group": e.group.name, "topic": ""})

    weeks = []
    for week in calendar.Calendar(firstweekday=0).monthdatescalendar(month.year, month.month):
        row = []
        for d in week:
            items = by_day.get(d, []) if d.month == month.month else []
            row.append({"date": d, "in": d.month == month.month, "today": d == today,
                        "kind": _day_kind(items) if items else "", "items": items})
        weeks.append(row)

    counts = {k: sum(1 for items in by_day.values() for x in items if x["kind"] == k) for k in _PRIORITY}
    held = sum(counts.values())
    lessons = [{"date": d, **x} for d in sorted(by_day, reverse=True) for x in by_day[d]
               if x["kind"] in _PRIORITY or x["kind"] == "cancel"]
    this = month_start(today)
    return {
        "weeks": weeks, "weekdays": WEEKDAYS, "counts": counts, "held": held, "lessons": lessons,
        "percent": round((counts["ok"] + counts["warn"]) * 100 / held) if held else None,
        "month": month.strftime("%Y-%m"), "label": month_label(month),
        "prev": add_months(month, -1).strftime("%Y-%m"), "next": add_months(month, 1).strftime("%Y-%m"),
        "has_prev": add_months(month, -1) >= add_months(this, -36),
        "has_next": add_months(month, 1) <= add_months(this, 1),
        "is_current": month == this,
    }
