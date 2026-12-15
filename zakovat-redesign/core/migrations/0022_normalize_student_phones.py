from django.db import migrations


def _canonical(raw):
    digits = "".join(ch for ch in (raw or "") if ch.isdigit())
    if len(digits) == 9:
        digits = "998" + digits
    if 11 <= len(digits) <= 15:
        return "+" + digits
    return (raw or "").strip()


def normalize_phones(apps, schema_editor):
    Student = apps.get_model("core", "Student")
    for student in Student.objects.all():
        new = _canonical(student.phone)
        if new != student.phone:
            student.phone = new
            student.save(update_fields=["phone"])


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0021_group_price_source"),
    ]

    operations = [
        migrations.RunPython(normalize_phones, migrations.RunPython.noop),
    ]
