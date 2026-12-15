from datetime import date
from decimal import Decimal

from django.test import TestCase

from core.models import Course, Enrollment, Group, Payment, Student, User


class AdminPolishTests(TestCase):
    def setUp(self):
        self.boss = User.objects.create_superuser(username="boss", email="", password="pass-123-xyz")
        teacher = User.objects.create_user(username="ustoz", password="pass-123-xyz", role="teacher")
        course = Course.objects.create(name="Ingliz", price=Decimal("1000000"))
        group = Group.objects.create(price=300000, course=course, name="G1", teacher=teacher, schedule="Du", start_date=date(2026, 1, 1))
        self.debtor = Enrollment.objects.create(student=Student.objects.create(full_name="Qarzdor", phone="+998901"), group=group)
        paid = Enrollment.objects.create(student=Student.objects.create(full_name="Tolagan", phone="+998902"), group=group)
        Payment.objects.create(enrollment=paid, amount=Decimal("1000000"))
        self.client.force_login(self.boss)

    def test_enrollment_list_renders_with_finance_columns(self):
        response = self.client.get("/admin/core/enrollment/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Qarz:")
        self.assertContains(response, "To&#x27;liq to&#x27;langan")

    def test_debtor_filter_returns_only_debtors(self):
        response = self.client.get("/admin/core/enrollment/?debt=debtor")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Qarzdor")
        self.assertNotContains(response, "Tolagan")

    def test_payment_list_renders(self):
        response = self.client.get("/admin/core/payment/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "1 000 000 so")

    def test_status_badges_render(self):
        response = self.client.get("/admin/core/enrollment/")
        self.assertContains(response, "zk-badge")


class AdminLocalizationTests(TestCase):
    def setUp(self):
        self.boss = User.objects.create_superuser(username="uz_boss", email="", password="pass-123-xyz")
        self.client.force_login(self.boss)

    def test_changelist_is_in_uzbek(self):
        response = self.client.get("/admin/core/enrollment/")
        self.assertContains(response, "tahrirlash uchun tanlang")
        self.assertContains(response, "Sonini ko'rsatish")
        self.assertNotContains(response, "Select ")
        self.assertNotContains(response, "Show counts")
