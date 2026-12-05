"""Chiqish sanasi noma'lum «chiqib ketgan» yozilishlar ro'yxati (faqat o'qiydi).

Bunday yozilishlarda ledger kurs oxirigacha har oy qarz hisoblaydi. Migratsiya 0027 faqat arxiv orqali
yopilganlarni tuzatadi; qolganlarining sanasini taxmin qilmaymiz — admin bilan birga belgilanadi
(Admin → Yozilishlar → «Chiqqan sana»).

    manage.py report_left_without_date
"""

from django.core.management.base import BaseCommand

from core.models import Enrollment


class Command(BaseCommand):
    help = "Chiqish sanasi yozilmagan «chiqib ketgan» yozilishlarni ko'rsatadi (bazaga yozmaydi)."

    def handle(self, *args, **options):
        rows = (Enrollment.objects.filter(status__in=["left", "completed"], left_at__isnull=True)
                .select_related("student", "group__course").order_by("student__full_name"))
        count = 0
        for e in rows:
            count += 1
            source = "arxiv (archived_at yo'q)" if e.left_by_archive else "qo'lda"
            self.stdout.write(
                f"#{e.id} | {e.student.full_name} | {e.group.course.name} · {e.group.name} | "
                f"holat {e.status} | qo'shilgan {(getattr(e, 'billing_start_date', None) or e.joined_at):%d.%m.%Y} | manba: {source} | hozirgi qarz: {e.debt:,.0f}".replace(",", " ")
            )
        if count:
            self.stdout.write(self.style.WARNING(f"Jami {count} ta. Har biriga chiqish sanasini birga belgilaymiz."))
        else:
            self.stdout.write(self.style.SUCCESS("Chiqish sanasi noma'lum yozilish yo'q."))
