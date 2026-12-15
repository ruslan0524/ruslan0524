"""v45: maxsus dropdown (asl select yashirin), checkbox kartochkalari, bir nechta guruhga yozish."""

from decimal import Decimal

from django.urls import reverse

from core.models import Course, Enrollment, Group, User
from core.test_v38 import V38Base


class CustomSelectAndEnrollTests(V38Base):
    def test_base_loads_custom_select_script(self):
        self.client.force_login(self.admin)
        html = self.client.get(reverse("dashboard_home")).content.decode()
        self.assertIn("core/zk-select.js", html)

    def test_enroll_page_renders_checkbox_cards(self):
        self.client.force_login(self.admin)
        html = self.client.get(reverse("dashboard_student_enroll", args=[self.student.id])).content.decode()
        self.assertIn("zk-checks", html)

    def test_enroll_adds_one_group_from_checkbox(self):
        german = Course.objects.create(name="Nemis tili", price=Decimal("300000"))
        teacher2 = User.objects.create_user(username="de_v45", password="pass-123-xyz", role="teacher", subject=german)
        group = Group.objects.create(price=300000, course=german, name="A1", teacher=teacher2,
                                     schedule="Se-Pa 10:00", start_date="2026-11-01")
        self.client.force_login(self.admin)
        response = self.client.post(reverse("dashboard_student_enroll", args=[self.student.id]), {
            "groups": [group.id], "discount": "0",
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Enrollment.objects.filter(student=self.student, group=group).exists())

    def test_same_course_second_group_is_allowed_when_times_differ(self):  # v77: bir fan, ikki guruh
        other_teacher = User.objects.create_user(username="ing2_v45", password="pass-123-xyz", role="teacher",
                                                 subject=self.course)
        second = Group.objects.create(price=300000, course=self.course, name="B1", teacher=other_teacher,
                                      schedule="Se-Pa 10:00", start_date="2026-11-01")
        before = Enrollment.objects.filter(student=self.student).count()
        self.client.force_login(self.admin)
        self.client.post(reverse("dashboard_student_enroll", args=[self.student.id]), {
            "groups": [second.id], "discount": "0",
        })
        self.assertEqual(Enrollment.objects.filter(student=self.student).count(), before + 1)
