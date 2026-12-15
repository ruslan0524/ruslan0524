import base64
from datetime import date
from decimal import Decimal
from urllib.parse import parse_qs, urlparse

from django.test import TestCase, override_settings
from django.utils import timezone

import bot_panels
from core import online_pay
from core.models import Course, Enrollment, Group, OutboxMessage, Student, User
from core.reminders import send_reminders

PAY = dict(PAYME_MERCHANT_ID="m123", PAYME_ACCOUNT_FIELD="enrollment_id", CLICK_SERVICE_ID="555", CLICK_MERCHANT_ID="777")


class OnlinePayTests(TestCase):
    def setUp(self):
        t = User.objects.create_user("op_t", password="x", role="teacher")
        course = Course.objects.create(name="Ingliz", price=Decimal("400000"))
        group = Group.objects.create(course=course, name="E1", teacher=t, price=400000, schedule="Du 10:00",
                                     start_date=timezone.localdate().replace(day=1) - timezone.timedelta(days=40))
        self.student = Student.objects.create(full_name="Vali Karimov", phone="+998901112200", parent_telegram_id=4242)
        self.enr = Enrollment.objects.create(student=self.student, group=group)

    def test_disabled_without_settings(self):
        self.assertFalse(online_pay.enabled())
        self.assertEqual(online_pay.student_pay_options(self.student), [])

    @override_settings(**PAY)
    def test_links_carry_enrollment_and_amount(self):
        [o] = online_pay.student_pay_options(self.student)
        self.assertGreater(o["amount"], 0)
        links = dict(o["links"])
        raw = base64.b64decode(links["Payme"].rsplit("/", 1)[1]).decode()
        self.assertIn("m=m123", raw)
        self.assertIn(f"ac.enrollment_id={self.enr.id}", raw)
        self.assertIn(f"a={o['amount'] * 100}", raw)
        q = parse_qs(urlparse(links["Click"]).query)
        self.assertEqual(q["service_id"], ["555"])
        self.assertEqual(q["merchant_id"], ["777"])
        self.assertEqual(q["transaction_param"], [str(self.enr.id)])
        self.assertEqual(q["amount"], [str(o["amount"])])

    @override_settings(PAYME_MERCHANT_ID="m123")
    def test_only_payme_when_click_is_not_set(self):
        [o] = online_pay.student_pay_options(self.student)
        self.assertEqual([n for n, _ in o["links"]], ["Payme"])

    @override_settings(**PAY)
    def test_tiny_amounts_get_no_button(self):
        self.enr.status = Enrollment.Status.LEFT
        self.enr.save()
        cheap = Group.objects.create(course=self.enr.group.course, name="E2", teacher=self.enr.group.teacher, price=500,
                                     schedule="Se 10:00", start_date=timezone.localdate().replace(day=1))
        Enrollment.objects.create(student=self.student, group=cheap)
        self.assertEqual(online_pay.student_pay_options(self.student), [])

    @override_settings(**PAY)
    def test_reminder_carries_pay_buttons(self):
        send_reminders(once_per_month=False)
        msg = OutboxMessage.objects.get(chat_id=4242)
        rows = msg.reply_markup["inline_keyboard"]
        self.assertEqual([b["text"].split(" ·")[0] for b in rows[0]], ["Payme", "Click"])
        self.assertTrue(rows[0][0]["url"].startswith("https://checkout.paycom.uz/"))

    def test_reminder_without_pay_settings_has_no_keyboard(self):
        send_reminders(once_per_month=False)
        self.assertFalse(OutboxMessage.objects.get(chat_id=4242).reply_markup)

    def test_bot_menu_gets_pay_button_only_when_enabled(self):
        flat = lambda **kw: [t for r in bot_panels._menu_rows("parent", **kw) for t in r]
        self.assertNotIn(bot_panels.BTN_PAY, flat())
        self.assertIn(bot_panels.BTN_PAY, flat(pay=True))
        stud = [t for r in bot_panels._menu_rows("student", pay=True) for t in r]
        self.assertIn(bot_panels.BTN_PAY, stud)
        staff = [t for r in bot_panels._menu_rows("admin", pay=True) for t in r]
        self.assertNotIn(bot_panels.BTN_PAY, staff)
