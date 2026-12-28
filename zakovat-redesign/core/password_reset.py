"""Xodim parolini Telegram bot orqali tiklash.

Bot (telefon raqami bilan bog'langan xodimga) bir martalik havola beradi, xodim yangi parolni shu sahifada o'zi qo'yadi.
Parol chatda hech qachon yuborilmaydi. Havola PASSWORD_RESET_TIMEOUT (10 daqiqa) ichida va parol bir marta
o'zgartirilguncha ishlaydi (Django default_token_generator).
"""
import logging

from django.conf import settings
from django.contrib.auth.forms import SetPasswordForm
from django.contrib.auth.tokens import default_token_generator
from django.db.models import Q
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .auth_views import PANEL_ROLES
from .models import User
from .ratelimit import client_ip, rate_limit

logger = logging.getLogger(__name__)


def _staff():
    return User.objects.filter(Q(role__in=PANEL_ROLES) | Q(is_superuser=True), is_active=True)


def reset_link(telegram_id):
    """(login, havola) — shu Telegram akkauntiga bog'langan xodim uchun; bo'lmasa yoki manzil sozlanmagan bo'lsa None."""
    base = settings.PORTAL_URL.split("/tg/")[0].split("/portal")[0].rstrip("/")
    user = _staff().filter(telegram_id=telegram_id).first() if telegram_id else None
    if user is None or not base:
        return None
    path = reverse("staff_set_password", args=[user.pk, default_token_generator.make_token(user)])
    return user.username, base + path


@never_cache
@require_http_methods(["GET", "POST"])
@rate_limit("password_reset", limit=20, window=300)
def set_password(request, user_id, token):
    user = _staff().filter(pk=user_id).first()
    if user is None or not default_token_generator.check_token(user, token):
        return render(request, "dashboard/set_password.html", {"invalid": True}, status=400)
    form = SetPasswordForm(user, request.POST or None)
    form.fields["new_password1"].label = "Yangi parol (kamida 8 belgi)"
    form.fields["new_password2"].label = "Yangi parolni takrorlang"
    for field in form.fields.values():
        field.help_text = ""
        field.widget.attrs.update({"class": "zk-input w-full", "autocomplete": "new-password"})
    if request.method == "POST" and form.is_valid():
        form.save()  # eski sessiyalar ham bekor bo'ladi
        logger.info("parol tiklandi: user=%s ip=%s", user.username, client_ip(request))
        return redirect(reverse("staff_login") + "?yangilandi=1")
    return render(request, "dashboard/set_password.html", {"form": form, "login_name": user.username})
