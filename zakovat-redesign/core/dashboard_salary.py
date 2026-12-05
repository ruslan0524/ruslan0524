"""Ustozlar oyligi: admin hisoblaydi va to'laydi; ustoz faqat o'zini ko'radi."""
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from . import salary
from .dashboard import _can_use_panel
from .dashboard_forms import _is_finance
from .ledger_dates import add_months, month_label, month_start
from .models import Expense, SalaryPayout, TeacherRate, User


def _month(request):
    try:
        return month_start(request.GET.get("oy") or request.POST.get("oy") or timezone.localdate())
    except ValueError:
        return month_start(timezone.localdate())


@login_required
def salary_page(request):
    if not _can_use_panel(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")
    finance = _is_finance(request.user)
    month = _month(request)
    data = salary.rows(month, None if finance else request.user)
    return render(request, "dashboard/salary.html", {
        "rows": data, "finance": finance, "label": month_label(month), "month": month.strftime("%Y-%m"),
        "prev": add_months(month, -1).strftime("%Y-%m"), "next": add_months(month, 1).strftime("%Y-%m"),
        "total": sum((r["amount"] for r in data), Decimal("0")), "modes": TeacherRate.Mode.choices})


@login_required
def salary_rate(request, user_id):
    if request.method != "POST" or not _is_finance(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")
    teacher = get_object_or_404(User, pk=user_id)
    mode = request.POST.get("mode", "")
    try:
        value = Decimal((request.POST.get("rate") or "0").replace(" ", "").replace(",", "."))
    except InvalidOperation:
        value = None
    if mode not in {c for c, _ in TeacherRate.Mode.choices} or value is None or value < 0 or \
            (mode == "percent" and value > 100):
        messages.error(request, "Qiymat noto'g'ri (foiz 0–100 oralig'ida bo'lishi kerak).")
    else:
        TeacherRate.objects.update_or_create(teacher=teacher, defaults={"mode": mode, "rate": value})
        messages.success(request, "Oylik qoidasi saqlandi.")
    return redirect(f"/dashboard/oyliklar/?oy={_month(request):%Y-%m}")


@login_required
def salary_pay(request, user_id):
    """Oylikni to'langan deb belgilaydi va chiqimlarga yozadi (bir oy uchun bir marta)."""
    if request.method != "POST" or not _is_finance(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")
    teacher = get_object_or_404(User, pk=user_id)
    month = _month(request)
    r = salary.calc(teacher, month)
    if r["amount"] <= 0:
        messages.error(request, "Oylik summasi 0 — avval qoidani belgilang.")
    else:
        with transaction.atomic():
            if SalaryPayout.objects.filter(teacher=teacher, month=month).exists():
                messages.warning(request, "Bu oy oyligi allaqachon to'langan.")
            else:
                name = teacher.get_full_name() or teacher.username
                ex = Expense.objects.create(category=Expense.Category.SALARY, title=f"Oylik: {name} ({month:%m.%Y})",
                                            amount=r["amount"], spent_on=timezone.localdate(), recorded_by=request.user)
                SalaryPayout.objects.create(teacher=teacher, month=month, amount=r["amount"], expense=ex,
                                            paid_by=request.user)
                messages.success(request, f"{name}: oylik to'langan deb belgilandi va chiqimlarga yozildi.")
    return redirect(f"/dashboard/oyliklar/?oy={month:%Y-%m}")
