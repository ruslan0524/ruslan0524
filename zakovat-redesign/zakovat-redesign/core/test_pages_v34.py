from datetime import date
from decimal import Decimal

from django.test import TestCase

import bot_panels
from core.models import Course, Enrollment, Group, Student, User


class DashboardSplitTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="v34_admin", password="x-pass-123", role="admin")
        self.teacher = User.objects.create_user(username="v34_ustoz", password="x-pass-123", role="teacher")
        course = Course.objects.create(name="Biologiya", price=Decimal("400000"))
        self.group = Group.objects.create(price=300000, course=course, name="B1", teacher=self.teacher,
                                          schedule="Du-Chor 18:00", start_date=date(2026, 1, 1))
        self.student = Student.objects.create(full_name="Sanjar Ota", phone="+998900000401")
        Enrollment.objects.create(student=self.student, group=self.group)

    def test_home_is_statistics_only(self):
        self.client.force_login(self.admin)
        home = self.client.get("/dashboard/")
        self.assertEqual(home.status_code, 200)
        self.assertContains(home, "Kurslar")
        self.assertContains(home, "Oxirgi amallar")
        self.assertNotContains(home, f"/dashboard/davomat/{self.group.id}/")
        self.assertNotContains(home, "belgilandi")

    def test_attendance_index_has_group_and_link_for_admin(self):
        self.client.force_login(self.admin)
        response = self.client.get("/dashboard/davomat/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f"/dashboard/davomat/{self.group.id}/")

    def test_menu_contains_finance_only_for_admin(self):
        self.client.force_login(self.admin)
        self.assertContains(self.client.get("/dashboard/menu/"), "Lidlar")  # moliya bo'limlari faqat admin/moliya uchun
        self.client.force_login(self.teacher)
        teacher_menu = self.client.get("/dashboard/menu/")
        self.assertContains(teacher_menu, "Reyting")
        self.assertNotContains(teacher_menu, "Hisobot")

    def test_rankings_page_loads(self):
        self.client.force_login(self.teacher)
        response = self.client.get("/dashboard/reyting/", {"guruh": self.group.id})
        self.assertContains(response, "Markaz reytingi")
        self.assertContains(response, "B1")

    def test_students_page_shows_groups_block(self):
        self.client.force_login(self.admin)
        response = self.client.get("/dashboard/oquvchilar/")
        self.assertContains(response, "Guruhlar")
        self.assertContains(response, "Biologiya")

    def test_bottom_menu_items(self):
        """v92: admin/moliya 5 ta (To'lovlar qo'shildi), qolganlar 4 ta."""
        self.client.force_login(self.admin)
        html = self.client.get("/dashboard/").content.decode()
        start = html.index('<nav aria-label="Asosiy menyu"')
        nav = html[start:html.index("</nav>", start)]
        self.assertEqual(nav.count("<a href"), 5)
        for label in ("Bosh sahifa", "O'quvchilar", "Davomat", "To'lovlar", "Boshqa"):
            self.assertIn(label, nav)


class BotThreeButtonsTests(TestCase):
    def test_every_role_has_exactly_three_buttons(self):
        for role in ("admin", "finance", "teacher", "student", "parent"):
            rows = bot_panels._menu_rows(role)
            expected = 4 if role == "teacher" else 3  # ustoz botda davomat tugmasini ham ko'radi (v61)
            self.assertEqual(sum(len(r) for r in rows), expected, role)

    def test_management_buttons_are_gone(self):
        all_texts = {t for role in ("admin", "teacher", "student") for row in bot_panels._menu_rows(role) for t in row}
        for forbidden in ("O'quvchilar", "To'lov", "Guruhlar", "Qarzdorlar"):
            self.assertFalse(any(forbidden in t for t in all_texts), forbidden)
