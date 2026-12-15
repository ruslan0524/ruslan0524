from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone

import bot_panels
from core import bot_queries as q
from core.models import Attendance, Course, Enrollment, Group, Lesson, Payment, Student, Test, TestResult, User


class ParentCabinetTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user(username="v47_ustoz", password="x-pass-123", role="teacher",
                                                first_name="Dilshod", last_name="Rahimov")
        course = Course.objects.create(name="Matematika", price=Decimal("500000"))
        self.group = Group.objects.create(price=300000, course=course, name="M1", teacher=self.teacher,
                                          schedule="Du-Chor-Ju 18:00", start_date=date(2026, 1, 1))
        self.child = Student.objects.create(full_name="Sardor Karimov", phone="+998900000501",
                                            parent_phone="+998900000502", parent_telegram_id=701)
        self.enrollment = Enrollment.objects.create(student=self.child, group=self.group)
        today = timezone.localdate()
        lesson = Lesson.objects.create(group=self.group, date=today)
        Attendance.objects.create(lesson=lesson, enrollment=self.enrollment, status="present")
        test = Test.objects.create(group=self.group, title="Mavzu testi", date=today, max_score=Decimal("100"))
        TestResult.objects.create(test=test, enrollment=self.enrollment, score=Decimal("85"))
        Payment.objects.create(enrollment=self.enrollment, amount=Decimal("200000"), method="cash")

    def test_parent_menu_has_child_results_button(self):
        rows = bot_panels._menu_rows("parent")
        flat = [t for r in rows for t in r]
        self.assertIn(bot_panels.BTN_CHILD, flat)
        self.assertNotIn(bot_panels.BTN_REPORT, flat)

    def test_child_results_text_has_all_sections(self):
        self.assertEqual([s.id for s in q.children_of(701)], [self.child.id])
        text = q.child_results_text(self.child)
        self.assertIn("Matematika · M1", text)
        self.assertIn("Dilshod Rahimov", text)
        self.assertIn("Shu oy davomati: 100%", text)
        self.assertIn("85/100", text)
        self.assertIn("Mavzu testi", text)
        self.assertIn("Kutilayotgan to'lov:", text)  # 500 000 - 200 000 = 300 000

    def test_child_results_handles_no_tests(self):
        TestResult.objects.all().delete()
        self.assertIn("Hozircha test yo'q.", q.child_results_text(self.child))


class BotAbsenceNotificationTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(username="v47_staff", password="x-pass-123", role="teacher", telegram_id=801)
        course = Course.objects.create(name="Fizika", price=Decimal("400000"))
        group = Group.objects.create(price=300000, course=course, name="F1", teacher=self.staff,
                                     schedule="Du 18:00", start_date=date(2026, 1, 1))
        self.student = Student.objects.create(full_name="Ali Sanjar", phone="+998900000601",
                                              parent_telegram_id=702)
        self.enrollment = Enrollment.objects.create(student=self.student, group=group)
        self.lesson = Lesson.objects.create(group=group, date=timezone.localdate())

    def test_bot_absent_mark_sends_parent_reason_buttons_immediately(self):
        sent = []

        def fake_send(chat_id, text, reply_markup=None):
            sent.append((chat_id, text, reply_markup))
            return True

        with patch("core.notifications.send_telegram", side_effect=fake_send):
            q.set_attendance(self.lesson.id, self.enrollment.id, "a", 801)
            q.set_attendance(self.lesson.id, self.enrollment.id, "a", 801)  # ikkinchi marta yubormaydi
        self.assertEqual(len(sent), 1)
        chat_id, text, markup = sent[0]
        self.assertEqual(chat_id, 702)
        self.assertIn("Ali Sanjar", text)
        labels = [b["text"] for row in markup["inline_keyboard"] for b in row]
        self.assertEqual(labels, ["🤒 Kasal", "🚗 Oilaviy", "✍️ Boshqa"])

    def test_present_mark_does_not_notify_parent(self):
        with patch("core.notifications.send_telegram", return_value=True) as sender:
            q.set_attendance(self.lesson.id, self.enrollment.id, "p", 801)
        sender.assert_not_called()


class PaymentMethodTests(TestCase):
    def test_method_choices_are_the_three_requested(self):
        labels = dict(Payment.Method.choices)
        self.assertEqual(labels["cash"], "Naqd pul")
        self.assertEqual(labels["card"], "Plastik karta")
        self.assertEqual(labels["transfer"], "Click/Payme o'tkazma")
        self.assertEqual(len(labels), 3)

    def test_report_shows_method_breakdown(self):
        admin = User.objects.create_user(username="v47_fin", password="x-pass-123", role="finance")
        course = Course.objects.create(name="Kimyo", price=Decimal("300000"))
        group = Group.objects.create(price=300000, course=course, name="K1", teacher=admin,
                                     schedule="Se 18:00", start_date=date(2026, 1, 1))
        student = Student.objects.create(full_name="Bekzod", phone="+998900000701")
        enrollment = Enrollment.objects.create(student=student, group=group)
        Payment.objects.create(enrollment=enrollment, amount=Decimal("150000"), method="card")
        self.client.force_login(admin)
        month = timezone.localdate().strftime("%Y-%m")
        response = self.client.get(f"/dashboard/hisobot/?oy={month}")
        self.assertContains(response, "Plastik karta")
        self.assertContains(response, "Click/Payme o&#x27;tkazma")
        self.assertIn("150 000", bot_queries_report())


def bot_queries_report():
    return q.report_text()
