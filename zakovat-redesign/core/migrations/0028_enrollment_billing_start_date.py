# v78: «joined_at» maydoni «billing_start_date» deb nomlanadi. Bazadagi ustun O'ZGARMAYDI (db_column="joined_at"),
# shuning uchun bu migratsiya bazada hech qanday SQL bajarmaydi va v77.1 kodi shu bazada ishlay oladi.

import core.models
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0027_backfill_archived_left_at"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.RenameField(model_name="enrollment", old_name="joined_at", new_name="billing_start_date"),
                migrations.AlterField(
                    model_name="enrollment",
                    name="billing_start_date",
                    field=models.DateField(
                        db_column="joined_at",
                        default=core.models.first_of_current_month,
                        help_text="Moliyaviy hisob shu kundan boshlanadi. Ommaviy importda — oyning 1-kuni, "
                                  "keyin qo'shilganlarda — haqiqiy qo'shilgan kun.",
                        verbose_name="Hisob boshlanish sanasi",
                    ),
                ),
            ],
            database_operations=[],
        ),
    ]
