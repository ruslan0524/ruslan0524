"""Xodim parolini Telegram botning o'zida almashtirish (saytda alohida sahifa yo'q).

Bot yangi parolni ikki marta so'raydi va solishtiradi; parol yozilgan xabarlarni chatdan o'chiradi.
Birinchi kiritilgan parol ochiq matnda saqlanmaydi (faqat hash). Shaxs telefon raqami bilan bog'langan telegram_id orqali taniladi.
"""
import logging

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db.models import Q

from .auth_views import PANEL_ROLES
from .models import User

logger = logging.getLogger(__name__)

MESSAGES = {
    "password_too_short": "Parol kamida 8 ta belgidan iborat bo'lsin.",
    "password_too_common": "Bu parol juda oddiy, boshqasini tanlang.",
    "password_entirely_numeric": "Parol faqat raqamlardan iborat bo'lmasin.",
    "password_too_similar": "Parol ismingiz yoki loginingizga juda o'xshash.",
}


def staff_user(telegram_id):
    """Shu Telegram akkauntiga bog'langan faol xodim yoki None."""
    if not telegram_id:
        return None
    return (User.objects.filter(Q(role__in=PANEL_ROLES) | Q(is_superuser=True), is_active=True, telegram_id=telegram_id)
            .first())


def login_name(telegram_id):
    user = staff_user(telegram_id)
    return user.username if user else None


def password_errors(telegram_id, password):
    """Parol talablarga javob bermasa o'zbekcha sabablar ro'yxati."""
    user = staff_user(telegram_id)
    if user is None:
        return ["Parol faqat xodimlar uchun."]
    if len(password) > 128:
        return ["Parol juda uzun."]
    try:
        validate_password(password, user)
    except ValidationError as exc:
        return [MESSAGES.get(error.code, " ".join(error.messages)) for error in exc.error_list]
    return []


def change_password(telegram_id, password) -> bool:
    """Yangi parolni saqlaydi (eski sessiyalar bekor bo'ladi)."""
    user = staff_user(telegram_id)
    if user is None or password_errors(telegram_id, password):
        return False
    user.set_password(password)
    user.save(update_fields=["password"])
    logger.info("parol botda almashtirildi: user=%s", user.username)
    return True
