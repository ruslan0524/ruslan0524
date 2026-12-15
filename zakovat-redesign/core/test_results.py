from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from core.models import Course, Enrollment, Group, Student, Test, TestResult, User
from core.rankings import competition_ranks, enrollment_results, group_standings


class CompetitionRanksTests(TestCase):
    def test_ties_share_rank_and_unranked_go_none(self):
        ranks = competition_ranks({"a": Decimal("90"), "b": Decimal("90"), "c": Decimal("70"), "d": None})
        self.assertEqual(ranks, {"a": 1, "b": 1, "c": 3, "d": None})


class GroupStandingsTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user(username="ustoz_rk", password="pass-123-xyz", role="teacher")
        course = Course.objects.create(name="Matematika", price=Decimal("500000"))
        self.group = Group.objects.create(price=300000, 
            course=course, name="M1", teacher=self.teacher, schedule="Du-Chor-Ju 18:00", start_date="2026-11-01",
        )
        self.other_group = Group.objects.create(price=300000, 
            course=course, name="M2", teacher=self.teacher, schedule="Se-Pa-Sha 10:00", start_date="2026-11-01",
        )
        self.t1 = Test.objects.create(group=self.group, title="1-test", max_score=100)
        self.t2 = Test.objects.create(group=self.group, title="2-test", max_score=50)

        self.ali = self._enroll("Ali", self.group)
        self.vali = self._enroll("Vali", self.group)
        self._enroll("Guli", self.group)  # natijasi yo'q

        TestResult.objects.create(test=self.t1, enrollment=self.ali, score=Decimal("80"))
        TestResult.objects.create(test=self.t2, enrollment=self.ali, score=Decimal("40"))
        TestResult.objects.create(test=self.t1, enrollment=self.vali, score=Decimal("90"))

    def _enroll(self, name, group):
        student = Student.objects.create(full_name=name, phone=f"+99890{Student.objects.count():07d}")
        return Enrollment.objects.create(student=student, group=group)

    def test_percent_and_standings_order(self):
        rows = group_standings(self.group)
        self.assertEqual([r["name"] for r in rows], ["Vali", "Ali", "Guli"])
        self.assertEqual(rows[0]["rank"], 1)
        self.assertEqual(rows[1]["average"], Decimal("80.0"))
        self.assertIsNone(rows[2]["rank"])

    def test_student_outcome_for_profile(self):
        outcome = enrollment_results(self.ali)
        self.assertEqual(outcome["rank"], 2)
        self.assertEqual(outcome["ranked_total"], 2)
        self.assertEqual(outcome["average"], Decimal("80.0"))
        self.assertEqual(len(outcome["results"]), 2)
        self.assertEqual(outcome["results"][0]["percent"], Decimal("80.0"))  # 40/50

    def test_score_above_max_is_rejected(self):
        bad = TestResult(test=self.t2, enrollment=self.vali, score=Decimal("51"))
        with self.assertRaises(ValidationError):
            bad.clean()

    def test_enrollment_from_other_group_is_rejected(self):
        outsider = self._enroll("Karim", self.other_group)
        bad = TestResult(test=self.t1, enrollment=outsider, score=Decimal("50"))
        with self.assertRaises(ValidationError):
            bad.clean()

    def test_portal_api_shows_only_own_rank(self):
        session = self.client.session
        session["portal_student_ids"] = [self.ali.student_id]
        session.save()
        data = self.client.get("/portal/api/me/").json()
        group = data["groups"][0]
        self.assertEqual(group["rank"], 2)
        self.assertEqual(group["ranked_total"], 2)
        self.assertNotIn("Vali", str(data))  # boshqa talabalar ismi chiqmasligi kerak
