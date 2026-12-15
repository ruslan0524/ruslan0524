"""Qog'ozda to'liq yopilgan oyni tizimda ham yopish: shu oy bo'yicha qolgan qarzlar «Tuzatish» bilan nolga tushiriladi.

    manage.py close_paper_month --month 2026-11                      # reja: nechta yozilish, qancha summa (bazaga yozmaydi)
    manage.py close_paper_month --month 2026-11 --user admin --apply # bajarish

Kassaga soxta pul yozilmaydi: «Kassaga tushdi» va tushum hisobotlari o'zgarmaydi, faqat shu oyning qarzi yo'qoladi.
Qisman to'lagan o'quvchining faqat qolgan qismi yopiladi. Ortiqcha to'lov va boshqa oylarga tegilmaydi.
Takroriy ishga tushirish xavfsiz (qarz qolmagan yozilishlar o'tkazib yuboriladi). Har bir tuzatish Amallar jurnalida ko'rinadi.
Shundan keyin oyni muzlatish: manage.py close_months --until 2026-11 --apply
"""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from core.billing import engine, services
from core.ledger import month_label, month_start, parse_for_month
from core.models import Enrollment, User


class Command(BaseCommand):
    help = "Qog'ozda yopilgan oyning qarzlarini tizimda nolga tushiradi (standart — faqat reja)."

    def add_arguments(self, parser):
        parser.add_argument("--month", required=True, help="YYYY-MM, masalan 2026-11")
        parser.add_argument("--user", help="Admin foydalanuvchi nomi (--apply uchun majburiy)")
        parser.add_argument("--reason", default="", help="Sabab (standart: «<Oy> qog'ozda to'liq yopilgan»)")
        parser.add_argument("--apply", action="store_true", help="Haqiqatan yozish")

    def handle(self, *args, **opts):
        month = parse_for_month(opts["month"])
        today = timezone.localdate()
        if month is None:
            raise CommandError("--month YYYY-MM ko'rinishida bo'lishi kerak.")
        month = month_start(month)
        if month >= month_start(today):
            raise CommandError("Faqat o'tgan oyni yopish mumkin (joriy va kelgusi oy emas).")
        reason = opts["reason"].strip() or f"{month_label(month)} qog'ozda to'liq yopilgan"
        user = None
        if opts["apply"]:
            user = User.objects.filter(username=opts["user"] or "").first()
            if user is None:
                raise CommandError("--apply uchun mavjud admin kerak: --user <foydalanuvchi_nomi>.")

        qs = (Enrollment.objects.exclude(status=Enrollment.Status.CANCELLED)
              .select_related("student", "group__course").order_by("student__full_name"))
        todo, total = [], Decimal("0")
        accounts = engine.accounts(qs, today)
        for e in qs:
            row = next((r for r in accounts[e.id].rows if r["month"] == month), None)
            if row is None:
                continue
            left = row["due"] - row["paid"]
            if row["due"] > 0 and left > 0:
                todo.append((e, left))
                total += left

        self.stdout.write(f"{month_label(month)}: qarzi bor {len(todo)} ta yozilish, jami {total:,.0f} so'm".replace(",", " "))
        for e, left in todo[:10]:
            self.stdout.write(f"  {e.student.full_name} · {e.group.course.name} {e.group.name}: {left:,.0f}".replace(",", " "))
        if len(todo) > 10:
            self.stdout.write(f"  … yana {len(todo) - 10} ta")
        if not opts["apply"]:
            self.stdout.write("Bu faqat reja: bazaga hech narsa yozilmadi. Bajarish uchun --user <admin> --apply qo'shing.")
            return

        done = 0
        try:
            with transaction.atomic():  # biri xato bo'lsa hech narsa yozilmaydi
                for e, left in todo:
                    services.add_adjustment(e, month=month, amount=-left, user=user, reason=reason, today=today)
                    done += 1
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages)) from exc
        self.stdout.write(self.style.SUCCESS(f"Tayyor: {done} ta yozilish, {total:,.0f} so'm qarz yopildi.".replace(",", " ")))
