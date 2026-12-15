"""debt_snapshot: qarzlar surati va solishtiruvi (faqat o'qiydi)."""
import csv
import os
import tempfile
from datetime import date
from decimal import Decimal
from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from core.models import Course, Enrollment, Group, Payment, Student, User


class DebtSnapshotTests(TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        t = User.objects.create_user(username="snap_t", password="x-pass-123", role="teacher")
        c = Course.objects.create(name="Snap", price=0, duration_months=3)
        self.g = Group.objects.create(course=c, name="S1", teacher=t, schedule="Du 18:00",
                                      start_date=date(2026, 9, 1), price=Decimal("300000"))
        s = Student.objects.create(full_name="Surat Talaba", phone="+998900008801")
        self.e = Enrollment.objects.create(student=s, group=self.g, billing_start_date=date(2026, 9, 1))
        Payment.objects.create(enrollment=self.e, amount=Decimal("300000"), method="cash",
                               for_month=date(2026, 9, 1))

    def path(self, name):
        return os.path.join(self.tmp, name)

    def snap(self, name):
        call_command("debt_snapshot", out=self.path(name), today="2026-11-24", stdout=StringIO())
        with open(self.path(name), encoding="utf-8") as fh:
            return list(csv.DictReader(fh))

    def test_snapshot_writes_one_row_per_enrollment_with_debt(self):
        rows = self.snap("a.csv")
        self.assertEqual(len(rows), 1)
        self.assertEqual(Decimal(rows[0]["overdue_debt"]), Decimal("600000"))  # okt + noy
        self.assertEqual(Decimal(rows[0]["amount_paid"]), Decimal("300000"))

    def test_snapshot_does_not_write_to_database(self):
        before = (Enrollment.objects.count(), Payment.objects.count())
        self.snap("a.csv")
        self.assertEqual((Enrollment.objects.count(), Payment.objects.count()), before)

    def test_compare_reports_no_difference_for_identical_snapshots(self):
        self.snap("a.csv")
        self.snap("b.csv")
        out = StringIO()
        call_command("debt_snapshot", compare=[self.path("a.csv"), self.path("b.csv")], stdout=out)
        self.assertIn("Farq yo'q", out.getvalue())

    def test_compare_shows_changed_debt_and_totals(self):
        self.snap("a.csv")
        Payment.objects.create(enrollment=self.e, amount=Decimal("300000"), method="cash",
                               for_month=date(2026, 10, 1))
        self.snap("b.csv")
        out = StringIO()
        call_command("debt_snapshot", compare=[self.path("a.csv"), self.path("b.csv")], stdout=out)
        text = out.getvalue()
        self.assertIn("overdue_debt: 600000", text)
        self.assertIn("1 ta yozilishda farq bor", text)
        self.assertIn("FARQ", text)

    def test_compare_flags_missing_rows(self):
        self.snap("a.csv")
        other = Student.objects.create(full_name="Yangi Talaba", phone="+998900008802")
        Enrollment.objects.create(student=other, group=self.g, billing_start_date=date(2026, 11, 1))
        self.snap("b.csv")
        out = StringIO()
        call_command("debt_snapshot", compare=[self.path("a.csv"), self.path("b.csv")], stdout=out)
        self.assertIn("YANGI QATOR", out.getvalue())
