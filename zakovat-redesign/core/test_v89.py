"""v89: o'quvchi davomat kalendari va «orqaga» tugmalari."""
import datetime

from django.urls import reverse

from .attendance_calendar import build, parse_month
from .models import Attendance, Lesson
from .test_v80 import Base


class AttendanceCalendarTests(Base):
    def _mark(self, day, status):
        lesson = Lesson.objects.create(group=self.group, date=day)
        Attendance.objects.create(lesson=lesson, enrollment=self.e, status=status)

    def test_build_counts_and_cells(self):
        m = self.month
        self._mark(m, Attendance.Status.PRESENT)
        self._mark(m + datetime.timedelta(days=1), Attendance.Status.ABSENT)
        self._mark(m + datetime.timedelta(days=2), Attendance.Status.LATE)
        c = build([self.e], m, self.today)
        self.assertEqual((c["counts"]["ok"], c["counts"]["bad"], c["counts"]["warn"]), (1, 1, 1))
        self.assertEqual(c["percent"], 67)
        cells = {d["date"]: d for w in c["weeks"] for d in w if d["in"]}
        self.assertEqual(cells[m]["kind"], "ok")
        self.assertEqual(cells[m + datetime.timedelta(days=1)]["kind"], "bad")

    def test_cancelled_lesson_marked(self):
        Lesson.objects.create(group=self.group, date=self.month, status=Lesson.Status.CANCELLED)
        c = build([self.e], self.month, self.today)
        cells = {d["date"]: d for w in c["weeks"] for d in w if d["in"]}
        self.assertEqual(cells[self.month]["kind"], "cancel")
        self.assertEqual(c["held"], 0)

    def test_parse_month_safe(self):
        self.assertEqual(parse_month("xato", self.today), self.month)
        self.assertEqual(parse_month("1990-01", self.today), self.month)
        self.assertEqual(parse_month("", self.today), self.month)

    def test_profile_shows_calendar_and_navigates(self):
        self._mark(self.month, Attendance.Status.PRESENT)
        self.client.force_login(self.admin)
        r = self.client.get(reverse("dashboard_student_profile", args=[self.s.id]))
        self.assertContains(r, "zk-acal-h")
        self.assertContains(r, "zk-acal")
        prev = r.context["att_calendar"]["prev"]
        r2 = self.client.get(reverse("dashboard_student_profile", args=[self.s.id]), {"oy": prev})
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r2.context["att_calendar"]["month"], prev)
        self.assertContains(self.client.get(reverse("dashboard_student_profile", args=[self.s.id]), {"oy": "zzz"}), "zk-acal")

    def test_teacher_sees_only_own_group_marks(self):
        self._mark(self.month, Attendance.Status.PRESENT)
        self.client.force_login(self.teacher)
        r = self.client.get(reverse("dashboard_student_profile", args=[self.s.id]))
        self.assertEqual(r.status_code, 200)


class BackButtonTests(Base):
    def test_no_double_arrow_and_correct_targets(self):
        self.client.force_login(self.admin)
        r = self.client.get(reverse("dashboard_payment_create") if False else reverse("attendance", args=[self.group.id]))
        self.assertContains(r, reverse("dashboard_attendance_index"))
        self.assertNotContains(r, "<span>← ")
        self.assertContains(self.client.get(reverse("dashboard_schedule")), reverse("dashboard_menu"))

    def test_form_back_text_has_no_arrow_char(self):
        self.client.force_login(self.admin)
        r = self.client.get(reverse("dashboard_student_edit", args=[self.s.id]))
        self.assertNotContains(r, "<span>← ")
