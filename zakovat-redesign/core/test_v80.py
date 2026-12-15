"""v80: analitika, qarz eslatmalari, uy vazifasi, lidlar."""
import datetime
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Course, Expense, Group, Payment, Student, User
from .students_service import enroll


class Base(TestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.month = self.today.replace(day=1)
        self.admin = User.objects.create_user("a80", password="x", role="admin", is_staff=True)
        self.teacher = User.objects.create_user("t80", password="x", role="teacher")
        c = Course.objects.create(name="Ingliz tili", duration_months=6)
        self.group = Group.objects.create(course=c, name="G1", teacher=self.teacher, schedule="Du-Chor-Ju 16:00",
                                          price=Decimal("300000"), start_date=datetime.date(2026, 1, 1))
        self.s = Student.objects.create(full_name="Test Talaba", phone="+998900000001", parent_telegram_id=777)
        self.e, _ = enroll(self.s, self.group, joined_on=self.month, source="panel")


class AnalyticsTests(Base):
    def test_page_numbers(self):
        Payment.objects.create(enrollment=self.e, amount=Decimal("100000"), method="cash", recorded_by=self.admin)
        Expense.objects.create(title="Ijara", amount=Decimal("40000"), spent_on=self.today)
        self.client.force_login(self.admin)
        r = self.client.get(reverse("dashboard_analytics"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context["income"], Decimal("100000"))
        self.assertEqual(r.context["profit"], Decimal("60000"))
        self.assertEqual(len(r.context["money"]), 6)
        self.assertEqual(r.context["flow"][-1]["joined"], 1)
        self.assertEqual(r.context["groups"][0]["students"], 1)

    def test_teacher_forbidden(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse("dashboard_analytics")).status_code, 403)


class ReminderTests(Base):
    def test_send_once_and_fallback(self):
        from .reminders import send_reminders
        from .models import OutboxMessage
        r = send_reminders(self.today)
        self.assertEqual(r["sent"], ["Test Talaba"])
        self.assertEqual(OutboxMessage.objects.filter(chat_id=777).count(), 1)
        r2 = send_reminders(self.today)
        self.assertEqual(r2["already"], ["Test Talaba"])
        self.assertEqual(OutboxMessage.objects.filter(chat_id=777).count(), 1)

    def test_no_telegram_listed(self):
        from .reminders import send_reminders
        self.s.parent_telegram_id = None
        self.s.save()
        self.assertEqual(send_reminders(self.today)["no_telegram"], ["Test Talaba"])

    def test_panel_button_admin_only(self):
        from .models import OutboxMessage
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.post(reverse("dashboard_payment_remind")).status_code, 403)
        self.client.force_login(self.admin)
        r = self.client.post(reverse("dashboard_payment_remind"))
        self.assertEqual(r.status_code, 302)
        self.assertEqual(OutboxMessage.objects.filter(chat_id=777).count(), 1)


class HomeworkTests(Base):
    def test_create_mark_and_scope(self):
        from .models import Homework, HomeworkResult, OutboxMessage
        self.client.force_login(self.teacher)
        due = (self.today + datetime.timedelta(days=2)).isoformat()
        r = self.client.post(reverse("dashboard_homework_create"), {
            "group": self.group.id, "title": "1-mashq", "description": "5 ta misol", "link": "", "due_date": due, "notify": "on"})
        self.assertEqual(r.status_code, 302)
        hw = Homework.objects.get()
        self.assertEqual(OutboxMessage.objects.filter(chat_id=777).count(), 1)
        self.client.post(reverse("dashboard_homework_detail", args=[hw.id]), {f"st_{self.e.id}": "done"})
        self.assertEqual(HomeworkResult.objects.get().status, "done")
        self.client.post(reverse("dashboard_homework_detail", args=[hw.id]), {f"st_{self.e.id}": ""})
        self.assertEqual(HomeworkResult.objects.count(), 0)
        other = User.objects.create_user("t80b", password="x", role="teacher")
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse("dashboard_homework_detail", args=[hw.id])).status_code, 404)

    def test_past_due_rejected(self):
        self.client.force_login(self.teacher)
        r = self.client.post(reverse("dashboard_homework_create"), {
            "group": self.group.id, "title": "x", "due_date": (self.today - datetime.timedelta(days=1)).isoformat()})
        self.assertEqual(r.status_code, 200)


class CalendarTests(Base):
    def test_calendar_renders_for_teacher_and_admin(self):
        for u in (self.teacher, self.admin):
            self.client.force_login(u)
            r = self.client.get(reverse("dashboard_calendar") + "?oy=2026-11")
            self.assertEqual(r.status_code, 200)
            self.assertEqual(len(r.context["weeks"][0]), 7)
        r = self.client.get(reverse("dashboard_calendar") + "?oy=xx&guruh=all")
        self.assertEqual(r.status_code, 200)


class LeadTests(Base):
    def test_funnel_and_convert(self):
        from .models import Enrollment, Lead
        self.client.force_login(self.admin)
        r = self.client.post(reverse("dashboard_lead_create"), {
            "full_name": "Yangi Lid", "phone": "90 123 45 67", "course": self.group.course_id, "source": "instagram",
            "stage": "new", "note": "qo'ng'iroq qilsin"})
        self.assertEqual(r.status_code, 302)
        lead = Lead.objects.get()
        self.assertTrue(lead.phone.startswith("+998"))
        self.client.post(reverse("dashboard_lead_stage", args=[lead.id]), {"stage": "contacted"})
        lead.refresh_from_db()
        self.assertEqual(lead.stage, "contacted")
        r = self.client.post(reverse("dashboard_lead_stage", args=[lead.id]), {"stage": "enrolled"})  # qo'lda yozildi qilib bo'lmaydi
        lead.refresh_from_db()
        self.assertEqual(lead.stage, "contacted")
        r = self.client.post(reverse("dashboard_lead_convert", args=[lead.id]), {"group": self.group.id})
        self.assertEqual(r.status_code, 302)
        lead.refresh_from_db()
        self.assertEqual(lead.stage, "enrolled")
        self.assertTrue(Enrollment.objects.filter(student=lead.student, group=self.group, status="active").exists())
        self.assertEqual(self.client.get(reverse("dashboard_leads")).status_code, 200)

    def test_teacher_forbidden(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse("dashboard_leads")).status_code, 403)
        self.assertEqual(self.client.post(reverse("dashboard_lead_create"), {}).status_code, 403)


class SalaryTests(Base):
    def test_percent_calc_pay_once_and_scope(self):
        from .models import Expense, SalaryPayout, TeacherRate
        from .salary import calc
        Payment.objects.create(enrollment=self.e, amount=Decimal("200000"), method="cash", recorded_by=self.admin)
        TeacherRate.objects.create(teacher=self.teacher, mode="percent", rate=Decimal("40"))
        self.assertEqual(calc(self.teacher, self.today)["amount"], Decimal("80000"))
        self.client.force_login(self.admin)
        url = reverse("dashboard_salary_pay", args=[self.teacher.id]) + f"?oy={self.today:%Y-%m}"
        self.client.post(url)
        self.client.post(url)
        self.assertEqual(SalaryPayout.objects.count(), 1)
        self.assertEqual(Expense.objects.filter(category="salary").count(), 1)
        self.assertEqual(Expense.objects.get().amount, Decimal("80000"))
        # ustoz faqat o'zini ko'radi va qoidani o'zgartira olmaydi
        self.client.force_login(self.teacher)
        r = self.client.get(reverse("dashboard_salary"))
        self.assertEqual([x["teacher"] for x in r.context["rows"]], [self.teacher])
        self.assertEqual(self.client.post(reverse("dashboard_salary_rate", args=[self.teacher.id]),
                                          {"mode": "fixed", "rate": "1"}).status_code, 403)

    def test_rate_validation(self):
        from .models import TeacherRate
        self.client.force_login(self.admin)
        self.client.post(reverse("dashboard_salary_rate", args=[self.teacher.id]), {"mode": "percent", "rate": "150"})
        self.assertEqual(TeacherRate.objects.count(), 0)
        self.client.post(reverse("dashboard_salary_rate", args=[self.teacher.id]), {"mode": "per_lesson", "rate": "50 000"})
        self.assertEqual(TeacherRate.objects.get().rate, Decimal("50000"))


class AuditPageTests(Base):
    def test_admin_only_and_paginated(self):
        from .models import AuditLog
        for i in range(35):
            AuditLog.objects.create(user=self.admin, action="payment_edit", reason=f"r{i}")
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse("dashboard_audit")).status_code, 403)
        self.client.force_login(self.admin)
        r = self.client.get(reverse("dashboard_audit"))
        self.assertEqual(len(r.context["page"]), 30)
        r = self.client.get(reverse("dashboard_audit") + "?sahifa=2&amal=payment_edit&xodim=all")
        self.assertEqual(len(r.context["page"]), 5)


class BadScheduleTests(Base):
    def test_invalid_time_does_not_crash(self):
        from .attendance_rules import schedule_state
        self.group.schedule = "Du-Chor 24:00"
        self.group.save()
        self.assertEqual(schedule_state(self.group)["state"], "no_time")
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("dashboard_attendance_index")).status_code, 200)


class TeacherHomeTests(Base):
    def test_teacher_home_and_portal_payload(self):
        from .models import Homework
        Homework.objects.create(group=self.group, title="Eski", due_date=self.today - datetime.timedelta(days=1))
        self.client.force_login(self.teacher)
        r = self.client.get(reverse("dashboard_home"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context["hw_to_check"], 1)
        self.assertEqual(r.context["students_total"], 1)
        self.assertContains(r, "Tekshirilishi kerak")
        from .portal import _next_lesson
        n = _next_lesson(self.group)
        self.assertTrue(n is None or n["date"] >= self.today.isoformat())


class ScheduleAndProfileTests(Base):
    def test_schedule_week_and_profile(self):
        self.client.force_login(self.admin)
        r = self.client.get(reverse("dashboard_schedule"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context["total"], 3)  # Du-Chor-Ju
        self.assertContains(r, "zk-weekcol")
        self.assertContains(r, "zk-daybar")
        p = self.client.get(reverse("dashboard_student_profile", args=[self.s.id]))
        self.assertContains(p, "Test Talaba")
        self.assertNotContains(p, "truncate text-xl")
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse("dashboard_schedule")).status_code, 200)
