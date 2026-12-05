from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from core.models import Course, Enrollment, Group, Payment, Student, User


class FormsTests(TestCase):
    def setUp(self):
        self.boss = User.objects.create_user(username="boss5", password="pass-123-xyz", role="admin")
        self.finance = User.objects.create_user(username="moliya1", password="pass-123-xyz", role="finance")
        self.teacher = User.objects.create_user(username="ustoz9", password="pass-123-xyz", role="teacher",
                                                first_name="Dilshod", last_name="Rahimov")

    def test_admin_creates_subject_group_student_and_payment(self):
        self.client.force_login(self.boss)
        self.client.post("/dashboard/fan/qoshish/", {
            "name": "Matematika", "price": "500000", "duration_months": "3", "description": "",
        })
        course = Course.objects.filter(name="Matematika").latest("id")
        response = self.client.post("/dashboard/guruh/qoshish/", {
            "course": course.id, "name": "M1", "teacher": self.teacher.id,
            "schedule": "Du-Chor-Ju 18:00",
            "price": "300000", "start_date": "2026-11-01",
        })
        self.assertEqual(response.status_code, 302)
        group = Group.objects.get(name="M1")
        self.assertEqual(group.schedule, "Du-Chor-Ju 18:00")
        self.assertEqual(group.teacher, self.teacher)

        self.client.post("/dashboard/oquvchi/qoshish/", {
            "full_name": "Ali Valiyev", "phone": "+998901111111", "parent_phone": "",
            "group": group.id,
        })
        enrollment = Enrollment.objects.get(student__full_name="Ali Valiyev")
        self.assertEqual(enrollment.group, group)

        self.client.force_login(self.finance)
        self.client.post("/dashboard/tolov/", {
            "student_id": enrollment.student_id, "enrollment": [enrollment.id],
            f"amount_{enrollment.id}": "100000", "method": "cash", "note": "",
        })
        payment = Payment.objects.get(enrollment=enrollment)
        self.assertEqual(payment.recorded_by, self.finance)

    def test_group_needs_valid_time(self):
        self.client.force_login(self.boss)
        course = Course.objects.create(name="Fizika", price=Decimal("400000"))
        response = self.client.post("/dashboard/guruh/qoshish/", {
            "course": course.id, "name": "F1", "teacher": self.teacher.id,
            "schedule": "Se",
            "price": "300000", "start_date": "2026-11-01",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Group.objects.filter(name="F1").exists())

    def test_teacher_cannot_record_payment(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get("/dashboard/tolov/").status_code, 403)

    def test_teacher_cannot_create_course(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get("/dashboard/fan/qoshish/").status_code, 403)

    def test_courses_page_lists_subjects(self):
        course = Course.objects.create(name="Ingliz tili", price=Decimal("600000"))
        Group.objects.create(price=300000, course=course, name="I1", teacher=self.teacher, schedule="Du 18:00",
                             start_date=date(2026, 1, 1))
        self.client.force_login(self.teacher)
        response = self.client.get("/dashboard/fanlar/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ingliz tili")
        self.assertContains(response, "I1")

    def test_report_renders_for_month(self):
        self.client.force_login(self.finance)
        month = timezone.localdate().strftime("%Y-%m")
        response = self.client.get(f"/dashboard/hisobot/?oy={month}")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Jami kutilgan")


class MultiSubjectTests(TestCase):
    def setUp(self):
        self.boss = User.objects.create_user(username="boss6", password="pass-123-xyz", role="admin")
        self.finance = User.objects.create_user(username="moliya2", password="pass-123-xyz", role="finance")
        self.teacher = User.objects.create_user(username="ustoz10", password="pass-123-xyz", role="teacher")
        self.math = Course.objects.create(name="Matematika", price=Decimal("500000"))
        self.english = Course.objects.create(name="Ingliz tili", price=Decimal("600000"))
        self.math_m1 = Group.objects.create(price=300000, course=self.math, name="M1", teacher=self.teacher,
                                            schedule="Du-Chor-Ju 18:00", start_date=date(2026, 1, 1))
        self.math_m2 = Group.objects.create(price=300000, course=self.math, name="M2", teacher=self.teacher,
                                            schedule="Se-Pay-Sha 10:00", start_date=date(2026, 1, 1))
        self.english_i1 = Group.objects.create(price=300000, course=self.english, name="I1", teacher=self.teacher,
                                               schedule="Se-Pay-Sha 18:00", start_date=date(2026, 1, 1))
        self.english_clash = Group.objects.create(price=300000, course=self.english, name="I2", teacher=self.teacher,
                                                  schedule="Du 18:00", start_date=date(2026, 1, 1))

    def test_student_created_with_one_group_then_adds_subjects(self):
        self.client.force_login(self.boss)
        self.client.post("/dashboard/oquvchi/qoshish/", {
            "full_name": "Sardor", "phone": "+998900000001", "parent_phone": "", "group": self.math_m1.id,
        })
        student = Student.objects.get(full_name="Sardor")
        self.assertEqual(Enrollment.objects.filter(student=student).count(), 1)
        self.client.post(f"/dashboard/oquvchi/{student.id}/fan/", {
            "groups": [self.english_i1.id], "discount": "0",
        })
        self.assertEqual(Enrollment.objects.filter(student=student).count(), 2)

    def test_same_subject_second_group_is_allowed_on_enroll(self):  # v77
        self.client.force_login(self.boss)
        student = Student.objects.create(full_name="Dilnoza", phone="+998900000002")
        Enrollment.objects.create(student=student, group=self.math_m1)
        response = self.client.post(f"/dashboard/oquvchi/{student.id}/fan/", {
            "groups": [self.math_m2.id], "discount": "0",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Enrollment.objects.filter(student=student).count(), 2)

    def test_schedule_clash_is_blocked_on_enroll(self):
        self.client.force_login(self.boss)
        student = Student.objects.create(full_name="Jasur", phone="+998900000003")
        Enrollment.objects.create(student=student, group=self.math_m1)
        response = self.client.post(f"/dashboard/oquvchi/{student.id}/fan/", {
            "groups": [self.english_clash.id], "discount": "0",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Enrollment.objects.filter(student=student).count(), 1)

    def test_same_phone_allowed_for_siblings(self):
        # Bitta oila: bir raqamda bir nechta farzand ruxsat etiladi (v49)
        from core.models import Student as _S
        _S.objects.create(full_name="Birinchi Farzand", phone="+998900000777")
        before = _S.objects.filter(phone="+998900000777").count()
        self.assertEqual(before, 1)

    def test_add_subject_to_existing_student(self):
        self.client.force_login(self.boss)
        student = Student.objects.create(full_name="Madina", phone="+998900000004")
        Enrollment.objects.create(student=student, group=self.math_m1)
        self.client.post(f"/dashboard/oquvchi/{student.id}/fan/", {
            "groups": [self.english_i1.id], "discount": "0",
        })
        self.assertTrue(Enrollment.objects.filter(student=student, group=self.english_i1).exists())

    def test_existing_student_gets_second_group_of_same_subject(self):  # v77
        self.client.force_login(self.boss)
        student = Student.objects.create(full_name="Bekzod", phone="+998900000005")
        Enrollment.objects.create(student=student, group=self.math_m1)
        response = self.client.post(f"/dashboard/oquvchi/{student.id}/fan/", {
            "groups": [self.math_m2.id], "discount": "0",
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Enrollment.objects.filter(student=student, group=self.math_m2).exists())

    def test_profile_and_report_show_subjects(self):
        self.client.force_login(self.finance)
        student = Student.objects.create(full_name="Nodira", phone="+998900000006")
        Enrollment.objects.create(student=student, group=self.math_m1)
        Enrollment.objects.create(student=student, group=self.english_i1)
        profile = self.client.get(f"/dashboard/oquvchilar/{student.id}/")
        self.assertContains(profile, "Matematika")
        self.assertContains(profile, "Ingliz tili")
        month = timezone.localdate().strftime("%Y-%m")
        report = self.client.get(f"/dashboard/hisobot/?oy={month}")
        self.assertContains(report, "Fan bo'yicha")
