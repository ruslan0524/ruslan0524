from datetime import date, datetime
from decimal import Decimal
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.test import TestCase

from core import attendance_rules as rules
from core.models import Attendance, Course, Enrollment, Group, Lesson, Student, User

TZ = ZoneInfo("Asia/Tashkent")
MON_18_05 = datetime(2026, 11, 16, 18, 5, tzinfo=TZ)     # dushanba, dars 18:00 — ochiq
MON_17_00 = datetime(2026, 11, 16, 17, 0, tzinfo=TZ)     # hali ochilmagan
MON_22_00 = datetime(2026, 11, 16, 22, 0, tzinfo=TZ)     # vaqt o'tgan
TUE_18_05 = datetime(2026, 11, 17, 18, 5, tzinfo=TZ)     # seshanba — dars yo'q


class AttendanceRulesTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user(username="ust1", password="x-pass-123", role="teacher", telegram_id=21)
        self.admin = User.objects.create_user(username="adm1", password="x-pass-123", role="admin")
        course = Course.objects.create(name="Ingliz", price=Decimal("600000"))
        self.group = Group.objects.create(price=300000, course=course, name="I1", teacher=self.teacher,
                                          schedule="Du-Chor-Ju 18:00", start_date=date(2026, 1, 1))
        self.student = Student.objects.create(full_name="Ali", phone="+998900000021")
        self.enrollment = Enrollment.objects.create(student=self.student, group=self.group)

    def test_schedule_states(self):
        with patch("core.attendance_rules._now", return_value=MON_18_05):
            self.assertEqual(rules.schedule_state(self.group)["state"], "open")
        with patch("core.attendance_rules._now", return_value=MON_17_00):
            self.assertEqual(rules.schedule_state(self.group)["state"], "upcoming")
        with patch("core.attendance_rules._now", return_value=MON_22_00):
            self.assertEqual(rules.schedule_state(self.group)["state"], "open")  # kun oxirigacha ochiq
        with patch("core.attendance_rules._now", return_value=datetime(2026, 11, 17, 0, 30, tzinfo=TZ)):
            self.assertEqual(rules.schedule_state(self.group)["state"], "closed")
        with patch("core.attendance_rules._now", return_value=TUE_18_05):
            state = rules.schedule_state(self.group)
            self.assertEqual(state["state"], "closed")
            self.assertIn("Keyingi dars", state["text"])

    def test_teacher_cannot_mark_outside_window(self):
        self.client.force_login(self.teacher)
        with patch("core.attendance_rules._now", return_value=TUE_18_05):
            self.client.post(f"/dashboard/davomat/{self.group.id}/",
                             {f"status_{self.enrollment.id}": "absent", "action": "save"})
        self.assertFalse(Attendance.objects.filter(enrollment=self.enrollment).exists())

    def test_submit_locks_teacher_but_admin_can_edit(self):
        self.client.force_login(self.teacher)
        url = f"/dashboard/davomat/{self.group.id}/"
        with patch("core.attendance_rules._now", return_value=MON_18_05):
            self.client.post(url, {f"status_{self.enrollment.id}": "present", "action": "submit"})
        lesson = Lesson.objects.get(group=self.group, date=MON_18_05.date())
        self.assertIsNotNone(lesson.attendance_submitted_at)

        # Ustoz yuborgandan keyin o'zgartira olmaydi
        with patch("core.attendance_rules._now", return_value=MON_18_05):
            self.client.post(url, {f"status_{self.enrollment.id}": "absent", "action": "save"})
        self.assertEqual(Attendance.objects.get(enrollment=self.enrollment).status, "present")

        # Admin tahrirlay oladi
        self.client.force_login(self.admin)
        with patch("core.attendance_rules._now", return_value=MON_22_00):
            self.client.post(url, {f"status_{self.enrollment.id}": "absent", "action": "save"})
        self.assertEqual(Attendance.objects.get(enrollment=self.enrollment).status, "absent")

    def test_teacher_submit_requires_everyone_marked(self):
        other = Student.objects.create(full_name="Bobur", phone="+998900000022")
        Enrollment.objects.create(student=other, group=self.group)
        self.client.force_login(self.teacher)
        with patch("core.attendance_rules._now", return_value=MON_18_05):
            self.client.post(f"/dashboard/davomat/{self.group.id}/",
                             {f"status_{self.enrollment.id}": "present", "action": "submit"})
        self.assertIsNone(Lesson.objects.get(group=self.group, date=MON_18_05.date()).attendance_submitted_at)

    def test_bot_gate_follows_same_rules(self):
        from core import bot_queries as q
        with patch("core.attendance_rules._now", return_value=TUE_18_05):
            self.assertFalse(q.attendance_gate(21, self.group.id)["ok"])
        with patch("core.attendance_rules._now", return_value=MON_18_05):
            gate = q.attendance_gate(21, self.group.id)
            self.assertTrue(gate["editable"])
            ok, _ = q.submit_attendance(gate["lesson_id"], 21)
            self.assertFalse(ok)  # talaba belgilanmagan
            Attendance.objects.create(lesson_id=gate["lesson_id"], enrollment=self.enrollment, status="present")
            ok, _ = q.submit_attendance(gate["lesson_id"], 21)
            self.assertTrue(ok)
            self.assertFalse(q.attendance_gate(21, self.group.id)["editable"])


class BotAttendanceAndAccessTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user(username="ust2", password="x-pass-123", role="teacher", telegram_id=31)
        course = Course.objects.create(name="Fizika", price=Decimal("500000"))
        self.group = Group.objects.create(price=300000, course=course, name="F1", teacher=self.teacher,
                                          schedule="Du-Chor-Ju 18:00", start_date=date(2026, 1, 1))
        self.student = Student.objects.create(full_name="Sardor", phone="+998900000031", telegram_id=41)
        self.enrollment = Enrollment.objects.create(student=self.student, group=self.group)

    def test_set_attendance_keldi_kelmadi_sababli(self):
        from core import bot_queries as q
        with patch("core.attendance_rules._now", return_value=MON_18_05):
            lesson = Lesson.objects.get(group=self.group) if Lesson.objects.filter(group=self.group).exists() \
                else Lesson.objects.create(group=self.group, date=MON_18_05.date())
            q.set_attendance(lesson.id, self.enrollment.id, "a", 31)
            self.assertEqual(Attendance.objects.get(enrollment=self.enrollment).status, "absent")
            q.set_attendance(lesson.id, self.enrollment.id, "e", 31, note="kasal")
            record = Attendance.objects.get(enrollment=self.enrollment)
            self.assertEqual(record.status, "excused")
            self.assertEqual(record.note, "kasal")

    def test_student_opens_portal_with_bot_link(self):
        from core.telegram_login import make_panel_token
        response = self.client.get("/tg/login/", {"t": make_panel_token(41)})
        self.assertRedirects(response, "/portal/", fetch_redirect_response=False)
        api = self.client.get("/portal/api/me/")
        self.assertEqual(api.status_code, 200)
        self.assertEqual(api.json()["name"], "Sardor")
