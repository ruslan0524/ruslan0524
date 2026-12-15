from datetime import date
from decimal import Decimal
from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.utils import timezone

from core.billing import engine
from core.ledger import add_months, month_start
from core.models import AuditLog, Course, Enrollment, FinancialAdjustment, Group, Payment, Student, User


class PaperMonthTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("pm_admin", password="x", role="admin", is_staff=True)
        t = User.objects.create_user("pm_t", password="x", role="teacher")
        course = Course.objects.create(name="Tarix", price=Decimal("300000"))
        today = timezone.localdate()
        self.prev = add_months(month_start(today), -1)
        self.group = Group.objects.create(course=course, name="T1", teacher=t, price=300000, schedule="Du-Chor-Ju 18:00",
                                          start_date=add_months(self.prev, -2))
        self.enrs = []
        for i in range(3):
            s = Student.objects.create(full_name=f"Bola {i}", phone=f"+9989000000{i}")
            e = Enrollment.objects.create(student=s, group=self.group, billing_start_date=add_months(self.prev, -2))
            self.enrs.append(e)

    def _run(self, *args):
        out = StringIO()
        call_command("close_paper_month", "--month", self.prev.strftime("%Y-%m"), *args, stdout=out)
        return out.getvalue()

    def _row(self, e):
        acc = engine.account(Enrollment.objects.get(pk=e.pk))
        return next(r for r in acc.rows if r["month"] == self.prev)

    def test_plan_changes_nothing(self):
        before = self._row(self.enrs[0])["due"] - self._row(self.enrs[0])["paid"]
        text = self._run()
        self.assertIn("faqat reja", text)
        self.assertEqual(FinancialAdjustment.objects.count(), 0)
        self.assertGreater(before, 0)

    def test_apply_zeroes_the_month_without_fake_cash(self):
        p = Payment.objects.create(enrollment=self.enrs[1], amount=Decimal("100000"), method="cash",
                                   recorded_by=self.admin, for_month=self.prev)
        cash_before = Payment.objects.valid().count()
        self._run("--user", "pm_admin", "--apply")
        for e in self.enrs:
            row = self._row(e)
            self.assertLessEqual(row["due"] - row["paid"], 0, e.student.full_name)
        self.assertEqual(Payment.objects.valid().count(), cash_before)          # yangi to'lov yozilmadi
        self.assertEqual(Payment.objects.get(pk=p.pk).amount, Decimal("100000"))  # mavjud to'lovga tegilmadi
        self.assertEqual(AuditLog.objects.filter(action="adjustment_add").count(), FinancialAdjustment.objects.count())

    def test_partial_payer_only_gets_the_remainder_closed(self):
        Payment.objects.create(enrollment=self.enrs[1], amount=Decimal("100000"), method="cash",
                               recorded_by=self.admin, for_month=self.prev)
        self._run("--user", "pm_admin", "--apply")
        adj = FinancialAdjustment.objects.get(enrollment=self.enrs[1], month=self.prev)
        self.assertEqual(adj.amount, Decimal("-200000"))

    def test_running_twice_is_safe(self):
        self._run("--user", "pm_admin", "--apply")
        n = FinancialAdjustment.objects.count()
        text = self._run("--user", "pm_admin", "--apply")
        self.assertEqual(FinancialAdjustment.objects.count(), n)
        self.assertIn("qarzi bor 0 ta", text)

    def test_needs_admin_and_a_past_month(self):
        with self.assertRaises(CommandError):
            self._run("--apply")
        with self.assertRaises(CommandError):
            call_command("close_paper_month", "--month", timezone.localdate().strftime("%Y-%m"), stdout=StringIO())
        teacher = User.objects.create_user("pm_t2", password="x", role="teacher")
        with self.assertRaises(CommandError):
            self._run("--user", "pm_t2", "--apply")
