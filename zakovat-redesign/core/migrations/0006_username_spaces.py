import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0005_seed_subjects'),
    ]

    operations = [
        migrations.AlterField(
            model_name='user',
            name='username',
            field=models.CharField(
                error_messages={'unique': 'Bunday foydalanuvchi nomi allaqachon mavjud.'},
                help_text='Ism va familiya yoki login. Masalan: Maxmudov Ruslan',
                max_length=150,
                unique=True,
                validators=[django.core.validators.RegexValidator("^[\\w .@+'ʻʼ-]+$", "Foydalanuvchi nomida faqat harf, raqam, bo'shliq va @ . + - _ ' belgilari bo'lishi mumkin.")],
                verbose_name='Foydalanuvchi nomi',
            ),
        ),
    ]
