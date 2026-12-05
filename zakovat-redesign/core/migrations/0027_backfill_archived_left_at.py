"""v77.1: arxivlangan o'quvchilarga arxiv sanasidan keyin yangi oylik qarz yozilmasin.

v77 dan oldin arxivlash yozilishni «Chiqib ketgan» qilardi, lekin chiqish sanasini (left_at) yozmasdi.
Ledger esa left_at bo'lmasa, kurs oxirigacha har oy qarz hisoblardi.

Bu migratsiya FAQAT shunday qatorlarga tegadi:
    status = left  VA  left_by_archive = True  VA  left_at IS NULL  VA  o'quvchi archived_at bor
va ularga left_at = o'quvchi arxivlangan kun (Toshkent vaqti bilan) qo'yadi.
Arxiv oyi to'liq hisoblanadi (ledger qoidasi), undan keyingi oylar hisoblanmaydi.

Hech qanday qator o'chirilmaydi. Qo'lda «chiqib ketgan» qilingan, sanasi noma'lum yozilishlarga
tegilmaydi — ular `manage.py report_left_without_date` bilan ko'rib chiqiladi.

Orqaga qaytarish ataylab hech narsa qilmaydi (no-op): v77 kodi ham arxivlashda left_at yozadi, shuning uchun
"qaysi qatorni shu migratsiya to'ldirgan" ni ishonchli ajratib bo'lmaydi va to'g'ri sanalarni o'chirib yuborish xavfi bor.
To'ldirilgan left_at v77 kodi uchun ham to'g'ri ma'no beradi. To'liq qaytarish kerak bo'lsa — deploy oldidan olingan backup.
"""

from django.db import migrations
from django.utils import timezone


def _archive_date(student):
    return timezone.localtime(student.archived_at).date()


def forwards(apps, schema_editor):
    Enrollment = apps.get_model("core", "Enrollment")
    rows = (Enrollment.objects
            .filter(status="left", left_by_archive=True, left_at__isnull=True, student__archived_at__isnull=False)
            .select_related("student"))
    for enrollment in rows:
        Enrollment.objects.filter(pk=enrollment.pk, left_at__isnull=True).update(left_at=_archive_date(enrollment.student))


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0026_enrollment_cancel"),
    ]

    operations = [
        migrations.RunPython(forwards, migrations.RunPython.noop),
    ]
