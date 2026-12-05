import decimal

import django.core.validators
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('core', '0011_attendance_note'),
    ]

    operations = [
        migrations.AlterField(
            model_name='auditlog',
            name='action',
            field=models.CharField(choices=[('payment_cancel', "To'lov bekor qilindi"), ('payment_edit', "To'lov tahrirlandi"), ('student_archive', 'Talaba arxivlandi'), ('student_restore', 'Talaba arxivdan qaytarildi')], max_length=30, verbose_name='Amal'),
        ),
        migrations.CreateModel(
            name='PaymentRevision',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('edited_at', models.DateTimeField(auto_now_add=True, verbose_name='Tahrirlangan vaqt')),
                ('reason', models.CharField(max_length=200, verbose_name='Sabab')),
                ('old_amount', models.DecimalField(decimal_places=2, max_digits=12, verbose_name='Avvalgi summa')),
                ('old_method', models.CharField(max_length=20, verbose_name='Avvalgi usul')),
                ('old_note', models.CharField(blank=True, max_length=200, verbose_name='Avvalgi izoh')),
                ('edited_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='payment_revisions', to=settings.AUTH_USER_MODEL, verbose_name='Tahrirlagan xodim')),
                ('old_enrollment', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='+', to='core.enrollment', verbose_name='Avvalgi yozilish')),
                ('payment', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='revisions', to='core.payment', verbose_name="To'lov")),
            ],
            options={
                'verbose_name': "To'lov tahriri",
                'verbose_name_plural': "To'lov tahrirlari",
                'ordering': ['-edited_at'],
            },
        ),
        migrations.CreateModel(
            name='Test',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=150, verbose_name='Test nomi')),
                ('date', models.DateField(default=django.utils.timezone.localdate, verbose_name='Sana')),
                ('max_score', models.PositiveSmallIntegerField(default=100, validators=[django.core.validators.MinValueValidator(1)], verbose_name='Maksimal ball')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Yaratilgan vaqt')),
                ('group', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='tests', to='core.group', verbose_name='Guruh')),
            ],
            options={
                'verbose_name': 'Test',
                'verbose_name_plural': 'Testlar',
                'ordering': ['-date', '-id'],
            },
        ),
        migrations.CreateModel(
            name='TestResult',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('score', models.DecimalField(decimal_places=1, max_digits=5, validators=[django.core.validators.MinValueValidator(decimal.Decimal('0'))], verbose_name='Ball')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Yangilangan vaqt')),
                ('enrollment', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='test_results', to='core.enrollment', verbose_name='Yozilish')),
                ('recorded_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='recorded_test_results', to=settings.AUTH_USER_MODEL, verbose_name='Kiritgan xodim')),
                ('test', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='results', to='core.test', verbose_name='Test')),
            ],
            options={
                'verbose_name': 'Test natijasi',
                'verbose_name_plural': 'Test natijalari',
                'ordering': ['-test__date', '-test_id'],
                'constraints': [models.UniqueConstraint(fields=('test', 'enrollment'), name='unique_result_per_test')],
            },
        ),
    ]
