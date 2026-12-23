"""SMS yuborish (zaxira kanal: Telegramga ulanmagan oilalar uchun). Provayder sozlanmasa hech narsa yuborilmaydi.

Hozircha Eskiz (notify.eskiz.uz). Kalitlar .env da: SMS_PROVIDER=eskiz, ESKIZ_EMAIL, ESKIZ_PASSWORD, SMS_SENDER.
Token Django keshida (barcha gunicorn worker'lar uchun umumiy). SMS navbatga (SmsLog PENDING) qo'yiladi,
bot jarayoni deliver_queue() bilan yuboradi; request ichida sinxron yuborilmaydi.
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
from django.core.cache import cache
from django.utils import timezone

from .models import SmsLog

logger = logging.getLogger(__name__)
BASE = "https://notify.eskiz.uz/api"
TOKEN_CACHE_KEY = "zakovat:eskiz-token"
TOKEN_TTL = 12 * 3600          # Eskiz tokeni ~30 kun yashaydi; tez-tez yangilash zarar qilmaydi
MAX_ATTEMPTS = 5               # navbatdagi SMS shuncha urinishdan keyin FAILED
BACKOFF_MINUTES = (1, 5, 15, 60)  # urinishlar orasidagi kutish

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
    """Shu raqamga shu matn yaqinda yuborilgan yoki navbatda turgan bo'lsa True (dublikatdan himoya)."""
    return SmsLog.objects.filter(
        phone=phone, text=text, status__in=(SmsLog.Status.SENT, SmsLog.Status.PENDING),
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


def reset_token():
    cache.delete(TOKEN_CACHE_KEY)


def _login():
    data = _post("/auth/login", {"email": settings.ESKIZ_EMAIL, "password": settings.ESKIZ_PASSWORD})
    token = (data.get("data") or {}).get("token")
    if token:
        cache.set(TOKEN_CACHE_KEY, token, TOKEN_TTL)
    return token


def _get_token():
    return cache.get(TOKEN_CACHE_KEY) or _login()


def _deliver(number, text):
    """Provayderga bitta SMS jo'natadi: (ok, xato matni). Istisno chiqarmaydi. 401 bo'lsa tokenni yangilab bir marta qayta urinadi."""
    try:
        fields = {"mobile_phone": number, "message": text, "from": settings.SMS_SENDER}
        try:
            result = _post("/message/sms/send", fields, _get_token())
        except urllib.error.HTTPError as exc:
            if exc.code != 401:
                raise
            reset_token()
            result = _post("/message/sms/send", fields, _login())
        ok = str(result.get("status", "")).lower() in ("waiting", "success", "ok") or bool(result.get("id"))
        return ok, ("" if ok else str(result)[:200])
    except Exception as exc:  # tarmoq/provayder xatosi: ishni to'xtatmaymiz
        logger.warning("SMS yuborilmadi (%s): %s", number, type(exc).__name__)
        return False, f"{type(exc).__name__}: {exc}"[:200]


def queue_sms(phone, text, student=None):
    """SMS ni navbatga qo'yadi (PENDING). Sozlanmagan, raqam noto'g'ri yoki dublikat bo'lsa None. Test rejimida darhol yuboriladi."""
    number = normalize_phone(phone)
    if not enabled() or not number or recently_sms(number, text):
        return None
    log = SmsLog.objects.create(phone=number, text=text, student=student, status=SmsLog.Status.PENDING)
    if getattr(settings, "OUTBOX_INLINE", False):
        deliver_one(log)
        log.refresh_from_db()
    return log


def deliver_one(log, now=None) -> bool:
    """Navbatdagi bitta SMS ni yuboradi. Bir vaqtda ikki jarayon bir SMS ni yubormasligi uchun urinish raqami bilan band qilinadi."""
    now = now or timezone.now()
    claimed = SmsLog.objects.filter(pk=log.pk, status=SmsLog.Status.PENDING, attempts=log.attempts).update(attempts=log.attempts + 1)
    if not claimed:
        return False
    attempts = log.attempts + 1
    ok, error = _deliver(log.phone, log.text)
    if ok:
        SmsLog.objects.filter(pk=log.pk).update(status=SmsLog.Status.SENT, error="")
        return True
    if attempts >= MAX_ATTEMPTS:
        SmsLog.objects.filter(pk=log.pk).update(status=SmsLog.Status.FAILED, error=error)
        logger.error("SMS yuborilmadi, urinishlar tugadi (id=%s)", log.pk)
    else:
        delay = timedelta(minutes=BACKOFF_MINUTES[min(attempts, len(BACKOFF_MINUTES)) - 1])
        SmsLog.objects.filter(pk=log.pk).update(next_attempt_at=now + delay, error=error)
    return False


def deliver_queue(limit=20, now=None) -> int:
    """Vaqti kelgan navbatdagi SMS larni yuboradi (bot har necha soniyada chaqiradi). Yuborilganlar soni.
    SMS sozlanmagan bo'lsa hech narsa qilmaydi."""
    if not enabled():
        return 0
    now = now or timezone.now()
    due = list(SmsLog.objects.filter(status=SmsLog.Status.PENDING, next_attempt_at__lte=now).order_by("next_attempt_at", "id")[:limit])
    return sum(1 for log in due if deliver_one(log, now))


def send_sms(phone, text, student=None) -> bool:
    """Bitta SMS ni darhol (sinxron) yuboradi va jurnalga yozadi. Faqat qo'lda/bir martalik chaqiruvlar uchun; ommaviy yuborishda queue_sms."""
    number = normalize_phone(phone)
    if not enabled() or not number or recently_sms(number, text):
        return False
    ok, error = _deliver(number, text)
    SmsLog.objects.create(phone=number, text=text, student=student,
                          status=SmsLog.Status.SENT if ok else SmsLog.Status.FAILED, error=error,
                          attempts=1)
    return ok
