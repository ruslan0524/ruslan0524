"""Qarzdor o'quvchilarning ota-onalariga (yo'q bo'lsa o'zlariga) to'lov eslatmasi yuboradi, adminlarga xulosa beradi.

Server cron (har oyning 20-sanasi, soat 10:00):
    0 10 20 * * cd /root/zakovat && docker compose exec -T web python manage.py send_payment_reminders

Bir oyda bir o'quvchiga bir marta. Sinash: --dry-run. Qayta yuborish: --force.
"""
from django.core.management.base import BaseCommand
from django.utils import timezone

from core.models import User
from core.notifications import enqueue_telegram
from core.reminders import send_reminders


class Command(BaseCommand):
    help = "Qarzdorlarga oylik to'lov eslatmasi."

    def add_arguments(self, p):
        p.add_argument("--dry-run", action="store_true")
        p.add_argument("--force", action="store_true", help="Shu oyda yuborilganlarga ham qayta yuboradi.")

    def handle(self, *a, **o):
        today = timezone.localdate()
        r = send_reminders(today, once_per_month=not o["force"], dry_run=o["dry_run"])
        msg = f"Yuborildi: {len(r['sent'])}, oldin yuborilgan: {len(r['already'])}, Telegram ulanmagan: {len(r['no_telegram'])}"
        if r["sms"]:
            msg += f", SMS: {len(r['sms'])}"
        self.stdout.write(msg)
        if r["no_telegram"]:
            self.stdout.write("Telegram ulanmagan: " + ", ".join(r["no_telegram"]))
        if not o["dry_run"] and (r["sent"] or r["sms"] or r["no_telegram"]):
            text = f"🔔 Qarz eslatmalari — {today:%d.%m.%Y}\n{msg}"
            if r["no_telegram"]:
                text += "\n\nTelegram ulanmaganlar (qo'ng'iroq qiling):\n" + "\n".join(f"• {n}" for n in r["no_telegram"][:30])
            for u in User.objects.filter(role="admin", is_active=True, telegram_id__isnull=False):
                enqueue_telegram(u.telegram_id, text)
