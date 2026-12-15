"""To'lov holati: oy bo'yicha har bir o'quvchi qancha to'lagan/qarzi (sahifa, CSV va Telegram hisoboti uchun)."""
from datetime import timedelta
from decimal import Decimal

from django.db.models import Sum

from .billing.engine import accounts
from .ledger_dates import add_months, month_label, month_start
from .models import Enrollment, Payment

ZERO = Decimal("0")
STATUS_LABEL = {"paid": "To'lagan", "partial": "Qisman", "unpaid": "To'lamagan"}


def month_rows(month, enrollments=None, today=None, accs=None):
    """[{enrollment, student, course, group, phone, due, paid, left, status}] — faqat shu oyda hisobi bor yozilishlar."""
    from django.utils import timezone
    today = today or timezone.localdate()
    month = month_start(month)
    if enrollments is None:
        enrollments = Enrollment.objects.exclude(status=Enrollment.Status.CANCELLED).select_related(
            "student", "group__course", "group__teacher")
    enrollments = list(enrollments)
    accs = accs if accs is not None else accounts(enrollments, today)
    rows = []
    for e in enrollments:
        row = next((r for r in accs[e.id].rows if r["month"] == month), None)
        if row is None or (row["due"] <= 0 and row["paid"] <= 0):
            continue
        due, paid = row["due"], row["paid"]
        if due > 0 and paid >= due:
            status = "paid"
        elif paid > 0:
            status = "partial"
        else:
            status = "unpaid"
        rows.append({
            "enrollment": e, "student": e.student, "student_id": e.student_id,
            "course": e.group.course.name, "group": e.group.name, "group_id": e.group_id,
            "course_id": e.group.course_id, "phone": e.student.phone, "parent_phone": e.student.parent_phone,
            "due": due, "paid": paid, "left": max(due - paid, ZERO), "status": status,
            "extra": max(paid - due, ZERO),
        })
    rows.sort(key=lambda r: (-r["left"], r["student"].full_name.lower()))
    return rows


def totals(rows):
    t = {"due": sum((r["due"] for r in rows), ZERO), "paid": sum((min(r["paid"], r["due"]) for r in rows), ZERO),
         "left": sum((r["left"] for r in rows), ZERO), "paid_n": 0, "partial_n": 0, "unpaid_n": 0}
    for r in rows:
        t[r["status"] + "_n"] += 1
    t["percent"] = int(round(t["paid"] * 100 / t["due"])) if t["due"] > 0 else 0
    t["count"] = len(rows)
    return t


def received(start, end):
    """Kassaga haqiqatda tushgan pul [start, end) — bekor qilinmaganlar."""
    return Payment.objects.valid().filter(paid_at__date__gte=start, paid_at__date__lt=end).aggregate(s=Sum("amount"))["s"] or ZERO


def report_text(today):
    """Rahbarga kunlik Telegram xabari."""
    from .notifications import fmt_money
    month = month_start(today)
    rows = month_rows(month, today=today)
    t = totals(rows)
    day = received(today, today + timedelta(days=1))
    month_cash = received(month, add_months(month, 1))
    debtors = [r for r in rows if r["status"] != "paid"]
    lines = [f"📊 Zakovat — {today:%d.%m.%Y}", "",
             f"Bugun kassaga tushdi: {fmt_money(day)}",
             f"{month_label(month)} bo'yicha kassaga tushgan: {fmt_money(month_cash)}", "",
             f"Hisoblangan: {fmt_money(t['due'])}",
             f"To'langan: {fmt_money(t['paid'])} ({t['percent']}%)",
             f"Qarz: {fmt_money(t['left'])}", "",
             f"To'lagan: {t['paid_n']} · Qisman: {t['partial_n']} · To'lamagan: {t['unpaid_n']}"]
    if debtors:
        lines += ["", "Eng katta qarzlar:"]
        for r in debtors[:10]:
            lines.append(f"• {r['student'].full_name} ({r['course']}): {fmt_money(r['left'])}")
        if len(debtors) > 10:
            lines.append(f"… yana {len(debtors) - 10} ta. To'liq ro'yxat panelda: «To'lov holati».")
    return "\n".join(lines)


def monthly_report_text(month):
    """Rahbarga oylik moliyaviy xulosa (o'tgan oy uchun): tushum, xarajat, foyda, qarz, o'quvchilar harakati."""
    from .models import Expense, Enrollment
    from .notifications import fmt_money
    month = month_start(month)
    nxt = add_months(month, 1)
    rows = month_rows(month, today=nxt - timedelta(days=1))
    t = totals(rows)
    cash = received(month, nxt)
    spent = Expense.objects.filter(spent_on__gte=month, spent_on__lt=nxt).aggregate(s=Sum("amount"))["s"] or ZERO
    joined = Enrollment.objects.exclude(status=Enrollment.Status.CANCELLED).filter(
        billing_start_date__gte=month, billing_start_date__lt=nxt).count()
    left = Enrollment.objects.filter(left_at__gte=month, left_at__lt=nxt).count()
    debtors = [r for r in rows if r["status"] != "paid"]
    lines = [f"📅 Zakovat — {month_label(month)} yakuni", "",
             f"Kassaga tushdi: {fmt_money(cash)}",
             f"Xarajat: {fmt_money(spent)}",
             f"Sof natija: {fmt_money(cash - spent)}", "",
             f"Hisoblangan: {fmt_money(t['due'])}",
             f"To'langan: {fmt_money(t['paid'])} ({t['percent']}%)",
             f"Qarz qoldig'i: {fmt_money(t['left'])}", "",
             f"To'lagan: {t['paid_n']} · Qisman: {t['partial_n']} · To'lamagan: {t['unpaid_n']}",
             f"Yangi yozilish: {joined} · Chiqib ketgan: {left}"]
    if debtors:
        lines += ["", "Eng katta qarzlar:"]
        lines += [f"• {r['student'].full_name} ({r['course']}): {fmt_money(r['left'])}" for r in debtors[:10]]
    return "\n".join(lines)
