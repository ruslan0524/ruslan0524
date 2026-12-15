from datetime import date, datetime, timedelta
from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core import cash_control
from core.billing import services
from core.ledger_dates import add_months, focus_month, month_start
from core.models import CashClose, Course, Enrollment, Group, Payment, Student, User


class FocusMonthTests(TestCase):
    def test_previous_month_stays_open_until_the_close_day(self):
        self.assertEqual(focus_month(date(2027, 1, 5), 10), date(2026, 12, 1))
        self.assertEqual(focus_month(date(2027, 1, 10), 10), date(2026, 12, 1))
        self.assertEqual(focus_month(date(2027, 1, 11), 10), date(2027, 1, 1))
        self.assertEqual(focus_month(date(2027, 3, 20), 10), date(2027, 3, 1))

    def test_payment_form_default_month_follows_it(self):
        from core import dashboard_payments
        with patch.object(dashboard_payments.timezone, "localdate", return_value=date(2027, 1, 5)):
            self.assertEqual(dashboard_payments._default_month(), "2026-12")
        with patch.object(dashboard_payments.timezone, "localdate", return_value=date(2027, 1, 25)):
            self.assertEqual(dashboard_payments._default_month(), "2027-01")


class Base(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("pd5_admin", password="x", role="admin", is_staff=True)
        self.fin = User.objects.create_user("pd5_fin", password="x", role="finance", is_staff=True)
        t = User.objects.create_user("pd5_t", password="x", role="teacher")
        self.today = timezone.localdate()
        self.cur = month_start(self.today)
        course = Course.objects.create(name="Kimyo", price=Decimal("300000"))
        self.group = Group.objects.create(course=course, name="K1", teacher=t, price=300000, schedule="Du-Chor 18:00",
                                          start_date=add_months(self.cur, -2))
        self.student = Student.objects.create(full_name="Sana Bola", phone="+998900000009")
        self.enr, _ = services.enroll(self.student, self.group, source="panel", billing_start=add_months(self.cur, -2))
        self.client.force_login(self.fin)

    def _pay(self, amount=100000, paid_on=None, **extra):
        data = {"student_id": self.student.id, "method": "cash", "for_month": add_months(self.cur, -1).strftime("%Y-%m"),
                "enrollment": [self.enr.id], f"amount_{self.enr.id}": str(amount), "confirm_warnings": "1"}
        if paid_on:
            data["paid_on"] = paid_on.isoformat()
        data.update(extra)
        return self.client.post(reverse("dashboard_payment"), data)


class PaymentDateTests(Base):
    def test_default_is_today_and_entry_time_is_set(self):
        self._pay()
        p = Payment.objects.get()
        self.assertEqual(timezone.localtime(p.paid_at).date(), self.today)
        self.assertEqual(timezone.localtime(p.entered_at).date(), self.today)

    def test_backdated_payment_is_dated_that_day_but_entered_today(self):
        d = self.today - timedelta(days=5)
        self._pay(paid_on=d)
        p = Payment.objects.get()
        self.assertEqual(timezone.localtime(p.paid_at).date(), d)
        self.assertEqual(timezone.localtime(p.entered_at).date(), self.today)

    def test_backdated_payment_does_not_inflate_todays_cash(self):
        self._pay(paid_on=self.today - timedelta(days=5))
        self._pay(amount=50000)                                   # bugungi haqiqiy to'lov
        s = cash_control.day_summary(self.today)
        self.assertEqual(s["total"], Decimal("50000"))
        self.assertEqual(len(s["backfilled"]), 1)
        self.assertEqual(s["backfilled_total"], Decimal("100000"))
        old = cash_control.day_summary(self.today - timedelta(days=5))
        self.assertEqual(old["total"], Decimal("100000"))
        self.assertIn("Keyin kiritilgan", " ".join(old["rows"][0]["flags"]))

    def test_future_and_too_old_dates_are_refused(self):
        self._pay(paid_on=self.today + timedelta(days=1))
        self._pay(paid_on=self.today - timedelta(days=200))
        self.assertEqual(Payment.objects.count(), 0)

    def test_closed_day_refuses_backdating_for_finance_but_not_admin(self):
        d = self.today - timedelta(days=3)
        CashClose.objects.create(day=d, closed_by=self.fin, expected_cash=0, counted_cash=0)
        self._pay(paid_on=d)
        self.assertEqual(Payment.objects.count(), 0)
        self.client.force_login(self.admin)
        self._pay(paid_on=d)
        self.assertEqual(Payment.objects.count(), 1)

    def test_duplicate_guard_uses_entry_time_so_backdated_repeat_is_caught(self):
        self._pay(paid_on=self.today - timedelta(days=2))
        r = self._pay(paid_on=self.today - timedelta(days=2), confirm_warnings="")
        self.assertContains(r, "allaqachon kiritilgan")

    def test_admin_can_fix_the_payment_date(self):
        self._pay()
        p = Payment.objects.get()
        d = self.today - timedelta(days=4)
        self.client.force_login(self.admin)
        r = self.client.post(reverse("dashboard_payment_edit", args=[p.id]), {
            "enrollment": self.enr.id, "amount": "100000", "method": "cash", "note": "", "paid_on": d.isoformat(),
            "reason": "Sana noto'g'ri kiritilgan"})
        self.assertEqual(r.status_code, 302)
        p.refresh_from_db()
        self.assertEqual(timezone.localtime(p.paid_at).date(), d)
        self.assertIsNotNone(p.revisions.get().old_paid_at)


class MonthCloseTests(Base):
    def test_report_shows_open_state_and_admin_can_close(self):
        prev = add_months(self.cur, -1)
        self.client.force_login(self.admin)
        page = self.client.get(reverse("dashboard_report"), {"oy": prev.strftime("%Y-%m")})
        self.assertTrue(page.context["close_is_open"])
        self.assertTrue(page.context["can_close"])
        r = self.client.post(reverse("dashboard_month_close"), {"oy": prev.strftime("%Y-%m")})
        self.assertEqual(r.status_code, 302)
        page = self.client.get(reverse("dashboard_report"), {"oy": prev.strftime("%Y-%m")})
        self.assertTrue(page.context["month_closed"])

    def test_finance_cannot_close_and_current_month_cannot_be_closed(self):
        prev = add_months(self.cur, -1)
        self.assertEqual(self.client.post(reverse("dashboard_month_close"), {"oy": prev.strftime("%Y-%m")}).status_code, 403)
        self.client.force_login(self.admin)
        self.client.post(reverse("dashboard_month_close"), {"oy": self.cur.strftime("%Y-%m")})
        self.assertFalse(self.client.get(reverse("dashboard_report"), {"oy": self.cur.strftime("%Y-%m")}).context["month_closed"])


class AnalyticsConsistencyTests(Base):
    def test_cash_is_grouped_by_local_month_and_cards_match_the_title_month(self):
        from core import dashboard_analytics as an
        Payment.objects.create(enrollment=self.enr, amount=Decimal("120000"), method="cash", recorded_by=self.fin,
                               for_month=self.cur, paid_at=timezone.make_aware(datetime.combine(self.cur, datetime.min.time())) + timedelta(minutes=30))
        data = an.build(today=self.cur + timedelta(days=20))      # 21-sana: ish oyi — joriy oy
        self.assertEqual(data["totals"] is not None, True)
        self.assertEqual(data["money"][-1]["income"], Decimal("120000"))   # oyning 00:30 dagi to'lovi shu oyga tushadi
        self.assertEqual(data["income"], Decimal("120000"))

    def test_group_change_is_not_counted_as_leaving_or_joining(self):
        from core import dashboard_analytics as an
        g2 = Group.objects.create(course=self.group.course, name="K2", teacher=self.group.teacher, price=300000,
                                  schedule="Se-Pay 18:00", start_date=add_months(self.cur, -2))
        services.transfer_student(self.enr, g2, self.cur + timedelta(days=1), user=self.admin)
        data = an.build(today=self.cur + timedelta(days=20))
        self.assertEqual(data["flow"][-1]["left"], 0)
        self.assertEqual(data["flow"][-1]["joined"], 0)


class AlreadyPaidMonthTests(Base):
    def _post(self, month, amount=300000, confirm=False):
        data = {"student_id": self.student.id, "method": "cash", "for_month": month.strftime("%Y-%m"),
                "enrollment": [self.enr.id], f"amount_{self.enr.id}": str(amount)}
        if confirm:
            data["confirm_warnings"] = "1"
        return self.client.post(reverse("dashboard_payment"), data)

    def test_second_payment_for_a_fully_paid_month_needs_confirmation(self):
        month = add_months(self.cur, -1)
        self.assertEqual(self._post(month).status_code, 302)               # birinchi to'lov — to'liq
        r = self._post(month)                                               # ikkinchisi — xato bo'lishi mumkin
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "allaqachon to&#x27;liq to&#x27;langan")
        self.assertEqual(Payment.objects.count(), 1)
        self.assertEqual(self._post(month, confirm=True).status_code, 302)  # xodim ongli ravishda tasdiqlasa
        self.assertEqual(Payment.objects.count(), 2)

    def test_partial_payment_month_is_not_blocked(self):
        month = add_months(self.cur, -1)
        self._post(month, amount=100000)
        self.assertEqual(self._post(month, amount=200000).status_code, 302)   # qolgan qismi: ogohlantirishsiz
        self.assertEqual(Payment.objects.count(), 2)

    def test_groups_api_lists_fully_paid_months(self):
        month = add_months(self.cur, -1)
        self._post(month)
        data = self.client.get(reverse("payment_student_groups", args=[self.student.id])).json()["groups"][0]
        self.assertIn(month.strftime("%Y-%m"), data["paid_months"])
