"""O'tgan oylarni yopish (muzlatish): yopilgan oy summasi keyingi narx/chegirma/kod o'zgarishlarida o'zgarmaydi.

    manage.py close_months --previous            # reja: o'tgan oygacha nechta oy yopiladi (bazaga yozmaydi)
    manage.py close_months --previous --apply    # bajarish
    manage.py close_months --until 2026-11 --apply

Joriy va kelgusi oy yopilmaydi. Takroriy ishga tushirish xavfsiz (yopilgan oy qayta yozilmaydi).
v78 relizida: reliz oyidan keyingi oyning 1-kunida «--until <reliz oyi> --apply» — reliz oyi eski qoida bilan yopiladi.
"""

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from core.billing.services import close_months
from core.ledger import add_months, month_label, month_start, parse_for_month


class Command(BaseCommand):
    help = "O'tgan oylarni yopadi (standart — faqat reja)."

    def add_arguments(self, parser):
        parser.add_argument("--until", help="YYYY-MM — shu oy ham yopiladi")
        parser.add_argument("--previous", action="store_true", help="O'tgan oygacha")
        parser.add_argument("--apply", action="store_true", help="Haqiqatan yopish")

    def handle(self, *args, **opts):
        today = timezone.localdate()
        if opts["previous"]:
            until = add_months(month_start(today), -1)
        else:
            until = parse_for_month(opts["until"] or "")
            if until is None:
                raise CommandError("--until YYYY-MM yoki --previous kerak.")
        try:
            touched, months = close_months(until, apply=opts["apply"], today=today)
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages)) from exc
        verb = "yopildi" if opts["apply"] else "yopiladi (reja, bazaga yozilmadi)"
        self.stdout.write(f"{month_label(until)} gacha: {touched} ta yozilish, {months} ta oy {verb}.")
