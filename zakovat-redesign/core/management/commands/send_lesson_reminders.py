import re

from django.core.management.base import BaseCommand
from django.utils import timezone

from core.attendance_rules import parse_schedule
from core.models import Enrollment
from core.notifications import enqueue_telegram, recently_sent
from core.reminders import recipient

# Python weekday(): 0=Dushanba ... 6=Yakshanba; kodlar parse_schedule bilan bir xil
DAY_CODES = ["du", "se", "chor", "pay", "ju", "sha", "yak"]


class Command(BaseCommand):
    help = "Bugun dars bo'ladigan o'quvchilarga ertalabki eslatma yuboradi. Kuniga bir marta (cron) ishga tushiring."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Yubormasdan, ro'yxatni ko'rsatadi.")

    def handle(self, *args, **options):
        code = DAY_CODES[timezone.localdate().weekday()]
        count = 0
        enrollments = (Enrollment.objects.filter(status=Enrollment.Status.ACTIVE)
                       .select_related("student", "group__course"))
        for enrollment in enrollments:
            days = parse_schedule(enrollment.group.schedule)[0]
            student = enrollment.student
            chat = recipient(student)  # ota-ona Telegrami bo'lsa — unga, bo'lmasa o'quvchining o'ziga
            if code not in days or not chat:
                continue
            found = re.search(r"\d{1,2}:\d{2}", enrollment.group.schedule)
            time_text = found.group(0) if found else ""
            who = f"{student.full_name} uchun " if student.parent_telegram_id else ""
            text = (f"🌅 Assalomu alaykum! Bugun {who}soat {time_text} da «{enrollment.group.course.name} · "
                    f"{enrollment.group.name}» darsi bor. Sizni kutamiz!")
            if options["dry_run"]:
                self.stdout.write(f"{student.full_name}: {enrollment.group.name} {time_text}")
                count += 1
            elif recently_sent(chat, text):
                continue  # bugun allaqachon navbatga qo'yilgan: takror yuborilmaydi
            else:
                enqueue_telegram(chat, text)  # navbat: bot ishlamasa ham xabar yo'qolmaydi
                count += 1
        self.stdout.write(f"Dars eslatmalari: {count} ta")
