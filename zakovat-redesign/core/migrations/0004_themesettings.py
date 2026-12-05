import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0003_course_verbose_fan'),
    ]

    operations = [
        migrations.CreateModel(
            name='ThemeSettings',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('primary_color', models.CharField(validators=[django.core.validators.RegexValidator('^#[0-9a-fA-F]{6}$', "Rang #rrggbb ko'rinishida bo'lishi kerak, masalan #166534")], default='#166534', help_text='Tugmalar va sarlavhalar uchun, masalan #166534', max_length=7, verbose_name='Asosiy rang')),
                ('accent_color', models.CharField(validators=[django.core.validators.RegexValidator('^#[0-9a-fA-F]{6}$', "Rang #rrggbb ko'rinishida bo'lishi kerak, masalan #166534")], default='#16a34a', help_text='Havolalar va fokus uchun, masalan #16a34a', max_length=7, verbose_name="Urg'u rangi")),
                ('background_color', models.CharField(validators=[django.core.validators.RegexValidator('^#[0-9a-fA-F]{6}$', "Rang #rrggbb ko'rinishida bo'lishi kerak, masalan #166534")], default='#f4f7f5', help_text='Sahifa foni, masalan #f4f7f5', max_length=7, verbose_name='Fon rangi')),
            ],
            options={
                'verbose_name': 'Ranglar sozlamasi',
                'verbose_name_plural': 'Ranglar sozlamasi',
            },
        ),
    ]
