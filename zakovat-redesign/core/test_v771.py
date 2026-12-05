"""v77.1 hotfix testlari.

A. Xato qo'shilgan yozilish o'chirilmaydi, bekor qilinadi: davomat va test natijalari saqlanadi.
B. Arxivlangan o'quvchiga arxiv oyidan keyin qarz yozilmaydi; arxiv oyi to'liq. Migratsiya 0027.
C. Bot davomatida yozilish shu dars guruhiga tegishli va faol bo'lishi shart.
D. Admin panelda tarixni CASCADE bilan o'chiradigan amallar yopiq.
"""
from datetime import date
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.contrib import admin
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import RequestFactory, TestCase, TransactionTestCase
from django.utils import timezone

from core import registration as reg
from core.ledger import charge_schedule, enrollment_ledger
from core.models import (Attendance, AuditLog, Course, Enrollment, Group, Lesson, Payment, Student, Test,
                         TestResult, User)


class _Base(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="v771_admin", password="x-pass-123", role="admin")
        self.teacher = User.objects.create_user(username="v771_t", password="x-pass-123", role="teacher",
                                                telegram_id=7711)
        self.course = Course.objects.create(name="Fizika", price=Decimal("0"), duration_months=6)
        self.group = Group.objects.create(course=self.course, name="F1", teacher=self.teacher, schedule="Du 18:00",
                                          start_date=date(2026, 9, 1), price=Decimal("300000"))
        self.other_group = Group.objects.create(course=self.course, name="F2", teacher=self.teacher,
                                                schedule="Se 18:00", start_date=date(2026, 9, 1),
                                                price=Decimal("300000"))
        self.student = Student.objects.create(full_name="Bekor Talaba", phone="+998900077101",
                                              parent_telegram_id=7712)
        self.e = Enrollment.objects.create(student=self.student, group=self.group, billing_start_date=date(2026, 9, 1))

    def cancel_url(self, student=None, group=None):
        return f"/dashboard/guruh/{(group or self.group).id}/oquvchi/{(student or self.student).id}/bekor/"


class CancelEnrollmentTests(_Base):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin)
        lesson = Lesson.objects.create(group=self.group, date=date(2026, 11, 2))
        Attendance.objects.create(lesson=lesson, enrollment=self.e, status=Attendance.Status.PRESENT)
        test = Test.objects.create(group=self.group, title="Nazorat 1", date=date(2026, 11, 3), max_score=100)
        TestResult.objects.create(test=test, enrollment=self.e, score=87)

    def test_cancel_keeps_attendance_and_test_results(self):
        self.client.post(self.cancel_url(), {"reason": "noto'g'ri guruhga qo'shilgan"})
        self.e.refresh_from_db()
        self.assertEqual(self.e.status, Enrollment.Status.CANCELLED)
        self.assertEqual(self.e.cancel_reason, "noto'g'ri guruhga qo'shilgan")
        self.assertEqual(self.e.cancelled_by, self.admin)
        self.assertIsNotNone(self.e.cancelled_at)
        self.assertEqual(Attendance.objects.filter(enrollment=self.e).count(), 1)
        self.assertEqual(TestResult.objects.filter(enrollment=self.e).count(), 1)
        self.assertTrue(Enrollment.objects.filter(pk=self.e.pk).exists())

    def test_cancel_is_audited(self):
        self.client.post(self.cancel_url(), {"reason": "xato qo'shildi"})
        log = AuditLog.objects.get(action=AuditLog.Action.ENROLLMENT_CANCEL)
        self.assertEqual(log.user, self.admin)
        self.assertEqual(log.student, self.student)
        self.assertIn("xato qo'shildi", log.reason)

    def test_cancel_requires_reason(self):
        self.client.post(self.cancel_url(), {"reason": " "})
        self.e.refresh_from_db()
        self.assertEqual(self.e.status, Enrollment.Status.ACTIVE)
        self.assertFalse(AuditLog.objects.filter(action=AuditLog.Action.ENROLLMENT_CANCEL).exists())

    def test_cancel_refused_when_valid_payment_exists(self):
        Payment.objects.create(enrollment=self.e, amount=Decimal("300000"), method="cash", recorded_by=self.admin)
        self.client.post(self.cancel_url(), {"reason": "xato qo'shildi"})
        self.e.refresh_from_db()
        self.assertEqual(self.e.status, Enrollment.Status.ACTIVE)

    def test_cancel_allowed_when_payment_was_cancelled(self):
        p = Payment.objects.create(enrollment=self.e, amount=Decimal("300000"), method="cash", recorded_by=self.admin)
        Payment.objects.filter(pk=p.pk).update(cancelled_at=timezone.now(), cancelled_by=self.admin,
                                               cancel_reason="xato")
        self.client.post(self.cancel_url(), {"reason": "xato qo'shildi"})
        self.e.refresh_from_db()
        self.assertEqual(self.e.status, Enrollment.Status.CANCELLED)
        self.assertEqual(Payment.objects.filter(enrollment=self.e).count(), 1)  # to'lov yozuvi ham saqlanadi

    def test_cancel_needs_post(self):
        self.assertEqual(self.client.get(self.cancel_url()).status_code, 405)

    def test_teacher_cannot_cancel(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.post(self.cancel_url(), {"reason": "xato qo'shildi"}).status_code, 403)
        self.e.refresh_from_db()
        self.assertEqual(self.e.status, Enrollment.Status.ACTIVE)

    def test_cancelled_enrollment_has_no_money_effect(self):
        Enrollment.objects.filter(pk=self.e.pk).update(discount=Decimal("100000"))
        self.e.refresh_from_db()
        self.e.cancel(self.admin, "xato qo'shildi")
        self.assertEqual(charge_schedule(self.e), [])
        self.assertEqual(enrollment_ledger(self.e), [])
        self.assertEqual(self.e.amount_due, Decimal("0"))  # chegirma manfiy balans yaratmaydi
        self.assertEqual(self.e.debt, Decimal("0"))
        self.assertEqual(self.student.debt, Decimal("0"))

    def test_cancelled_enrollment_hidden_from_group_and_profile(self):
        self.e.cancel(self.admin, "xato qo'shildi")
        group_html = self.client.get(f"/dashboard/guruh/{self.group.id}/").content.decode()
        self.assertNotIn("Bekor Talaba", group_html)
        profile_html = self.client.get(f"/dashboard/oquvchilar/{self.student.id}/").content.decode()
        self.assertNotIn("F1", profile_html)

    def test_cancelled_student_can_be_added_again(self):
        self.e.cancel(self.admin, "xato qo'shildi")
        self.client.post(f"/dashboard/guruh/{self.group.id}/oquvchi/", {
            "mode": "existing", "groups": [self.group.id], "student_ids": [self.student.id],
            "joined_on": "2026-11-15",
        })
        self.e.refresh_from_db()
        self.assertEqual(self.e.status, Enrollment.Status.ACTIVE)
        self.assertIsNone(self.e.cancelled_at)
        self.assertEqual(self.e.cancel_reason, "")
        self.assertEqual(Enrollment.objects.filter(student=self.student, group=self.group).count(), 1)
        self.assertEqual(TestResult.objects.filter(enrollment=self.e).count(), 1)

    def test_registration_can_reactivate_cancelled_enrollment(self):
        self.e.cancel(self.admin, "xato qo'shildi")
        req = reg.create_request(7713, "Bekor Talaba", "+998900077101", "", [self.group.id])
        with patch("core.registration._notify"):
            student, err = reg.approve(req, self.admin)
        self.assertIsNone(err)
        self.e.refresh_from_db()
        self.assertEqual(self.e.status, Enrollment.Status.ACTIVE)

    def test_group_page_offers_cancel_not_delete(self):
        html = self.client.get(f"/dashboard/guruh/{self.group.id}/").content.decode()
        self.assertIn("/bekor/", html)
        self.assertNotIn("/ochirish/", html)


class ArchiveDebtTests(_Base):
    def test_archive_month_full_and_no_later_months(self):
        today = timezone.localdate()
        e = Enrollment.objects.create(student=Student.objects.create(full_name="Arxiv Bola", phone="+998900077102"),
                                      group=self.group, billing_start_date=date(2026, 9, 1))
        e.student.archive(self.admin, "boshqa shaharga ko'chdi")
        e.refresh_from_db()
        self.assertEqual(e.left_at, today)
        rows = charge_schedule(e)
        self.assertEqual(rows[-1][0], today.replace(day=1))
        self.assertEqual(rows[-1][1], Decimal("300000"))  # arxiv oyi to'liq
        self.assertTrue(all(m <= today.replace(day=1) for m, _ in rows))

    def test_report_left_without_date_lists_manual_left_only(self):
        manual = Enrollment.objects.create(student=Student.objects.create(full_name="Qolda Chiqqan",
                                                                          phone="+998900077103"),
                                           group=self.group, billing_start_date=date(2026, 9, 1),
                                           status=Enrollment.Status.LEFT)
        out = StringIO()
        call_command("report_left_without_date", stdout=out)
        self.assertIn(f"#{manual.id}", out.getvalue())
        self.assertIn("qo'lda", out.getvalue())


class Migration0027Tests(TransactionTestCase):
    BEFORE = [("core", "0026_enrollment_cancel")]
    AFTER = [("core", "0027_backfill_archived_left_at")]

    def _migrate(self, targets):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(targets)
        return MigrationExecutor(connection).loader.project_state(targets).apps

    def tearDown(self):
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())

    def test_backfill_only_archived_rows_without_date(self):
        apps = self._migrate(self.BEFORE)
        U = apps.get_model("core", "User")
        C = apps.get_model("core", "Course")
        G = apps.get_model("core", "Group")
        S = apps.get_model("core", "Student")
        E = apps.get_model("core", "Enrollment")
        t = U.objects.create(username="m27_t", role="teacher")
        c = C.objects.create(name="M27", price=0, duration_months=6)
        g = G.objects.create(course=c, name="M", teacher=t, schedule="Du 18:00", start_date=date(2026, 9, 1),
                             price=Decimal("300000"))
        archived_at = timezone.make_aware(timezone.datetime(2026, 10, 12, 23, 30))  # Toshkent: 12-oktabr
        s1 = S.objects.create(full_name="Arxiv Bir", phone="+998900077201", status="left", archived_at=archived_at)
        s2 = S.objects.create(full_name="Qolda Ikki", phone="+998900077202")
        s3 = S.objects.create(full_name="Arxiv Uch", phone="+998900077203", status="left", archived_at=archived_at)
        e1 = E.objects.create(student=s1, group=g, joined_at=date(2026, 9, 1), status="left", left_by_archive=True)
        e2 = E.objects.create(student=s2, group=g, joined_at=date(2026, 9, 1), status="left")
        e3 = E.objects.create(student=s3, group=g, joined_at=date(2026, 9, 1), status="left", left_by_archive=True,
                              left_at=date(2026, 10, 20))
        e4 = E.objects.create(student=s2, group=G.objects.create(course=c, name="M2", teacher=t, schedule="Se 9:00",
                                                                 start_date=date(2026, 9, 1), price=1),
                              joined_at=date(2026, 9, 1))
        counts_before = E.objects.count()

        apps = self._migrate(self.AFTER)
        E = apps.get_model("core", "Enrollment")
        self.assertEqual(E.objects.get(pk=e1.pk).left_at, date(2026, 10, 12))
        self.assertIsNone(E.objects.get(pk=e2.pk).left_at)              # sanasi noma'lum — taxmin qilinmaydi
        self.assertEqual(E.objects.get(pk=e3.pk).left_at, date(2026, 10, 20))  # mavjud sana o'zgarmaydi
        self.assertIsNone(E.objects.get(pk=e4.pk).left_at)              # faol yozilishga tegilmaydi
        self.assertEqual(E.objects.count(), counts_before)              # hech narsa o'chmaydi

        # Qayta ishga tushirish (idempotent) va qaytarish (no-op) ma'lumotni buzmaydi
        apps = self._migrate(self.BEFORE)
        E = apps.get_model("core", "Enrollment")
        self.assertEqual(E.objects.get(pk=e1.pk).left_at, date(2026, 10, 12))
        apps = self._migrate(self.AFTER)
        E = apps.get_model("core", "Enrollment")
        self.assertEqual(E.objects.get(pk=e1.pk).left_at, date(2026, 10, 12))
        self.assertEqual(E.objects.count(), counts_before)


class BotAttendanceValidationTests(_Base):
    def setUp(self):
        super().setUp()
        self.lesson = Lesson.objects.create(group=self.group, date=timezone.localdate())
        other_student = Student.objects.create(full_name="Boshqa Guruh", phone="+998900077104",
                                               parent_telegram_id=7714)
        self.foreign = Enrollment.objects.create(student=other_student, group=self.other_group,
                                                 billing_start_date=date(2026, 9, 1))

    def _mark(self, enrollment_id, code="a"):
        from core import bot_queries as q
        sent = []
        with patch("core.notifications.send_telegram",
                   side_effect=lambda chat, text, reply_markup=None: sent.append(chat) or True):
            result = q.set_attendance(self.lesson.id, enrollment_id, code, 7711)
        return result, sent

    def test_foreign_group_enrollment_is_rejected_without_message(self):
        result, sent = self._mark(self.foreign.id)
        self.assertIsNone(result)
        self.assertEqual(sent, [])
        self.assertFalse(Attendance.objects.filter(lesson=self.lesson).exists())

    def test_cancelled_enrollment_is_rejected(self):
        self.e.cancel(self.admin, "xato qo'shildi")
        result, sent = self._mark(self.e.id)
        self.assertIsNone(result)
        self.assertEqual(sent, [])

    def test_own_group_enrollment_still_works(self):
        result, sent = self._mark(self.e.id)
        self.assertEqual(result, Attendance.Status.ABSENT)
        self.assertEqual(sent, [7712])


class AdminDeleteProtectionTests(_Base):
    def test_history_models_cannot_be_deleted_even_by_superuser(self):
        root = User.objects.create_superuser(username="v771_root", password="x-pass-123")
        request = RequestFactory().get("/admin/")
        request.user = root
        for model in (Student, Course, Group, Enrollment, Lesson, Attendance, Test, Payment, AuditLog):
            with self.subTest(model=model.__name__):
                self.assertFalse(admin.site._registry[model].has_delete_permission(request))

    def test_bulk_delete_action_not_offered(self):
        root = User.objects.create_superuser(username="v771_root2", password="x-pass-123")
        self.client.force_login(root)
        html = self.client.get("/admin/core/student/").content.decode()
        self.assertNotIn('value="delete_selected"', html)
