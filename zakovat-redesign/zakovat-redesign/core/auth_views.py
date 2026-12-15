"""Xodimlar (admin, moliya, ustoz) uchun kirish sahifasi: login + parol. Bot havolasi bilan kirish ham saqlanadi."""

import logging

from django.contrib.auth import login
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .models import User
from .ratelimit import client_ip, rate_limit

logger = logging.getLogger(__name__)
PANEL_ROLES = (User.Role.ADMIN, User.Role.FINANCE, User.Role.TEACHER)


class StaffLoginForm(AuthenticationForm):
    username = AuthenticationForm.base_fields["username"]

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not (user.is_superuser or user.role in PANEL_ROLES):
            raise self.get_invalid_login_error()


@never_cache
@require_http_methods(["GET", "POST"])
@rate_limit("staff_login", limit=15, window=60)
def staff_login(request):
    if request.user.is_authenticated:
        return redirect("/dashboard/")
    form = StaffLoginForm(request, data=request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            user = form.get_user()
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            logger.info("kirish: user=%s ip=%s", user.username, client_ip(request))
            nxt = request.GET.get("next", "")
            if not (nxt.startswith("/dashboard/") and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()})):
                nxt = "/dashboard/"
            return redirect(nxt)
        logger.warning("kirish rad etildi: username=%s ip=%s", request.POST.get("username", "")[:60], client_ip(request))
    return render(request, "dashboard/login.html", {"form": form})
