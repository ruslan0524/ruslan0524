from datetime import date, datetime
from decimal import Decimal
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.test import TestCase
from django.utils import timezone

from core import registration as reg
from core.models import Attendance, Course, Enrollment, Expense, Group, Lesson, RegistrationRequest, Student, User

TZ = ZoneInfo("Asia/Tashkent")
MON_18 = datetime(2026, 11, 16, 18, 5, tzinfo=TZ)


class MultiSelectRegistrationTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="v61_adm", password="x-pass-123", role="admin", telegram_id=11)
        t = User.objects.create_user(username="v61_t", password="x-pass-123", role="teacher")
        self.math = Course.objects.create(name="Matematika", price=Decimal("500000"))
        self.eng = Course.objects.create(name="Ingliz", price=Decimal("500000"))
        self.m1 = Group.objects.create(price=300000, course=self.math, name="M1", teacher=t, schedule="Du 18:00", start_date=date(2026, 1, 1))
        self.e1 = Group.objects.create(price=300000, course=self.eng, name="I1", teacher=t, schedule="Se 18:00", start_date=date(2026, 1, 1))

    def test_request_keeps_all_selected_groups_and_is_not_a_student(self):
        req = reg.create_request(601, "Ko'p Fanli", "+998900001101", "", [self.m1.id, self.e1.id])
        self.assertEqual(req.groups.count(), 2)
        self.assertFalse(Student.objects.filter(full_name="Ko'p Fanli").exists())

    def test_approval_enrolls_all_selected_groups_at_once(self):
        req = reg.create_request(602, "Bir Varaq", "+998900001102", "", [self.m1.id, self.e1.id])
        with patch("core.registration._notify"):
            student, err = reg.approve(req, self.admin)
        self.assertIsNone(err)
        self.assertEqual(Enrollment.objects.filter(student=student, status="active").count(), 2)

    def test_same_subject_selection_is_allowed_on_approval_when_times_differ(self):  # v77
        m2 = Group.objects.create(price=300000, course=self.math, name="M2", teacher=self.m1.teacher, schedule="Se 10:00",
                                  start_date=date(2026, 1, 1))
        req = reg.create_request(603, "Ikki Matem", "+998900001103", "", [self.m1.id, m2.id])
        with patch("core.registration._notify"):
            student, err = reg.approve(req, self.admin)
        self.assertIsNotNone(student)
        self.assertEqual(student.enrollments.filter(status="active").count(), 2)


class TeacherBotAttendanceTests(TestCase):
    def setUp(self):
        self.t = User.objects.create_user(username="v61_bt", password="x-pass-123", role="teacher", telegram_id=701)
        course = Course.objects.create(name="Kimyo", price=Decimal("400000"))
        self.group = Group.objects.create(price=300000, course=course, name="K1", teacher=self.t, schedule="Du 18:00", start_date=date(2026, 1, 1))
        self.student = Student.objects.create(full_name="Dars Oquvchi", phone="+998900001111", parent_telegram_id=702)
        self.enr = Enrollment.objects.create(student=self.student, group=self.group)

    def test_teacher_menu_has_attendance_button(self):
        import bot_panels
        self.assertIn(bot_panels.BTN_ATTEND, [t for r in bot_panels._menu_rows("teacher") for t in r])

    def test_absence_marked_by_teacher_notifies_parent_with_required_text(self):
        from core import bot_queries as q
        sent = []
        with patch("core.attendance_rules._now", return_value=MON_18):
            lesson = Lesson.objects.create(group=self.group, date=timezone.localdate())
            with patch("core.notifications.send_telegram",
                       side_effect=lambda chat, text, reply_markup=None: sent.append((chat, text)) or True):
                q.set_attendance(lesson.id, self.enr.id, "a", 701)
        self.assertEqual(sent[0][0], 702)
        self.assertIn("darsga kelmadi ❌", sent[0][1])

    def test_gate_closed_before_window(self):
        from core import bot_queries as q
        with patch("core.attendance_rules._now", return_value=datetime(2026, 11, 16, 9, 0, tzinfo=TZ)):
            self.assertFalse(q.attendance_gate(701, self.group.id)["ok"])


class ScheduleAndExpensesTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="v61_fin", password="x-pass-123", role="finance")
        t = User.objects.create_user(username="v61_st", password="x-pass-123", role="teacher")
        course = Course.objects.create(name="Tarix", price=Decimal("300000"))
        Group.objects.create(price=300000, course=course, name="T1", teacher=t, schedule="Du-Chor 19:30", start_date=date(2026, 1, 1))
        self.client.force_login(self.admin)

    def test_schedule_lists_group_under_its_days(self):
        page = self.client.get("/dashboard/jadval/").content.decode()
        self.assertIn("19:30", page)
        self.assertIn("Tarix", page)

    def test_expense_is_saved_and_reduces_net_profit(self):
        self.client.post("/dashboard/chiqimlar/", {
            "category": "rent", "title": "Ijara", "amount": "1000000",
            "spent_on": timezone.localdate().isoformat(), "note": "",
        })
        self.assertEqual(Expense.objects.get(title="Ijara").recorded_by, self.admin)
        ctx = self.client.get("/dashboard/").context
        self.assertEqual(ctx["month_expenses"], Decimal("1000000"))
        self.assertEqual(ctx["net_profit"], ctx["month_revenue"] - Decimal("1000000"))
