from decimal import Decimal

from django.test import TestCase

from core.models import Course, Enrollment, Group, Student, Test, TestResult, User
from core.rankings import overall_standings
from core.telegram_login import make_panel_token


class V32Base(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="admin_v32", password="pass-123-xyz", role="admin")
        self.t1 = User.objects.create_user(username="ustoz_a", password="pass-123-xyz", role="teacher")
        self.t2 = User.objects.create_user(username="ustoz_b", password="pass-123-xyz", role="teacher")
        course = Course.objects.create(name="Ingliz", price=Decimal("400000"))
        self.course = course
        self.g1 = Group.objects.create(price=300000, course=course, name="A1", teacher=self.t1,
                                       schedule="Du-Chor-Ju 18:00", start_date="2026-11-01")
        self.g2 = Group.objects.create(price=300000, course=course, name="B1", teacher=self.t2,
                                       schedule="Se-Pa-Sha 10:00", start_date="2026-11-01")
        self.s1 = Student.objects.create(full_name="Ali Valiyev", phone="+998901000001")
        self.s2 = Student.objects.create(full_name="Vali Aliyev", phone="+998901000002")
        self.e1 = Enrollment.objects.create(student=self.s1, group=self.g1)
        self.e2 = Enrollment.objects.create(student=self.s2, group=self.g2)
        self.test1 = Test.objects.create(group=self.g1, title="A test", max_score=100)
        self.test2 = Test.objects.create(group=self.g2, title="B test", max_score=50)


class OverallRankingTests(V32Base):
    def test_center_wide_and_teacher_scoped_ranking(self):
        TestResult.objects.create(test=self.test1, enrollment=self.e1, score=Decimal("60"))
        TestResult.objects.create(test=self.test2, enrollment=self.e2, score=Decimal("45"))  # 90%

        rows = overall_standings()
        self.assertEqual([r["name"] for r in rows], ["Vali Aliyev", "Ali Valiyev"])
        self.assertEqual([r["rank"] for r in rows], [1, 2])

        mine = overall_standings(teacher=self.t1)
        self.assertEqual([r["name"] for r in mine], ["Ali Valiyev"])


class TeacherScopeTests(V32Base):
    def test_teacher_cannot_open_other_teachers_test(self):
        self.client.force_login(self.t1)
        self.assertEqual(self.client.get(f"/dashboard/testlar/{self.test2.id}/natijalar/").status_code, 404)
        self.assertEqual(self.client.get(f"/dashboard/testlar/{self.test1.id}/natijalar/").status_code, 200)

    def test_teacher_creates_test_only_in_own_group(self):
        self.client.force_login(self.t1)
        url = "/dashboard/testlar/yangi/"
        ok = self.client.post(url, {"group": self.g1.id, "title": "Yangi", "date": "2026-11-14", "max_score": 100})
        self.assertEqual(ok.status_code, 302)
        self.assertTrue(Test.objects.filter(title="Yangi", group=self.g1).exists())

        bad = self.client.post(url, {"group": self.g2.id, "title": "Begona", "date": "2026-11-14", "max_score": 100})
        self.assertEqual(bad.status_code, 200)  # forma xato ko'rsatadi
        self.assertFalse(Test.objects.filter(title="Begona").exists())


class ScoreEntryTests(V32Base):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.t1)
        self.url = f"/dashboard/testlar/{self.test1.id}/natijalar/"
        self.s3 = Student.objects.create(full_name="Karim Karimov", phone="+998901000003")
        self.e3 = Enrollment.objects.create(student=self.s3, group=self.g1)

    def test_saves_scores_with_comma_decimal(self):
        response = self.client.post(self.url, {f"score_{self.e1.id}": "85,5", f"score_{self.e3.id}": ""})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(TestResult.objects.get(enrollment=self.e1).score, Decimal("85.5"))
        self.assertFalse(TestResult.objects.filter(enrollment=self.e3).exists())

    def test_invalid_value_saves_nothing(self):
        response = self.client.post(self.url, {f"score_{self.e1.id}": "70", f"score_{self.e3.id}": "150"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(TestResult.objects.exists())

    def test_empty_value_removes_old_result(self):
        TestResult.objects.create(test=self.test1, enrollment=self.e1, score=Decimal("50"))
        self.client.post(self.url, {f"score_{self.e1.id}": "", f"score_{self.e3.id}": ""})
        self.assertFalse(TestResult.objects.filter(enrollment=self.e1).exists())


class PanelLoginNextTests(V32Base):
    def setUp(self):
        super().setUp()
        self.t1.telegram_id = 1001
        self.t1.save(update_fields=["telegram_id"])
        self.token = make_panel_token(1001)

    def test_dashboard_next_is_used(self):
        response = self.client.get("/tg/login/", {"t": self.token, "next": "/dashboard/testlar/"})
        self.assertRedirects(response, "/dashboard/testlar/", fetch_redirect_response=False)

    def test_external_next_is_ignored(self):
        response = self.client.get("/tg/login/", {"t": self.token, "next": "https://evil.example/"})
        self.assertRedirects(response, "/dashboard/", fetch_redirect_response=False)


class StaffTests(V32Base):
    def test_admin_creates_teacher_without_password(self):
        self.client.force_login(self.admin)
        response = self.client.post("/dashboard/ustoz/qoshish/", {
            "username": "Yangi Ustoz", "phone": "+998901000009", "subject": self.course.id,
        })
        self.assertEqual(response.status_code, 302)
        teacher = User.objects.get(username="Yangi Ustoz")
        self.assertEqual(teacher.role, User.Role.TEACHER)
        self.assertFalse(teacher.has_usable_password())

    def test_teacher_cannot_create_teacher(self):
        self.client.force_login(self.t1)
        self.assertEqual(self.client.get("/dashboard/ustoz/qoshish/").status_code, 403)

    def test_profile_update(self):
        self.client.force_login(self.t1)
        response = self.client.post("/dashboard/profil/", {
            "section": "info", "username": "ustoz_a2", "phone": "+998901000011",
        })
        self.assertEqual(response.status_code, 302)
        self.t1.refresh_from_db()
        self.assertEqual(self.t1.username, "ustoz_a2")


class StudentsPageTests(V32Base):
    def test_admin_search_filters_students(self):
        TestResult.objects.create(test=self.test1, enrollment=self.e1, score=Decimal("60"))
        self.client.force_login(self.admin)
        response = self.client.get("/dashboard/oquvchilar/", {"q": "Ali Valiyev"})
        self.assertContains(response, "Ali Valiyev")
        self.assertNotContains(response, "Vali Aliyev")

    def test_teacher_sees_only_own_students(self):
        self.client.force_login(self.t1)
        response = self.client.get("/dashboard/oquvchilar/")
        self.assertContains(response, "Ali Valiyev")
        self.assertNotContains(response, "Vali Aliyev")
