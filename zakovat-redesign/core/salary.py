"""Ustoz oyligini hisoblash (faqat o'qish; to'lov dashboard_salary da)."""
from decimal import Decimal

from django.db.models import Sum

from .ledger_dates import add_months, month_start
from .models import Expense, Group, Lesson, Payment, SalaryPayout, TeacherRate, User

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


def pending(month, *, deduct_manual=True):
    """Oy uchun hisoblangan, lekin hali to'lanmagan oyliklar (sof foydani baholash uchun).

    Ikki marta sanalmasligi uchun:
      • «To'langan deb belgilangan» (SalaryPayout bor) ustozlar kirmaydi: ularning summasi allaqachon chiqim (Expense) bo'lib yozilgan;
      • «Chiqimlar»ga qo'lda «O'qituvchilar oyligi» turida kiritilgan (SalaryPayout bilan bog'lanmagan) summa shu oy uchun
        kutilayotgan oylikdan ayriladi (deduct_manual=True).
    Qaytaradi: {"total": ayirilgandan keyingi kutilayotgan summa, "gross": ayirishdan oldin, "deducted": ayirilgani, "count": ustozlar soni}.
    """
    month = month_start(month)
    end = add_months(month, 1)
    unpaid = [r for r in rows(month) if r["payout"] is None and r["amount"] > 0]
    gross = sum((r["amount"] for r in unpaid), ZERO)
    deducted = ZERO
    if deduct_manual and gross:
        linked = SalaryPayout.objects.filter(expense__isnull=False).values("expense_id")
        manual = (Expense.objects.filter(category=Expense.Category.SALARY, spent_on__gte=month, spent_on__lt=end)
                  .exclude(pk__in=linked).aggregate(s=Sum("amount"))["s"] or ZERO)
        deducted = min(gross, manual)
    return {"total": gross - deducted, "gross": gross, "deducted": deducted, "count": len(unpaid)}
