"""Payme / Click webhook'lari uchun umumiy mantiq: tranzaksiyani bajarish (Payment yaratish) va bekor qilish.

Hamma amallar atomik; bir tranzaksiya uchun Payment faqat bir marta yaratiladi (OnlineTransaction.payment — OneToOne).
Hech qachon kalit (secret) logga yozilmaydi.
"""
import logging
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from .models import AuditLog, Enrollment, OnlineTransaction, Payment

logger = logging.getLogger("zakovat.online_pay")


def find_enrollment(raw):
    """Yozilish raqami (matn yoki son) -> faol Enrollment yoki None."""
    try:
        pk = int(str(raw).strip())
    except (TypeError, ValueError):
        return None
    return Enrollment.objects.filter(pk=pk, status=Enrollment.Status.ACTIVE).select_related("student", "group").first()


def perform(tx_id):
    """created -> performed: Payment yaratadi. Allaqachon bajarilgan bo'lsa hech narsa qilmaydi. Yangilangan tranzaksiyani qaytaradi."""
    with transaction.atomic():
        tx = OnlineTransaction.objects.select_for_update().select_related("enrollment__student").get(pk=tx_id)
        if tx.state != OnlineTransaction.State.CREATED or tx.payment_id:
            return tx
        label = tx.get_provider_display()
        now = timezone.now()
        payment = Payment.objects.create(
            enrollment=tx.enrollment, amount=tx.amount, method=Payment.Method.TRANSFER, paid_at=now, recorded_by=None,
            note=f"{label} #{tx.external_id}"[:200],
        )
        tx.payment, tx.state, tx.performed_at = payment, OnlineTransaction.State.PERFORMED, now
        tx.save(update_fields=["payment", "state", "performed_at"])
        AuditLog.objects.create(action=AuditLog.Action.ONLINE_PAYMENT, payment=payment, student=tx.enrollment.student,
                                enrollment=tx.enrollment, reason=f"{label} orqali {tx.amount:,.0f} so'm"[:200])
    logger.info("%s: to'lov qabul qilindi tx=%s payment=%s", tx.provider, tx.pk, tx.payment_id)
    return tx


def cancel(tx_id, reason_code):
    """created -> cancelled yoki performed -> cancelled (Payment o'chirilmaydi, bekor deb belgilanadi). Allaqachon bekor bo'lsa o'zgarmaydi."""
    with transaction.atomic():
        tx = OnlineTransaction.objects.select_for_update().select_related("payment").get(pk=tx_id)
        if tx.state == OnlineTransaction.State.CANCELLED:
            return tx
        if tx.state == OnlineTransaction.State.PERFORMED and tx.payment and not tx.payment.is_cancelled:
            tx.payment.cancel(None, f"{tx.get_provider_display()} bekor qildi (sabab {reason_code})")
        tx.state, tx.cancelled_at, tx.reason = OnlineTransaction.State.CANCELLED, timezone.now(), reason_code
        tx.save(update_fields=["state", "cancelled_at", "reason"])
    logger.info("%s: tranzaksiya bekor tx=%s reason=%s", tx.provider, tx.pk, reason_code)
    return tx


def to_decimal(value):
    try:
        return Decimal(str(value))
    except Exception:
        return None
