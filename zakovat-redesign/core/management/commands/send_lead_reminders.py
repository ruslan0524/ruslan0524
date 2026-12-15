"""Lidlar bo'yicha kunlik eslatma (sinov darsi va qayta aloqa). Server cron: har kuni 08:00 (Toshkent).

    0 8 * * * cd /root/zakovat && docker compose exec -T web python manage.py send_lead_reminders >> /var/log/zakovat-report.log 2>&1
Sinov: python manage.py send_lead_reminders --dry-run
"""
from django.core.management.base import BaseCommand

from core.lead_reminders import send_lead_reminders


class Command(BaseCommand):
    help = "Xodimlarga sinov darsi va qayta aloqa eslatmalarini yuboradi."

    def add_arguments(self, p):
        p.add_argument("--dry-run", action="store_true")

    def handle(self, *a, **o):
        r = send_lead_reminders(dry_run=o["dry_run"])
        self.stdout.write(f"Sinov darsi: {r['trial']}, qayta aloqa: {r['callback']}, xodimlar: {r['recipients']}")
        if o["dry_run"]:
            for uid, items in r["lines"].items():
                self.stdout.write(f"\n[xodim {uid}]\n" + "\n".join(items))
