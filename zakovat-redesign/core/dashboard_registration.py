"""Admin: kunlik kod, ro'yxatdan o'tish so'rovlarini tasdiqlash yoki rad etish."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import registration as reg
from .dashboard_forms import _is_admin
from .models import Group, RegistrationRequest


def _deny():
    return HttpResponseForbidden("Faqat administrator uchun.")


@login_required
def requests_page(request):
    if not _is_admin(request.user):
        return _deny()
    pending = RegistrationRequest.objects.filter(status=RegistrationRequest.Status.PENDING)
    return render(request, "dashboard/tasdiqlar.html", {
        "code": reg.today_code(),
        "pending": pending,
        "groups": Group.objects.filter(is_active=True).select_related("course").order_by("course__name", "name"),
        "recent": RegistrationRequest.objects.exclude(status=RegistrationRequest.Status.PENDING)[:10],
    })


@login_required
@require_POST
def approve_view(request, req_id):
    if not _is_admin(request.user):
        return _deny()
    req = get_object_or_404(RegistrationRequest, pk=req_id)
    group = None
    if request.POST.get("group"):
        group = get_object_or_404(Group, pk=request.POST["group"], is_active=True)
    student, error = reg.approve(req, request.user, extra_group=group)
    if error:
        messages.error(request, error)
    else:
        messages.success(request, f"{student.full_name} tasdiqlandi va bazaga qo'shildi.")
    return redirect("dashboard_requests")


@login_required
@require_POST
def reject_view(request, req_id):
    if not _is_admin(request.user):
        return _deny()
    req = get_object_or_404(RegistrationRequest, pk=req_id)
    if reg.reject(req, request.user):
        messages.success(request, f"{req.full_name} so'rovi rad etildi.")
    else:
        messages.error(request, "Bu so'rov allaqachon ko'rib chiqilgan.")
    return redirect("dashboard_requests")


@login_required
@require_POST
def regenerate_code_view(request):
    if not _is_admin(request.user):
        return _deny()
    code = reg.regenerate_today_code()
    messages.success(request, f"Bugungi yangi kod: {code.code}")
    return redirect("dashboard_requests")
