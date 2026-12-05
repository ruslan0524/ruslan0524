from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from core.models import Attendance, Enrollment, Payment, PaymentReminderLog, RegistrationRequest, Student

# Bu bog'liqliklar birlashtirishda ko'chiriladi yoki tozalanadi; boshqalari bo'lsa, to'xtaymiz
HANDLED_STUDENT = {"Enrollment", "RegistrationRequest", "PaymentReminderLog"}
HANDLED_ENROLLMENT = {"Payment", "Attendance", "EnrollmentPrice", "EnrollmentDiscount", "FinancialAdjustment",
                      "MonthlyCharge"}
# Bir xil guruhdagi takroriy yozilishda bular avtomatik birlashtirilmaydi (moliyaviy qaror — qo'lda)
MANUAL_IF_DUPLICATE = ("discounts", "adjustments", "closed_months")


class Command(BaseCommand):
    help = (
        "Takroriy o'quvchi profillarini birlashtiradi. Standart holatda faqat rejani ko'rsatadi. "
        "Bajarish uchun --apply qo'shing. Bir xil guruhdagi yozilishlarning to'lov va davomati asosiy yozilishga ko'chiriladi."
    )

    def add_arguments(self, parser):
        parser.add_argument("--keep", type=int, required=True, help="Saqlanadigan asosiy profil id")
        parser.add_argument("--drop", type=str, required=True, help="O'chiriladigan profil id lari: 5,7")
        parser.add_argument("--apply", action="store_true", help="Haqiqatan bajarish")

    def handle(self, *args, **options):
        keep_id = options["keep"]
        drop_ids = sorted({int(x) for x in options["drop"].split(",") if x.strip()})
        if keep_id in drop_ids:
            raise CommandError("Asosiy id o'chiriladiganlar ro'yxatida bo'lmasin.")
        keep = Student.objects.filter(pk=keep_id).first()
        if keep is None:
            raise CommandError(f"Asosiy profil topilmadi: id={keep_id}")
        drops = list(Student.objects.filter(pk__in=drop_ids))
        if len(drops) != len(drop_ids):
            raise CommandError("O'chiriladigan id lardan ba'zilari topilmadi.")

        unknown = []
        for rel in Student._meta.related_objects:
            if rel.related_model.__name__ in HANDLED_STUDENT:
                continue
            count = rel.related_model.objects.filter(**{f"{rel.field.name}__in": drop_ids}).count()
            if count:
                unknown.append(f"{rel.related_model.__name__}.{rel.field.name}: {count}")
        drop_enrollments = Enrollment.objects.filter(student_id__in=drop_ids)
        for rel in Enrollment._meta.related_objects:
            if rel.related_model.__name__ in HANDLED_ENROLLMENT:
                continue
            count = rel.related_model.objects.filter(**{f"{rel.field.name}__in": drop_enrollments}).count()
            if count:
                unknown.append(f"{rel.related_model.__name__}.{rel.field.name}: {count}")
        if unknown:
            raise CommandError("Qo'shimcha bog'liq yozuvlar bor, avtomatik birlashtirib bo'lmaydi: " + ", ".join(unknown))

        keep_map = {e.group_id: e for e in Enrollment.objects.filter(student=keep)}
        same_group = [e for e in drop_enrollments if e.group_id in keep_map]
        for e in same_group:
            busy = [name for name in MANUAL_IF_DUPLICATE if getattr(e, name).exists()]
            if busy:
                raise CommandError(f"Takroriy yozilish #{e.id} da chegirma/tuzatish/yopilgan oy bor ({', '.join(busy)}). "
                                   "Avval admin bilan qo'lda hal qiling.")

        self.stdout.write(f"Asosiy: id={keep.id} {keep.full_name!r} · {keep.phone}")
        self.stdout.write(f"O'chiriladi: {[(s.id, s.full_name, s.phone) for s in drops]}")
        self.stdout.write(f"Yozilishlar: {drop_enrollments.count()} ta, shulardan {len(same_group)} tasi bir xil guruhda "
                          "(to'lov va davomat asosiy yozilishga ko'chadi)")

        if not options["apply"]:
            self.stdout.write(self.style.WARNING("\nHech narsa o'zgartirilmadi. Bajarish uchun --apply qo'shing."))
            return

        with transaction.atomic():
            tg = keep.telegram_id or next((s.telegram_id for s in drops if s.telegram_id), None)
            for e in list(drop_enrollments):
                target = keep_map.get(e.group_id)
                if target is None:
                    e.student = keep
                    e.save(update_fields=["student"])
                    keep_map[e.group_id] = e
                    continue
                for att in list(Attendance.objects.filter(enrollment=e)):
                    if Attendance.objects.filter(enrollment=target, lesson_id=att.lesson_id).exists():
                        att.delete()  # asosiyda shu dars allaqachon belgilangan
                    else:
                        att.enrollment = target
                        att.save(update_fields=["enrollment"])
                Payment.objects.filter(enrollment=e).update(enrollment=target)
                e.price_history.all().delete()  # takroriy yozilishdagi narx surati; asosiy yozilishning narxi qoladi
                e.delete()
            RegistrationRequest.objects.filter(student_id__in=drop_ids).update(student=keep)
            PaymentReminderLog.objects.filter(student_id__in=drop_ids).delete()
            Student.objects.filter(pk__in=drop_ids).update(telegram_id=None)  # unikal ID to'qnashmasin
            if keep.telegram_id is None and tg:
                keep.telegram_id = tg
            if not keep.phone:
                keep.phone = next((s.phone for s in drops if s.phone), "")
            keep.save()
            Student.objects.filter(pk__in=drop_ids).delete()
        self.stdout.write(self.style.SUCCESS(f"Birlashtirildi: {len(drop_ids)} ta profil → id={keep.id}"))
