"""Hisobot: oy hisobi (shu oy uchun), kassa (qabul qilingan sana bo'yicha) va bugungi holat aralashmasligi kerak."""
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.billing import services
from core.ledger import add_months, month_start
from core.models import Course, Enrollment, Group, Payment, Student, User


class ReportTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("rp_admin", password="x", role="admin", is_staff=True)
        t = User.objects.create_user("rp_t", password="x", role="teacher")
        self.cur = month_start(timezone.localdate())
        self.prev = add_months(self.cur, -1)
        course = Course.objects.create(name="Fizika", price=Decimal("300000"))
        group = Group.objects.create(course=course, name="F1", teacher=t, price=300000, schedule="Du-Chor 18:00",
                                     start_date=add_months(self.cur, -2))
        self.a = Student.objects.create(full_name="A to'lagan", phone="+998900000001")
        self.b = Student.objects.create(full_name="B to'lamagan", phone="+998900000002")
        start = add_months(self.cur, -2)
        self.ea, _ = services.enroll(self.a, group, source="panel", billing_start=start)
        self.eb, _ = services.enroll(self.b, group, source="panel", billing_start=start)
        # A noyabr (oldingi oy) pulini hozirgi oyda kiritgan, hozirgi oy pulini ham kiritgan
        Payment.objects.create(enrollment=self.ea, amount=Decimal("300000"), method="cash", recorded_by=self.admin, for_month=self.prev)
        Payment.objects.create(enrollment=self.ea, amount=Decimal("300000"), method="cash", recorded_by=self.admin, for_month=self.cur)
        self.client.force_login(self.admin)

    def _ctx(self, month):
        return self.client.get(reverse("dashboard_report"), {"oy": month.strftime("%Y-%m")}).context

    def test_previous_month_counts_payments_entered_later(self):
        c = self._ctx(self.prev)
        self.assertEqual(c["total_due"], Decimal("600000"))
        self.assertEqual(c["total_paid_for_month"], Decimal("300000"))    # A ning oldingi oy puli, hozir kiritilgan bo'lsa ham
        self.assertEqual(c["month_left"], Decimal("300000"))
        self.assertEqual(c["paid_percent"], 50)
        self.assertEqual(c["cash_total"], Decimal("0"))                     # oldingi oyda kassaga hech narsa kirmagan

    def test_current_month_cash_splits_this_and_other_months(self):
        c = self._ctx(self.cur)
        self.assertEqual(c["cash_total"], Decimal("600000"))
        self.assertEqual(c["cash_this"], Decimal("300000"))
        self.assertEqual(c["cash_other"], Decimal("300000"))
        self.assertEqual(c["total_paid_for_month"], Decimal("300000"))
        self.assertEqual(c["month_left"], Decimal("300000"))

    def test_total_debt_is_all_months_and_independent_of_selected_month(self):
        self.assertEqual(self._ctx(self.prev)["total_debt"], self._ctx(self.cur)["total_debt"])
        self.assertEqual(self._ctx(self.cur)["total_debt"], Decimal("1200000"))  # B: 3 oy (900 000) + A: 2 oy oldingi oy (300 000)

    def test_group_and_subject_rows_use_the_same_month_numbers(self):
        c = self._ctx(self.prev)
        [row] = c["rows"]
        [subj] = c["subjects"]
        for r in (row, subj):
            self.assertEqual((r["due"], r["paid_month"], r["debt"]), (Decimal("600000"), Decimal("300000"), Decimal("300000")))
            self.assertEqual(r["due"] - r["paid_month"], r["debt"])           # Qoldi = Hisoblangan − To'langan

    def test_paper_closed_month_shows_adjustment_and_zero_left(self):
        services.add_adjustment(self.eb, month=self.prev, amount=Decimal("-300000"), user=self.admin, reason="Qog'ozda yopilgan")
        c = self._ctx(self.prev)
        self.assertEqual(c["total_due"], Decimal("300000"))
        self.assertEqual(c["adjust_total"], Decimal("-300000"))
        self.assertEqual(c["month_left"], Decimal("0"))
        self.assertEqual(c["paid_percent"], 100)

    def test_page_labels(self):
        html = self.client.get(reverse("dashboard_report"), {"oy": self.prev.strftime("%Y-%m")}).content.decode()
        for text in ("hisobi", "Kassa:", "Bugungi holat", "Hisoblangan", "To'langan", "Qoldi"):
            self.assertIn(text, html)
