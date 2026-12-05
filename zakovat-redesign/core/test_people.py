from datetime import date
from decimal import Decimal

from django.test import TestCase

from core.models import Attendance, Course, Enrollment, Group, Lesson, Payment, Student, User


class PeopleTests(TestCase):
    def setUp(self):
        self.boss = User.objects.create_user(username="boss2", password="pass-123-xyz", role="admin")
        self.teacher = User.objects.create_user(username="ustoz3", password="pass-123-xyz", role="teacher",
                                                first_name="Ali", last_name="Karimov")
        self.other = User.objects.create_user(username="ustoz4", password="pass-123-xyz", role="teacher")
        course = Course.objects.create(name="Nemis", price=Decimal("1000000"))
        g1 = Group.objects.create(price=300000, course=course, name="A1-1", teacher=self.teacher,
                                  schedule="Du 18:00", start_date=date(2026, 1, 1))
        g2 = Group.objects.create(price=300000, course=course, name="A1-2", teacher=self.other,
                                  schedule="Se 18:00", start_date=date(2026, 1, 1))
        self.student = Student.objects.create(full_name="Azizbek Usubjonov", phone="+998505803813")
        self.enrollment = Enrollment.objects.create(student=self.student, group=g1)
        Payment.objects.create(enrollment=self.enrollment, amount=Decimal("400000"))
        lesson = Lesson.objects.create(group=g1, date=date(2026, 1, 5), topic="Salom")
        Attendance.objects.create(lesson=lesson, enrollment=self.enrollment, status="present")
        self.hidden = Student.objects.create(full_name="Boshqa Talaba", phone="+998901")
        Enrollment.objects.create(student=self.hidden, group=g2)

    def test_admin_profile_shows_finance(self):
        self.client.force_login(self.boss)
        response = self.client.get(f"/dashboard/oquvchilar/{self.student.id}/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Jami kerak")
        self.assertContains(response, "AU")

    def test_teacher_profile_hides_finance(self):
        self.client.force_login(self.teacher)
        response = self.client.get(f"/dashboard/oquvchilar/{self.student.id}/")
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Jami kerak")
        self.assertContains(response, "Keldi")

    def test_teacher_cannot_open_other_group_student(self):
        self.client.force_login(self.teacher)
        response = self.client.get(f"/dashboard/oquvchilar/{self.hidden.id}/")
        self.assertEqual(response.status_code, 404)

    def test_teachers_page_is_admin_only(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get("/dashboard/ustozlar/").status_code, 403)
        self.client.force_login(self.boss)
        response = self.client.get("/dashboard/ustozlar/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ali Karimov")

    def test_students_search(self):
        self.client.force_login(self.boss)
        response = self.client.get("/dashboard/oquvchilar/?q=Azizbek")
        self.assertContains(response, "Azizbek Usubjonov")
        self.assertNotContains(response, "Boshqa Talaba")
