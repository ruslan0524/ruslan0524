from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0036_lead_crm"),
    ]

    operations = [
        migrations.CreateModel(
            name="SmsLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("phone", models.CharField(max_length=20, verbose_name="Telefon")),
                ("text", models.TextField(verbose_name="Matn")),
                ("status", models.CharField(choices=[("sent", "Yuborildi"), ("failed", "Yuborilmadi")], db_index=True, max_length=10, verbose_name="Holat")),
                ("error", models.CharField(blank=True, max_length=200, verbose_name="Xato")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Vaqt")),
                ("student", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="sms_log", to="core.student")),
            ],
            options={"verbose_name": "SMS", "verbose_name_plural": "SMS jurnali", "ordering": ["-created_at"]},
        ),
    ]
