"""Rahbar(lar)ga kunlik moliyaviy xulosa (Telegram). Server cron: har kuni 21:00.

    0 21 * * * cd /root/zakovat && docker compose exec -T web python manage.py send_finance_report >> /var/log/zakovat-report.log 2>&1
Sinov: python manage.py send_finance_report --dry-run   (yubormaydi, matnni ko'rsatadi)
"""
from django.core.management.base import BaseCommand
from django.utils import timezone

from core.finance_overview import report_text
from core.models import User
from core.notifications import enqueue_telegram


class Command(BaseCommand):
    help = "Adminlarga kunlik to'lov xulosasini yuboradi."

    def add_arguments(self, p):
        p.add_argument("--dry-run", action="store_true")

    def handle(self, *a, **o):
        text = report_text(timezone.localdate())
        admins = list(User.objects.filter(role="admin", is_active=True, telegram_id__isnull=False))
        if o["dry_run"]:
            self.stdout.write(text)
            self.stdout.write(f"\nQabul qiluvchilar: {[u.username for u in admins]}")
            return
        for u in admins:
            enqueue_telegram(u.telegram_id, text)
        self.stdout.write(f"Navbatga qo'yildi: {len(admins)} ta admin.")
