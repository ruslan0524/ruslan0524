"""v44: aqlli to'lov qo'shish — qidiruv, guruh narxi, bir nechta guruhga to'lov."""

from decimal import Decimal

from django.urls import reverse

from core.models import Course, Enrollment, Group, Payment, Student, User
from core.test_v38 import V38Base


class SmartPaymentTests(V38Base):
    def setUp(self):
        super().setUp()
        german = Course.objects.create(name="Nemis tili", price=Decimal("300000"))
        teacher2 = User.objects.create_user(username="de_v44", password="pass-123-xyz", role="teacher", subject=german)
        self.group_de = Group.objects.create(price=300000, course=german, name="A1", teacher=teacher2,
                                             schedule="Se-Pa 10:00", start_date="2026-11-01")
        self.enrollment_de = Enrollment.objects.create(student=self.student, group=self.group_de)

    def test_search_by_name_and_phone(self):
        self.client.force_login(self.admin)
        by_name = self.client.get(reverse("payment_search"), {"q": "Ali Val"}).json()["results"]
        self.assertEqual([r["name"] for r in by_name], ["Ali Valiyev"])
        by_phone = self.client.get(reverse("payment_search"), {"q": "901111111"}).json()["results"]
        self.assertEqual(by_phone[0]["id"], self.student.id)

    def test_archived_student_is_found_and_marked(self):
        from django.utils import timezone
        self.student.archived_at = timezone.now()
        self.student.save(update_fields=["archived_at"])
        self.client.force_login(self.admin)
        found = self.client.get(reverse("payment_search"), {"q": "Ali"}).json()["results"]
        self.assertEqual([(r["id"], r["archived"]) for r in found], [(self.student.id, True)])

    def test_groups_return_price_and_balance(self):
        self.client.force_login(self.admin)
        data = self.client.get(reverse("payment_student_groups", args=[self.student.id])).json()["groups"]
        self.assertEqual(len(data), 2)
        by_course = {g["course"]: g for g in data}
        self.assertEqual(by_course["Ingliz tili"]["price"], 400000)
        self.assertEqual(by_course["Nemis tili"]["price"], 300000)
        self.assertEqual(by_course["Nemis tili"]["balance"], 300000)

    def test_pay_two_groups_creates_two_payments(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("dashboard_payment"), {
            "student_id": self.student.id,
            "enrollment": [self.enrollment.id, self.enrollment_de.id],
            f"amount_{self.enrollment.id}": "400 000",
            f"amount_{self.enrollment_de.id}": "300000",
            "method": "cash",
            "note": "",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Payment.objects.count(), 2)
        self.assertEqual(sum(p.amount for p in Payment.objects.all()), Decimal("700000"))
        self.assertTrue(all(p.recorded_by_id == self.admin.id for p in Payment.objects.all()))

    def test_rejects_zero_amount_and_creates_nothing(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("dashboard_payment"), {
            "student_id": self.student.id,
            "enrollment": [self.enrollment.id],
            f"amount_{self.enrollment.id}": "0",
            "method": "cash",
        })
        self.assertFalse(Payment.objects.exists())

    def test_rejects_group_of_another_student(self):
        other = Student.objects.create(full_name="Boshqa Talaba", phone="+998903333333")
        other_enr = Enrollment.objects.create(student=other, group=self.group_de)
        self.client.force_login(self.admin)
        self.client.post(reverse("dashboard_payment"), {
            "student_id": self.student.id,
            "enrollment": [other_enr.id],
            f"amount_{other_enr.id}": "300000",
            "method": "cash",
        })
        self.assertFalse(Payment.objects.exists())

    def test_page_renders_for_finance(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("dashboard_payment"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Jami summa")
        self.assertContains(response, "zk-glass")
