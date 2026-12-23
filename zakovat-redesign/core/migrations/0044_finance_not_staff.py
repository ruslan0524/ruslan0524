from django.db import migrations


def clear_staff(apps, schema_editor):
    """v107: moliya xodimi Django admin'iga kirmaydi. Mavjud moliya xodimlaridan is_staff olib tashlanadi (superuser tegilmaydi)."""
    User = apps.get_model("core", "User")
    User.objects.filter(role="finance", is_superuser=False, is_staff=True).update(is_staff=False)


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0043_payment_dates"),
    ]

    operations = [
        migrations.RunPython(clear_staff, migrations.RunPython.noop),
    ]
