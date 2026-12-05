from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from core.models import AuditLog, Course, Enrollment, Group, Payment, PaymentRevision, Student, User


class PaymentCorrectionTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="admin_pe", password="pass-123-xyz", role="admin")
        self.finance = User.objects.create_user(username="fin_pe", password="pass-123-xyz", role="finance")
        self.teacher = User.objects.create_user(username="ustoz_pe", password="pass-123-xyz", role="teacher")
        course = Course.objects.create(name="Ingliz tili", price=Decimal("400000"))
        self.group = Group.objects.create(price=300000, 
            course=course, name="E1", teacher=self.teacher, schedule="Du-Chor-Ju 18:00", start_date="2026-11-01",
        )
        self.student = Student.objects.create(full_name="Ali Valiyev", phone="+998901112233")
        self.enrollment = Enrollment.objects.create(student=self.student, group=self.group)
        self.payment = Payment.objects.create(
            enrollment=self.enrollment, amount=Decimal("400000"), method="cash", recorded_by=self.finance,
        )

    def test_correct_updates_payment_and_keeps_history(self):
        self.payment.correct(
            self.admin, enrollment=self.enrollment, amount=Decimal("480000"),
            method="transfer", note="to'g'rilandi", reason="Summa xato yozilgan edi",
        )
        self.payment.refresh_from_db()
        self.assertEqual(self.payment.amount, Decimal("480000"))
        self.assertEqual(self.payment.method, "transfer")
        self.assertEqual(self.enrollment.amount_paid, Decimal("480000"))

        revision = PaymentRevision.objects.get(payment=self.payment)
        self.assertEqual(revision.old_amount, Decimal("400000"))
        self.assertEqual(revision.old_method, "cash")
        self.assertEqual(revision.edited_by, self.admin)

        self.assertTrue(AuditLog.objects.filter(
            action=AuditLog.Action.PAYMENT_EDIT, payment=self.payment, user=self.admin,
        ).exists())

    def test_no_change_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.payment.correct(
                self.admin, enrollment=self.enrollment, amount=Decimal("400000"),
                method="cash", note="", reason="Hech narsa o'zgarmadi",
            )
        self.assertFalse(PaymentRevision.objects.exists())

    def test_reason_and_amount_are_validated(self):
        with self.assertRaises(ValidationError):
            self.payment.correct(self.admin, enrollment=self.enrollment, amount=Decimal("1000"),
                                 method="cash", note="", reason="ab")
        with self.assertRaises(ValidationError):
            self.payment.correct(self.admin, enrollment=self.enrollment, amount=Decimal("0"),
                                 method="cash", note="", reason="Nol summa")

    def test_cancelled_payment_cannot_be_edited(self):
        self.payment.cancel(self.admin, "Noto'g'ri yozilgan")
        with self.assertRaises(ValidationError):
            self.payment.correct(self.admin, enrollment=self.enrollment, amount=Decimal("1000"),
                                 method="cash", note="", reason="Bekor qilingan")

    def test_edit_view_is_admin_only(self):
        url = f"/dashboard/tolov/{self.payment.id}/tahrirlash/"
        self.client.force_login(self.finance)
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_admin_edit_view_saves_correction(self):
        url = f"/dashboard/tolov/{self.payment.id}/tahrirlash/"
        self.client.force_login(self.admin)
        response = self.client.post(url, {
            "enrollment": self.enrollment.id, "amount": "480000", "method": "transfer",
            "note": "", "reason": "Summa xato yozilgan edi",
        })
        self.assertEqual(response.status_code, 302)
        self.payment.refresh_from_db()
        self.assertEqual(self.payment.amount, Decimal("480000"))

        profile = self.client.get(f"/dashboard/oquvchilar/{self.student.id}/")
        self.assertEqual(profile.status_code, 200)
        self.assertContains(profile, "tahrirlangan")
