"""Telegram Mini App foydalanuvchisini tekshirish.

Telegram ilova ochilganda initData yuboradi. U imzolangan bo'ladi, shuning uchun
foydalanuvchi o'zini boshqa odam sifatida ko'rsata olmaydi.
Hujjat: https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app
"""

import hashlib
import hmac
import json
import time
from datetime import timedelta
from urllib.parse import parse_qsl

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import TelegramAuthNonce

MAX_AGE_SECONDS = 24 * 60 * 60
FUTURE_SKEW_SECONDS = 5 * 60  # soat farqi uchun ruxsat etilgan chegara


def verify_init_data(init_data: str, bot_token: str | None = None, now: int | None = None) -> dict | None:
    """To'g'ri imzolangan va muddati o'tmagan bo'lsa, Telegram foydalanuvchisini qaytaradi."""
    token = bot_token if bot_token is not None else settings.BOT_TOKEN
    if not init_data or not token:
        return None

    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        return None

    data_check_string = "\n".join(f"{key}={value}" for key, value in sorted(pairs.items()))
    secret_key = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    expected_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_hash, received_hash):
        return None

    try:
        auth_date = int(pairs.get("auth_date", "0"))
    except ValueError:
        return None
    current_time = now if now is not None else int(time.time())
    if current_time - auth_date > MAX_AGE_SECONDS:
        return None
    if auth_date > current_time + FUTURE_SKEW_SECONDS:  # kelajakdagi sana — soxta yoki noto'g'ri
        return None

    try:
        user = json.loads(pairs.get("user", "{}"))
    except json.JSONDecodeError:
        return None
    return user if isinstance(user, dict) and "id" in user else None


def consume_init_data(init_data: str) -> bool:
    """Shu initData hali ishlatilmagan bo'lsa True va uni belgilaydi. Ikkinchi marta — False (replay)."""
    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    key = pairs.get("hash", "")
    if not key:
        return False
    # Eski yozuvlarni tozalaymiz (imzo 24 soatdan keyin baribir yaroqsiz)
    TelegramAuthNonce.objects.filter(used_at__lt=timezone.now() - timedelta(days=2)).delete()
    try:
        with transaction.atomic():
            TelegramAuthNonce.objects.create(hash_key=key)
    except IntegrityError:
        return False
    return True
