from collections import defaultdict

from django.core.management.base import BaseCommand

from core.models import Payment, Student
from core.names import normalize_username
from core.phones import phone_key


class Command(BaseCommand):
    help = (
        "O'quvchi profillarining takrorlarini topadi (F.I.Sh. yoki telefon bo'yicha). "
        "Hech narsani o'zgartirmaydi; har guruh uchun merge_students buyrug'ini tavsiya qiladi."
    )

    def describe(self, s):
        groups = ", ".join(s.enrollments.values_list("group__name", flat=True)) or "guruhsiz"
        payments = Payment.objects.filter(enrollment__student=s).count()
        return f"id={s.id} {s.full_name!r} {s.phone} [{groups}] to'lovlar={payments}"

    def report(self, title, buckets):
        found = False
        for key, students in buckets.items():
            if len(students) < 2:
                continue
            found = True
            self.stdout.write(self.style.WARNING(f"\n{title}: {key}"))
            for s in students:
                self.stdout.write(f"  {self.describe(s)}")
            # Asosiy: ko'proq yozilish, keyin ko'proq to'lov, keyin eng kichik id
            keep = max(students, key=lambda s: (s.enrollments.count(),
                                                Payment.objects.filter(enrollment__student=s).count(), -s.id))
            drops = ",".join(str(s.id) for s in students if s.id != keep.id)
            self.stdout.write(self.style.SUCCESS(
                f"  → python manage.py merge_students --keep {keep.id} --drop {drops}"))
        return found

    def handle(self, *args, **options):
        students = list(Student.objects.all().order_by("id"))
        by_name, by_phone = defaultdict(list), defaultdict(list)
        for s in students:
            by_name[normalize_username(s.full_name)].append(s)
            key = phone_key(s.phone)
            if key:
                by_phone[key].append(s)
        a = self.report("Bir xil F.I.Sh.", by_name)
        b = self.report("Bir xil telefon", by_phone)
        if not a and not b:
            self.stdout.write(self.style.SUCCESS("Takroriy o'quvchi profillari topilmadi."))
