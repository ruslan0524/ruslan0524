"""v79: To'lov holati sahifasi, CSV va kunlik hisobot."""
import datetime
from decimal import Decimal
from unittest import mock

from django.core import mail  # noqa: F401
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .finance_overview import month_rows, report_text, totals
from .models import Course, Group, OutboxMessage, Payment, Student, User
from .students_service import enroll


class PaymentStatusTests(TestCase):
    def setUp(self):
        today = timezone.localdate()
        self.month = today.replace(day=1)
        self.admin = User.objects.create_user("a79c", password="x", role="admin", is_staff=True, telegram_id=555111)
        self.teacher = User.objects.create_user("t79c", password="x", role="teacher")
        c = Course.objects.create(name="Matematika", duration_months=6)
        self.group = Group.objects.create(course=c, name="M1", teacher=self.teacher, schedule="Du-Chor-Ju 16:00",
                                          price=Decimal("300000"), start_date=datetime.date(2026, 1, 1))
        self.students = []
        for i, name in enumerate(("Aaa Paid", "Bbb Partial", "Ccc Unpaid")):
            s = Student.objects.create(full_name=name, phone=f"+99890000000{i}")
            e, _ = enroll(s, self.group, joined_on=self.month, source="import")
            self.students.append((s, e))
        Payment.objects.create(enrollment=self.students[0][1], amount=Decimal("300000"), method="cash",
                               recorded_by=self.admin)
        Payment.objects.create(enrollment=self.students[1][1], amount=Decimal("100000"), method="cash",
                               recorded_by=self.admin)

    def test_rows_statuses_and_totals(self):
        rows = month_rows(self.month)
        by = {r["student"].full_name: r for r in rows}
        self.assertEqual(by["Aaa Paid"]["status"], "paid")
        self.assertEqual(by["Bbb Partial"]["status"], "partial")
        self.assertEqual(by["Bbb Partial"]["left"], Decimal("200000"))
        self.assertEqual(by["Ccc Unpaid"]["status"], "unpaid")
        t = totals(rows)
        self.assertEqual((t["paid_n"], t["partial_n"], t["unpaid_n"]), (1, 1, 1))
        self.assertEqual(t["due"], Decimal("900000"))
        self.assertEqual(t["paid"], Decimal("400000"))
        self.assertEqual(t["left"], Decimal("500000"))
        self.assertEqual(rows[0]["student"].full_name, "Ccc Unpaid")  # eng katta qarz birinchi

    def test_page_filter_and_access(self):
        self.client.force_login(self.admin)
        url = reverse("dashboard_payment_status")
        html = self.client.get(url).content.decode()
        for n in ("Aaa Paid", "Bbb Partial", "Ccc Unpaid"):
            self.assertIn(n, html)
        html = self.client.get(url, {"holat": "unpaid"}).content.decode()
        self.assertIn("Ccc Unpaid", html)
        self.assertNotIn("Aaa Paid", html.split('id="pay-list"')[1])
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_csv(self):
        self.client.force_login(self.admin)
        r = self.client.get(reverse("dashboard_payment_status"), {"csv": 1})
        self.assertEqual(r.status_code, 200)
        body = r.content.decode("utf-8")
        self.assertIn("Bbb Partial", body)
        self.assertIn("200000", body)
        self.assertTrue(r["Content-Type"].startswith("text/csv"))

    def test_cancelled_payment_not_counted(self):
        Payment.objects.filter(enrollment=self.students[0][1]).update(cancelled_at=timezone.now())
        by = {r["student"].full_name: r for r in month_rows(self.month)}
        self.assertEqual(by["Aaa Paid"]["status"], "unpaid")

    def test_report_text_and_command(self):
        text = report_text(timezone.localdate())
        self.assertIn("Qarz: 500 000 so'm", text)
        self.assertIn("Ccc Unpaid", text)
        out = mock.MagicMock()
        call_command("send_finance_report", stdout=out)
        self.assertEqual(OutboxMessage.objects.filter(chat_id=555111).count(), 1)
        self.assertIn("Qarz", OutboxMessage.objects.get(chat_id=555111).text)
