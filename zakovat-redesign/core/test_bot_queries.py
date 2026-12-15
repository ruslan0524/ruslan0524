from datetime import date
from decimal import Decimal

from django.test import TestCase

from core import bot_queries as q
from core.models import Attendance, Course, Enrollment, Group, Lesson, Payment, Student, User


class BotQueriesTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="adm", password="x-pass-123", role="admin", telegram_id=1)
        self.teacher = User.objects.create_user(username="tch", password="x-pass-123", role="teacher", telegram_id=2)
        course = Course.objects.create(name="Matematika", price=Decimal("500000"))
        self.group = Group.objects.create(price=300000, course=course, name="M1", teacher=self.teacher,
                                          schedule="Du-Chor-Ju 18:00", start_date=date(2026, 1, 1))
        self.student = Student.objects.create(full_name="Ali Valiyev", phone="+998900000001", telegram_id=10,
                                              parent_phone="+998900000002")
        self.enrollment = Enrollment.objects.create(student=self.student, group=self.group)

    def test_roles(self):
        self.assertEqual(q.role_of(1), "admin")
        self.assertEqual(q.role_of(2), "teacher")
        self.assertEqual(q.role_of(10), "student")
        self.assertEqual(q.role_of(999), None)

    def test_teacher_access_only_to_own_group(self):
        other = User.objects.create_user(username="tch2", password="x-pass-123", role="teacher", telegram_id=3)
        self.assertTrue(q.can_access_group(2, self.group.id))
        self.assertFalse(q.can_access_group(3, self.group.id))
        self.assertTrue(q.can_access_group(1, self.group.id))
        self.assertIsNotNone(other)

    def test_student_card_hides_money_for_student(self):
        self.assertNotIn("Kutilayotgan to'lov", q.student_text(self.student, show_finance=False))
        self.assertIn("Kutilayotgan to'lov", q.student_text(self.student, show_finance=True))

    def test_attendance_cycle_and_mark_all(self):
        lesson = q.open_lesson(self.group)
        self.assertEqual(q.cycle_attendance(lesson, self.enrollment.id, 2), Attendance.Status.PRESENT)
        self.assertEqual(q.cycle_attendance(lesson, self.enrollment.id, 2), Attendance.Status.ABSENT)
        self.assertEqual(q.cycle_attendance(lesson, self.enrollment.id, 2), Attendance.Status.LATE)
        self.assertEqual(q.cycle_attendance(lesson, self.enrollment.id, 2), Attendance.Status.EXCUSED)
        self.assertEqual(q.cycle_attendance(lesson, self.enrollment.id, 2), Attendance.Status.PRESENT)
        other = Student.objects.create(full_name="Bobur", phone="+998900000003")
        Enrollment.objects.create(student=other, group=self.group)
        q.mark_all_present(lesson, 2)
        board = q.attendance_board(lesson)
        self.assertTrue(all(status == Attendance.Status.PRESENT for _, _, status in board))

    def test_parent_sees_child_subjects_and_payments(self):
        Payment.objects.create(enrollment=self.enrollment, amount=Decimal("100000"))
        students = [self.student]
        self.assertIn("Matematika", q.my_subjects_text(students))
        self.assertIn("100 000 so'm", q.my_payments_text(students))

    def test_debtors_and_report(self):
        self.assertIn("Ali Valiyev", q.debtors_text())
        self.assertIn("Jami kutilgan", q.report_text())

    def test_search_and_teachers(self):
        self.assertEqual(q.search_rows("ali")[0][1], "Ali Valiyev")
        self.assertIn("Ustozlar", q.teachers_text())

    def test_lesson_is_unique_per_day(self):
        q.open_lesson(self.group)
        q.open_lesson(self.group)
        self.assertEqual(Lesson.objects.filter(group=self.group).count(), 1)


class BotCreateHelpersTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user(username="tc", password="x-pass-123", role="teacher")
        self.course = Course.objects.create(name="Ingliz", price=Decimal("600000"))
        self.group = Group.objects.create(price=300000, course=self.course, name="I1", teacher=self.teacher,
                                          schedule="Du-Chor-Ju 18:00", start_date=date(2026, 1, 1))

    def test_parse_helpers(self):
        self.assertEqual(q.parse_price("500 000"), Decimal("500000"))
        self.assertIsNone(q.parse_price("0"))
        self.assertEqual(q.parse_months(""), 3)
        self.assertEqual(q.parse_months("6"), 6)
        self.assertIsNone(q.parse_months("abc"))
        self.assertEqual(q.valid_schedule(" Du  Chor 18:00 "), "Du Chor 18:00")
        self.assertIsNone(q.valid_schedule("Du Chor"))
        self.assertEqual(q.parse_date("12.11.2026"), date(2026, 11, 12))
        self.assertIsNone(q.parse_date("32.13.2026"))

    def test_create_course_and_group(self):
        course = q.create_course("Fizika", Decimal("400000"), 4)
        self.assertEqual(course.duration_months, 4)
        group = q.create_group(course.id, "F1", self.teacher.id, "Se-Pay 10:00", date(2026, 2, 1))
        self.assertEqual(group.teacher, self.teacher)

    def test_create_student_with_subjects(self):
        math = Course.objects.create(name="Matematika", price=Decimal("500000"))
        mg = Group.objects.create(price=300000, course=math, name="M1", teacher=self.teacher,
                                  schedule="Se-Pay 10:00", start_date=date(2026, 1, 1))
        student, errors = q.create_student("Sardor", "+998901112233", "", [self.group.id, mg.id])
        self.assertEqual(errors, [])
        self.assertEqual(Enrollment.objects.filter(student=student).count(), 2)

    def test_create_student_rejects_schedule_clash(self):
        math = Course.objects.create(name="Matematika", price=Decimal("500000"))
        clash = Group.objects.create(price=300000, course=math, name="M1", teacher=self.teacher,
                                     schedule="Du 18:00", start_date=date(2026, 1, 1))
        student, errors = q.create_student("Jasur", "+998901112244", "", [self.group.id, clash.id])
        self.assertIsNone(student)
        self.assertTrue(errors)
        self.assertFalse(Student.objects.filter(full_name="Jasur").exists())

    def test_create_student_needs_a_group(self):
        student, errors = q.create_student("Bobur", "+998901112255", "", [])
        self.assertIsNone(student)
        self.assertTrue(errors)


class CreateTeacherTests(TestCase):
    def test_create_teacher_and_duplicate_phone(self):
        user, err = q.create_teacher("Dilshod Rahimov", "+998901234567")
        self.assertIsNone(err)
        self.assertEqual(user.role, "teacher")
        self.assertEqual(user.first_name, "Dilshod")
        self.assertEqual(user.last_name, "Rahimov")
        again, err = q.create_teacher("Boshqa", "+998901234567")
        self.assertIsNone(again)
        self.assertTrue(err)
