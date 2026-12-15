import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0006_username_spaces'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='themesettings',
            options={'verbose_name': 'Sozlamalar', 'verbose_name_plural': 'Sozlamalar'},
        ),
        migrations.AddField(
            model_name='themesettings',
            name='payment_card',
            field=models.CharField(blank=True, help_text='Markaz qabul qiladigan karta, masalan 8600 1234 5678 9012', max_length=19, validators=[django.core.validators.RegexValidator('^\\d{4}( ?\\d{4}){3}$', "Karta raqami 16 ta raqam bo'lishi kerak, masalan 8600 1234 5678 9012")], verbose_name="To'lov kartasi raqami"),
        ),
        migrations.AddField(
            model_name='themesettings',
            name='card_holder',
            field=models.CharField(blank=True, max_length=100, verbose_name='Karta egasi'),
        ),
    ]
