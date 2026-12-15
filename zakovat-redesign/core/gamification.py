"""O'yin elementlari: o'quvchi va guruh nishonlari (badges) hamda foiz hisoblari."""

from .ledger import current_month_status
from .models import Attendance, Enrollment, TestResult

PRESENT_STATUSES = (Attendance.Status.PRESENT, Attendance.Status.LATE)


def percent(part, whole):
    return round(part * 100 / whole) if whole else None


def badge_context(enrollments):
    """Ro'yxat uchun nishon ma'lumotlari oldindan (so'rovlar soni o'quvchilar soniga bog'liq emas)."""
    from collections import Counter

    from .rankings import group_standings
    ids = [e.id for e in enrollments]
    att_total, att_ok = Counter(), Counter()
    for eid, status in Attendance.objects.filter(enrollment_id__in=ids).values_list("enrollment_id", "status"):
        att_total[eid] += 1
        att_ok[eid] += status in PRESENT_STATUSES
    tests = Counter(TestResult.objects.filter(enrollment_id__in=ids).values_list("enrollment_id", flat=True))
    ranks = {}
    for group_id in {e.group_id for e in enrollments}:
        group = next(e.group for e in enrollments if e.group_id == group_id)
        for row in group_standings(group):
            ranks[row["enrollment_id"]] = row["rank"]
    return {"att_total": att_total, "att_ok": att_ok, "tests": tests, "ranks": ranks}


def student_badges(enrollments, ctx=None):
    """Talaba nishonlari: davomat qiroli, qarzsiz, tirishqoq, top 3."""
    badges = []
    enrollments = list(enrollments)
    if not enrollments:
        return badges
    if ctx is None:
        ctx = badge_context(enrollments)
    total = sum(ctx["att_total"][e.id] for e in enrollments)
    present = sum(ctx["att_ok"][e.id] for e in enrollments)
    pct = percent(present, total)
    if pct is not None and pct >= 90 and total >= 5:
        badges.append({"label": "Davomat qiroli", "icon": "calendar", "color": "emerald"})
    statuses = [st for st in (current_month_status(e) for e in enrollments) if st]
    if statuses and all(st == "paid" for st in statuses):  # joriy oy to'langan bo'lsa, qarzsiz
        badges.append({"label": "Qarzsiz", "icon": "shield", "color": "sky"})
    if sum(ctx["tests"][e.id] for e in enrollments) >= 3:
        badges.append({"label": "Tirishqoq", "icon": "flame", "color": "orange"})
    for e in enrollments:
        rank = ctx["ranks"].get(e.id)
        if rank and rank <= 3:
            badges.append({"label": "Top 3", "icon": "trophy", "color": "amber"})
            break
    return badges


def group_badges(group):
    """Guruh nishonlari va davomat foizi (oxirgi 30 kun emas — barcha darslar bo'yicha)."""
    marks = Attendance.objects.filter(lesson__group=group)
    total = marks.count()
    good = marks.filter(status__in=PRESENT_STATUSES).count()
    pct = percent(good, total)
    badges = []
    if pct is not None and pct >= 80:
        badges.append({"label": "Faol guruh", "icon": "flame", "color": "emerald"})
    if Enrollment.objects.filter(group=group, status=Enrollment.Status.ACTIVE).count() >= 10:
        badges.append({"label": "Katta guruh", "icon": "users", "color": "indigo"})
    return {"pct": pct, "badges": badges}
