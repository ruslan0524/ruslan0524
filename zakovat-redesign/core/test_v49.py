import re
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo
from unittest.mock import patch

from asgiref.sync import async_to_sync
from django.test import TestCase

from core import attendance_rules as rules
from core.models import Course, Enrollment, Group, Payment, Student, User

TZ = ZoneInfo("Asia/Tashkent")


class SiblingsAndPhonesTests(TestCase):
    def test_siblings_share_one_phone_and_parent_links_all(self):
        import bot  # noqa: F401  (link funksiyasi bot.py da)
        from bot import link_student_by_phone
        Student.objects.create(full_name="Aziz Ota", phone="+998900000801", parent_phone="+998909990001")
        Student.objects.create(full_name="Dilnoza Ota", phone="+998900000802", parent_phone="+998909990001")
        result = async_to_sync(link_student_by_phone)(9001, "+998909990001", as_parent=True)
        students, kind = result
        self.assertEqual(kind, "parent")
        self.assertEqual(sorted(s.full_name for s in students), ["Aziz Ota", "Dilnoza Ota"])
        self.assertEqual(Student.objects.filter(parent_telegram_id=9001).count(), 2)

    def test_child_of_other_parent_is_not_taken(self):
        from bot import link_student_by_phone
        Student.objects.create(full_name="Begona", phone="+998900000803", parent_phone="+998909990002",
                               parent_telegram_id=9100)
        self.assertIsNone(async_to_sync(link_student_by_phone)(9101, "+998909990002", as_parent=True))


class TeacherWithOwnChildTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user(username="v49_ustoz", password="x-pass-123", role="teacher",
                                                telegram_id=500)
        other = User.objects.create_user(username="v49_boshqa", password="x-pass-123", role="teacher")
        course = Course.objects.create(name="Nemis tili", price=Decimal("600000"))
        self.own_group = Group.objects.create(price=300000, course=course, name="N1", teacher=self.teacher,
                                              schedule="Du 18:00", start_date=date(2026, 1, 1))
        other_group = Group.objects.create(price=300000, course=course, name="N2", teacher=other,
                                           schedule="Se 18:00", start_date=date(2026, 1, 1))
        self.child = Student.objects.create(full_name="Ustozning Farzandi", phone="+998900000811",
                                            parent_telegram_id=500)
        Enrollment.objects.create(student=self.child, group=other_group)
        self.stranger = Student.objects.create(full_name="Begona Oquvchi", phone="+998900000812")
        Enrollment.objects.create(student=self.stranger, group=other_group)

    def test_teacher_sees_own_child_profile_but_not_strangers(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(f"/dashboard/oquvchilar/{self.child.id}/").status_code, 200)
        self.assertEqual(self.client.get(f"/dashboard/oquvchilar/{self.stranger.id}/").status_code, 404)

    def test_home_shows_own_children_section(self):
        self.client.force_login(self.teacher)
        home = self.client.get("/dashboard/")
        self.assertContains(home, "Mening farzandlarim")
        self.assertContains(home, "Ustozning Farzandi")
        self.assertNotContains(home, "Begona Oquvchi")

    def test_menu_offers_child_button_only_when_child_exists(self):
        import bot_panels
        flat = [t for r in bot_panels._menu_rows("teacher", has_children=True) for t in r]
        self.assertIn(bot_panels.BTN_CHILD, flat)
        flat = [t for r in bot_panels._menu_rows("teacher") for t in r]
        self.assertNotIn(bot_panels.BTN_CHILD, flat)


class CourseNavigationAndFiltersTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="v49_admin", password="x-pass-123", role="admin")
        t = User.objects.create_user(username="v49_t2", password="x-pass-123", role="teacher")
        self.math = Course.objects.create(name="Matematika", price=Decimal("500000"))
        self.english = Course.objects.create(name="Ingliz tili", price=Decimal("600000"))
        self.mg = Group.objects.create(price=300000, course=self.math, name="M1", teacher=t, schedule="Du 18:00", start_date=date(2026, 1, 1))
        self.eg = Group.objects.create(price=300000, course=self.english, name="I1", teacher=t, schedule="Se 18:00", start_date=date(2026, 1, 1))
        self.debtor = Student.objects.create(full_name="Qarzdor Talaba", phone="+998900000821")
        self.payer = Student.objects.create(full_name="Tolagan Talaba", phone="+998900000822")
        Enrollment.objects.create(student=self.debtor, group=self.mg)
        pe = Enrollment.objects.create(student=self.payer, group=self.eg)
        Payment.objects.create(enrollment=pe, amount=Decimal("600000"), method="cash")
        self.client.force_login(self.admin)

    def test_course_detail_page_lists_its_groups(self):
        response = self.client.get(f"/dashboard/fanlar/{self.math.id}/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "M1")
        # CSRF tokeni tasodifiy harflardan iborat: unda «I1» uchrab qolmasligi uchun token qiymatlarini olib tashlaymiz
        page = re.sub(r"[A-Za-z0-9]{32,}", "", response.content.decode())
        self.assertNotIn("I1", page)

    def test_home_course_items_link_to_course_page(self):
        home = self.client.get("/dashboard/").content.decode()
        self.assertIn(f"/dashboard/oquvchilar/?fan={self.math.id}", home)
        self.assertIn(f"/dashboard/oquvchilar/?fan={self.english.id}", home)

    def test_students_filter_by_course(self):
        response = self.client.get("/dashboard/oquvchilar/", {"fan": self.math.id})
        self.assertContains(response, "Qarzdor Talaba")
        self.assertNotContains(response, "Tolagan Talaba")

    def test_financial_indicators_green_and_red(self):
        html = self.client.get("/dashboard/oquvchilar/").content.decode()
        self.assertIn("bg-rose-500", html)     # qarzdor
        self.assertIn("bg-emerald-500", html)  # to'langan
        self.assertIn('id="live-q"', html)     # tezkor qidiruv

    def test_group_filter_and_live_search_markup(self):
        response = self.client.get("/dashboard/oquvchilar/", {"guruh": self.eg.id})
        self.assertContains(response, "Tolagan Talaba")
        self.assertNotContains(response, "Qarzdor Talaba")


class AttendanceUntilEndOfDayTests(TestCase):
    def setUp(self):
        t = User.objects.create_user(username="v49_davomat", password="x-pass-123", role="teacher")
        course = Course.objects.create(name="Fizika", price=Decimal("400000"))
        self.group = Group.objects.create(price=300000, course=course, name="F1", teacher=t, schedule="Du 18:00", start_date=date(2026, 1, 1))

    def test_open_from_start_until_end_of_day(self):
        for hour, minute in ((17, 50), (18, 0), (21, 30), (23, 59)):
            moment = datetime(2026, 11, 16, hour, minute, tzinfo=TZ)  # dushanba
            with patch("core.attendance_rules._now", return_value=moment):
                self.assertEqual(rules.schedule_state(self.group)["state"], "open", (hour, minute))
