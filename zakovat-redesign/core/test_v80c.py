"""To'lov qabul qilishda chegirma, arxivdagi o'quvchini topish."""
from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.models import Course, Enrollment, EnrollmentDiscount, Group, Payment, Student, User


class PaymentWithDiscountTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("pd_admin", password="x", role="admin", is_staff=True)
        self.fin = User.objects.create_user("pd_fin", password="x", role="finance", is_staff=True)
        teacher = User.objects.create_user("pd_t", password="x", role="teacher")
        course = Course.objects.create(name="Nemis", price=Decimal("300000"))
        self.group = Group.objects.create(course=course, name="A1", teacher=teacher, price=300000,
                                          schedule="Du-Chor 18:00", start_date=timezone.localdate().replace(day=1))
        self.student = Student.objects.create(full_name="Ali Valiyev", phone="+998901112233")
        self.enr = Enrollment.objects.create(student=self.student, group=self.group)
        self.month = timezone.localdate().strftime("%Y-%m")

    def _post(self, **extra):
        data = {"student_id": self.student.id, "method": Payment.Method.values[0], "for_month": self.month,
                "enrollment": [self.enr.id], f"amount_{self.enr.id}": "250000"}
        data.update(extra)
        return self.client.post(reverse("dashboard_payment"), data)

    def test_admin_gives_discount_while_taking_payment(self):
        self.client.force_login(self.admin)
        self._post(**{f"discount_{self.enr.id}": "50000", f"discount_kind_{self.enr.id}": "fixed",
                      f"discount_months_{self.enr.id}": "1"})
        self.assertEqual(Payment.objects.count(), 1)
        self.assertEqual(EnrollmentDiscount.objects.filter(enrollment=self.enr).count(), 1)
        self.enr.refresh_from_db()
        self.assertEqual(self.enr.account.debt, Decimal("0"))   # 300 000 − 50 000 chegirma = 250 000 to'langan

    def test_finance_cannot_give_discount_and_nothing_is_saved(self):
        self.client.force_login(self.fin)
        self._post(**{f"discount_{self.enr.id}": "50000"})
        self.assertEqual(Payment.objects.count(), 0)
        self.assertEqual(EnrollmentDiscount.objects.count(), 0)

    def test_bad_discount_rolls_back_the_payment(self):
        self.client.force_login(self.admin)
        self._post(**{f"discount_{self.enr.id}": "150", f"discount_kind_{self.enr.id}": "percent"})
        self.assertEqual(Payment.objects.count(), 0)
        self.assertEqual(EnrollmentDiscount.objects.count(), 0)

    def test_payment_without_discount_still_works_for_finance(self):
        self.client.force_login(self.fin)
        self._post()
        self.assertEqual(Payment.objects.count(), 1)

    def test_discount_field_is_offered_to_admin_only(self):
        self.client.force_login(self.admin)
        self.assertIn("CAN_DISCOUNT = true", self.client.get(reverse("dashboard_payment")).content.decode())
        self.client.force_login(self.fin)
        self.assertIn("CAN_DISCOUNT = false", self.client.get(reverse("dashboard_payment")).content.decode())


class PaymentSearchTests(TestCase):
    def setUp(self):
        self.fin = User.objects.create_user("ps_fin", password="x", role="finance", is_staff=True)
        self.client.force_login(self.fin)

    def test_archived_student_is_found_and_marked(self):
        s = Student.objects.create(full_name="Arxiv Bola", phone="+998900001122")
        s.archived_at = timezone.now()
        s.save()
        data = self.client.get(reverse("payment_search"), {"q": "arxiv"}).json()["results"]
        self.assertEqual([r["name"] for r in data], ["Arxiv Bola"])
        self.assertTrue(data[0]["archived"])

    def test_more_than_eight_matches_are_returned(self):
        for i in range(12):
            Student.objects.create(full_name=f"Karimov Ali{i}", phone=f"+99890000{i:04d}")
        data = self.client.get(reverse("payment_search"), {"q": "karimov"}).json()["results"]
        self.assertEqual(len(data), 12)
