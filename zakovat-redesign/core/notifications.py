"""Telegram xabarlari: ota-onaga kelmaslik xabari, sabab qabul qilish va xodimlarga bildirishnoma.

Bu modul aiogram'ga bog'liq emas: bot ham, Django view ham, management command ham shu yerni ishlatadi.
Telegram API ga oddiy HTTP so'rov (urllib) yuboriladi, shuning uchun qo'shimcha paket kerak emas.
"""

import json
import logging
import urllib.request
from datetime import timedelta

from django.conf import settings
from django.db.models import Q
from django.utils import timezone

from .models import Attendance, Notification, OutboxMessage, User

logger = logging.getLogger(__name__)
API_URL = "https://api.telegram.org/bot{token}/{method}"


def send_telegram(chat_id, text, reply_markup=None) -> bool:
    """Xabar yuboradi. Muvaffaqiyatli bo'lsa True. Xato bo'lsa jurnalga yozadi, istisno chiqarmaydi."""
    token = settings.BOT_TOKEN
    if not token or not chat_id:
        return False
    payload = {"chat_id": int(chat_id), "text": text}
    if reply_markup is not None:
        payload["reply_markup"] = reply_markup
    request = urllib.request.Request(
        API_URL.format(token=token, method="sendMessage"),
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            body = json.loads(response.read().decode("utf-8"))
        return bool(body.get("ok"))
    except Exception:  # tarmoq yoki Telegram xatosi: davomat saqlanishi kerak, shuning uchun yutamiz
        logger.warning("Telegram xabari yuborilmadi (chat_id=%s)", chat_id, exc_info=True)
        return False


# Qayta urinish oraliqlari (daqiqa): 1, 5, 15, 60, 180; undan keyin xabar «yuborilmadi» deb belgilanadi.
OUTBOX_BACKOFF_MINUTES = (1, 5, 15, 60, 180)
OUTBOX_MAX_ATTEMPTS = len(OUTBOX_BACKOFF_MINUTES) + 1


def recently_sent(chat_id, text, hours=20) -> bool:
    """Shu chatga aynan shu matn oxirgi `hours` soatda navbatga qo'yilganmi (cron ikki marta ishlasa takror ketmasligi uchun)."""
    return OutboxMessage.objects.filter(chat_id=int(chat_id), text=text,
                                        created_at__gte=timezone.now() - timedelta(hours=hours)).exists()


def enqueue_telegram(chat_id, text, reply_markup=None):
    """Xabarni navbatga qo'yadi (veb so'rov Telegram'ni kutmaydi). Test rejimida (OUTBOX_INLINE) darhol yuboriladi."""
    if not chat_id:
        return None
    message = OutboxMessage.objects.create(chat_id=int(chat_id), text=text, reply_markup=reply_markup)
    if getattr(settings, "OUTBOX_INLINE", False):
        deliver_message(message)
    return message


def deliver_message(message, now=None) -> bool:
    """Bitta xabarni yuboradi; muvaffaqiyatsiz bo'lsa keyingi urinish vaqtini belgilaydi. Bir vaqtda ikki marta yuborilmaydi."""
    now = now or timezone.now()
    claimed = OutboxMessage.objects.filter(pk=message.pk, status=OutboxMessage.Status.PENDING,
                                           attempts=message.attempts).update(attempts=message.attempts + 1)
    if not claimed:
        return False
    attempts = message.attempts + 1
    ok = send_telegram(message.chat_id, message.text, reply_markup=message.reply_markup)
    if ok:
        OutboxMessage.objects.filter(pk=message.pk).update(status=OutboxMessage.Status.SENT, sent_at=timezone.now())
        return True
    if attempts >= OUTBOX_MAX_ATTEMPTS:
        OutboxMessage.objects.filter(pk=message.pk).update(status=OutboxMessage.Status.FAILED)
        logger.error("Telegram xabari yuborilmadi, urinishlar tugadi (chat_id=%s, id=%s)", message.chat_id, message.pk)
    else:
        delay = timedelta(minutes=OUTBOX_BACKOFF_MINUTES[attempts - 1])
        OutboxMessage.objects.filter(pk=message.pk).update(next_attempt_at=now + delay)
    return False


def deliver_outbox(limit=25, now=None) -> int:
    """Navbatdagi vaqti kelgan xabarlarni yuboradi. Bot jarayoni har bir necha soniyada chaqiradi. Yuborilganlar soni."""
    now = now or timezone.now()
    due = list(OutboxMessage.objects.filter(status=OutboxMessage.Status.PENDING, next_attempt_at__lte=now)
               .order_by("next_attempt_at", "id")[:limit])
    return sum(1 for message in due if deliver_message(message, now))


def fmt_money(value) -> str:
    return f"{value:,.0f}".replace(",", " ") + " so'm"


def absence_text(attendance) -> str:
    """Ota-onaga yuboriladigan matn. Matn talab qilingan shaklda qat'iy saqlanadi."""
    student = attendance.enrollment.student
    group = attendance.enrollment.group
    return (
        f"Assalomu alaykum! Farzandingiz {student.full_name} bugun "
        f"{group.course.name} · {group.name} darsga kelmadi ❌. "
        "Iltimos, sababini belgilang:"
    )


def absence_keyboard(attendance_id: int) -> dict:
    return {
        "inline_keyboard": [
            [{"text": "🤒 Kasal", "callback_data": f"ab:{attendance_id}:sick"}],
            [{"text": "🚗 Oilaviy", "callback_data": f"ab:{attendance_id}:family"}],
            [{"text": "✍️ Boshqa", "callback_data": f"ab:{attendance_id}:other"}],
        ]
    }


def notify_absent_parents(lesson) -> int:
    """Darsdagi «Kelmadi» belgilangan, ota-onasi hali xabar olmagan talabalarga xabar yuboradi."""
    pending = (
        Attendance.objects.filter(
            lesson=lesson, status=Attendance.Status.ABSENT, parent_notified_at__isnull=True,
            enrollment__student__parent_telegram_id__isnull=False,
        )
        .select_related("enrollment__student", "enrollment__group__course")
    )
    queued = 0
    for attendance in pending:
        chat_id = attendance.enrollment.student.parent_telegram_id
        # Belgi navbatga qo'yilganda o'rnatiladi: ikki marta xabar ketmaydi, yuborish/qayta urinish navbat zimmasida
        attendance.parent_notified_at = timezone.now()
        attendance.save(update_fields=["parent_notified_at"])
        enqueue_telegram(chat_id, absence_text(attendance), reply_markup=absence_keyboard(attendance.id))
        queued += 1
    return queued


def absence_for_telegram(attendance_id: int, telegram_id: int):
    """Faqat shu talabaning ota-onasi (yoki talabaning o'zi) javob bera oladi."""
    attendance = (
        Attendance.objects.select_related("enrollment__student", "enrollment__group__course", "lesson")
        .filter(pk=attendance_id).first()
    )
    if attendance is None:
        return None
    student = attendance.enrollment.student
    if telegram_id in (student.parent_telegram_id, student.telegram_id):
        return attendance
    return None


def _staff_for(attendance) -> list:
    """Xabarnoma oladiganlar: shu guruh ustozi va barcha admin(lar)."""
    group = attendance.enrollment.group
    users = User.objects.filter(Q(role=User.Role.ADMIN) | Q(is_superuser=True) | Q(pk=group.teacher_id))
    return list(users.distinct())


def record_absence_reason(attendance_id: int, code: str, text: str = "") -> Attendance:
    """Sababni bazaga yozadi va ustoz/adminga bildirishnoma yaratadi (ichki + Telegram)."""
    attendance = Attendance.objects.select_related(
        "enrollment__student", "enrollment__group__course", "enrollment__group__teacher", "lesson",
    ).get(pk=attendance_id)
    attendance.absence_reason = code
    attendance.absence_reason_text = text.strip()[:200] if code == Attendance.AbsenceReason.OTHER else ""
    attendance.absence_reason_at = timezone.now()
    attendance.save(update_fields=["absence_reason", "absence_reason_text", "absence_reason_at"])

    student = attendance.enrollment.student
    group = attendance.enrollment.group
    reason = Attendance.AbsenceReason(code).label
    if attendance.absence_reason_text:
        reason += f": {attendance.absence_reason_text}"
    message = (
        f"Kelmaslik sababi: {student.full_name} · {group.course.name} · {group.name} "
        f"({attendance.lesson.date:%d.%m.%Y}) — {reason}"
    )
    for user in _staff_for(attendance):
        Notification.objects.create(recipient=user, attendance=attendance, message=message)
        if user.telegram_id:
            send_telegram(user.telegram_id, f"🔔 {message}")
    return attendance


def reason_reply_text(attendance) -> str:
    label = attendance.get_absence_reason_display()
    if attendance.absence_reason == Attendance.AbsenceReason.OTHER and attendance.absence_reason_text:
        label += f": {attendance.absence_reason_text}"
    return f"✅ Rahmat! Sabab saqlandi: {label}"


def notify_absent_one(attendance) -> bool:
    """Bitta «Kelmadi» belgisi uchun ota-onaga darhol xabar (bot va veb uchun umumiy). Bir marta yuboriladi."""
    if attendance.status != Attendance.Status.ABSENT or attendance.parent_notified_at:
        return False
    student = attendance.enrollment.student
    if not student.parent_telegram_id:
        return False
    attendance.parent_notified_at = timezone.now()
    attendance.save(update_fields=["parent_notified_at"])
    enqueue_telegram(student.parent_telegram_id, absence_text(attendance), reply_markup=absence_keyboard(attendance.id))
    return True
