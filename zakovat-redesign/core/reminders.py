"""Qarzdorlarga Telegram eslatma: cron buyrug'i va panel tugmasi shu yerdan foydalanadi."""
from collections import defaultdict

from django.utils import timezone

from .billing.engine import attach_accounts
from .models import Enrollment, PaymentReminderLog
from . import online_pay, sms
from .notifications import enqueue_telegram, fmt_money


def debtors(today=None, student_ids=None):
    """{student: [enrollment, ...]} — qarzi bor faol yozilishlar (jami qarz bo'yicha)."""
    qs = Enrollment.objects.filter(status=Enrollment.Status.ACTIVE).select_related("student", "group__course")
    if student_ids is not None:
        qs = qs.filter(student_id__in=student_ids)
    by = defaultdict(list)
    for e in attach_accounts(qs.order_by("student__full_name"), today):
        if e.debt > 0:
            by[e.student].append(e)
    return by


def recipient(student):
    return student.parent_telegram_id or student.telegram_id


def build_text(student, items, today):
    lines = [f"• {e.group.course.name} · {e.group.name}: {fmt_money(e.debt)}" for e in items]
    total = sum((e.debt for e in items), 0)
    return (f"Assalomu alaykum! {student.full_name} uchun {today:%d.%m.%Y} holatiga kutilayotgan to'lov mavjud.\n\n"
            + "\n".join(lines) + f"\n\nJami kutilayotgan to'lov: {fmt_money(total)}\n\n"
            "Iltimos, to'lovni qulay vaqtda amalga oshiring. Savollar bo'lsa, markaz bilan bog'laning.")


def send_reminders(today=None, student_ids=None, once_per_month=True, dry_run=False):
    """Natija: {'sent': [...], 'sms': [...], 'no_telegram': [...], 'already': [...]} (o'quvchi ismlari).
    Telegram yo'q bo'lsa va SMS sozlangan bo'lsa SMS yuboriladi; hech biri bo'lmasa 'no_telegram' ro'yxatiga tushadi."""
    today = today or timezone.localdate()
    month = today.replace(day=1)
    out = {"sent": [], "sms": [], "no_telegram": [], "already": []}
    for student, items in debtors(today, student_ids).items():
        chat = recipient(student)
        phone = sms.normalize_phone(student.parent_phone) or sms.normalize_phone(student.phone)
        use_sms = not chat and phone and sms.enabled()
        if not chat and not use_sms:
            out["no_telegram"].append(student.full_name)
            continue
        if once_per_month and PaymentReminderLog.objects.filter(student=student, month=month).exists():
            out["already"].append(student.full_name)
            continue
        if use_sms:
            total = sum((e.debt for e in items), 0)
            text = sms.DEBT_TEXT.format(name=student.full_name, amount=f"{total:,.0f}".replace(",", " "))
            if dry_run:
                out["sms"].append(student.full_name)
            elif (log := sms.queue_sms(phone, text, student=student)) and log.status != log.Status.FAILED:
                PaymentReminderLog.objects.get_or_create(student=student, month=month)
                out["sms"].append(student.full_name)
            else:
                out["no_telegram"].append(student.full_name)
            continue
        if not dry_run:
            keyboard = online_pay.telegram_keyboard([o for o in (online_pay.pay_options(e) for e in items) if o])
            enqueue_telegram(chat, build_text(student, items, today), reply_markup=keyboard)
            PaymentReminderLog.objects.get_or_create(student=student, month=month)
        out["sent"].append(student.full_name)
    return out
