from django.conf import settings
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('core', '0013_user_subject'),
    ]

    operations = [
        migrations.AddField(
            model_name='attendance',
            name='absence_reason',
            field=models.CharField(blank=True, choices=[('sick', "Tobim yo'q"), ('family', 'Oilaviy sabab'), ('other', 'Boshqa sabab')], max_length=20, verbose_name='Kelmaslik sababi (ota-ona)'),
        ),
        migrations.AddField(
            model_name='attendance',
            name='absence_reason_text',
            field=models.CharField(blank=True, max_length=200, verbose_name='Sabab matni'),
        ),
        migrations.AddField(
            model_name='attendance',
            name='absence_reason_at',
            field=models.DateTimeField(blank=True, null=True, verbose_name='Sabab yuborilgan'),
        ),
        migrations.AddField(
            model_name='attendance',
            name='parent_notified_at',
            field=models.DateTimeField(blank=True, null=True, verbose_name='Ota-onaga xabar yuborilgan'),
        ),
        migrations.CreateModel(
            name='Notification',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('message', models.TextField(verbose_name='Matn')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Yaratilgan')),
                ('is_read', models.BooleanField(default=False, verbose_name="O'qilgan")),
                ('attendance', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='notifications', to='core.attendance', verbose_name='Davomat')),
                ('recipient', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='notifications', to=settings.AUTH_USER_MODEL, verbose_name='Qabul qiluvchi')),
            ],
            options={
                'verbose_name': 'Bildirishnoma',
                'verbose_name_plural': 'Bildirishnomalar',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='PaymentReminderLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('month', models.DateField(verbose_name='Oy (1-kuni)')),
                ('sent_at', models.DateTimeField(auto_now_add=True, verbose_name='Yuborilgan')),
                ('student', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='payment_reminders', to='core.student', verbose_name='Talaba')),
            ],
            options={
                'verbose_name': "To'lov eslatmasi",
                'verbose_name_plural': "To'lov eslatmalari",
                'constraints': [models.UniqueConstraint(fields=('student', 'month'), name='unique_payment_reminder_per_month')],
            },
        ),
    ]
