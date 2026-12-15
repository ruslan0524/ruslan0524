from decimal import Decimal

from django.db import migrations

# Boshlang'ich fanlar ro'yxati. Mavjud fanlar (nomi bo'yicha) o'zgartirilmaydi,
# faqat yo'qlari qo'shiladi. Narxlarni admin yoki "Fanlar" bo'limidan keyin belgilang.
SUBJECTS = [
    "Matematika",
    "Fizika",
    "Kimyo",
    "Biologiya",
    "Ona tili",
    "Ingliz tili",
    "Tarix",
    "Huquq",
    "Mental arifmetika",
    "Nemis tili",
]


def seed_subjects(apps, schema_editor):
    Course = apps.get_model("core", "Course")
    for name in SUBJECTS:
        if not Course.objects.filter(name__iexact=name).exists():
            Course.objects.create(
                name=name,
                description="",
                price=Decimal("0"),
                duration_months=3,
                is_active=True,
            )


def unseed_subjects(apps, schema_editor):
    # Xavfsizlik uchun fanlarni o'chirmaymiz: ular guruh va yozuvlar bilan bog'langan bo'lishi mumkin.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0004_themesettings'),
    ]

    operations = [
        migrations.RunPython(seed_subjects, unseed_subjects),
    ]
