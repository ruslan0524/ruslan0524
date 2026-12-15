"""V76 Bosqich 1: Organization/Branch/TelegramAuthNonce jadvallari, organization FK (nullable), Payment musbat summa cheklovi.

Bu migratsiya faqat sxemani o'zgartiradi. Mavjud qatorlarga tegmaydi (FK NULL bo'lib qoladi).
Payment cheklovidan oldin nol yoki manfiy summali to'lovlar borligi tekshiriladi; bo'lsa, migratsiya to'xtaydi
va hech narsa o'zgarmaydi (transaction ichida).
"""

import django.db.models.deletion
from django.db import migrations, models


def precheck_payment_amounts(apps, schema_editor):
    Payment = apps.get_model("core", "Payment")
    bad = Payment.objects.filter(amount__lte=0).values_list("id", flat=True)[:20]
    bad = list(bad)
    if bad:
        raise RuntimeError(
            "Migratsiya to'xtatildi: summasi 0 yoki manfiy bo'lgan to'lovlar bor "
            f"(id: {bad}). Avval ularni qo'lda tuzating, so'ng qayta ishga tushiring."
        )


class Migration(migrations.Migration):
    atomic = True

    dependencies = [
        ("core", "0022_normalize_student_phones"),
    ]

    operations = [
        migrations.CreateModel(
            name="Organization",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=150, verbose_name="Nomi")),
                ("slug", models.SlugField(max_length=60, unique=True, verbose_name="Qisqa nom")),
                ("is_active", models.BooleanField(default=True, verbose_name="Faol")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"verbose_name": "Tashkilot", "verbose_name_plural": "Tashkilotlar", "ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="Branch",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=150, verbose_name="Filial nomi")),
                ("address", models.CharField(blank=True, max_length=255, verbose_name="Manzil")),
                ("is_active", models.BooleanField(default=True, verbose_name="Faol")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "organization",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="branches",
                        to="core.organization",
                        verbose_name="Tashkilot",
                    ),
                ),
            ],
            options={
                "verbose_name": "Filial",
                "verbose_name_plural": "Filiallar",
                "ordering": ["name"],
                "constraints": [
                    models.UniqueConstraint(fields=("organization", "name"), name="unique_branch_name_per_org"),
                ],
            },
        ),
        migrations.CreateModel(
            name="TelegramAuthNonce",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("hash_key", models.CharField(max_length=64, unique=True)),
                ("used_at", models.DateTimeField(auto_now_add=True, db_index=True)),
            ],
        ),
        migrations.AddField(
            model_name="student",
            name="organization",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                                    to="core.organization", verbose_name="Tashkilot"),
        ),
        migrations.AddField(
            model_name="course",
            name="organization",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                                    to="core.organization", verbose_name="Tashkilot"),
        ),
        migrations.AddField(
            model_name="group",
            name="organization",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                                    to="core.organization", verbose_name="Tashkilot"),
        ),
        migrations.AddField(
            model_name="group",
            name="branch",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                                    to="core.branch", verbose_name="Filial"),
        ),
        migrations.AddField(
            model_name="expense",
            name="organization",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                                    to="core.organization", verbose_name="Tashkilot"),
        ),
        migrations.AddField(
            model_name="registrationrequest",
            name="organization",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                                    to="core.organization", verbose_name="Tashkilot"),
        ),
        migrations.AddField(
            model_name="dailycode",
            name="organization",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT,
                                    to="core.organization", verbose_name="Tashkilot"),
        ),
        migrations.RunPython(precheck_payment_amounts, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="payment",
            constraint=models.CheckConstraint(condition=models.Q(("amount__gt", 0)), name="payment_amount_positive"),
        ),
    ]
