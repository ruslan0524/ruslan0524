from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from core.ledger import enrollment_ledger, month_start, add_months, parse_for_month
from core.models import Course, Enrollment, Group, Payment, Student, User


class MonthlyLedgerTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="v56_admin", password="x-pass-123", role="admin")
        t = User.objects.create_user(username="v56_t", password="x-pass-123", role="teacher")
        # oylik = 300 000 / 3 oy = 100 000 (narx oylik emas, umumiy kurs narxi; har oy bo'linadi)
        course = Course.objects.create(name="Ingliz", price=Decimal("300000"), duration_months=3)
        group = Group.objects.create(course=course, name="I1", teacher=t, schedule="Du 18:00",
                                     start_date=date(2026, 1, 1), price=Decimal("100000"))
        self.student = Student.objects.create(full_name="Oylik Talaba", phone="+998900000901")
        self.e = Enrollment.objects.create(student=self.student, group=group)
        self.cur = month_start(timezone.localdate())

    def test_unpaid_current_month_is_debt(self):
        rows = enrollment_ledger(self.e)
        self.assertEqual(rows[0]["month"], self.cur)
        self.assertEqual(rows[0]["status"], "debt")
        self.assertEqual(rows[0]["due"], Decimal("100000"))
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[1]["status"], "upcoming")

    def test_payment_tagged_for_month_marks_that_month_paid(self):
        Payment.objects.create(enrollment=self.e, amount=Decimal("100000"), for_month=self.cur)
        self.assertEqual(enrollment_ledger(self.e)[0]["status"], "paid")

    def test_untagged_payment_goes_to_oldest_debt_first(self):
        Payment.objects.create(enrollment=self.e, amount=Decimal("150000"))
        rows = enrollment_ledger(self.e)
        self.assertEqual(rows[0]["status"], "paid")
        self.assertEqual(rows[0]["paid"], Decimal("100000"))
        self.assertEqual(rows[1]["paid"], Decimal("50000"))  # qolgani keyingi oyga

    def test_payment_form_stores_selected_month(self):
        self.client.force_login(self.admin)
        month = self.cur.strftime("%Y-%m")
        self.client.post("/dashboard/tolov/", {
            "student_id": self.student.id, "enrollment": [self.e.id],
            f"amount_{self.e.id}": "100000", "method": "cash", "note": "", "for_month": month,
        })
        self.assertTrue(Payment.objects.filter(enrollment=self.e, for_month=self.cur).exists())

    def test_profile_shows_monthly_status(self):
        self.client.force_login(self.admin)
        html = self.client.get(f"/dashboard/oquvchilar/{self.student.id}/").content.decode()
        self.assertIn("Oylik to'lov holati", html)
        self.assertIn("Qarz", html)

    def test_students_indicator_uses_current_month(self):
        self.client.force_login(self.admin)
        dot = "ring-2 ring-white bg-rose-500"  # o'quvchining qizil nuqtasi (legenda nuqtasidan farqli)
        html = self.client.get("/dashboard/oquvchilar/").content.decode()
        self.assertIn(dot, html)
        Payment.objects.create(enrollment=self.e, amount=Decimal("100000"), for_month=self.cur)
        html = self.client.get("/dashboard/oquvchilar/").content.decode()
        self.assertNotIn(dot, html)
        self.assertIn("ring-2 ring-white bg-emerald-500", html)

    def test_helpers(self):
        self.assertEqual(parse_for_month("2026-11"), date(2026, 11, 1))
        self.assertIsNone(parse_for_month("x"))
        self.assertEqual(add_months(date(2026, 11, 1), 2), date(2027, 1, 1))


class NavigationAndBotTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="v56_nav", password="x-pass-123", role="admin")
        t = User.objects.create_user(username="v56_t2", password="x-pass-123", role="teacher")
        course = Course.objects.create(name="Biologiya", price=Decimal("400000"))
        self.group = Group.objects.create(price=300000, course=course, name="B1", teacher=t, schedule="Du 18:00", start_date=date(2026, 1, 1))

    def test_group_card_links_to_group_detail(self):
        self.client.force_login(self.admin)
        html = self.client.get("/dashboard/oquvchilar/").content.decode()
        self.assertIn(f'href="/dashboard/fanlar/{self.group.course_id}/"', html)  # v79: avval fan
        html = self.client.get(f"/dashboard/fanlar/{self.group.course_id}/").content.decode()
        self.assertIn(f'href="/dashboard/guruh/{self.group.id}/"', html)

    def test_group_detail_has_students_and_attendance(self):
        self.client.force_login(self.admin)
        html = self.client.get(f"/dashboard/guruh/{self.group.id}/").content.decode()
        self.assertIn("O'quvchilar", html)
        self.assertIn(f"/dashboard/davomat/{self.group.id}/", html)

    def test_bot_commands_include_start_and_menu(self):
        import bot
        names = [c.command for c in bot.BOT_COMMANDS]
        self.assertIn("start", names)
        self.assertIn("menu", names)
