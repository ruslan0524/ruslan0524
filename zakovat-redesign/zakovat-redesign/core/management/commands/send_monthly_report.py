"""Adminlarga o'tgan oy bo'yicha moliyaviy xulosa. Server cron: har oyning 1-sanasi 09:00 (Toshkent).

    0 9 1 * * cd /root/zakovat && docker compose exec -T web python manage.py send_monthly_report >> /var/log/zakovat-report.log 2>&1
Sinov: python manage.py send_monthly_report --dry-run   [--month 2026-10]
"""
import datetime

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from core.finance_overview import monthly_report_text
from core.ledger_dates import add_months, month_start
from core.models import User
from core.notifications import enqueue_telegram, recently_sent


class Command(BaseCommand):
    help = "Adminlarga o'tgan oy moliyaviy xulosasini yuboradi."

    def add_arguments(self, p):
        p.add_argument("--dry-run", action="store_true")
        p.add_argument("--force", action="store_true", help="Yaqinda yuborilgan bo'lsa ham qayta yuboradi")
        p.add_argument("--month", help="YYYY-MM (standart: o'tgan oy)")

    def handle(self, *a, **o):
        if o["month"]:
            try:
                month = datetime.datetime.strptime(o["month"], "%Y-%m").date()
            except ValueError:
                raise CommandError("Oy formati: YYYY-MM")
        else:
            month = add_months(month_start(timezone.localdate()), -1)
        text = monthly_report_text(month)
        admins = list(User.objects.filter(role="admin", is_active=True, telegram_id__isnull=False))
        if o["dry_run"]:
            self.stdout.write(text + f"\n\nQabul qiluvchilar: {[u.username for u in admins]}")
            return
        sent = 0
        for u in admins:
            if not o["force"] and recently_sent(u.telegram_id, text, hours=24 * 20):
                continue  # shu oy hisoboti yaqinda yuborilgan: takror ketmaydi
            enqueue_telegram(u.telegram_id, text)
            sent += 1
        self.stdout.write(f"Navbatga qo'yildi: {sent} ta admin.")
