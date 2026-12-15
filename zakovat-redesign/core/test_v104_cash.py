from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core import cash_control
from core.billing import services
from core.ledger import add_months, month_start
from core.models import CashClose, Course, Enrollment, Group, Payment, Student, User


class Base(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("cs_admin", password="x", role="admin", is_staff=True)
        self.fin = User.objects.create_user("cs_fin", password="x", role="finance", is_staff=True, first_name="Dilnoza")
        self.teacher = User.objects.create_user("cs_t", password="x", role="teacher")
        self.today = timezone.localdate()
        self.cur = month_start(self.today)
        course = Course.objects.create(name="Tarix", price=Decimal("300000"))
        self.group = Group.objects.create(course=course, name="T1", teacher=self.teacher, price=300000,
                                          schedule="Du-Chor 18:00", start_date=add_months(self.cur, -1))
        self.student = Student.objects.create(full_name="Sinov Bola", phone="+998900000001")
        self.enr, _ = services.enroll(self.student, self.group, source="panel", billing_start=add_months(self.cur, -1))
        self.client.force_login(self.fin)

    def _pay(self, amount, confirm=False, **extra):
        data = {"student_id": self.student.id, "method": "cash", "for_month": self.cur.strftime("%Y-%m"),
                "enrollment": [self.enr.id], f"amount_{self.enr.id}": str(amount)}
        if confirm:
            data["confirm_warnings"] = "1"
        data.update(extra)
        return self.client.post(reverse("dashboard_payment"), data)


class PaymentGuardTests(Base):
    def test_normal_payment_saves_without_warning(self):
        r = self._pay(300000)
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Payment.objects.count(), 1)

    def test_duplicate_within_minutes_asks_for_confirmation(self):
        self._pay(100000)
        r = self._pay(100000)
        self.assertEqual(r.status_code, 200)                     # saqlanmadi, ogohlantirish chiqdi
        self.assertContains(r, "allaqachon kiritilgan")
        self.assertContains(r, "Baribir saqlash")
        self.assertEqual(Payment.objects.count(), 1)
        r = self._pay(100000, confirm=True)                       # xodim ishonch hosil qildi
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Payment.objects.count(), 2)

    def test_amount_far_above_what_is_due_asks_for_confirmation(self):
        r = self._pay(5000000)
        self.assertContains(r, "ko&#x27;p. Summa to&#x27;g&#x27;rimi?")
        self.assertEqual(Payment.objects.count(), 0)
        self.assertEqual(self._pay(5000000, confirm=True).status_code, 302)
        self.assertEqual(Payment.objects.count(), 1)

    def test_warning_page_keeps_the_entered_data(self):
        r = self._pay(5000000)
        self.assertContains(r, f'name="amount_{self.enr.id}" value="5000000"')
        self.assertContains(r, 'name="confirm_warnings" value="1"')

    def test_service_helper(self):
        self.assertEqual(cash_control.payment_warnings([(self.enr, Decimal("300000"))]), [])


class CashControlTests(Base):
    def _day(self, **kw):
        return cash_control.day_summary(self.today)

    def test_summary_totals_staff_and_methods(self):
        Payment.objects.create(enrollment=self.enr, amount=Decimal("100000"), method="cash", recorded_by=self.fin, for_month=self.cur)
        Payment.objects.create(enrollment=self.enr, amount=Decimal("50000"), method="card", recorded_by=self.admin, for_month=self.cur)
        s = self._day()
        self.assertEqual((s["total"], s["cash"], s["card"], s["count"]), (Decimal("150000"), Decimal("100000"), Decimal("50000"), 2))
        self.assertEqual({k for k, _ in s["by_staff"]}, {"Dilnoza", "cs_admin"})

    def test_flags(self):
        p1 = Payment.objects.create(enrollment=self.enr, amount=Decimal("100000"), method="cash", recorded_by=self.fin, for_month=self.cur)
        p2 = Payment.objects.create(enrollment=self.enr, amount=Decimal("100000"), method="cash", recorded_by=self.fin, for_month=add_months(self.cur, -1))
        p3 = Payment.objects.create(enrollment=self.enr, amount=Decimal("2000000"), method="cash", recorded_by=self.fin, for_month=None)
        p1b = Payment.objects.create(enrollment=self.enr, amount=Decimal("100000"), method="cash", recorded_by=self.fin, for_month=self.cur)
        flags = {r["p"].id: r["flags"] for r in self._day()["rows"]}
        self.assertIn("Takroriy summa", flags[p1.id])
        self.assertIn("Takroriy summa", flags[p1b.id])
        self.assertNotIn("Takroriy summa", flags[p2.id])      # boshqa oy uchun bir xil summa takror emas
        self.assertTrue(any(f.startswith("Eski oy") for f in flags[p2.id]))
        self.assertIn("Katta summa", flags[p3.id])
        self.assertIn("Oy ko'rsatilmagan", flags[p3.id])

    def test_cancelled_payments_are_listed_not_counted(self):
        p = Payment.objects.create(enrollment=self.enr, amount=Decimal("70000"), method="cash", recorded_by=self.fin, for_month=self.cur)
        p.cancel(self.admin, "Xato kiritilgan")
        s = self._day()
        self.assertEqual((s["total"], len(s["cancelled"]), s["cancelled_total"]), (Decimal("0"), 1, Decimal("70000")))

    def test_close_day_matches(self):
        Payment.objects.create(enrollment=self.enr, amount=Decimal("100000"), method="cash", recorded_by=self.fin, for_month=self.cur)
        r = self.client.post(reverse("dashboard_cash_close"), {"kun": self.today.isoformat(), "counted_cash": "100000"}, follow=True)
        c = CashClose.objects.get(day=self.today)
        self.assertEqual((c.expected_cash, c.counted_cash, c.difference, c.payments_count), (Decimal("100000"), Decimal("100000"), Decimal("0"), 1))
        self.assertContains(r, "mos keldi")

    def test_difference_needs_a_reason(self):
        Payment.objects.create(enrollment=self.enr, amount=Decimal("100000"), method="cash", recorded_by=self.fin, for_month=self.cur)
        self.client.post(reverse("dashboard_cash_close"), {"kun": self.today.isoformat(), "counted_cash": "90000"})
        self.assertFalse(CashClose.objects.exists())
        self.client.post(reverse("dashboard_cash_close"), {"kun": self.today.isoformat(), "counted_cash": "90000", "note": "10 000 sarflandi"})
        c = CashClose.objects.get()
        self.assertEqual(c.difference, Decimal("-10000"))

    def test_day_closes_only_once_and_not_in_the_future(self):
        cash_control.close_day(self.today, self.fin, "0")
        with self.assertRaises(ValidationError):
            cash_control.close_day(self.today, self.fin, "0")
        with self.assertRaises(ValidationError):
            cash_control.close_day(self.today + timedelta(days=1), self.fin, "0")

    def test_cancel_after_close_is_visible(self):
        p = Payment.objects.create(enrollment=self.enr, amount=Decimal("100000"), method="cash", recorded_by=self.fin, for_month=self.cur)
        cash_control.close_day(self.today, self.fin, "100000")
        p.cancel(self.admin, "Xato kiritilgan")
        s = self._day()
        self.assertEqual(s["changed_after_close"], Decimal("-100000"))
        self.assertContains(self.client.get(reverse("dashboard_cash")), "Kassa yopilgandan keyin")

    def test_page_access_and_unclosed_days(self):
        self.assertEqual(self.client.get(reverse("dashboard_cash")).status_code, 200)
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse("dashboard_cash")).status_code, 403)
        self.assertEqual(self.client.post(reverse("dashboard_cash_close"), {"counted_cash": "0"}).status_code, 403)
