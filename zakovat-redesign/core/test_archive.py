from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import Client, TestCase

from core import bot_queries as q
from core import portal
from core.dashboard_forms import StudentEditForm
from core.models import AuditLog, Course, Enrollment, Group, Payment, Student, User


class ArchiveBase(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("adm", password="x", role=User.Role.ADMIN, phone="+998901110001")
        self.finance = User.objects.create_user("fin", password="x", role=User.Role.FINANCE, phone="+998901110002")
        self.teacher = User.objects.create_user("tch", password="x", role=User.Role.TEACHER, phone="+998901110003")
        self.boss = User.objects.create_superuser("boss", password="x", phone="+998901110004")
        course = Course.objects.create(name="Nemis", price=Decimal("500000"), duration_months=3)
        self.group = Group.objects.create(price=300000, course=course, name="G1", teacher=self.teacher,
                                          schedule="Du 18:00", start_date="2026-09-01")
        self.student = Student.objects.create(full_name="Ali Valiyev", phone="+998900000001")
        self.enrollment = Enrollment.objects.create(student=self.student, group=self.group)
        self.payment = Payment.objects.create(enrollment=self.enrollment, amount=Decimal("200000"), method="cash")

    def client_for(self, user):
        c = Client()
        c.force_login(user)
        return c


class PaymentCancelModelTests(ArchiveBase):
    def test_cancel_keeps_row_and_removes_from_totals(self):
        self.assertEqual(self.enrollment.amount_paid, Decimal("200000"))
        self.payment.cancel(self.admin, "  Xato  summa ")
        self.payment.refresh_from_db()
        self.assertTrue(self.payment.is_cancelled)
        self.assertEqual((self.payment.cancel_reason, self.payment.cancelled_by_id), ("Xato summa", self.admin.id))
        self.assertTrue(Payment.objects.filter(pk=self.payment.pk).exists())  # o'chirilmagan
        self.assertEqual(self.enrollment.amount_paid, Decimal("0"))
        self.assertEqual(self.enrollment.balance, Decimal("300000"))  # muddatsiz obuna: bugungacha — joriy oy, guruh narxi
        log = AuditLog.objects.get()
        self.assertEqual((log.action, log.user_id, log.student_id, log.payment_id, log.reason),
                         ("payment_cancel", self.admin.id, self.student.id, self.payment.id, "Xato summa"))

    def test_double_cancel_and_short_reason_rejected(self):
        with self.assertRaises(ValidationError):
            self.payment.cancel(self.admin, "x")
        self.payment.cancel(self.admin, "Xato kiritildi")
        with self.assertRaises(ValidationError):
            self.payment.cancel(self.admin, "Yana bir marta")
        self.assertEqual(AuditLog.objects.count(), 1)

    def test_cancelled_payment_excluded_everywhere(self):
        self.payment.cancel(self.admin, "Xato kiritildi")
        self.assertIn("Shu oy tushgan: 0 so'm", q.report_text())
        self.assertIn("hali qayd etilmagan", q.my_payments_text([self.student]))
        self.assertEqual(portal._group_payload(self.enrollment)["payments"], [])
        html = self.client_for(self.admin).get("/dashboard/").context["month_revenue"]
        self.assertEqual(html, Decimal("0"))


class StudentArchiveModelTests(ArchiveBase):
    def test_archive_closes_enrollments_keeps_history_and_restores(self):
        manual_left = Enrollment.objects.create(
            student=self.student, status=Enrollment.Status.LEFT,
            group=Group.objects.create(price=300000, course=self.group.course, name="G2", teacher=self.teacher,
                                       schedule="Se 10:00", start_date="2026-09-01"),
        )
        self.student.archive(self.admin, "Kursni tugatdi")
        self.student.refresh_from_db()
        self.enrollment.refresh_from_db()
        self.assertEqual(self.student.status, "left")
        self.assertTrue(self.student.is_archived)
        self.assertEqual(self.enrollment.status, "left")
        self.assertTrue(self.enrollment.left_by_archive)
        self.assertEqual(Payment.objects.count(), 1)  # to'lovlar saqlanadi

        self.student.restore(self.admin)
        self.student.refresh_from_db()
        self.enrollment.refresh_from_db()
        manual_left.refresh_from_db()
        self.assertEqual(self.student.status, "active")
        self.assertFalse(self.student.is_archived)
        self.assertEqual(self.enrollment.status, "active")
        self.assertEqual(manual_left.status, "left")  # oldin o'zi ketgan yozilish qayta ochilmaydi
        self.assertEqual([a.action for a in AuditLog.objects.order_by("id")], ["student_archive", "student_restore"])

    def test_archive_twice_and_restore_active_rejected(self):
        with self.assertRaises(ValidationError):
            self.student.restore(self.admin)
        self.student.archive(self.admin, "Ketdi")
        with self.assertRaises(ValidationError):
            self.student.archive(self.admin, "Yana")

    def test_archived_debt_still_listed(self):
        # Joriy oy to'lanmagan (oylik hisob): arxivlangan qarz ro'yxatda va hisobda qoladi
        Payment.objects.filter(enrollment=self.enrollment).delete()
        self.student.archive(self.admin, "Qarz bilan ketdi")
        self.assertIn("[arxiv]", q.debtors_text())
        # Bosh sahifada qarzdorlar soni kartochkada; arxivlangan qarz ham hisobga olinadi
        self.assertGreaterEqual(self.client_for(self.admin).get("/dashboard/").context["debtor_count"], 1)

    def test_archived_student_leaves_attendance_and_active_lists(self):
        self.student.archive(self.admin, "Ketdi")
        self.assertEqual(q.active_student_rows(), [])
        self.assertEqual(q.attendance_board(__import__("core.models", fromlist=["Lesson"]).Lesson.objects.create(
            group=self.group, date="2026-09-02")), [])


class DashboardActionTests(ArchiveBase):
    def test_cancel_payment_flow(self):
        url = f"/dashboard/tolov/{self.payment.id}/bekor/"
        c = self.client_for(self.admin)
        self.assertEqual(c.get(url).status_code, 200)
        self.assertEqual(c.post(url, {"reason": "x"}).status_code, 200)  # juda qisqa
        self.payment.refresh_from_db()
        self.assertFalse(self.payment.is_cancelled)
        r = c.post(url, {"reason": "Noto'g'ri summa"})
        self.assertEqual(r.status_code, 302)
        self.payment.refresh_from_db()
        self.assertTrue(self.payment.is_cancelled)
        page = c.get(f"/dashboard/oquvchilar/{self.student.id}/").content.decode()
        self.assertIn("Bekor qilingan: Noto&#x27;g&#x27;ri summa", page)
        self.assertEqual(c.post(url, {"reason": "Yana"}).status_code, 302)  # qayta bosish xavfsiz
        self.assertEqual(AuditLog.objects.count(), 1)

    def test_cancel_denied_for_non_admin(self):
        url = f"/dashboard/tolov/{self.payment.id}/bekor/"
        for user in (self.finance, self.teacher):
            self.assertEqual(self.client_for(user).post(url, {"reason": "Sabab bor"}).status_code, 403)
        self.payment.refresh_from_db()
        self.assertFalse(self.payment.is_cancelled)

    def test_archive_requires_debt_confirmation(self):
        url = f"/dashboard/oquvchi/{self.student.id}/arxiv/"
        c = self.client_for(self.admin)
        self.assertEqual(c.post(url, {"reason": "Ketdi"}).status_code, 200)  # qarz 300 000, tasdiq yo'q
        self.student.refresh_from_db()
        self.assertFalse(self.student.is_archived)
        self.assertEqual(c.post(url, {"reason": "Ketdi", "confirm_debt": "on"}).status_code, 302)
        self.student.refresh_from_db()
        self.assertTrue(self.student.is_archived)
        self.assertEqual(self.student.archive_reason, "Ketdi")

    def test_archive_without_debt_and_restore(self):
        Payment.objects.create(enrollment=self.enrollment, amount=Decimal("300000"), method="cash")
        c = self.client_for(self.admin)
        self.assertEqual(c.post(f"/dashboard/oquvchi/{self.student.id}/arxiv/", {"reason": "Tugatdi"}).status_code, 302)
        restore = f"/dashboard/oquvchi/{self.student.id}/qaytarish/"
        self.assertEqual(c.get(restore).status_code, 405)  # faqat POST
        self.assertEqual(c.post(restore).status_code, 302)
        self.student.refresh_from_db()
        self.assertFalse(self.student.is_archived)

    def test_archive_denied_for_non_admin(self):
        for user in (self.finance, self.teacher):
            self.assertEqual(self.client_for(user).get(f"/dashboard/oquvchi/{self.student.id}/arxiv/").status_code, 403)
            self.assertEqual(self.client_for(user).post(f"/dashboard/oquvchi/{self.student.id}/qaytarish/").status_code, 403)

    def test_buttons_visible_only_for_admin(self):
        page = lambda u: self.client_for(u).get(f"/dashboard/oquvchilar/{self.student.id}/").content.decode()
        admin_html, fin_html = page(self.admin), page(self.finance)
        self.assertIn(f"/dashboard/tolov/{self.payment.id}/bekor/", admin_html)
        self.assertIn("Arxivlash", admin_html)
        self.assertNotIn("/bekor/", fin_html)
        self.assertNotIn("Arxivlash", fin_html)

    def test_edit_form_status_rules(self):
        form = StudentEditForm(instance=self.student)
        self.assertEqual([v for v, _ in form.fields["status"].choices], ["active", "paused"])
        self.student.archive(self.admin, "Ketdi")
        self.assertTrue(StudentEditForm(instance=self.student).fields["status"].disabled)


class AdminImmutabilityTests(ArchiveBase):
    def test_payment_cannot_be_deleted_or_changed_even_by_boss(self):
        c = self.client_for(self.boss)
        self.assertEqual(c.get(f"/admin/core/payment/{self.payment.id}/delete/").status_code, 403)
        self.assertEqual(c.get(f"/admin/core/payment/{self.payment.id}/change/").status_code, 200)
        c.post(f"/admin/core/payment/{self.payment.id}/change/", {"amount": "1", "method": "transfer", "note": "x"})
        self.payment.refresh_from_db()
        self.assertEqual(self.payment.amount, Decimal("200000"))

    def test_audit_log_is_read_only(self):
        self.payment.cancel(self.admin, "Xato kiritildi")
        log = AuditLog.objects.get()
        c = self.client_for(self.boss)
        self.assertEqual(c.get("/admin/core/auditlog/").status_code, 200)
        self.assertEqual(c.get(f"/admin/core/auditlog/{log.id}/delete/").status_code, 403)
        self.assertEqual(c.get("/admin/core/auditlog/add/").status_code, 403)
