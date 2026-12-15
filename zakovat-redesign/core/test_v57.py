from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from core.ledger import enrollment_ledger, month_start
from core.models import Course, Enrollment, Group, Payment, Student, User


class GroupPriceTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="v57_admin", password="x-pass-123", role="admin")
        self.teacher = User.objects.create_user(username="v57_ustoz", password="x-pass-123", role="teacher")
        self.course = Course.objects.create(name="Kimyo", price=Decimal("900000"), duration_months=3)
        self.client.force_login(self.admin)

    def test_create_form_shows_and_saves_price(self):
        page = self.client.get("/dashboard/guruh/qoshish/")
        self.assertContains(page, "Guruh narxi (so&#x27;m / oy)")
        self.client.post("/dashboard/guruh/qoshish/", {
            "course": self.course.id, "name": "K1", "teacher": self.teacher.id,
            "schedule": "Du-Chor 18:00", "start_date": "2026-11-01", "price": "350000",
        })
        self.assertEqual(Group.objects.get(name="K1").price, Decimal("350000"))

    def test_edit_form_shows_price(self):
        g = Group.objects.create(course=self.course, name="K2", teacher=self.teacher,
                                 schedule="Se 18:00", start_date=date(2026, 1, 1), price=Decimal("300000"))
        self.assertContains(self.client.get(f"/dashboard/guruh/{g.id}/tahrirlash/"), "Guruh narxi")

    def test_monthly_due_is_group_price(self):
        g = Group.objects.create(course=self.course, name="K3", teacher=self.teacher,
                                 schedule="Se 18:00", start_date=date(2026, 1, 1), price=Decimal("350000"))
        st = Student.objects.create(full_name="Narxli Talaba", phone="+998900000951")
        e = Enrollment.objects.create(student=st, group=g)
        self.assertEqual(enrollment_ledger(e)[0]["due"], Decimal("350000"))


class NoFalseDebtFreeTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="v57_adm2", password="x-pass-123", role="admin")
        t = User.objects.create_user(username="v57_t3", password="x-pass-123", role="teacher")
        course = Course.objects.create(name="Tarix", price=Decimal("300000"), duration_months=3)
        g = Group.objects.create(course=course, name="T1", teacher=t, schedule="Du 18:00",
                                 start_date=date(2026, 1, 1), price=Decimal("300000"))
        self.student = Student.objects.create(full_name="Yangi Oy Talaba", phone="+998900000961")
        self.e = Enrollment.objects.create(student=self.student, group=g)
        self.cur = month_start(timezone.localdate())
        self.client.force_login(self.admin)

    def test_unpaid_current_month_is_debt_not_debt_free(self):
        self.assertEqual(enrollment_ledger(self.e)[0]["status"], "debt")
        html = self.client.get("/dashboard/oquvchilar/").content.decode()
        self.assertIn("ring-2 ring-white bg-rose-500", html)
        self.assertNotIn("Qarzsiz", html)

    def test_payment_makes_month_paid_and_debt_free(self):
        Payment.objects.create(enrollment=self.e, amount=Decimal("300000"), for_month=self.cur)
        self.assertEqual(enrollment_ledger(self.e)[0]["status"], "paid")
        html = self.client.get("/dashboard/oquvchilar/").content.decode()
        self.assertIn("ring-2 ring-white bg-emerald-500", html)
        self.assertIn("Qarzsiz", html)
