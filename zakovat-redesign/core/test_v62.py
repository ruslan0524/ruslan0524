from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from core.attendance_rules import day_code, parse_schedule, schedule_days_full
from core.ledger import enrollment_ledger
from core.models import Course, Enrollment, Group, Student, User


class ScheduleSingleLogicTests(TestCase):
    def test_full_and_short_day_names_are_the_same(self):
        self.assertEqual(parse_schedule("Seshanba, Payshanba, Shanba 18:00")[0], {"se", "pay", "sha"})
        self.assertEqual(parse_schedule("Se-Pay-Sha 18:00")[0], {"se", "pay", "sha"})
        self.assertEqual(parse_schedule("Dushanba-Chorshanba-Juma 09:30")[0], {"du", "chor", "ju"})
        self.assertEqual(day_code("Yakshanba"), "yak")

    def test_schedule_days_are_shown_in_full_in_week_order(self):
        self.assertEqual(schedule_days_full("Shanba-Seshanba 10:00"), "Seshanba, Shanba")

    def test_saturday_lesson_appears_on_schedule_and_davomat_pages(self):
        t = User.objects.create_user(username="v62_t", password="x-pass-123", role="teacher")
        c = Course.objects.create(name="Shanba fani", price=Decimal("100000"))
        Group.objects.create(price=300000, course=c, name="SH1", teacher=t, schedule="Shanba 10:00", start_date=date(2026, 1, 1))
        self.client.force_login(t)
        schedule_page = self.client.get("/dashboard/jadval/").content.decode()
        self.assertIn("Shanba fani", schedule_page)
        davomat = self.client.get("/dashboard/davomat/").content.decode()
        self.assertIn("Shanba fani", davomat)
        self.assertIn("Shanba", davomat)


class MultiGroupStudentFormTests(TestCase):
    def setUp(self):
        self.finance = User.objects.create_user(username="v62_fin", password="x-pass-123", role="finance")
        t = User.objects.create_user(username="v62_t2", password="x-pass-123", role="teacher")
        self.math = Course.objects.create(name="Matematika", price=Decimal("600000"))
        self.eng = Course.objects.create(name="Ingliz", price=Decimal("600000"))
        self.m1 = Group.objects.create(course=self.math, name="M1", teacher=t, schedule="Du 18:00",
                                       start_date=date(2026, 1, 1), price=Decimal("300000"))
        self.e1 = Group.objects.create(course=self.eng, name="I1", teacher=t, schedule="Se 18:00",
                                       start_date=date(2026, 1, 1), price=Decimal("250000"))
        self.client.force_login(self.finance)

    def test_student_is_enrolled_in_all_selected_groups_with_own_ledger(self):
        self.client.post("/dashboard/oquvchi/qoshish/", {
            "full_name": "Kop Guruhli", "phone": "+998900001201", "parent_phone": "",
            "group": [self.m1.id, self.e1.id], "discount": "0", "joined_on": "2026-11-01",
        })
        st = Student.objects.get(full_name="Kop Guruhli")
        enrollments = Enrollment.objects.filter(student=st)
        self.assertEqual(enrollments.count(), 2)
        dues = sorted(enrollment_ledger(e)[0]["due"] for e in enrollments)  # 1-noyabrdan: to'liq oy
        self.assertEqual(dues, [Decimal("250000"), Decimal("300000")])  # har guruhning o'z narxi

    def test_same_subject_in_two_groups_is_allowed_when_times_differ(self):
        # v77: bir fanning ikki guruhiga yozilish mumkin (dars vaqti to'qnashmasa)
        m2 = Group.objects.create(price=300000, course=self.math, name="M2", teacher=self.m1.teacher, schedule="Se 10:00",
                                  start_date=date(2026, 1, 1))
        self.client.post("/dashboard/oquvchi/qoshish/", {
            "full_name": "Ikki Matem", "phone": "+998900001202", "parent_phone": "",
            "group": [self.m1.id, m2.id], "discount": "0",
        })
        student = Student.objects.get(full_name="Ikki Matem")
        self.assertEqual(student.enrollments.filter(status="active").count(), 2)
