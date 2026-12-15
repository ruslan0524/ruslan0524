"""O'quvchi moliyasi: narx, chegirma va tuzatish (faqat admin). Barcha qoidalar core.billing.services da."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from .billing import services
from .ledger import parse_for_month
from .models import Enrollment, EnrollmentDiscount


def _admin(user) -> bool:
    return user.is_superuser or getattr(user, "role", "") == "admin"


def _run(request, enrollment, action, ok_text):
    if not _admin(request.user):
        return HttpResponseForbidden("Faqat admin uchun.")
    try:
        action()
    except ValidationError as exc:
        messages.error(request, " ".join(exc.messages))
    else:
        messages.success(request, ok_text)
    return redirect("dashboard_student_profile", student_id=enrollment.student_id)


def _month(request, name, required=True):
    value = parse_for_month(request.POST.get(name, ""))
    if value is None and required:
        raise ValidationError("Oyni tanlang.")
    return value


@login_required
@require_POST
def price_change(request, enrollment_id):
    e = get_object_or_404(Enrollment, pk=enrollment_id)
    return _run(request, e, lambda: services.change_price(
        e, request.POST.get("price"), _month(request, "month"), request.user, request.POST.get("reason", "")),
        "Narx o'zgartirildi (o'tgan oylar o'zgarmadi).")


@login_required
@require_POST
def discount_add(request, enrollment_id):
    e = get_object_or_404(Enrollment, pk=enrollment_id)
    return _run(request, e, lambda: services.give_discount(
        e, kind=request.POST.get("kind"), value=request.POST.get("value"), start_month=_month(request, "start"),
        months=request.POST.get("months"), user=request.user, reason=request.POST.get("reason", "")),
        "Chegirma qo'shildi (o'tgan oylar uchun tuzatish avtomatik yozildi).")


@login_required
@require_POST
def discount_stop(request, discount_id):
    d = get_object_or_404(EnrollmentDiscount.objects.select_related("enrollment"), pk=discount_id)
    return _run(request, d.enrollment, lambda: services.stop_discount(d, request.user, request.POST.get("reason", "")),
                "Chegirma joriy oydan to'xtatildi.")


@login_required
@require_POST
def adjustment_add(request, enrollment_id):
    e = get_object_or_404(Enrollment, pk=enrollment_id)
    return _run(request, e, lambda: services.add_adjustment(
        e, month=_month(request, "month"), amount=request.POST.get("amount"), user=request.user,
        reason=request.POST.get("reason", "")), "Tuzatish yozildi.")
