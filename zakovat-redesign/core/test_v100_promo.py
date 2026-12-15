from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.billing import services
from core.models import Course, Enrollment, EnrollmentDiscount, Group, Payment, PromoCode, PromoRedemption, Student, User


class PromoBase(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("pc_admin", password="x", role="admin", is_staff=True)
        self.fin = User.objects.create_user("pc_fin", password="x", role="finance", is_staff=True)
        t = User.objects.create_user("pc_t", password="x", role="teacher")
        course = Course.objects.create(name="Biologiya", price=Decimal("300000"))
        self.month = timezone.localdate().replace(day=1)
        self.group = Group.objects.create(course=course, name="B1", teacher=t, price=300000, schedule="Du-Chor 18:00",
                                          start_date=self.month)
        self.student = Student.objects.create(full_name="Dost Karimov", phone="+998901110000")
        self.enr = Enrollment.objects.create(student=self.student, group=self.group)
        self.promo = PromoCode.objects.create(code=" dost10 ", kind="percent", value=Decimal("10"), months=1)

    def _pay(self, **extra):
        data = {"student_id": self.student.id, "method": "cash", "for_month": self.month.strftime("%Y-%m"),
                "enrollment": [self.enr.id], f"amount_{self.enr.id}": "270000"}
        data.update(extra)
        return self.client.post(reverse("dashboard_payment"), data)


class PromoServiceTests(PromoBase):
    def test_code_is_normalised(self):
        self.assertEqual(self.promo.code, "DOST10")

    def test_redeem_creates_discount_and_redemption(self):
        services.redeem_promo(self.enr, "dost10", start_month=self.month, user=self.admin)
        self.assertEqual(EnrollmentDiscount.objects.filter(enrollment=self.enr).count(), 1)
        self.assertEqual(PromoRedemption.objects.count(), 1)
        self.assertEqual(Enrollment.objects.get(pk=self.enr.pk).account.debt, Decimal("270000"))

    def test_same_code_cannot_be_used_twice_on_one_enrollment(self):
        services.redeem_promo(self.enr, "DOST10", start_month=self.month, user=self.admin)
        with self.assertRaises(ValidationError):
            services.redeem_promo(self.enr, "DOST10", start_month=self.month, user=self.admin)
        self.assertEqual(EnrollmentDiscount.objects.count(), 1)

    def test_limit_expiry_inactive_unknown(self):
        self.promo.max_uses = 1
        self.promo.save()
        other = Enrollment.objects.create(student=Student.objects.create(full_name="Boshqa", phone="+998901110001"), group=self.group)
        services.redeem_promo(self.enr, "DOST10", start_month=self.month, user=self.admin)
        with self.assertRaisesMessage(ValidationError, "limiti"):
            services.redeem_promo(other, "DOST10", start_month=self.month, user=self.admin)
        self.promo.max_uses = None
        self.promo.valid_until = timezone.localdate() - timedelta(days=1)
        self.promo.save()
        with self.assertRaisesMessage(ValidationError, "muddati"):
            services.redeem_promo(other, "DOST10", start_month=self.month, user=self.admin)
        self.promo.valid_until = None
        self.promo.is_active = False
        self.promo.save()
        with self.assertRaisesMessage(ValidationError, "faol emas"):
            services.redeem_promo(other, "DOST10", start_month=self.month, user=self.admin)
        with self.assertRaisesMessage(ValidationError, "topilmadi"):
            services.redeem_promo(other, "YOQ", start_month=self.month, user=self.admin)

    def test_only_admin_can_redeem(self):
        with self.assertRaises(ValidationError):
            services.redeem_promo(self.enr, "DOST10", start_month=self.month, user=self.fin)
        self.assertEqual(PromoRedemption.objects.count(), 0)


class PromoPaymentFormTests(PromoBase):
    def test_admin_pays_with_promo(self):
        self.client.force_login(self.admin)
        r = self._pay(**{f"promo_{self.enr.id}": "dost10"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Payment.objects.count(), 1)
        self.assertEqual(PromoRedemption.objects.count(), 1)
        self.assertEqual(Enrollment.objects.get(pk=self.enr.pk).account.debt, Decimal("0"))

    def test_bad_code_saves_nothing(self):
        self.client.force_login(self.admin)
        self._pay(**{f"promo_{self.enr.id}": "YOQ"})
        self.assertEqual(Payment.objects.count(), 0)
        self.assertEqual(PromoRedemption.objects.count(), 0)

    def test_promo_and_manual_discount_together_are_refused(self):
        self.client.force_login(self.admin)
        self._pay(**{f"promo_{self.enr.id}": "DOST10", f"discount_{self.enr.id}": "5000"})
        self.assertEqual(Payment.objects.count(), 0)

    def test_finance_cannot_use_promo(self):
        self.client.force_login(self.fin)
        self._pay(**{f"promo_{self.enr.id}": "DOST10"})
        self.assertEqual(Payment.objects.count(), 0)

    def test_promo_check_endpoint(self):
        self.client.force_login(self.admin)
        ok = self.client.get(reverse("promo_check"), {"code": "dost10"}).json()
        self.assertTrue(ok["ok"])
        self.assertEqual((ok["kind"], ok["value"]), ("percent", 10.0))
        self.assertFalse(self.client.get(reverse("promo_check"), {"code": "nope"}).json()["ok"])
        self.client.force_login(self.fin)
        self.assertEqual(self.client.get(reverse("promo_check"), {"code": "dost10"}).status_code, 403)
