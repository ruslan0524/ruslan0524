from datetime import date
from decimal import Decimal

from django.test import TestCase, override_settings

from core.models import Course, Enrollment, Group, Student, Test, TestResult, User
from core.tests import TOKEN, make_init_data


class TeacherMultiGroupRegressionTests(TestCase):
    def setUp(self):
        self.t = User.objects.create_user(username="kop_ustoz", password="x-pass-123", role="teacher", telegram_id=501)
        self.other = User.objects.create_user(username="boshqa_ustoz", password="x-pass-123", role="teacher")
        c1 = Course.objects.create(name="Ingliz", price=Decimal("600000"))
        c2 = Course.objects.create(name="Matematika", price=Decimal("500000"))
        self.g1 = Group.objects.create(price=300000, course=c1, name="A1", teacher=self.t, schedule="Du-Chor-Ju 18:00", start_date=date(2026, 1, 1))
        self.g2 = Group.objects.create(price=300000, course=c2, name="M1", teacher=self.t, schedule="Se-Pay 10:00", start_date=date(2026, 1, 1))
        self.g3 = Group.objects.create(price=300000, course=c2, name="Begona", teacher=self.other, schedule="Sha 10:00", start_date=date(2026, 1, 1))
        self.s1 = Student.objects.create(full_name="Ali Ingliz", phone="+998900000101")
        self.s2 = Student.objects.create(full_name="Vali Matem", phone="+998900000102")
        self.s3 = Student.objects.create(full_name="Begona Talaba", phone="+998900000103")
        self.e1 = Enrollment.objects.create(student=self.s1, group=self.g1)
        self.e2 = Enrollment.objects.create(student=self.s2, group=self.g2)
        self.e3 = Enrollment.objects.create(student=self.s3, group=self.g3)
        self.t1 = Test.objects.create(group=self.g1, title="Test-1", date=date(2026, 11, 1), max_score=Decimal("100"))
        self.t2 = Test.objects.create(group=self.g2, title="Test-M", date=date(2026, 11, 2), max_score=Decimal("100"))
        TestResult.objects.create(test=self.t1, enrollment=self.e1, score=Decimal("90"))
        TestResult.objects.create(test=self.t2, enrollment=self.e2, score=Decimal("70"))

    def test_teacher_sees_all_own_groups(self):
        self.client.force_login(self.t)
        home = self.client.get("/dashboard/")
        self.assertContains(home, "Ingliz")
        self.assertContains(home, "Matematika")
        self.assertNotContains(home, "Begona Talaba")
        self.assertNotContains(home, "/dashboard/davomat/%d/" % self.g3.id)

    def test_teacher_tests_list_covers_both_groups(self):
        self.client.force_login(self.t)
        page = self.client.get("/dashboard/testlar/")
        self.assertContains(page, "Test-1")
        self.assertContains(page, "Test-M")

    def test_teacher_can_open_results_of_each_group(self):
        self.client.force_login(self.t)
        self.assertEqual(self.client.get(f"/dashboard/testlar/{self.t1.id}/natijalar/").status_code, 200)
        self.assertEqual(self.client.get(f"/dashboard/testlar/{self.t2.id}/natijalar/").status_code, 200)
        self.assertEqual(self.client.get(f"/dashboard/testlar/{self.t1.id}/natijalar/").status_code, 200)


@override_settings(BOT_TOKEN=TOKEN)
class StudentOwnDataRegressionTests(TestCase):
    def setUp(self):
        t = User.objects.create_user(username="ustoz_x", password="x-pass-123", role="teacher")
        c = Course.objects.create(name="Ingliz", price=Decimal("600000"))
        g = Group.objects.create(price=300000, course=c, name="A1", teacher=t, schedule="Du 18:00", start_date=date(2026, 1, 1))
        self.me = Student.objects.create(full_name="Men Talaba", phone="+998900000201", telegram_id=601)
        self.other = Student.objects.create(full_name="Boshqa Talaba", phone="+998900000202", telegram_id=602)
        self.em = Enrollment.objects.create(student=self.me, group=g)
        self.eo = Enrollment.objects.create(student=self.other, group=g)
        test = Test.objects.create(group=g, title="Quiz", date=date(2026, 11, 1), max_score=Decimal("100"))
        TestResult.objects.create(test=test, enrollment=self.em, score=Decimal("80"))
        TestResult.objects.create(test=test, enrollment=self.eo, score=Decimal("95"))

    def test_student_sees_own_result_and_rank_only(self):
        r = self.client.get("/portal/api/me/", HTTP_X_TELEGRAM_INIT_DATA=make_init_data(601))
        body = r.content.decode()
        self.assertEqual(r.status_code, 200)
        self.assertIn('"rank": 2', body)
        self.assertNotIn("Boshqa Talaba", body)
        self.assertNotIn("95", body)

    def test_student_cannot_open_teacher_pages(self):
        self.assertEqual(self.client.get("/dashboard/testlar/").status_code, 302)
