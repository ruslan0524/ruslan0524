"""v38 testlari: bot menyusi, ota-ona kelmaslik xabari, sabab, oylik eslatma, profil, aqlli guruh formasi."""

from decimal import Decimal
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from core.dashboard_forms import GroupForm
from core.models import Attendance, Course, Enrollment, Group, Lesson, Notification, PaymentReminderLog, Student, User
from core.notifications import absence_for_telegram, absence_text, record_absence_reason

PARENT_TG = 555555
OTHER_TG = 999999


class V38Base(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="admin_v38", password="pass-123-xyz", role="admin")
        self.admin.is_staff = True
        self.admin.save(update_fields=["is_staff"])
        self.course = Course.objects.create(name="Ingliz tili", price=Decimal("400000"))
        self.teacher = User.objects.create_user(username="ustoz_v38", password="pass-123-xyz",
                                                role="teacher", subject=self.course)
        self.group = Group.objects.create(price=400000, course=self.course, name="A2", teacher=self.teacher,
                                          schedule="Du-Chor-Ju 18:00", start_date="2026-11-01")
        self.student = Student.objects.create(full_name="Ali Valiyev", phone="+998901111111",
                                              parent_phone="+998902222222", parent_telegram_id=PARENT_TG)
        self.enrollment = Enrollment.objects.create(student=self.student, group=self.group)


class BotMenuTests(TestCase):
    def test_every_role_gets_exactly_three_clean_buttons(self):
        from bot_panels import BTN_ATTEND, BTN_CHILD, BTN_HELP, BTN_PANEL, BTN_REPORT, _menu_rows
        expected = [BTN_PANEL, BTN_REPORT, BTN_HELP]  # teacher: BTN_ATTEND qo'shiladi
        expected_parent = [BTN_PANEL, BTN_CHILD, BTN_HELP]
        self.assertEqual(expected, ["🌐 Boshqaruv paneli", "📊 Hisobot / Statistika", "⚙️ Sozlamalar / Yordam"])
        for role in ("admin", "finance", "teacher", "student", "parent"):
            flat = [t for row in _menu_rows(role) for t in row]
            want = expected_parent if role == "parent" else expected
            if role == "teacher":
                want = [BTN_PANEL, BTN_ATTEND, BTN_REPORT, BTN_HELP]
            self.assertEqual(flat, want, role)


class AbsenceNotificationTests(V38Base):
    def mark(self, status):
        self.client.force_login(self.admin)
        return self.client.post(reverse("attendance", args=[self.group.id]), {
            f"status_{self.enrollment.id}": status, "action": "save",
        })

    def test_absent_sends_parent_message_with_reason_buttons_once(self):
        with mock.patch("core.notifications.send_telegram", return_value=True) as send:
            self.mark(Attendance.Status.ABSENT)
            self.mark(Attendance.Status.ABSENT)  # qayta saqlash: ikkinchi marta xabar ketmasligi kerak
        self.assertEqual(send.call_count, 1)
        chat_id, text = send.call_args.args[0], send.call_args.args[1]
        markup = send.call_args.kwargs["reply_markup"]
        self.assertEqual(chat_id, PARENT_TG)
        self.assertIn("Farzandingiz Ali Valiyev bugun Ingliz tili · A2 darsga kelmadi ❌.", text)
        self.assertTrue(text.endswith("Iltimos, sababini belgilang:"))
        labels = [btn["text"] for row in markup["inline_keyboard"] for btn in row]
        self.assertEqual(labels, ["🤒 Kasal", "🚗 Oilaviy", "✍️ Boshqa"])
        att = Attendance.objects.get(enrollment=self.enrollment)
        self.assertIsNotNone(att.parent_notified_at)

    def test_present_sends_nothing(self):
        with mock.patch("core.notifications.send_telegram", return_value=True) as send:
            self.mark(Attendance.Status.PRESENT)
        send.assert_not_called()

    def test_absence_text_matches_spec(self):
        att = Attendance.objects.create(
            lesson=Lesson.objects.create(group=self.group, date="2026-11-13"),
            enrollment=self.enrollment, status=Attendance.Status.ABSENT,
        )
        text = absence_text(att)
        self.assertEqual(
            text,
            "Assalomu alaykum! Farzandingiz Ali Valiyev bugun Ingliz tili · A2 darsga kelmadi ❌. "
            "Iltimos, sababini belgilang:",
        )

    def test_only_the_parent_can_answer(self):
        att = Attendance.objects.create(
            lesson=Lesson.objects.create(group=self.group, date="2026-11-13"),
            enrollment=self.enrollment, status=Attendance.Status.ABSENT,
        )
        self.assertIsNotNone(absence_for_telegram(att.id, PARENT_TG))
        self.assertIsNone(absence_for_telegram(att.id, OTHER_TG))

    def test_reason_is_saved_and_staff_notified(self):
        att = Attendance.objects.create(
            lesson=Lesson.objects.create(group=self.group, date="2026-11-13"),
            enrollment=self.enrollment, status=Attendance.Status.ABSENT,
        )
        with mock.patch("core.notifications.send_telegram", return_value=True):
            record_absence_reason(att.id, Attendance.AbsenceReason.SICK)
        att.refresh_from_db()
        self.assertEqual(att.absence_reason, "sick")
        self.assertIsNotNone(att.absence_reason_at)
        recipients = set(Notification.objects.filter(attendance=att).values_list("recipient__username", flat=True))
        self.assertEqual(recipients, {"admin_v38", "ustoz_v38"})

    def test_other_reason_keeps_free_text(self):
        att = Attendance.objects.create(
            lesson=Lesson.objects.create(group=self.group, date="2026-11-13"),
            enrollment=self.enrollment, status=Attendance.Status.ABSENT,
        )
        record_absence_reason(att.id, Attendance.AbsenceReason.OTHER, "  Shifokorga bordik  ")
        att.refresh_from_db()
        self.assertEqual(att.absence_reason, "other")
        self.assertEqual(att.absence_reason_text, "Shifokorga bordik")

    def test_home_shows_and_marks_notifications_read(self):
        att = Attendance.objects.create(
            lesson=Lesson.objects.create(group=self.group, date="2026-11-13"),
            enrollment=self.enrollment, status=Attendance.Status.ABSENT,
        )
        with mock.patch("core.notifications.send_telegram", return_value=True):
            record_absence_reason(att.id, Attendance.AbsenceReason.FAMILY)
        self.client.force_login(self.admin)
        html = self.client.get(reverse("dashboard_home")).content.decode()
        self.assertIn("Bildirishnomalar", html)
        self.client.post(reverse("notifications_read"))
        self.assertFalse(Notification.objects.filter(recipient=self.admin, is_read=False).exists())


class PaymentReminderTests(V38Base):
    def run_command(self, *args):
        out = StringIO()
        call_command("send_payment_reminders", *args, stdout=out)
        return out.getvalue()

    def test_debtor_gets_one_reminder_per_month(self):
        with mock.patch("core.notifications.send_telegram", return_value=True) as send:
            self.run_command()
            self.run_command()  # bir oyda ikkinchi marta yubormaydi
        self.assertEqual(send.call_count, 1)
        self.assertEqual(send.call_args.args[0], PARENT_TG)
        text = send.call_args.args[1]
        self.assertIn("Ali Valiyev", text)
        self.assertIn("Ingliz tili · A2", text)
        self.assertIn("400 000 so'm", text)
        self.assertEqual(PaymentReminderLog.objects.count(), 1)

    def test_dry_run_sends_nothing(self):
        with mock.patch("core.notifications.send_telegram", return_value=True) as send:
            self.run_command("--dry-run")
        send.assert_not_called()
        self.assertFalse(PaymentReminderLog.objects.exists())

    def test_student_without_parent_telegram_is_skipped(self):
        self.student.parent_telegram_id = None
        self.student.save(update_fields=["parent_telegram_id"])
        with mock.patch("core.notifications.send_telegram", return_value=True) as send:
            self.run_command()
        send.assert_not_called()


class ProfileAndGroupFormTests(V38Base):
    def test_profile_shows_attendance_rank_and_payment_status(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("dashboard_student_profile", args=[self.student.id]))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertIn("Davomat", html)
        self.assertIn("Markaz reytingi", html)
        self.assertIn("Qarz bor", html)  # to'lov bo'lmagani uchun qarz
        self.assertEqual(response.context["payment_status"]["kind"], "bad")

    def test_group_form_teacher_options_carry_subject(self):
        form = GroupForm()
        html = str(form["teacher"])
        self.assertIn(f'data-subject="{self.course.id}"', html)

    def test_group_form_teacher_without_subject_has_no_attribute(self):
        User.objects.create_user(username="nofan", password="pass-123-xyz", role="teacher")
        html = str(GroupForm()["teacher"])
        self.assertNotIn('data-subject=""', html)


class GroupDetailTests(V38Base):
    def test_group_page_lists_its_students(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("dashboard_group_detail", args=[self.group.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ali Valiyev")
        self.assertEqual([r["name"] for r in response.context["rows"]], ["Ali Valiyev"])

    def test_group_page_excludes_left_students(self):
        self.enrollment.status = Enrollment.Status.LEFT
        self.enrollment.save(update_fields=["status"])
        self.client.force_login(self.admin)
        response = self.client.get(reverse("dashboard_group_detail", args=[self.group.id]))
        self.assertEqual(response.context["rows"], [])

    def test_teacher_sees_only_own_group(self):
        other_teacher = User.objects.create_user(username="other_v38", password="pass-123-xyz", role="teacher")
        other_group = Group.objects.create(price=300000, course=self.course, name="B1", teacher=other_teacher,
                                           schedule="Se-Pa 10:00", start_date="2026-11-01")
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse("dashboard_group_detail", args=[self.group.id])).status_code, 200)
        self.assertEqual(self.client.get(reverse("dashboard_group_detail", args=[other_group.id])).status_code, 404)

    def test_students_page_has_add_button_and_group_links(self):
        self.client.force_login(self.admin)
        html = self.client.get(reverse("dashboard_students")).content.decode()
        self.assertIn("+ O'quvchi", html)
        self.assertIn(reverse("dashboard_course_detail", args=[self.group.course_id]), html)  # v79: fan → guruh
        fan = self.client.get(reverse("dashboard_course_detail", args=[self.group.course_id])).content.decode()
        self.assertIn(reverse("dashboard_group_detail", args=[self.group.id]), fan)

    def test_add_student_form_preselects_group(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("dashboard_student_create") + f"?group={self.group.id}")
        self.assertIn(self.group.id, [int(x) for x in response.context["form"].initial["group"]])


class CoursesAndHeaderTests(V38Base):
    def test_groups_of_one_course_are_listed_in_natural_order(self):
        for name in ("A10", "B1"):  # asosiy sozlamada "A2" allaqachon bor
            teacher = User.objects.create_user(username=f"t_{name}", password="pass-123-xyz", role="teacher")
            Group.objects.create(price=300000, course=self.course, name=name, teacher=teacher,
                                 schedule="Du 10:00", start_date="2026-11-01")
        self.client.force_login(self.admin)
        response = self.client.get(reverse("dashboard_courses"))
        self.assertEqual(response.status_code, 200)
        course_row = next(c for c in response.context["courses"] if c["id"] == self.course.id)
        names = [g["name"] for g in course_row["groups"]]
        self.assertEqual(names, ["A2", "A10", "B1"])
        self.assertNotContains(response, "<details")  # accordion va chevron belgisi olib tashlangan: guruhlar doim ko'rinadi

    def test_header_has_no_logo_image(self):
        self.client.force_login(self.admin)
        html = self.client.get(reverse("dashboard_home")).content.decode()
        self.assertNotIn("core/logo.jpg", html)
        self.assertIn("Zakovat", html)

    def test_back_button_is_shared_component(self):
        self.client.force_login(self.admin)
        html = self.client.get(reverse("dashboard_group_detail", args=[self.group.id])).content.decode()
        self.assertIn('href="%s"' % reverse("dashboard_students"), html)
        self.assertIn("zk-back", html)
