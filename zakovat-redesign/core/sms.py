"""SMS yuborish (zaxira kanal: Telegramga ulanmagan oilalar uchun). Provayder sozlanmasa hech narsa yuborilmaydi.

Hozircha Eskiz (notify.eskiz.uz). Kalitlar .env da: SMS_PROVIDER=eskiz, ESKIZ_EMAIL, ESKIZ_PASSWORD, SMS_SENDER.
Eslatma: Eskiz matn shablonlarini oldindan tasdiqlaydi; matn shablonga mos bo'lishi kerak (DEBT_TEXT).
"""
import json
import logging
import re
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from .models import SmsLog

logger = logging.getLogger(__name__)
BASE = "https://notify.eskiz.uz/api"
_token = {"value": None}

DEBT_TEXT = "Zakovat o'quv markazi: {name} uchun kutilayotgan to'lov {amount} so'm. Iltimos, to'lovni amalga oshiring."


def enabled() -> bool:
    return settings.SMS_PROVIDER == "eskiz" and bool(settings.ESKIZ_EMAIL and settings.ESKIZ_PASSWORD)


def normalize_phone(raw):
    """+998 90 123 45 67, 90 123-45-67, 998901234567 -> '998901234567'; noto'g'ri bo'lsa None."""
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 9:
        digits = "998" + digits
    return digits if len(digits) == 12 and digits.startswith("998") else None


def recently_sms(phone, text, hours=20) -> bool:
    return SmsLog.objects.filter(phone=phone, text=text, status=SmsLog.Status.SENT,
                                 created_at__gte=timezone.now() - timedelta(hours=hours)).exists()


def _post(path, fields, token=None):
    boundary = uuid.uuid4().hex
    body = b"".join(
        (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n").encode("utf-8")
        for k, v in fields.items()
    ) + f"--{boundary}--\r\n".encode()
    headers = {"Content-Type": f"multipart/form-data; boundary={boundary}"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(BASE + path, data=body, headers=headers)
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode("utf-8"))


def _login():
    data = _post("/auth/login", {"email": settings.ESKIZ_EMAIL, "password": settings.ESKIZ_PASSWORD})
    _token["value"] = (data.get("data") or {}).get("token")
    return _token["value"]


def send_sms(phone, text, student=None) -> bool:
    """Bitta SMS yuboradi va jurnalga yozadi. Istisno chiqarmaydi. Sozlanmagan yoki raqam noto'g'ri bo'lsa False."""
    number = normalize_phone(phone)
    if not enabled() or not number:
        return False
    if recently_sms(number, text):
        return False
    error = ""
    ok = False
    try:
        token = _token["value"] or _login()
        fields = {"mobile_phone": number, "message": text, "from": settings.SMS_SENDER}
        try:
            result = _post("/message/sms/send", fields, token)
        except urllib.error.HTTPError as exc:
            if exc.code != 401:
                raise
            result = _post("/message/sms/send", fields, _login())  # token eskirgan: bir marta qayta kirib urinamiz
        ok = str(result.get("status", "")).lower() in ("waiting", "success", "ok") or bool(result.get("id"))
        if not ok:
            error = str(result)[:200]
    except Exception as exc:  # tarmoq/provayder xatosi: ishni to'xtatmaymiz
        error = f"{type(exc).__name__}: {exc}"[:200]
        logger.warning("SMS yuborilmadi (%s)", number, exc_info=True)
    SmsLog.objects.create(phone=number, text=text, student=student,
                          status=SmsLog.Status.SENT if ok else SmsLog.Status.FAILED, error=error)
    return ok
