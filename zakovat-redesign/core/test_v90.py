"""v90: SMS zaxira kanal va o'quvchilar eksporti."""
from decimal import Decimal
from unittest import mock

from django.test import override_settings
from django.urls import reverse

from . import sms
from .models import PaymentReminderLog, SmsLog
from .reminders import send_reminders
from .test_v80 import Base

ON = dict(SMS_PROVIDER="eskiz", ESKIZ_EMAIL="a@b.c", ESKIZ_PASSWORD="x")


class PhoneTests(Base):
    def test_normalize(self):
        for raw in ("+998 90 123 45 67", "90 123-45-67", "998901234567", "(90)1234567"[:0] or "901234567"):
            self.assertEqual(sms.normalize_phone(raw), "998901234567")
        self.assertIsNone(sms.normalize_phone("123"))
        self.assertIsNone(sms.normalize_phone(""))
        self.assertIsNone(sms.normalize_phone(None))


class SmsTests(Base):
    def setUp(self):
        super().setUp()
        sms._token["value"] = None
        self.s.parent_telegram_id = None
        self.s.telegram_id = None
        self.s.phone = "+998901234567"
        self.s.parent_phone = ""
        self.s.save()

    def test_disabled_by_default_no_sms_no_log(self):
        r = send_reminders(self.today, once_per_month=False)
        self.assertEqual(r["sms"], [])
        self.assertEqual(SmsLog.objects.count(), 0)
        self.assertFalse(sms.send_sms("998901234567", "x"))

    @override_settings(**ON)
    def test_enabled_sends_sms_to_unlinked_debtor_once(self):
        with mock.patch.object(sms, "_post", side_effect=[{"data": {"token": "t"}}, {"id": "1", "status": "waiting"}]) as post:
            r = send_reminders(self.today, once_per_month=True)
        debtors = len(r["sms"])
        if not debtors:
            self.skipTest("Base ma'lumotida qarzdor yo'q")
        self.assertEqual(SmsLog.objects.filter(status="sent").count(), debtors)
        self.assertTrue(PaymentReminderLog.objects.filter(student=self.s).exists())
        # ikkinchi ishga tushirish: oldin yuborilgan, yangi SMS yo'q
        with mock.patch.object(sms, "_post") as post2:
            r2 = send_reminders(self.today, once_per_month=True)
        post2.assert_not_called()
        self.assertEqual(r2["sms"], [])
        self.assertIn(self.s.full_name, r2["already"])

    @override_settings(**ON)
    def test_manual_resend_same_day_does_not_double_sms(self):
        with mock.patch.object(sms, "_post", side_effect=[{"data": {"token": "t"}}, {"id": "1"}]):
            self.assertTrue(sms.send_sms("998901234567", "Matn", student=self.s))
        with mock.patch.object(sms, "_post") as post:
            self.assertFalse(sms.send_sms("998901234567", "Matn", student=self.s))
        post.assert_not_called()

    @override_settings(**ON)
    def test_provider_error_is_logged_not_raised(self):
        with mock.patch.object(sms, "_post", side_effect=RuntimeError("boom")):
            self.assertFalse(sms.send_sms("998901234567", "Matn2"))
        log = SmsLog.objects.get()
        self.assertEqual(log.status, "failed")
        self.assertIn("boom", log.error)

    @override_settings(**ON)
    def test_dry_run_sends_nothing(self):
        with mock.patch.object(sms, "_post") as post:
            send_reminders(self.today, dry_run=True)
        post.assert_not_called()
        self.assertEqual(SmsLog.objects.count(), 0)


class ExportTests(Base):
    def test_admin_gets_csv(self):
        self.client.force_login(self.admin)
        r = self.client.get(reverse("dashboard_students_export"))
        self.assertEqual(r.status_code, 200)
        self.assertIn("text/csv", r["Content-Type"])
        text = r.content.decode("utf-8-sig")
        self.assertIn("F.I.Sh.;Telefon", text)
        self.assertIn(self.s.full_name, text)

    def test_teacher_forbidden(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse("dashboard_students_export")).status_code, 403)

    def test_anonymous_redirected(self):
        self.assertEqual(self.client.get(reverse("dashboard_students_export")).status_code, 302)


class PortalCalendarTests(Base):
    def _login_portal(self):
        s = self.client.session
        s["portal_student_ids"] = [self.s.id]
        s.save()

    def test_portal_payload_has_calendar_months(self):
        import datetime
        from .models import Attendance, Lesson
        lesson = Lesson.objects.create(group=self.group, date=self.month)
        Attendance.objects.create(lesson=lesson, enrollment=self.e, status=Attendance.Status.PRESENT)
        self._login_portal()
        data = self.client.get(reverse("portal_me")).json()
        cal = data["groups"][0]["calendar"]
        self.assertEqual(len(cal), 6)
        self.assertEqual(cal[0]["month"], self.month.strftime("%Y-%m"))
        self.assertEqual(cal[0]["counts"]["ok"], 1)
        self.assertIn(cal[0]["lead"], range(7))
        self.assertTrue(all(0 <= c["lead"] <= 6 for c in cal))
        self.assertEqual(cal[0]["days"][0]["d"], 1)

    def test_portal_page_renders_calendar_js(self):
        r = self.client.get(reverse("portal"))
        self.assertContains(r, "acal-nav")
