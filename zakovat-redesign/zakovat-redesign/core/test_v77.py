"""v77: yarim oy hisobi (qo'shilgan/chiqqan sana), guruhdan chiqarish, xato yozilishni o'chirish."""
from datetime import date
from decimal import Decimal

from django.test import TestCase

from core.ledger import charge_schedule, enrollment_ledger
from core.models import Course, Enrollment, Group, Payment, Student, User
from core.students_service import enroll


class _Base(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="v77_admin", password="x-pass-123", role="admin")
        self.teacher = User.objects.create_user(username="v77_t", password="x-pass-123", role="teacher")
        self.course = Course.objects.create(name="Ingliz", price=Decimal("1800000"), duration_months=6)
        self.group = Group.objects.create(course=self.course, name="A", teacher=self.teacher, schedule="Du 18:00",
                                          start_date=date(2026, 9, 1), price=Decimal("300000"))
        self.student = Student.objects.create(full_name="Yarim Oy", phone="+998900007701")

    def enroll(self, joined, group=None):
        e = Enrollment.objects.create(student=self.student, group=group or self.group, billing_start_date=joined)
        return e


class ProrationTests(_Base):
    def test_full_month_join_is_not_prorated(self):
        e = self.enroll(date(2026, 11, 1))
        rows = charge_schedule(e)
        self.assertEqual(len(rows), 6)
        self.assertTrue(all(due == Decimal("300000") for _, due in rows))

    def test_mid_month_join_pays_remaining_days(self):
        # 15-noyabr: 15..30 = 16 kun / 30 kun → 300 000 × 16/30 = 160 000
        e = self.enroll(date(2026, 11, 15))
        rows = charge_schedule(e)
        self.assertEqual(rows[0][1], Decimal("160000"))
        self.assertEqual(rows[1][1], Decimal("300000"))
        # bugungacha hisoblangan (v78): joriy oygacha bo'lgan oylar yig'indisi (sanaga bog'liq emas)
        from django.utils import timezone
        this = timezone.localdate().replace(day=1)
        self.assertEqual(e.amount_due, sum((due for m, due in rows if m <= this), Decimal("0")))

    def test_february_length_is_used(self):
        # 10-fevral 2027 (28 kunli oy): 10..28 = 19 kun → 280 000 × 19/28 = 190 000
        group = Group.objects.create(course=self.course, name="B", teacher=self.teacher, schedule="Se 18:00",
                                     start_date=date(2027, 2, 1), price=Decimal("280000"))
        e = self.enroll(date(2027, 2, 10), group=group)
        self.assertEqual(charge_schedule(e)[0][1], Decimal("190000"))

    def test_leaving_month_is_charged_in_full(self):
        # v77.1 qarori (24.11.2026): chiqish/arxiv oyi TO'LIQ hisoblanadi, keyingi oylar hisoblanmaydi.
        # (v77 da bu oy kunlar bo'yicha edi: 100 000.)
        e = self.enroll(date(2026, 9, 1))
        e.status = Enrollment.Status.LEFT
        e.left_at = date(2026, 11, 10)
        e.save()
        rows = charge_schedule(e)
        self.assertEqual([m.month for m, _ in rows], [9, 10, 11])
        self.assertEqual(rows[2][1], Decimal("300000"))
        self.assertEqual(e.amount_due, Decimal("900000"))

    def test_partial_first_month_shows_as_partial_in_ledger(self):
        e = self.enroll(date(2026, 11, 15))
        rows = enrollment_ledger(e, today=date(2026, 11, 24))
        self.assertTrue(rows[0]["partial"])
        self.assertFalse(rows[1]["partial"])
        self.assertEqual(rows[0]["status"], "debt")
        self.assertEqual(rows[0]["due"], Decimal("160000"))

    def test_payment_for_partial_month_closes_it(self):
        e = self.enroll(date(2026, 11, 15))
        Payment.objects.create(enrollment=e, amount=Decimal("160000"), for_month=date(2026, 11, 1),
                               method="cash", recorded_by=self.admin)
        self.assertEqual(enrollment_ledger(e, today=date(2026, 11, 24))[0]["status"], "paid")


class RemoveAndDeleteTests(_Base):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin)
        self.e = self.enroll(date(2026, 9, 1))

    def test_remove_keeps_payments_and_sets_left_date(self):
        Payment.objects.create(enrollment=self.e, amount=Decimal("300000"), method="cash", recorded_by=self.admin)
        url = f"/dashboard/guruh/{self.group.id}/oquvchi/{self.student.id}/chiqarish/"
        self.client.post(url, {"left_on": "2026-10-05"})
        self.e.refresh_from_db()
        self.assertEqual(self.e.status, Enrollment.Status.LEFT)
        self.assertEqual(self.e.left_at, date(2026, 10, 5))
        self.assertEqual(self.e.payments.count(), 1)

    def test_remove_is_not_possible_with_get(self):
        url = f"/dashboard/guruh/{self.group.id}/oquvchi/{self.student.id}/chiqarish/"
        self.assertEqual(self.client.get(url).status_code, 405)
        self.e.refresh_from_db()
        self.assertEqual(self.e.status, Enrollment.Status.ACTIVE)

    # v77.1: o'chirish amali butunlay olib tashlandi (test natijalarini ham o'chirardi) — o'rniga «bekor qilish».
    def test_old_delete_url_is_gone_when_payment_exists(self):
        Payment.objects.create(enrollment=self.e, amount=Decimal("100000"), method="cash", recorded_by=self.admin)
        resp = self.client.post(f"/dashboard/guruh/{self.group.id}/oquvchi/{self.student.id}/ochirish/")
        self.assertEqual(resp.status_code, 404)
        self.assertTrue(Enrollment.objects.filter(pk=self.e.pk).exists())

    def test_old_delete_url_is_gone_for_clean_enrollment(self):
        resp = self.client.post(f"/dashboard/guruh/{self.group.id}/oquvchi/{self.student.id}/ochirish/")
        self.assertEqual(resp.status_code, 404)
        self.assertTrue(Enrollment.objects.filter(pk=self.e.pk).exists())

    def test_removed_student_can_be_added_back(self):
        self.client.post(f"/dashboard/guruh/{self.group.id}/oquvchi/{self.student.id}/chiqarish/",
                         {"left_on": "2026-10-05"})
        self.client.post(f"/dashboard/guruh/{self.group.id}/oquvchi/", {
            "mode": "existing", "groups": [self.group.id], "student_ids": [self.student.id],
            "joined_on": "2026-11-15",
        })
        self.e.refresh_from_db()
        self.assertEqual(self.e.status, Enrollment.Status.ACTIVE)
        self.assertIsNone(self.e.left_at)
        self.assertEqual(self.e.billing_start_date, date(2026, 11, 15))
        self.assertEqual(Enrollment.objects.filter(student=self.student, group=self.group).count(), 1)

    def test_enroll_service_reactivates_instead_of_duplicating(self):
        self.e.status = Enrollment.Status.LEFT
        self.e.save()
        _, changed = enroll(self.student, self.group, joined_on=date(2026, 11, 1))
        self.assertTrue(changed)
        self.assertEqual(Enrollment.objects.filter(student=self.student, group=self.group).count(), 1)

    def test_add_existing_uses_chosen_join_date(self):
        other = Student.objects.create(full_name="Boshqa Talaba", phone="+998900007702")
        self.client.post(f"/dashboard/guruh/{self.group.id}/oquvchi/", {
            "mode": "existing", "groups": [self.group.id], "student_ids": [other.id], "joined_on": "2026-11-15",
        })
        e = Enrollment.objects.get(student=other, group=self.group)
        self.assertEqual(e.billing_start_date, date(2026, 11, 15))

    def test_future_join_date_is_clamped_to_today(self):
        other = Student.objects.create(full_name="Kelajak Talaba", phone="+998900007703")
        self.client.post(f"/dashboard/guruh/{self.group.id}/oquvchi/", {
            "mode": "existing", "groups": [self.group.id], "student_ids": [other.id], "joined_on": "2999-01-01",
        })
        e = Enrollment.objects.get(student=other, group=self.group)
        self.assertLessEqual(e.billing_start_date, date.today())


class SameSubjectRuleTests(_Base):
    def test_clash_still_blocks_even_for_different_subjects(self):
        from core.dashboard_forms import check_groups
        other_course = Course.objects.create(name="Rus tili", price=Decimal("100000"), duration_months=3)
        same_time = Group.objects.create(course=other_course, name="R1", teacher=self.teacher, schedule="Du 18:00",
                                         start_date=date(2026, 9, 1), price=Decimal("100000"))
        existing = [self.group]
        self.assertTrue(check_groups([same_time], existing=existing))

    def test_same_subject_different_time_is_not_an_error(self):
        from core.dashboard_forms import check_groups
        second = Group.objects.create(course=self.course, name="A2", teacher=self.teacher, schedule="Se 18:00",
                                      start_date=date(2026, 9, 1), price=Decimal("300000"))
        self.assertEqual(check_groups([second], existing=[self.group]), [])


class PagesRenderTests(_Base):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin)
        self.e = self.enroll(date(2026, 9, 1))

    def test_group_page_shows_remove_controls_for_admin(self):
        html = self.client.get(f"/dashboard/guruh/{self.group.id}/").content.decode()
        self.assertIn("/chiqarish/", html)
        self.assertIn("Xato qo'shilgan", html)  # toza yozilish: o'chirish mumkin

    def test_group_page_hides_delete_when_payment_exists(self):
        Payment.objects.create(enrollment=self.e, amount=Decimal("100000"), method="cash", recorded_by=self.admin)
        html = self.client.get(f"/dashboard/guruh/{self.group.id}/").content.decode()
        self.assertIn("/chiqarish/", html)
        self.assertNotIn("Xato qo'shilgan", html)

    def test_add_student_page_has_join_date_field(self):
        html = self.client.get(f"/dashboard/guruh/{self.group.id}/oquvchi/").content.decode()
        self.assertIn('name="joined_on"', html)
