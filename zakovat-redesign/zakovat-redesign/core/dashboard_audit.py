"""Amallar jurnali: kim, qachon, nimani o'zgartirdi (faqat admin; sahifalangan)."""
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import HttpResponseForbidden
from django.shortcuts import render

from .dashboard_forms import _is_admin
from .models import AuditLog, User


@login_required
def audit_page(request):
    if not _is_admin(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")
    qs = AuditLog.objects.select_related("user", "student")
    action = request.GET.get("amal", "")
    who = request.GET.get("xodim", "")
    if action in {c for c, _ in AuditLog.Action.choices}:
        qs = qs.filter(action=action)
    if who.isdigit():
        qs = qs.filter(user_id=int(who))
    page = Paginator(qs, 30).get_page(request.GET.get("sahifa"))
    q = "&".join(f"{k}={v}" for k, v in (("amal", action), ("xodim", who)) if v)
    return render(request, "dashboard/audit.html", {
        "page": page, "actions": AuditLog.Action.choices, "action": action, "who": who, "q": q,
        "staff": User.objects.filter(audit_entries__isnull=False).distinct()})
