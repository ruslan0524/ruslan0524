"""Ustoz oyligini hisoblash (faqat o'qish; to'lov dashboard_salary da)."""
from decimal import Decimal

from django.db.models import Sum

from .ledger_dates import add_months, month_start
from .models import Group, Lesson, Payment, SalaryPayout, TeacherRate, User

ZERO = Decimal("0")


def calc(teacher, month):
    """{mode, rate, base, amount, lessons, income} — base: hisoblash asosi (tushum yoki darslar soni)."""
    month = month_start(month)
    end = add_months(month, 1)
    rate = TeacherRate.objects.filter(teacher=teacher).first()
    groups = Group.objects.filter(teacher=teacher)
    income = Payment.objects.valid().filter(enrollment__group__in=groups, paid_at__date__gte=month,
                                            paid_at__date__lt=end).aggregate(s=Sum("amount"))["s"] or ZERO
    lessons = Lesson.objects.filter(group__in=groups, date__gte=month, date__lt=end, status=Lesson.Status.HELD,
                                    attendance_submitted_at__isnull=False).count()
    out = {"rate": rate, "income": income, "lessons": lessons, "amount": ZERO}
    if rate:
        if rate.mode == TeacherRate.Mode.PERCENT:
            out["amount"] = (income * rate.rate / 100).quantize(Decimal("1"))
        elif rate.mode == TeacherRate.Mode.PER_LESSON:
            out["amount"] = (rate.rate * lessons).quantize(Decimal("1"))
        else:
            out["amount"] = rate.rate.quantize(Decimal("1"))
    return out


def rows(month, only=None):
    teachers = User.objects.filter(role__in=["teacher", "admin"], is_active=True, teaching_groups__isnull=False).distinct()
    if only is not None:
        teachers = teachers.filter(pk=only.pk)
    paid = {p.teacher_id: p for p in SalaryPayout.objects.filter(month=month_start(month))}
    out = []
    for t in teachers.order_by("first_name", "username"):
        r = calc(t, month)
        r.update({"teacher": t, "name": t.get_full_name() or t.username, "payout": paid.get(t.id)})
        out.append(r)
    return out
