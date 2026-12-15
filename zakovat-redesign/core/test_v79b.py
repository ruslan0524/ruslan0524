"""v79: to'lovdan keyin to'lovlar sahifasi; guruhlar fan bo'yicha."""
import datetime
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from .models import Course, Group, Student, User
from .students_service import enroll


class PaymentRedirectAndGroupingTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("a79b", password="x", role="admin", is_staff=True)
        t = User.objects.create_user("t79b", password="x", role="teacher")
        self.groups = []
        for course, name in (("Ingliz tili", "G1"), ("Matematika", "M1"), ("Ingliz tili", "G2")):
            c, _ = Course.objects.get_or_create(name=course, defaults={"duration_months": 6})
            self.groups.append(Group.objects.create(course=c, name=name, teacher=t, schedule="Du-Chor-Ju 18:00",
                                                    price=Decimal("200000"), start_date=datetime.date(2026, 1, 1)))
        self.student = Student.objects.create(full_name="Test Bola", phone="+998901112233")
        self.enr, _ = enroll(self.student, self.groups[0], joined_on=datetime.date(2026, 11, 1), source="import")
        self.client.force_login(self.admin)

    def test_payment_redirects_to_payments_page(self):
        r = self.client.post(reverse("dashboard_payment"), {
            "student_id": self.student.id, "method": "cash", "enrollment": [self.enr.id],
            f"amount_{self.enr.id}": "100000"})
        self.assertRedirects(r, reverse("dashboard_payment"), fetch_redirect_response=False)

    def test_students_page_lists_fans_then_groups_then_students(self):
        html = self.client.get(reverse("dashboard_students")).content.decode()
        self.assertIn("2 ta guruh", html)
        self.assertIn(reverse("dashboard_course_detail", args=[self.groups[0].course_id]), html)
        self.assertNotIn(reverse("dashboard_group_detail", args=[self.groups[0].id]), html)  # guruh — fan ichida
        fan = self.client.get(reverse("dashboard_course_detail", args=[self.groups[0].course_id])).content.decode()
        self.assertIn(reverse("dashboard_group_detail", args=[self.groups[0].id]), fan)
        self.assertIn(reverse("dashboard_group_detail", args=[self.groups[2].id]), fan)
        self.assertNotIn(reverse("dashboard_group_detail", args=[self.groups[1].id]), fan)  # boshqa fan
        grp = self.client.get(reverse("dashboard_group_detail", args=[self.groups[0].id])).content.decode()
        self.assertIn("Test Bola", grp)
        self.assertIn(reverse("dashboard_course_detail", args=[self.groups[0].course_id]), grp)  # orqaga — fanga
        stud = self.client.get(reverse("dashboard_students")).content.decode()
        self.assertIn("Test Bola", stud)

    def test_attendance_grouped_by_course(self):
        for url in (reverse("dashboard_attendance_index"),):
            html = self.client.get(url).content.decode()
            self.assertLess(html.index("Ingliz tili"), html.index("Matematika"), url)
            self.assertIn("2 ta guruh", html, url)


class BackButtonTests(TestCase):
    def test_subpages_use_single_back_button(self):
        admin = User.objects.create_user("a79d", password="x", role="admin", is_staff=True)
        self.client.force_login(admin)
        for name in ("dashboard_report", "dashboard_courses",
                     "dashboard_teachers", "dashboard_tests", "dashboard_rankings"):
            html = self.client.get(reverse(name)).content.decode()
            self.assertIn("rotate-180", html, name)   # yagona «orqaga» tugmasi (_back.html)
            self.assertNotIn("← ", html, name)        # eski oddiy havola yo'q

    def test_payment_pages_are_tabs_without_back_button(self):
        admin = User.objects.create_user("a80t", password="x", role="admin", is_staff=True)
        self.client.force_login(admin)
        for name in ("dashboard_payment", "dashboard_payment_status", "dashboard_expenses"):
            html = self.client.get(reverse(name)).content.decode()
            self.assertIn("To'lovlar bo'limi", html, name)       # To'lov / Holat / Chiqimlar o'tkazgichi
            self.assertNotIn("rotate-180", html, name)           # «Orqaga» tugmasi yo'q: pastki menyudagi bo'lim
        html = self.client.get(reverse("dashboard_menu")).content.decode()
        self.assertNotIn('zk-menu-title">To\'lov holati', html)  # «Boshqa» ichida takror yo'q
        self.assertNotIn('zk-menu-title">Chiqimlar', html)

    def test_password_form_is_styled_uzbek(self):
        teacher = User.objects.create_user("t79d", password="x", role="teacher")
        self.client.force_login(teacher)
        html = self.client.get(reverse("dashboard_me")).content.decode()
        self.assertIn("Eski parol", html)
        self.assertIn("zk-input", html)
        self.assertNotIn("Old password", html)
