import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0007_payment_card'),
    ]

    operations = [
        migrations.AlterField(
            model_name='group',
            name='teacher',
            field=models.ForeignKey(
                limit_choices_to={'role__in': ['teacher', 'admin']},
                on_delete=django.db.models.deletion.PROTECT,
                related_name='teaching_groups',
                to=settings.AUTH_USER_MODEL,
                verbose_name="O'qituvchi",
            ),
        ),
    ]
