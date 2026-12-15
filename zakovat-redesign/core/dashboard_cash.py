"""Kassa nazorati: kunlik to'lovlar, shubhali holatlar va kunni yopish (naqd pulni sanash bilan solishtirish)."""
from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import cash_control
from .dashboard_forms import _deny, _is_finance
from .models import CashClose


def _day(raw):
    today = timezone.localdate()
    try:
        d = date.fromisoformat((raw or "").strip())
    except ValueError:
        return today
    return min(d, today)


@login_required
def cash_page(request):
    if not _is_finance(request.user):
        return _deny()
    day = _day(request.GET.get("kun"))
    s = cash_control.day_summary(day)
    recent = list(CashClose.objects.select_related("closed_by")[:10])
    unclosed = []   # oxirgi 7 kun ichida to'lov kiritilgan, lekin yopilmagan kunlar
    from .models import Payment
    today = timezone.localdate()
    closed_days = set(CashClose.objects.filter(day__gte=today - timedelta(days=7)).values_list("day", flat=True))
    for d in sorted({timezone.localtime(t).date() for t in
                     Payment.objects.valid().filter(paid_at__date__gte=today - timedelta(days=7)).values_list("paid_at", flat=True)}):
        if d not in closed_days and d != today:
            unclosed.append(d)
    s.update({"prev_day": day - timedelta(days=1), "next_day": day + timedelta(days=1) if day < today else None,
              "is_today": day == today, "recent": recent, "unclosed": unclosed})
    return render(request, "dashboard/cash.html", s)


@login_required
@require_POST
def cash_close(request):
    if not _is_finance(request.user):
        return _deny()
    day = _day(request.POST.get("kun"))
    try:
        close = cash_control.close_day(day, request.user, request.POST.get("counted_cash", ""), request.POST.get("note", ""))
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
    else:
        diff = close.difference
        if diff == 0:
            messages.success(request, f"{day:%d.%m.%Y} kassasi yopildi: naqd pul mos keldi.")
        else:
            word = "ortiqcha" if diff > 0 else "kam"
            messages.warning(request, f"{day:%d.%m.%Y} kassasi yopildi. Naqd pul {abs(diff):,.0f} so'm {word}.".replace(",", " "))
    return redirect(f"{reverse('dashboard_cash')}?kun={day.isoformat()}")


@login_required
@require_POST
def month_close(request):
    """Oy hisobini yopish (narxlarni muzlatish): faqat administrator, faqat o'tgan oy."""
    from .billing import services
    from .dashboard_forms import _is_admin
    from .ledger import parse_for_month
    if not _is_admin(request.user):
        return _deny()
    month = parse_for_month(request.POST.get("oy", ""))
    back = f"{reverse('dashboard_report')}?oy={month.strftime('%Y-%m')}" if month else reverse("dashboard_report")
    if month is None:
        messages.error(request, "Oyni tanlang.")
        return redirect(back)
    try:
        touched, months = services.close_months(month, user=request.user, apply=True)
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
    else:
        messages.success(request, f"{touched} ta yozilish uchun {months} oy yopildi." if months else "Yopiladigan ochiq oy qolmagan.")
    return redirect(back)
