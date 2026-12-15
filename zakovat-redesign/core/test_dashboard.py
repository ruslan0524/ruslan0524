from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from core.models import Attendance, Course, Enrollment, Group, Lesson, Student, User


class DashboardTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="admin1", password="pass-123-xyz", role="admin")
        self.teacher = User.objects.create_user(username="ustoz1", password="pass-123-xyz", role="teacher")
        course = Course.objects.create(name="Nemis A1", price=Decimal("500000"))
        self.group = Group.objects.create(price=300000, 
            course=course, name="G1", teacher=self.teacher,
            schedule="Du-Chor-Juma 18:00", start_date=date(2026, 1, 1),
        )
        self.student = Student.objects.create(full_name="Ali Valiyev", phone="+998901111111")
        self.enrollment = Enrollment.objects.create(student=self.student, group=self.group)

    def test_requires_login(self):
        response = self.client.get("/dashboard/")
        self.assertEqual(response.status_code, 302)

    def test_admin_sees_finance_cards(self):
        self.client.force_login(self.admin)
        response = self.client.get("/dashboard/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "To'lov kutilayotganlar")
        self.assertContains(response, "Shu oy tushumi")

    def test_teacher_has_no_finance_data(self):
        self.client.force_login(self.teacher)
        response = self.client.get("/dashboard/")
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "To'lov kutilayotganlar")
        self.assertNotContains(response, "Shu oy tushumi")
        self.assertContains(response, "Nemis A1")

    def test_attendance_is_saved_during_lesson_window(self):
        from datetime import datetime
        from unittest.mock import patch
        from zoneinfo import ZoneInfo
        # 2026-11-16 — dushanba; dars 18:00
        moment = datetime(2026, 11, 16, 18, 5, tzinfo=ZoneInfo("Asia/Tashkent"))
        self.client.force_login(self.teacher)
        url = f"/dashboard/davomat/{self.group.id}/"
        with patch("core.attendance_rules._now", return_value=moment):
            response = self.client.post(url, {f"status_{self.enrollment.id}": "absent", "action": "save"})
        self.assertEqual(response.status_code, 302)
        lesson = Lesson.objects.get(group=self.group, date=moment.date())
        record = Attendance.objects.get(lesson=lesson, enrollment=self.enrollment)
        self.assertEqual(record.status, "absent")
        self.assertEqual(record.marked_by, self.teacher)

    def test_teacher_cannot_open_other_teachers_group(self):
        other = User.objects.create_user(username="ustoz2", password="pass-123-xyz", role="teacher")
        self.client.force_login(other)
        response = self.client.get(f"/dashboard/davomat/{self.group.id}/")
        self.assertEqual(response.status_code, 404)
