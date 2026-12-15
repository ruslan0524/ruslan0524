"""V76 Bosqich 1: mavjud ma'lumotlarni default tashkilot "Zakovat markazi" ga bog'lash.

Forward (ishga tushirish):
- Default tashkilot va "Asosiy filial" slug/nom bo'yicha get_or_create qilinadi (takror yaratilmaydi).
- organization IS NULL bo'lgan qatorlargagina tegiladi. Oldindan biriktirilgan tashkilotlar o'zgarmaydi.
- Group.branch faqat shu guruh default tashkilotga tegishli bo'lganda, default filialga biriktiriladi
  (boshqa tashkilot guruhiga begona filial biriktirilmaydi).
- Idempotent: ikki marta ishga tushirilsa, natija o'zgarmaydi.

Reverse (qaytarish):
- NO-OP. Hech qanday qator o'chirilmaydi va hech qanday FK o'zgartirilmaydi.
  Sabab: default tashkilotga bog'langan qatorlarni ajratish, keyinchalik qo'lda biriktirilgan
  bog'lanishlarni ham yo'qotib qo'yishi mumkin. Tashkilot/filial jadvallari 0023 reverse'da
  sxema bilan birga olib tashlanadi; biznes ma'lumotlari (Student, Group, Payment va h.k.) saqlanadi.
"""

from django.db import migrations

DEFAULT_SLUG = "zakovat"
DEFAULT_ORG_NAME = "Zakovat markazi"
DEFAULT_BRANCH_NAME = "Asosiy filial"
TENANT_MODELS = ["Student", "Course", "Group", "Expense", "RegistrationRequest", "DailyCode"]


def forwards(apps, schema_editor):
    Organization = apps.get_model("core", "Organization")
    Branch = apps.get_model("core", "Branch")
    org, _ = Organization.objects.get_or_create(slug=DEFAULT_SLUG, defaults={"name": DEFAULT_ORG_NAME})
    branch, _ = Branch.objects.get_or_create(organization=org, name=DEFAULT_BRANCH_NAME)
    for name in TENANT_MODELS:
        Model = apps.get_model("core", name)
        Model.objects.filter(organization__isnull=True).update(organization=org)
    Group = apps.get_model("core", "Group")
    # Faqat default tashkilotdagi guruhlarga default filial (boshqa tashkilot filialiga yo'q)
    Group.objects.filter(branch__isnull=True, organization=org).update(branch=branch)


def backwards(apps, schema_editor):
    # No-op: hech narsa o'chirilmaydi va FK lar o'zgarmaydi (docstring'ga qarang).
    return


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0023_enterprise_foundation_schema"),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
