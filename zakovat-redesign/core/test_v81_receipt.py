from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core.models import Course, Enrollment, Group, OutboxMessage, Payment, Student, User


class ReceiptTests(TestCase):
    def setUp(self):
        self.fin = User.objects.create_user("rc_fin", password="x", role="finance", is_staff=True, first_name="Dilnoza")
        self.teacher = User.objects.create_user("rc_t", password="x", role="teacher")
        course = Course.objects.create(name="Kimyo", price=Decimal("250000"))
        group = Group.objects.create(course=course, name="K1", teacher=self.teacher, price=250000, schedule="Du 10:00",
                                     start_date=timezone.localdate().replace(day=1))
        self.student = Student.objects.create(full_name="Sardor Aliyev", phone="+998901234567", parent_telegram_id=777)
        self.enr = Enrollment.objects.create(student=self.student, group=group)
        self.client.force_login(self.fin)

    def _pay(self):
        return Payment.objects.create(enrollment=self.enr, amount=Decimal("250000"), method="cash", recorded_by=self.fin,
                                      for_month=timezone.localdate().replace(day=1))

    def test_payment_form_redirects_to_receipt(self):
        r = self.client.post(reverse("dashboard_payment"), {
            "student_id": self.student.id, "method": "cash", "for_month": timezone.localdate().strftime("%Y-%m"),
            "enrollment": [self.enr.id], f"amount_{self.enr.id}": "250000"})
        p = Payment.objects.get()
        self.assertRedirects(r, f"{reverse('dashboard_receipt')}?id={p.id}")
        page = self.client.get(r.url)
        self.assertContains(page, "Sardor Aliyev")
        self.assertContains(page, "250\u00a0000 so")
        self.assertContains(page, f"№ {p.id:06d}")
        self.assertContains(page, "Qolgan to'lov: yo")

    def test_cancelled_payment_is_stamped(self):
        p = self._pay()
        p.cancel(self.fin, "Xato kiritilgan")
        self.assertContains(self.client.get(reverse("dashboard_receipt"), {"id": p.id}), "BEKOR QILINGAN")

    def test_teacher_cannot_open_receipts(self):
        p = self._pay()
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse("dashboard_receipt"), {"id": p.id}).status_code, 403)

    def test_unknown_id_is_404(self):
        self.assertEqual(self.client.get(reverse("dashboard_receipt"), {"id": 99999}).status_code, 404)
        self.assertEqual(self.client.get(reverse("dashboard_receipt")).status_code, 404)

    def test_send_goes_to_the_outbox_for_parent(self):
        p = self._pay()
        r = self.client.post(reverse("dashboard_receipt_send"), {"id": p.id, "next": reverse("dashboard_payment")})
        self.assertEqual(r.status_code, 302)
        msg = OutboxMessage.objects.get()
        self.assertEqual(msg.chat_id, 777)
        self.assertIn(f"{p.id:06d}", msg.text)
        self.assertIn("250 000", msg.text)

    def test_send_without_telegram_says_so(self):
        self.student.parent_telegram_id = None
        self.student.save()
        p = self._pay()
        r = self.client.post(reverse("dashboard_receipt_send"), {"id": p.id}, follow=True)
        self.assertEqual(OutboxMessage.objects.count(), 0)
        self.assertContains(r, "Telegramga ulangan")
