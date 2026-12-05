from decimal import Decimal

from django.db import migrations, models


def backfill_group_prices(apps, schema_editor):
    """Narxi 0 bo'lgan guruhlarga bir martalik narx: fan narxi / davomiylik (oylik). Keyin har guruh o'z narxiga ega bo'ladi."""
    Group = apps.get_model("core", "Group")
    for group in Group.objects.select_related("course").filter(price=0):
        duration = max(group.course.duration_months or 1, 1)
        group.price = (Decimal(group.course.price or 0) / duration).quantize(Decimal("1"))
        group.save(update_fields=["price"])


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0020_registration_groups_expenses"),
    ]

    operations = [
        migrations.RunPython(backfill_group_prices, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="course",
            name="price",
            field=models.DecimalField(
                "Narxi (so'm) — eskirgan", max_digits=12, decimal_places=2, default=0, blank=True,
                help_text="Endi hisobga olinmaydi. Pul summasi guruh narxidan hisoblanadi.",
            ),
        ),
    ]
