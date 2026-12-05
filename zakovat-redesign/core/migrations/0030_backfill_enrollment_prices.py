# v78: har bir yozilish uchun narx tarixining birinchi yozuvi — migratsiya kunidagi guruh narxi, hisob boshlangan
# oydan. Shundan keyin guruh narxi o'zgarsa, mavjud o'quvchilarning narxi o'zgarmaydi.
# Hech narsa o'chirilmaydi/o'zgartirilmaydi, faqat qo'shiladi. Qaytarish: faqat shu migratsiya qo'shgan qatorlar
# o'chiriladi (source="migration").

from django.db import migrations

BATCH = 500


def backfill(apps, schema_editor):
    Enrollment = apps.get_model("core", "Enrollment")
    EnrollmentPrice = apps.get_model("core", "EnrollmentPrice")
    have = set(EnrollmentPrice.objects.values_list("enrollment_id", flat=True))
    rows = []
    for e in Enrollment.objects.select_related("group").only("id", "billing_start_date", "group__price").iterator():
        if e.id in have or not e.group.price or e.group.price <= 0:
            continue
        rows.append(EnrollmentPrice(
            enrollment_id=e.id, monthly_price=e.group.price, effective_month=e.billing_start_date.replace(day=1),
            source="migration", reason="v78: migratsiya kunidagi guruh narxi"))
    EnrollmentPrice.objects.bulk_create(rows, batch_size=BATCH)


def unbackfill(apps, schema_editor):
    apps.get_model("core", "EnrollmentPrice").objects.filter(source="migration").delete()


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0029_v78_finance_history"),
    ]

    operations = [
        migrations.RunPython(backfill, unbackfill),
    ]
