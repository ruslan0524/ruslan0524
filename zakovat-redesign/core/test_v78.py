"""v78 moliya qoidalari: muddatsiz oylik obuna, darslar bo'yicha birinchi oy, narx tarixi, chegirma, tuzatish,
yopilgan oylar, dars ko'chirish, guruh himoyasi, qo'shilish kanallari va v1 ga tez qaytish."""

from datetime import date, timedelta
from decimal import Decimal
from io import StringIO

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import connection
from django.test import TestCase, TransactionTestCase, override_settings
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from core.billing import services
from core.billing.engine import account, accounts, rnd
from core.models import (
    Attendance, AuditLog, Course, Enrollment, EnrollmentDiscount, EnrollmentPrice, FinancialAdjustment, Group, Lesson,
    MonthlyCharge, Payment, RegistrationRequest, Student, User,
)

D = Decimal
V2 = override_settings(BILLING_V2_FROM="2026-12", BILLING_ENGINE="v2")


class Base(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("v78_admin", password="x", role="admin", phone="+998907800001")
        self.fin = User.objects.create_user("v78_fin", password="x", role="finance", phone="+998907800002")
        self.teacher = User.objects.create_user("v78_t", password="x", role="teacher", phone="+998907800003")
        self.course = Course.objects.create(name="Fizika", price=0, duration_months=3)
        # Du-Chor-Ju: 2026-yil dekabrda 13 ta dars (2, 4, 7, 9, 11, 14, 16, 18, 21, 23, 25, 28, 30)
        self.group = Group.objects.create(course=self.course, name="F1", teacher=self.teacher,
                                          schedule="Du-Chor-Ju 18:00", start_date=date(2026, 1, 1),
                                          price=D("390000"))
        self.n = 0

    def student(self):
        self.n += 1
        return Student.objects.create(full_name=f"O'quvchi {self.n}", phone=f"+99890780{self.n:04d}")

    def enroll(self, start, group=None, **kw):
        return Enrollment.objects.create(student=self.student(), group=group or self.group, billing_start_date=start,
                                         **kw)

    def dues(self, e, today):
        return {r["month"]: r["due"] for r in account(e, today).rows}


@V2
class SubscriptionTests(Base):
    def test_first_month_by_remaining_lessons(self):
        e = self.enroll(date(2026, 12, 15))  # qolgan darslar: 16..30 = 7 / 13
        self.assertEqual((e.first_month_lessons_total, e.first_month_lessons_billed), (13, 7))
        self.assertEqual(self.dues(e, date(2026, 12, 20))[date(2026, 12, 1)], D("210000"))

    def test_joining_after_last_lesson_of_month_costs_nothing(self):
        e = self.enroll(date(2026, 12, 31))
        acc = account(e, date(2026, 12, 31))
        self.assertEqual(acc.rows[0]["due"], D("0"))
        self.assertEqual(acc.debt, D("0"))

    def test_first_day_is_full_month(self):
        e = self.enroll(date(2026, 12, 1))
        self.assertEqual(self.dues(e, date(2026, 12, 2))[date(2026, 12, 1)], D("390000"))

    def test_indefinite_billing_beyond_course_duration(self):
        e = self.enroll(date(2026, 12, 1))
        acc = account(e, date(2027, 6, 10))  # kurs 3 oy, lekin obuna muddatsiz
        months = [r["month"] for r in acc.rows]
        self.assertEqual(months[0], date(2026, 12, 1))
        self.assertEqual(months[-1], date(2027, 7, 1))           # keyingi oy — «kutilmoqda»
        self.assertEqual(acc.rows[-1]["status"], "upcoming")
        self.assertEqual(acc.accrued, 7 * D("390000"))           # dekabr..iyun
        self.assertEqual(acc.debt, 7 * D("390000"))

    def test_absences_do_not_reduce_payment(self):
        e = self.enroll(date(2026, 12, 1))
        for day in (2, 4, 7):
            lesson = Lesson.objects.create(group=self.group, date=date(2026, 12, day))
            Attendance.objects.create(lesson=lesson, enrollment=e, status=Attendance.Status.ABSENT)
        self.assertEqual(self.dues(e, date(2026, 12, 20))[date(2026, 12, 1)], D("390000"))

    def test_leave_month_full_and_no_later_months(self):
        e = self.enroll(date(2026, 12, 1))
        e.status, e.left_at = Enrollment.Status.LEFT, date(2027, 2, 3)
        e.save()
        dues = self.dues(e, date(2027, 5, 1))
        self.assertEqual(sorted(dues), [date(2026, 12, 1), date(2027, 1, 1), date(2027, 2, 1)])
        self.assertEqual(dues[date(2027, 2, 1)], D("390000"))

    def test_completed_requires_date_and_stops_billing(self):
        e = self.enroll(date(2026, 12, 1))
        e.status = Enrollment.Status.COMPLETED
        with self.assertRaises(ValidationError):
            e.full_clean()
        e.left_at = date(2027, 1, 20)
        e.full_clean()
        e.save()
        self.assertEqual(account(e, date(2027, 4, 1)).accrued, 2 * D("390000"))

    def test_left_without_date_gets_no_new_rule_months(self):
        e = self.enroll(date(2026, 12, 1))
        Enrollment.objects.filter(pk=e.pk).update(status=Enrollment.Status.LEFT)  # eski ma'lumot: sanasiz
        e.refresh_from_db()
        self.assertEqual(account(e, date(2027, 3, 1)).rows, [])

    def test_cancelled_enrollment_has_no_charges(self):
        e = self.enroll(date(2026, 12, 1))
        e.cancel(self.admin, "Xato qo'shilgan")
        self.assertEqual(account(e, date(2027, 1, 5)).rows, [])

    def test_rounding_is_half_up_to_whole_som(self):
        self.assertEqual(rnd(D("100.5")), D("101"))
        self.assertEqual(rnd(D("100.49")), D("100"))
        g = Group.objects.create(course=self.course, name="F2", teacher=self.teacher, schedule="Du-Chor-Ju 10:00",
                                 start_date=date(2026, 1, 1), price=D("100001"))
        e = self.enroll(date(2026, 12, 15), group=g)  # 100001 × 7/13 = 53846.69…
        self.assertEqual(self.dues(e, date(2026, 12, 20))[date(2026, 12, 1)], D("53847"))


@V2
class LegacyCutoverTests(Base):
    def test_months_before_cutover_keep_old_rules(self):
        e = self.enroll(date(2026, 9, 15))  # sentabr 15..30 = 16/30 kun
        dues = self.dues(e, date(2027, 1, 10))
        self.assertEqual(dues[date(2026, 9, 1)], D("208000"))     # 390000 × 16/30
        self.assertEqual(dues[date(2026, 11, 1)], D("390000"))
        self.assertEqual(dues[date(2026, 12, 1)], D("390000"))    # yangi qoida: kurs davomiyligi cheklamaydi
        self.assertIn(date(2027, 2, 1), dues)                     # keyingi oy
        rules = {r["month"]: r["rule"] for r in account(e, date(2027, 1, 10)).rows}
        self.assertEqual((rules[date(2026, 11, 1)], rules[date(2026, 12, 1)]), ("legacy", "v2"))

    @override_settings(BILLING_V2_FROM=None)
    def test_without_cutover_everything_is_legacy(self):
        e = self.enroll(date(2026, 9, 1))
        self.assertEqual(sorted(self.dues(e, date(2027, 3, 1))),
                         [date(2026, 9, 1), date(2026, 10, 1), date(2026, 11, 1)])  # kurs 3 oy

    @override_settings(BILLING_ENGINE="v1")
    def test_v1_engine_reproduces_v771_numbers(self):
        e = self.enroll(date(2026, 9, 15), discount=D("50000"))
        Payment.objects.create(enrollment=e, amount=D("100000"), method="cash")
        EnrollmentDiscount.objects.create(enrollment=e, kind="fixed", value=D("90000"), start_month=date(2026, 9, 1),
                                          reason="v1 da e'tiborsiz")
        acc = account(e, date(2026, 11, 24))
        self.assertEqual([r["due"] for r in acc.rows], [D("208000"), D("390000"), D("390000")])
        self.assertEqual(e.amount_due, D("208000") + 2 * D("390000") - D("50000"))  # v77.1: jadval − jami chegirma
        self.assertEqual(acc.debt, D("208000") + 2 * D("390000") - D("100000"))


@V2
class PriceHistoryTests(Base):
    def test_group_price_change_keeps_existing_price(self):
        e = self.enroll(date(2026, 12, 1))
        self.group.price = D("500000")
        self.group.save()
        newcomer = self.enroll(date(2027, 1, 1))
        today = date(2027, 1, 10)
        self.assertEqual(self.dues(e, today)[date(2027, 1, 1)], D("390000"))
        self.assertEqual(self.dues(newcomer, today)[date(2027, 1, 1)], D("500000"))
        self.assertEqual(e.price_history.get().source, EnrollmentPrice.Source.ENROLL)

    def test_admin_changes_price_from_current_month_only(self):
        e = self.enroll(date(2026, 12, 1))
        today = date(2027, 2, 10)
        with self.assertRaises(ValidationError):
            services.change_price(e, "450000", date(2027, 1, 1), self.admin, "kech", today=today)  # o'tgan oy
        with self.assertRaises(ValidationError):
            services.change_price(e, "450000", date(2027, 2, 1), self.fin, "moliya", today=today)  # faqat admin
        services.change_price(e, "450000", date(2027, 2, 1), self.admin, "Kelishuv", today=today)
        dues = self.dues(e, today)
        self.assertEqual((dues[date(2027, 1, 1)], dues[date(2027, 2, 1)]), (D("390000"), D("450000")))
        self.assertEqual(e.price_history.count(), 2)
        self.assertTrue(AuditLog.objects.filter(action=AuditLog.Action.PRICE_CHANGE, enrollment=e).exists())


@V2
class DiscountTests(Base):
    def test_percent_then_fixed_capped_at_zero(self):
        e = self.enroll(date(2026, 12, 1))
        today = date(2026, 12, 5)
        services.add_discount(e, kind="percent", value="10", start_month=date(2026, 12, 1), user=self.admin,
                              reason="Aka-uka", today=today)
        services.add_discount(e, kind="fixed", value="50000", start_month=date(2026, 12, 1), user=self.admin,
                              reason="Faol", today=today)
        row = account(e, today).rows[0]
        self.assertEqual((row["discount"], row["due"]), (D("39000") + D("50000"), D("301000")))
        services.add_discount(e, kind="fixed", value="900000", start_month=date(2026, 12, 1), user=self.admin,
                              reason="Grant", today=today)
        self.assertEqual(account(e, today).rows[0]["due"], D("0"))  # manfiy emas

    def test_fixed_discount_prorated_in_first_month(self):
        e = self.enroll(date(2026, 12, 15))  # 7/13
        services.add_discount(e, kind="fixed", value="130000", start_month=date(2026, 12, 1), user=self.admin,
                              reason="Chegirma", today=date(2026, 12, 15))
        row = account(e, date(2026, 12, 15)).rows[0]
        self.assertEqual((row["base"], row["discount"], row["due"]), (D("210000"), D("70000"), D("140000")))

    def test_one_month_discount_and_validity_period(self):
        e = self.enroll(date(2026, 12, 1))
        services.add_discount(e, kind="fixed", value="90000", start_month=date(2027, 1, 1), recurring=False,
                              user=self.admin, reason="Bir oy", today=date(2026, 12, 5))
        dues = self.dues(e, date(2027, 2, 10))
        self.assertEqual((dues[date(2026, 12, 1)], dues[date(2027, 1, 1)], dues[date(2027, 2, 1)]),
                         (D("390000"), D("300000"), D("390000")))

    def test_discount_rules(self):
        e = self.enroll(date(2026, 12, 1))
        today = date(2027, 1, 10)
        for kw in ({"kind": "percent", "value": "120"}, {"kind": "fixed", "value": "-5"},
                   {"kind": "fixed", "value": "5000", "start_month": date(2026, 12, 1)}):
            with self.assertRaises(ValidationError):
                services.add_discount(e, **{"start_month": date(2027, 1, 1), **kw}, user=self.admin, reason="Sinov",
                                      today=today)
        with self.assertRaises(ValidationError):
            services.add_discount(e, kind="fixed", value="5000", start_month=date(2027, 1, 1), user=self.fin,
                                  reason="Sinov", today=today)

    def test_stop_discount_keeps_past_months(self):
        e = self.enroll(date(2026, 12, 1))
        d = services.add_discount(e, kind="fixed", value="90000", start_month=date(2026, 12, 1), user=self.admin,
                                  reason="Faol", today=date(2026, 12, 1))
        services.stop_discount(d, self.admin, "Endi yo'q", today=date(2027, 2, 10))
        dues = self.dues(e, date(2027, 2, 10))
        self.assertEqual((dues[date(2027, 1, 1)], dues[date(2027, 2, 1)]), (D("300000"), D("390000")))
        d.refresh_from_db()
        self.assertIsNotNone(d.stopped_at)


@V2
class AdjustmentAndClosingTests(Base):
    def test_adjustment_is_a_separate_line(self):
        e = self.enroll(date(2026, 12, 1))
        today = date(2027, 2, 10)
        services.add_adjustment(e, month=date(2026, 12, 1), amount="-90000", user=self.admin, reason="Kasal edi",
                                today=today)
        row = account(e, today).rows[0]
        self.assertEqual((row["charge"], row["adjustment"], row["due"]), (D("390000"), D("-90000"), D("300000")))
        with self.assertRaises(ValidationError):
            services.add_adjustment(e, month=date(2027, 3, 1), amount="1000", user=self.admin, reason="Kelajak",
                                    today=today)
        with self.assertRaises(ValidationError):
            services.add_adjustment(e, month=date(2027, 1, 1), amount="1000", user=self.fin, reason="Moliya",
                                    today=today)

    def test_closed_month_is_frozen(self):
        e = self.enroll(date(2026, 12, 15))
        today = date(2027, 2, 10)
        with self.assertRaises(ValidationError):
            services.close_months(date(2027, 2, 1), today=today)  # joriy oy yopilmaydi
        touched, months = services.close_months(date(2027, 1, 1), today=today)
        self.assertEqual((touched, months), (1, 2))
        self.assertEqual(services.close_months(date(2027, 1, 1), today=today), (0, 0))  # takror — xavfsiz
        Enrollment.objects.filter(pk=e.pk).update(first_month_lessons_billed=13)  # tarixdagi o'zgarish
        EnrollmentPrice.objects.filter(enrollment=e).update(monthly_price=D("999999"))
        e.refresh_from_db()
        dues = self.dues(e, today)
        self.assertEqual((dues[date(2026, 12, 1)], dues[date(2027, 1, 1)]), (D("210000"), D("390000")))
        self.assertEqual(dues[date(2027, 2, 1)], D("999999"))  # ochiq oy — joriy ma'lumotdan
        self.assertEqual(MonthlyCharge.objects.get(enrollment=e, month=date(2026, 12, 1)).lessons_billed, 7)

    def test_close_months_command_plans_then_applies(self):
        self.enroll(date(2026, 9, 1))
        out = StringIO()
        call_command("close_months", "--until", "2026-10", stdout=out)
        self.assertIn("reja", out.getvalue())
        self.assertFalse(MonthlyCharge.objects.exists())
        call_command("close_months", "--until", "2026-10", "--apply", stdout=StringIO())
        self.assertEqual(MonthlyCharge.objects.count(), 2)


@V2
class PaymentAllocationTests(Base):
    def test_tagged_fifo_and_out_of_window(self):
        e = self.enroll(date(2026, 12, 1))
        Payment.objects.create(enrollment=e, amount=D("390000"), method="cash", for_month=date(2027, 1, 1))
        Payment.objects.create(enrollment=e, amount=D("100000"), method="cash")
        Payment.objects.create(enrollment=e, amount=D("50000"), method="cash", for_month=date(2026, 5, 1))
        acc = account(e, date(2027, 1, 10))
        by_month = {r["month"]: r for r in acc.rows}
        self.assertEqual(by_month[date(2027, 1, 1)]["status"], "paid")
        self.assertEqual(by_month[date(2026, 12, 1)]["paid"], D("100000"))  # belgilanmagan — eng eski qarzga
        self.assertEqual(acc.debt, D("290000"))
        self.assertEqual(acc.unallocated, D("50000"))                         # hisob oynasidan tashqari oy
        self.assertEqual(acc.out_of_window, [{"month": date(2026, 5, 1), "amount": D("50000")}])

    def test_bulk_accounts_use_constant_queries(self):
        for _ in range(3):
            e = self.enroll(date(2026, 12, 1))
            Payment.objects.create(enrollment=e, amount=D("1000"), method="cash")
        with CaptureQueriesContext(connection) as small:
            accounts(Enrollment.objects.all(), date(2027, 1, 10))
        for _ in range(20):
            self.enroll(date(2026, 12, 1))
        with CaptureQueriesContext(connection) as big:
            result = accounts(Enrollment.objects.all(), date(2027, 1, 10))
        self.assertEqual(len(result), 23)
        self.assertEqual(len(small), len(big))


@V2
class ReactivationTests(Base):
    def test_reactivation_keeps_history(self):
        e = self.enroll(date(2026, 12, 1))
        e.status, e.left_at = Enrollment.Status.LEFT, date(2027, 1, 10)
        e.save()
        today = date(2027, 1, 20)
        same, changed = services.enroll(e.student, self.group, source="panel", billing_start=date(2027, 1, 20),
                                        user=self.admin, today=today)
        self.assertTrue(changed)
        self.assertEqual(same.pk, e.pk)
        self.assertEqual(MonthlyCharge.objects.filter(enrollment=e).count(), 2)  # dekabr va chiqish oyi (yanvar)
        dues = self.dues(same, today)
        self.assertEqual((dues[date(2026, 12, 1)], dues[date(2027, 1, 1)]), (D("390000"), D("390000")))
        self.assertEqual(dues[date(2027, 2, 1)], D("390000"))
        self.assertEqual(account(same, today).accrued, 2 * D("390000"))  # yanvar ikki marta hisoblanmadi


@V2
class LessonCancelTests(Base):
    def test_cancel_and_reschedule(self):
        e = self.enroll(date(2026, 12, 1))
        today = date(2026, 12, 1)
        makeup = services.cancel_lesson(self.group, date(2026, 12, 2), date(2026, 12, 3), self.teacher,
                                        "Ustoz kasal", today=today)
        original = Lesson.objects.get(group=self.group, date=date(2026, 12, 2))
        self.assertEqual(original.status, Lesson.Status.CANCELLED)
        self.assertEqual((makeup.makeup_for_id, makeup.billing_month), (original.id, date(2026, 12, 1)))
        self.assertEqual(Lesson.objects.filter(group=self.group).count(), 2)  # hech narsa o'chmadi
        self.assertEqual(self.dues(e, date(2026, 12, 10))[date(2026, 12, 1)], D("390000"))  # to'lov o'zgarmaydi
        self.assertTrue(AuditLog.objects.filter(action=AuditLog.Action.LESSON_CANCEL).exists())

    def test_cancel_rules(self):
        today = date(2026, 12, 1)
        bad = [
            (date(2026, 12, 2), None, "majburiy"),             # yangi sana majburiy
            (date(2026, 12, 2), date(2026, 12, 4), "boshqa"),  # 4-dekabr — jadvaldagi dars kuni
            (date(2026, 12, 3), date(2026, 12, 5), "jadval"),  # 3-dekabr — dars kuni emas
            (date(2026, 12, 2), date(2026, 11, 28), "o'tgan"), # o'tgan kunga ko'chirilmaydi
        ]
        for original, new, _ in bad:
            with self.assertRaises(ValidationError):
                services.cancel_lesson(self.group, original, new, self.admin, "Sabab", today=today)
        stranger = User.objects.create_user("v78_t2", password="x", role="teacher")
        with self.assertRaises(ValidationError):
            services.cancel_lesson(self.group, date(2026, 12, 2), date(2026, 12, 3), stranger, "Sabab", today=today)
        e = self.enroll(date(2026, 12, 1))
        lesson = Lesson.objects.create(group=self.group, date=date(2026, 12, 7))
        Attendance.objects.create(lesson=lesson, enrollment=e, status=Attendance.Status.PRESENT)
        with self.assertRaises(ValidationError):  # davomat bor — bekor qilinmaydi
            services.cancel_lesson(self.group, date(2026, 12, 7), date(2026, 12, 8), self.admin, "Sabab", today=today)

    def test_attendance_closed_on_cancelled_day_and_bot_refuses(self):
        from core.attendance_rules import schedule_state
        from core.bot_queries import set_attendance
        today = timezone.localdate()
        e = self.enroll(today.replace(day=1))
        original = Lesson.objects.create(group=self.group, date=today, status=Lesson.Status.CANCELLED)
        self.assertEqual(schedule_state(self.group)["state"], "closed")
        self.assertIsNone(set_attendance(original.id, e.id, "p", 1))
        self.assertFalse(Attendance.objects.exists())

    def test_makeup_day_opens_attendance(self):
        from unittest import mock

        from core import attendance_rules
        today = timezone.localdate()
        g = Group.objects.create(course=self.course, name="Bo'sh", teacher=self.teacher,
                                 schedule="Du 00:00" if today.weekday() != 0 else "Se 00:00",
                                 start_date=date(2026, 1, 1), price=D("100000"))
        past = Lesson.objects.create(group=g, date=today - timedelta(days=7), status=Lesson.Status.CANCELLED)
        Lesson.objects.create(group=g, date=today, makeup_for=past)
        with mock.patch.object(attendance_rules, "local_now",
                               return_value=timezone.localtime().replace(hour=12, minute=0)):
            self.assertEqual(attendance_rules.schedule_state(g)["state"], "open")

    def test_web_cancel_form(self):
        today = timezone.localdate()
        self.client.force_login(self.admin)
        weekday = today.weekday()
        g = Group.objects.create(course=self.course, name="Web", teacher=self.teacher,
                                 schedule=["Du", "Se", "Chor", "Pay", "Ju", "Sha", "Yak"][weekday] + " 23:59",
                                 start_date=date(2026, 1, 1), price=D("100000"))
        r = self.client.post(f"/dashboard/davomat/{g.id}/bekor/", {
            "sana": today.isoformat(), "new_date": (today + timedelta(days=1)).isoformat(), "reason": "Bayram"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Lesson.objects.get(group=g, date=today).status, Lesson.Status.CANCELLED)
        html = self.client.get(f"/dashboard/davomat/{g.id}/").content.decode()
        self.assertIn("bekor qilingan", html)
        self.assertNotIn('name="status_', html)  # davomat formasi yo'q


class GroupGuardAndSourcesTests(Base):
    def test_priceless_or_unreadable_group_is_blocked(self):
        from core.dashboard_forms import check_groups
        no_price = Group.objects.create(course=self.course, name="0", teacher=self.teacher, schedule="Du 18:00",
                                        start_date=date(2026, 1, 1), price=0)
        bad_schedule = Group.objects.create(course=self.course, name="X", teacher=self.teacher,
                                            schedule="har kuni 18:00", start_date=date(2026, 1, 1), price=D("1"))
        for g in (no_price, bad_schedule):
            self.assertTrue(check_groups([g]))
            with self.assertRaises(ValidationError):
                services.enroll(self.student(), g, source="panel")
        self.assertFalse(Enrollment.objects.exists())

    def test_group_form_rejects_unreadable_schedule(self):
        from core.dashboard_forms import GroupForm
        form = GroupForm(data={"course": self.course.id, "name": "Y", "teacher": self.teacher.id,
                               "schedule": "har kuni 18:00", "start_date": "2026-12-01", "price": "100000"})
        self.assertFalse(form.is_valid())
        self.assertIn("schedule", form.errors)

    def test_billing_start_by_source(self):
        today = timezone.localdate()
        imported, _ = services.enroll(self.student(), self.group, source="import")
        panel, _ = services.enroll(self.student(), self.group, source="panel")
        self.assertEqual(imported.billing_start_date, today.replace(day=1))
        self.assertEqual(panel.billing_start_date, today)
        self.assertEqual((imported.source, panel.source), ("import", "panel"))
        self.assertIsNotNone(panel.entered_at)

    def test_registration_bills_from_approval_date(self):
        from core import registration as reg
        req = reg.create_request(780001, "Ro'yxat Talaba", "+998907809999", "", [self.group.id])
        student, error = reg.approve(req, self.admin)
        self.assertIsNone(error)
        e = Enrollment.objects.get(student=student)
        self.assertEqual((e.billing_start_date, e.source), (timezone.localdate(), "registration"))
        self.assertEqual(RegistrationRequest.objects.get().status, RegistrationRequest.Status.APPROVED)

    def test_import_bills_from_first_of_month(self):
        from core.dashboard_import import import_rows
        csv = f"full_name,phone,group\nImport Talaba,+998907808888,{self.group.name}\n".encode()
        created, enrolled, errors = import_rows(csv, user=self.admin)
        self.assertEqual((created, enrolled, errors), (1, 1, []))
        e = Enrollment.objects.get()
        self.assertEqual((e.billing_start_date, e.source), (timezone.localdate().replace(day=1), "import"))

    def test_only_admin_sets_discount_on_enroll(self):
        with self.assertRaises(ValidationError):
            services.enroll(self.student(), self.group, source="panel", discount=D("5000"), user=self.fin)
        e, _ = services.enroll(self.student(), self.group, source="panel", discount=D("5000"), user=self.admin)
        d = e.discounts.get()
        self.assertEqual((d.kind, d.value, d.end_month), ("fixed", D("5000"), None))

    def test_existing_enrollments_show_unknown_entry_date(self):
        e = self.enroll(date(2026, 9, 1))
        Enrollment.objects.filter(pk=e.pk).update(entered_at=None)  # v78 dan oldingi yozuv
        self.client.force_login(self.admin)
        html = self.client.get(f"/dashboard/oquvchilar/{e.student_id}/").content.decode()
        self.assertIn("Noma'lum", html)


class FinanceViewsTests(Base):
    def test_only_admin_uses_finance_forms(self):
        e = self.enroll(timezone.localdate().replace(day=1))
        month = timezone.localdate().strftime("%Y-%m")
        url = f"/dashboard/yozilish/{e.id}/narx/"
        self.client.force_login(self.fin)
        self.assertEqual(self.client.post(url, {"price": "500000", "month": month, "reason": "Kelishuv"}).status_code,
                         403)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(url, {"price": "500000", "month": month, "reason": "Kelishuv"}).status_code,
                         302)
        self.assertEqual(e.price_history.order_by("-effective_month").first().monthly_price, D("500000"))
        r = self.client.post(f"/dashboard/yozilish/{e.id}/chegirma/",
                             {"kind": "percent", "value": "10", "start": month, "reason": "Aka-uka"})
        self.assertEqual(r.status_code, 302)
        d = e.discounts.get()
        self.client.post(f"/dashboard/chegirma/{d.id}/toxtatish/", {"reason": "Tugadi"})
        d.refresh_from_db()
        self.assertIsNotNone(d.stopped_at)
        self.client.post(f"/dashboard/yozilish/{e.id}/tuzatish/", {"month": month, "amount": "-1000", "reason": "Xato"})
        self.assertEqual(FinancialAdjustment.objects.get().amount, D("-1000"))
        html = self.client.get(f"/dashboard/oquvchilar/{e.student_id}/").content.decode()
        self.assertIn("Chegirma va narx (admin)", html)


@V2
class LegacyDiscountCommandTests(Base):
    def test_dry_run_then_apply_by_id(self):
        e = self.enroll(date(2026, 9, 1), discount=D("90000"))
        out = StringIO()
        call_command("convert_legacy_discounts", stdout=out)
        self.assertIn(f"#{e.id}", out.getvalue())
        self.assertFalse(FinancialAdjustment.objects.exists())
        with self.assertRaises(Exception):
            call_command("convert_legacy_discounts", "--apply", stdout=StringIO())  # id siz bajarilmaydi
        before = account(e).debt
        call_command("convert_legacy_discounts", "--apply", "--ids", str(e.id), stdout=StringIO())
        self.assertEqual(FinancialAdjustment.objects.filter(enrollment=e).count(), 3)  # sen, okt, noy: −30 000
        self.assertEqual(account(e).debt, before - D("90000"))
        call_command("convert_legacy_discounts", "--apply", "--ids", str(e.id), stdout=StringIO())
        self.assertEqual(FinancialAdjustment.objects.filter(enrollment=e).count(), 3)  # takror — o'zgarmaydi


class MigrationTests(TestCase):
    def test_rename_is_state_only(self):
        import importlib
        from django.db import migrations
        module = importlib.import_module("core.migrations.0028_enrollment_billing_start_date")
        (op,) = module.Migration.operations
        self.assertIsInstance(op, migrations.SeparateDatabaseAndState)
        self.assertEqual(op.database_operations, [])  # ustun nomi bazada o'zgarmaydi (v77.1 bilan moslik)
        self.assertEqual(Enrollment._meta.get_field("billing_start_date").column, "joined_at")


class Migration0030Tests(TransactionTestCase):
    BEFORE = [("core", "0029_v78_finance_history")]
    AFTER = [("core", "0030_backfill_enrollment_prices")]

    def _migrate(self, targets):
        from django.db.migrations.executor import MigrationExecutor
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(targets)
        return MigrationExecutor(connection).loader.project_state(targets).apps

    def tearDown(self):
        from django.db.migrations.executor import MigrationExecutor
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())

    def test_price_backfill_and_reverse(self):
        apps = self._migrate(self.BEFORE)
        U, C, G, S, E = (apps.get_model("core", m) for m in ("User", "Course", "Group", "Student", "Enrollment"))
        t = U.objects.create(username="m30", role="teacher")
        c = C.objects.create(name="M30", price=0, duration_months=3)
        g = G.objects.create(course=c, name="G", teacher=t, schedule="Du 18:00", start_date=date(2026, 1, 1),
                             price=D("250000"))
        g0 = G.objects.create(course=c, name="G0", teacher=t, schedule="Du 18:00", start_date=date(2026, 1, 1),
                              price=0)
        e = E.objects.create(student=S.objects.create(full_name="A", phone="1"), group=g,
                             billing_start_date=date(2026, 9, 15))
        E.objects.create(student=S.objects.create(full_name="B", phone="2"), group=g0,
                         billing_start_date=date(2026, 9, 1))
        apps = self._migrate(self.AFTER)
        P = apps.get_model("core", "EnrollmentPrice")
        self.assertEqual(list(P.objects.values_list("enrollment_id", "monthly_price", "effective_month", "source")),
                         [(e.id, D("250000"), date(2026, 9, 1), "migration")])
        apps = self._migrate(self.BEFORE)
        self.assertEqual(apps.get_model("core", "EnrollmentPrice").objects.count(), 0)
        self.assertEqual(apps.get_model("core", "Enrollment").objects.count(), 2)  # yozilishlar o'chmaydi
