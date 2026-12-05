from datetime import date
from decimal import Decimal

from django.test import TestCase, override_settings

from core.models import Attendance, Course, Enrollment, Group, Lesson, Payment, Student, User
from core.tests import TOKEN, make_init_data


@override_settings(BOT_TOKEN=TOKEN)
class ParentPortalTests(TestCase):
    def setUp(self):
        teacher = User.objects.create(username="ustoz", role="teacher")
        course = Course.objects.create(name="Nemis A1", price=Decimal("1000000"))
        group = Group.objects.create(price=300000, course=course, name="A1-1", teacher=teacher,
                                     schedule="Du-Chor-Juma 18:00", start_date=date(2026, 1, 1))
        self.student = Student.objects.create(
            full_name="Farzand Talaba", phone="+998901112233",
            telegram_id=42, parent_telegram_id=77,
        )
        self.enrollment = Enrollment.objects.create(student=self.student, group=group)
        Payment.objects.create(enrollment=self.enrollment, amount=Decimal("300000"), method="transfer")
        lesson = Lesson.objects.create(group=group, date=date(2026, 1, 5), topic="Salom")
        Attendance.objects.create(lesson=lesson, enrollment=self.enrollment, status="present")

    def test_student_gets_student_role(self):
        r = self.client.get("/portal/api/me/", HTTP_X_TELEGRAM_INIT_DATA=make_init_data(42))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["role"], "student")

    def test_parent_sees_child_data_with_parent_role(self):
        r = self.client.get("/portal/api/me/", HTTP_X_TELEGRAM_INIT_DATA=make_init_data(77))
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["role"], "parent")
        self.assertEqual(data["name"], "Farzand Talaba")
        self.assertEqual((data["groups"][0]["monthly_price"], data["groups"][0]["debt"]), (300000, 0))  # joriy oy to'langan

    def test_stranger_is_unauthorized(self):
        r = self.client.get("/portal/api/me/", HTTP_X_TELEGRAM_INIT_DATA=make_init_data(999))
        self.assertEqual(r.status_code, 401)

    def test_one_parent_can_have_several_children(self):
        other = Student.objects.create(full_name="Ikkinchi farzand", phone="+998903334455")
        other.parent_telegram_id = 77
        other.save()
        self.assertEqual(Student.objects.filter(parent_telegram_id=77).count(), 2)
