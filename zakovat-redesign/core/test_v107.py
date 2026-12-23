from datetime import timedelta
from decimal import Decimal

from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from core import salary
from core.ledger_dates import month_start
from core.models import (Course, Enrollment, Expense, Group, OutboxMessage, Payment, SalaryPayout, Student, TeacherRate,
                         User)
from core.templatetags.zk_ui import icon


class SecurityTests(TestCase):
    def test_icon_escapes_class_attribute(self):
        html = str(icon("home", 'x" onload="alert(1)'))
        self.assertNotIn('onload="alert', html)
        self.assertIn("&quot;", html)

    def test_finance_is_not_staff_but_admin_and_superuser_are(self):
        fin = User.objects.create_user("v107_fin", password="x", role="finance", is_staff=True)
        self.assertFalse(fin.is_staff)
        adm = User.objects.create_user("v107_adm", password="x", role="admin")
        self.assertTrue(adm.is_staff)
        boss = User.objects.create_superuser("v107_boss", password="x")
        self.assertTrue(boss.is_staff)

    def test_finance_still_uses_the_dashboard(self):
        fin = User.objects.create_user("v107_fin2", password="x", role="finance")
        c = Client(); c.force_login(fin)
        self.assertEqual(c.get("/dashboard/").status_code, 200)

    def test_admin_form_does_not_make_finance_staff(self):
        from core.admin import _apply_role
        u = User(username="v107_x"); _apply_role(u, "finance")
        self.assertFalse(u.is_staff)
        _apply_role(u, "admin")
        self.assertTrue(u.is_staff)


class NetProfitTests(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.cur = month_start(self.today)
        self.fin = User.objects.create_user("np_fin", password="x", role="finance")
        self.t = User.objects.create_user("np_t", password="x", role="teacher", first_name="Ustoz")
        course = Course.objects.create(name="Kimyo", price=Decimal("300000"))
        self.group = Group.objects.create(course=course, name="K1", teacher=self.t, price=300000,
                                          schedule="Du-Chor 18:00", start_date=self.cur - timedelta(days=60))
        st = Student.objects.create(full_name="Sana Bola", phone="+998900000019")
        self.enr = Enrollment.objects.create(student=st, group=self.group)
        TeacherRate.objects.create(teacher=self.t, mode="percent", rate=Decimal("40"))
        Payment.objects.create(enrollment=self.enr, amount=Decimal("1000000"), paid_at=timezone.now(), for_month=self.cur,
                               method="cash")

    def test_unpaid_salary_is_pending_and_reduces_estimated_profit(self):
        self.assertEqual(salary.pending(self.cur)["total"], Decimal("400000"))
        c = Client(); c.force_login(self.fin)
        ctx = c.get("/dashboard/").context
        self.assertEqual(ctx["net_profit"], Decimal("1000000"))
        self.assertEqual(ctx["pending_salary"], Decimal("400000"))
        self.assertEqual(ctx["estimated_profit"], Decimal("600000"))

    def test_paid_salary_is_counted_once(self):
        exp = Expense.objects.create(category="salary", amount=Decimal("400000"), spent_on=self.today)
        SalaryPayout.objects.create(teacher=self.t, month=self.cur, amount=Decimal("400000"), expense=exp)
        self.assertEqual(salary.pending(self.cur)["total"], Decimal("0"))
        c = Client(); c.force_login(self.fin)
        ctx = c.get("/dashboard/").context
        self.assertEqual(ctx["net_profit"], Decimal("600000"))
        self.assertEqual(ctx["estimated_profit"], Decimal("600000"))

    def test_manual_salary_expense_is_not_double_counted(self):
        Expense.objects.create(category="salary", amount=Decimal("150000"), spent_on=self.today)
        p = salary.pending(self.cur)
        self.assertEqual(p["total"], Decimal("250000"))
        self.assertEqual(p["deducted"], Decimal("150000"))
        c = Client(); c.force_login(self.fin)
        ctx = c.get("/dashboard/").context
        self.assertEqual(ctx["estimated_profit"], Decimal("1000000") - Decimal("150000") - Decimal("250000"))

    def test_home_shows_new_cards(self):
        c = Client(); c.force_login(self.fin)
        html = c.get("/dashboard/").content.decode()
        self.assertIn("Kutilayotgan oylik", html)
        self.assertIn("Taxminiy sof foyda", html)


class UiTests(TestCase):
    def setUp(self):
        self.fin = User.objects.create_user("ui_fin", password="x", role="finance")
        self.t = User.objects.create_user("ui_t", password="x", role="teacher")
        course = Course.objects.create(name="Fizika", price=Decimal("300000"))
        self.g_full = Group.objects.create(course=course, name="F1", teacher=self.t, price=300000,
                                           schedule="Du-Chor 18:00", start_date=timezone.localdate(), room="2-xona")
        self.g_empty = Group.objects.create(course=course, name="F2", teacher=self.t, price=300000,
                                            schedule="Du-Chor 16:00", start_date=timezone.localdate())
        Enrollment.objects.create(student=Student.objects.create(full_name="A B", phone="+998900000021"), group=self.g_full)
        self.c = Client(); self.c.force_login(self.fin)

    def test_schedule_shows_room_badge_and_empty_group_marker(self):
        html = self.c.get(reverse("dashboard_schedule")).content.decode()
        self.assertIn("2-xona", html)
        self.assertIn("O&#x27;quvchi yo&#x27;q", html.replace("O'quvchi yo'q", "O&#x27;quvchi yo&#x27;q"))

    def test_menu_schedule_has_own_icon(self):
        html = self.c.get(reverse("dashboard_menu")).content.decode()
        self.assertIn('<circle cx="12" cy="12" r="9"/>', html)

    def test_salary_rate_form_is_collapsed(self):
        TeacherRate.objects.create(teacher=self.t, mode="percent", rate=Decimal("30"))
        html = self.c.get(reverse("dashboard_salary")).content.decode()
        self.assertIn("<details", html)
        self.assertIn("Tahrirlash", html)

    def test_students_filters_use_short_labels(self):
        html = self.c.get(reverse("dashboard_students")).content.decode()
        self.assertIn("Fan: hammasi", html)
        self.assertIn("Guruh: hammasi", html)

    def test_pay_tabs_do_not_wrap(self):
        html = self.c.get(reverse("dashboard_payment")).content.decode()
        self.assertIn("whitespace-nowrap", html)


class OutboxPageTests(TestCase):
    def setUp(self):
        self.fin = User.objects.create_user("ob_fin", password="x", role="finance")
        self.t = User.objects.create_user("ob_t", password="x", role="teacher")
        OutboxMessage.objects.create(chat_id=111, text="Salom", status="failed", attempts=5)

    def test_banner_links_to_list_and_retry_requeues(self):
        c = Client(); c.force_login(self.fin)
        home = c.get("/dashboard/").content.decode()
        self.assertIn(reverse("dashboard_outbox"), home)
        self.assertContains(c.get(reverse("dashboard_outbox")), "Salom")
        c.post(reverse("dashboard_outbox_retry"))
        self.assertEqual(OutboxMessage.objects.get().status, "pending")

    def test_teacher_cannot_open(self):
        c = Client(); c.force_login(self.t)
        self.assertNotEqual(c.get(reverse("dashboard_outbox")).status_code, 200)
        c.post(reverse("dashboard_outbox_retry"))
        self.assertEqual(OutboxMessage.objects.get().status, "failed")
