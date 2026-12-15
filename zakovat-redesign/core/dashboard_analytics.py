"""Analitika: tushum, chiqim, foyda, o'quvchilar oqimi, guruhlar va ustozlar (faqat moliya ko'ra oladiganlarga)."""
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncMonth
from django.shortcuts import render
from django.utils import timezone

from .attendance_rules import local_today
from .dashboard import _sees_finance, _can_use_panel, _teacher_name
from .dashboard_forms import _deny
from .finance_overview import month_rows, totals
from .ledger_dates import add_months, month_label

SHORT = ["Yan", "Fev", "Mar", "Apr", "May", "Iyn", "Iyl", "Avg", "Sen", "Okt", "Noy", "Dek"]
from .billing.engine import accounts
from .models import Attendance, Enrollment, Expense, Group, Lead, Payment

ZERO = Decimal("0")
PRESENT = ("present", "late")


def _bars(values, key):
    top = max([v[key] for v in values] + [1])
    for v in values:
        v["h"] = int(round(float(v[key]) * 100 / float(top))) if top else 0
    return values


def build(today=None, months=6, start=None, end=None):
    """start/end — oy boshlari (end shu oyni ham o'z ichiga oladi); berilmasa oxirgi `months` oy."""
    today = today or local_today()
    this_month = today.replace(day=1)
    start_given, end_given = bool(start), bool(end)
    if start and end:
        start, end_incl = start.replace(day=1), min(end.replace(day=1), this_month)
        months = max(1, min(24, (end_incl.year - start.year) * 12 + end_incl.month - start.month + 1))
        end = add_months(start, months)
    else:
        start = add_months(this_month, -(months - 1))
        end = add_months(this_month, 1)

    cash = defaultdict(lambda: ZERO)
    for p in Payment.objects.valid().filter(paid_at__date__gte=start, paid_at__date__lt=end).only("amount", "paid_at"):
        cash[timezone.localtime(p.paid_at).date().replace(day=1)] += p.amount   # mahalliy sana (oy chegarasida UTC xato bermasin)
    spent = defaultdict(lambda: ZERO)
    for ex in Expense.objects.filter(spent_on__gte=start, spent_on__lt=end).only("amount", "spent_on"):
        spent[ex.spent_on.replace(day=1)] += ex.amount
    joined = defaultdict(int)
    left = defaultdict(int)
    enrolls = list(Enrollment.objects.exclude(status=Enrollment.Status.CANCELLED)
                   .only("student_id", "billing_start_date", "left_at", "left_reason"))
    # Guruh almashtirgan o'quvchi «ketdi» ham, «yangi qo'shildi» ham emas: ko'chirish shu kuni chiqish + kirish bo'ladi
    moved = {(e.student_id, e.left_at) for e in enrolls if e.left_reason == Enrollment.LeftReason.MOVED_GROUP}
    for e in enrolls:
        if e.billing_start_date and start <= e.billing_start_date < end and (e.student_id, e.billing_start_date) not in moved:
            joined[e.billing_start_date.replace(day=1)] += 1
        if e.left_at and start <= e.left_at < end and e.left_reason != Enrollment.LeftReason.MOVED_GROUP:
            left[e.left_at.replace(day=1)] += 1

    money, flow = [], []
    for i in range(months):
        m = add_months(start, i)
        money.append({"label": SHORT[m.month - 1], "income": cash[m], "expense": spent[m], "profit": cash[m] - spent[m]})
        flow.append({"label": SHORT[m.month - 1], "joined": joined[m], "left": left[m]})
    top = max([x["income"] for x in money] + [x["expense"] for x in money] + [Decimal(1)])
    for x in money:
        x["hi"] = int(x["income"] * 100 / top)
        x["he"] = int(x["expense"] * 100 / top)
    ftop = max([x["joined"] for x in flow] + [x["left"] for x in flow] + [1])
    for x in flow:
        x["hj"] = int(x["joined"] * 100 / ftop)
        x["hl"] = int(x["left"] * 100 / ftop)

    all_enr = list(Enrollment.objects.exclude(status=Enrollment.Status.CANCELLED)
                   .select_related("student", "group__course", "group__teacher"))
    accs = accounts(all_enr, today)
    last_month = add_months(end, -1)  # ko'rsatkichlar kartalari oraliqning oxirgi oyi uchun
    if not (start_given and end_given):
        # Oraliq tanlanmagan: 10-sanagacha o'tgan oy hali yig'ilmoqda, kartalar shu oyni ko'rsatadi
        from django.conf import settings
        from .ledger_dates import focus_month
        last_month = focus_month(today, settings.MONTH_CLOSE_DAY)
    rows = month_rows(last_month, enrollments=all_enr, today=today, accs=accs)
    t = totals(rows)

    # Undirish: oy bo'yicha hisoblangan va to'langan; faol o'quvchilar oy oxirida; davomat foizi; lidlar
    due_m, paid_m = defaultdict(lambda: ZERO), defaultdict(lambda: ZERO)
    for e in all_enr:
        for r in accs[e.id].rows:
            m = r["month"]
            if start <= m < end:
                due_m[m] += r["due"]
                paid_m[m] += min(r["paid"], r["due"])
    att_m = {a["m"]: a for a in Attendance.objects.filter(lesson__date__gte=start, lesson__date__lt=end)
             .annotate(m=TruncMonth("lesson__date")).values("m").annotate(
                 total=Count("id"), good=Count("id", filter=Q(status__in=PRESENT)))}
    growth, attendance, collect = [], [], []
    for i in range(months):
        m = add_months(start, i)
        last = min(add_months(m, 1) - timedelta(days=1), today)
        n = len({e.student_id for e in all_enr if e.billing_start_date and e.billing_start_date <= last
                 and (e.left_at is None or e.left_at > last)})
        a = att_m.get(m)
        pct = int(round(a["good"] * 100 / a["total"])) if a and a["total"] else None
        cp = int(round(paid_m[m] * 100 / due_m[m])) if due_m[m] > 0 else None
        growth.append({"label": SHORT[m.month - 1], "n": n})
        attendance.append({"label": SHORT[m.month - 1], "pct": pct, "h": pct or 0})
        collect.append({"label": SHORT[m.month - 1], "due": due_m[m], "paid": paid_m[m], "pct": cp})
    gtop = max([g["n"] for g in growth] + [1])
    for g in growth:
        g["h"] = int(g["n"] * 100 / gtop)
    ctop = max([c["due"] for c in collect] + [Decimal(1)])
    for c in collect:
        c["hd"] = int(c["due"] * 100 / ctop)
        c["hp"] = int(c["paid"] * 100 / ctop)
    leads_qs = Lead.objects.filter(created_at__date__gte=start, created_at__date__lt=end)
    leads_total = leads_qs.count()
    leads_won = leads_qs.filter(stage="enrolled").count()
    leads = {"total": leads_total, "won": leads_won,
             "conv": int(round(leads_won * 100 / leads_total)) if leads_total else None}
    by_group = defaultdict(lambda: {"due": ZERO, "left": ZERO})
    for r in rows:
        by_group[r["group_id"]]["due"] += r["due"]
        by_group[r["group_id"]]["left"] += r["left"]

    since = today - timedelta(days=30)
    att = {a["lesson__group"]: a for a in Attendance.objects.filter(lesson__date__gte=since).values("lesson__group").annotate(
        total=Count("id"), good=Count("id", filter=Q(status__in=PRESENT)))}
    groups = []
    all_groups = list(Group.objects.filter(is_active=True).select_related("course", "teacher"))
    counts = dict(Enrollment.objects.filter(status=Enrollment.Status.ACTIVE, group__in=all_groups)
                  .values_list("group_id").annotate(n=Count("id")))
    for g in all_groups:
        n = counts.get(g.id, 0)
        a = att.get(g.id)
        pct = int(round(a["good"] * 100 / a["total"])) if a and a["total"] else None
        d = by_group.get(g.id, {"due": ZERO, "left": ZERO})
        paid_pct = int(round((d["due"] - d["left"]) * 100 / d["due"])) if d["due"] > 0 else None
        groups.append({"id": g.id, "name": f"{g.course.name} · {g.name}", "teacher": _teacher_name(g.teacher), "students": n,
                       "att": pct, "paid": paid_pct, "left": d["left"]})
    groups.sort(key=lambda x: (-x["students"], x["name"].lower()))

    teachers = defaultdict(lambda: {"groups": 0, "students": 0, "good": 0, "total": 0})
    for g in all_groups:
        tt = teachers[_teacher_name(g.teacher)]
        tt["groups"] += 1
        tt["students"] += counts.get(g.id, 0)
        a = att.get(g.id)
        if a:
            tt["good"] += a["good"]
            tt["total"] += a["total"]
    tlist = [{"name": k, "groups": v["groups"], "students": v["students"],
              "att": int(round(v["good"] * 100 / v["total"])) if v["total"] else None} for k, v in teachers.items()]
    tlist.sort(key=lambda x: -x["students"])

    active = Enrollment.objects.filter(status=Enrollment.Status.ACTIVE).values("student").distinct().count()
    idx = (last_month.year - start.year) * 12 + last_month.month - start.month
    this = money[idx] if 0 <= idx < len(money) else money[-1]   # kartalar sarlavhadagi oy bilan bir xil oyni ko'rsatsin
    return {"money": money, "flow": flow, "groups": groups, "teachers": tlist, "totals": t, "active_students": active,
            "income": this["income"], "expense": this["expense"], "profit": this["profit"], "month": month_label(last_month),
            "avg_check": int(this["income"] / active) if active else 0,
            "growth": growth, "attendance": attendance, "collect": collect, "leads": leads,
            "months": months, "range_from": start.strftime("%Y-%m"), "range_to": add_months(end, -1).strftime("%Y-%m"),
            "span": f"{month_label(start)} — {month_label(add_months(end, -1))}"}


@login_required
def analytics_page(request):
    if not _can_use_panel(request.user) or not _sees_finance(request.user):
        return _deny()
    import datetime

    def month_arg(name):
        try:
            return datetime.datetime.strptime(request.GET.get(name, ""), "%Y-%m").date()
        except ValueError:
            return None

    a, b = month_arg("dan"), month_arg("gacha")
    if a and b and a <= b:
        ctx = build(start=a, end=b)
        ctx["preset"] = 0
    else:
        raw = request.GET.get("oy", "6")
        n = int(raw) if raw in ("3", "6", "12") else 6
        ctx = build(months=n)
        ctx["preset"] = n
    return render(request, "dashboard/analytics.html", ctx)
