from datetime import date, timedelta
from decimal import Decimal

import io

from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from core import registration as reg
from core.bot_queries import create_group, debtors_text, report_text
from core.ledger import monthly_due
from core.phones import canonical_phone
from core.students_service import attach_groups, get_or_attach_student
from core.models import Course, Enrollment, Group, RegistrationRequest, Student, User


class V84Base(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="v84_admin", password="x-pass-123", role="admin",
                                              telegram_id=900001)
        self.teacher = User.objects.create_user(username="v84_t", password="x-pass-123", role="teacher")
        self.math = Course.objects.create(name="Matematika", price=Decimal("600000"))
        self.eng = Course.objects.create(name="Ingliz", price=Decimal("600000"))
        self.m1 = Group.objects.create(course=self.math, name="M1", teacher=self.teacher, schedule="Du 18:00",
                                       start_date=date(2026, 1, 1), price=Decimal("300000"))
        self.e1 = Group.objects.create(course=self.eng, name="I1", teacher=self.teacher, schedule="Se 18:00",
                                       start_date=date(2026, 1, 1), price=Decimal("250000"))

    def backdate(self, enrollment, days=150):
        # Yozilgan sana o'tmishga surilgan: o'tgan oylar bo'yicha qarz hosil bo'lishi uchun
        Enrollment.objects.filter(pk=enrollment.pk).update(billing_start_date=timezone.now() - timedelta(days=days))


class AmountDueTests(V84Base):
    def test_group_price_is_charged_monthly_until_today(self):
        st = Student.objects.create(full_name="Narx Sinov", phone="+998900001001")
        e = Enrollment.objects.create(student=st, group=self.m1)
        # Muddatsiz oylik obuna: bugungacha hisoblangan = joriy oy (guruh narxi), kurs davomiyligi emas
        self.assertEqual(e.amount_due, Decimal("300000"))
        self.assertEqual(e.debt, Decimal("300000"))


class DebtorTests(V84Base):
    def test_student_in_two_groups_is_counted_once_with_summed_debt(self):
        st = Student.objects.create(full_name="Ikki Guruh", phone="+998900001002")
        e1 = Enrollment.objects.create(student=st, group=self.m1)
        e2 = Enrollment.objects.create(student=st, group=self.e1)
        self.backdate(e1)
        self.backdate(e2)
        e1.refresh_from_db()
        e2.refresh_from_db()
        st.refresh_from_db()

        text = debtors_text()
        self.assertIn("Qarzdorlar: 1 ta talaba", text)  # bir talaba — bir marta
        self.assertEqual(text.count("Ikki Guruh"), 1)
        self.assertEqual(st.debt, e1.debt + e2.debt)  # jami qarz — ikki guruh yig'indisi
        self.assertGreater(st.debt, Decimal("0"))


class ReportTests(V84Base):
    @override_settings(BILLING_V2_FROM="2000-01")  # muddatsiz obuna: 150 kun oldin yozilgan — joriy oy ham hisoblanadi
    def test_report_text_is_not_zero_for_active_enrollments(self):
        st = Student.objects.create(full_name="Hisobot Talaba", phone="+998900001003")
        e = Enrollment.objects.create(student=st, group=self.m1)
        self.backdate(e)
        text = report_text()
        self.assertIn("Jami kutilgan:", text)
        self.assertNotIn("Jami kutilgan: 0", text)
        self.assertIn("Matematika", text)


class RegistrationApprovalTests(V84Base):
    def test_approval_enrolls_student_in_all_chosen_groups(self):
        req = reg.create_request(777001, "Yangi Talaba", "+998900001004", "", [self.m1.id, self.e1.id])
        student, error = reg.approve(req, self.admin)
        self.assertIsNone(error)
        self.assertEqual(Enrollment.objects.filter(student=student).count(), 2)
        req.refresh_from_db()
        self.assertEqual(req.status, RegistrationRequest.Status.APPROVED)

    def test_request_summary_lists_name_and_groups(self):
        req = reg.create_request(777002, "Xulosa Talaba", "+998900001005", "", [self.m1.id])
        text = reg.request_summary(req)
        self.assertIn("Xulosa Talaba", text)
        self.assertIn("Matematika", text)


class V85GroupPriceTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user(username="v85_t", password="x-pass-123", role="teacher")
        # Fan narxi katta, lekin pul hisobiga ta'sir qilmasligi kerak
        self.course = Course.objects.create(name="V85 fan", price=Decimal("9000000"), duration_months=3)
        self.student = Student.objects.create(full_name="V85 Talaba", phone="+998900002001")

    def group(self, name, price):
        return Group.objects.create(course=self.course, name=name, teacher=self.teacher, schedule="Du 18:00",
                                    start_date=date(2026, 1, 1), price=Decimal(price))

    def test_amount_due_uses_group_price_not_course_price(self):
        e = Enrollment.objects.create(student=self.student, group=self.group("A", "100000"))
        self.assertEqual(e.amount_due, Decimal("100000"))  # joriy oy: guruh narxi, fan narxi (9 mln) emas

    def test_two_groups_of_same_course_have_their_own_amounts(self):
        a = Enrollment.objects.create(student=self.student, group=self.group("A", "100000"))
        b = Enrollment.objects.create(student=self.student, group=self.group("B", "250000"))
        self.assertEqual(a.amount_due, Decimal("100000"))
        self.assertEqual(b.amount_due, Decimal("250000"))

    def test_monthly_due_is_the_group_price(self):
        e = Enrollment.objects.create(student=self.student, group=self.group("C", "180000"))
        self.assertEqual(monthly_due(e), Decimal("180000"))

    def test_group_without_price_owes_nothing_instead_of_course_price(self):
        e = Enrollment.objects.create(student=self.student, group=self.group("D", "0"))
        self.assertEqual(e.amount_due, Decimal("0"))

    def test_bot_created_group_stores_its_price(self):
        g = create_group(self.course.id, "E", self.teacher.id, "Se 10:00", date(2026, 2, 1), Decimal("420000"))
        g.refresh_from_db()
        self.assertEqual(g.price, Decimal("420000"))


class StatusTextTests(V84Base):
    def test_status_shows_overdue_debt_only(self):
        from core.bot_queries import enrollment_status_text, money
        from core.models import Payment
        st = Student.objects.create(full_name="Holat Talaba", phone="+998900001006")
        e = Enrollment.objects.create(student=st, group=self.m1)  # oylik 300000
        self.backdate(e, days=40)
        e.refresh_from_db()
        Payment.objects.create(enrollment=e, amount=Decimal("100000"), method="cash")
        text = enrollment_status_text(e)
        self.assertEqual(text, f"Kutilayotgan to'lov: {money(e.debt)}")  # faqat to'lanmagan qism, hisoblangan jami emas
        self.assertNotIn(money(e.amount_due), text)


class DuplicateAndPaymentTests(V84Base):
    def test_phone_lookup_ignores_format(self):
        from core.phones import find_student_by_phone
        st = Student.objects.create(full_name="Dublikat Talaba", phone="+998900003001")
        self.assertEqual(find_student_by_phone("+998 90 000 30 01"), st)
        self.assertEqual(find_student_by_phone("900003001"), st)
        self.assertIsNone(find_student_by_phone("+998900009999"))

    def test_registration_links_existing_profile_instead_of_creating_duplicate(self):
        st = Student.objects.create(full_name="Mavjud Talaba", phone="+998900003002")
        req = reg.create_request(777100, "Mavjud Talaba", "+998 90 000 30 02", "", [self.m1.id])
        student, error = reg.approve(req, self.admin)
        self.assertIsNone(error)
        self.assertEqual(student.pk, st.pk)
        self.assertEqual(Student.objects.filter(phone__contains="900003002").count(), 1)
        st.refresh_from_db()
        self.assertEqual(st.telegram_id, 777100)

    def test_link_refuses_profile_bound_to_another_telegram(self):
        st = Student.objects.create(full_name="Band Talaba", phone="+998900003003", telegram_id=888001)
        self.assertFalse(reg.link_existing_student(st, 888002))
        self.assertTrue(reg.link_existing_student(st, 888001))

    def test_payment_page_price_is_group_monthly_price(self):
        st = Student.objects.create(full_name="Narx Sahifa", phone="+998900003004")
        Enrollment.objects.create(student=st, group=self.m1)  # oylik 300000
        self.client.force_login(self.admin)
        data = self.client.get(reverse("payment_student_groups", args=[st.id])).json()["groups"]
        self.assertEqual(data[0]["price"], 300000)


class NameAndMergeTests(V84Base):
    def test_registration_links_unique_name_match_when_phone_unknown(self):
        st = Student.objects.create(full_name="Aziz Karimov", phone="+998900004001")
        req = reg.create_request(777300, "Aziz Karimov", "+998900004999", "", [self.m1.id])
        student, error = reg.approve(req, self.admin)
        self.assertIsNone(error)
        self.assertEqual(student.pk, st.pk)
        st.refresh_from_db()
        self.assertEqual(st.telegram_id, 777300)

    def test_ambiguous_name_is_never_auto_matched(self):
        Student.objects.create(full_name="Bir Xil Ism", phone="+998900004002")
        Student.objects.create(full_name="Bir Xil Ism", phone="+998900004003")
        self.assertIsNone(reg.find_student_by_name("Bir Xil Ism"))

    def test_merge_students_moves_enrollment_and_removes_duplicate(self):
        keep = Student.objects.create(full_name="Asosiy Profil", phone="+998900004004")
        drop = Student.objects.create(full_name="Asosiy Profil", phone="+998900004005")
        Enrollment.objects.create(student=drop, group=self.m1)
        call_command("merge_students", "--keep", str(keep.id), "--drop", str(drop.id), "--apply",
                     stdout=io.StringIO())
        self.assertTrue(Enrollment.objects.filter(student=keep, group=self.m1).exists())
        self.assertFalse(Student.objects.filter(pk=drop.id).exists())

    def test_lesson_reminder_dry_run_runs(self):
        out = io.StringIO()
        call_command("send_lesson_reminders", "--dry-run", stdout=out)
        self.assertIn("Dars eslatmalari", out.getvalue())


class StudentDedupeTests(V84Base):
    def test_web_add_with_existing_name_attaches_instead_of_creating(self):
        Student.objects.create(full_name="Dilshod Rahimov", phone="+998900006001")
        self.client.force_login(self.admin)
        self.client.post("/dashboard/oquvchi/qoshish/", {
            "full_name": "dilshod  rahimov", "phone": "+998900006009", "parent_phone": "",
            "group": [self.e1.id],
        })
        self.assertEqual(Student.objects.filter(full_name__iexact="Dilshod Rahimov").count(), 1)
        st = Student.objects.get(full_name__iexact="Dilshod Rahimov")
        self.assertTrue(Enrollment.objects.filter(student=st, group=self.e1).exists())

    def test_web_add_refuses_when_name_is_ambiguous(self):
        Student.objects.create(full_name="Ikki Profil", phone="+998900006002")
        Student.objects.create(full_name="Ikki Profil", phone="+998900006003")
        before = Student.objects.count()
        self.client.force_login(self.admin)
        self.client.post("/dashboard/oquvchi/qoshish/", {
            "full_name": "Ikki Profil", "phone": "+998900006004", "parent_phone": "", "group": [self.e1.id],
        })
        self.assertEqual(Student.objects.count(), before)

    def test_approval_refuses_ambiguous_name_without_phone_match(self):
        Student.objects.create(full_name="Noma Lum", phone="+998900006005")
        Student.objects.create(full_name="Noma Lum", phone="+998900006006")
        req = reg.create_request(777400, "Noma Lum", "+998900006999", "", [self.m1.id])
        student, error = reg.approve(req, self.admin)
        self.assertIsNone(student)
        self.assertIsNotNone(error)


class ConsolidationTests(V84Base):
    def test_canonical_phone_formats(self):
        self.assertEqual(canonical_phone("93 687 01 04"), "+998936870104")
        self.assertEqual(canonical_phone("+998 90 000 30 01"), "+998900003001")

    def test_service_attaches_to_existing_by_name_ignoring_case_and_spaces(self):
        st = Student.objects.create(full_name="Servis Talaba", phone="+998900007001")
        student, created, error = get_or_attach_student("servis   talaba", "90 000 70 01")
        self.assertIsNone(error)
        self.assertFalse(created)
        self.assertEqual(student.pk, st.pk)
        self.assertEqual(Student.objects.filter(full_name__iexact="Servis Talaba").count(), 1)

    def test_service_refuses_ambiguous_name(self):
        Student.objects.create(full_name="Ikki Xil", phone="+998900007002")
        Student.objects.create(full_name="Ikki Xil", phone="+998900007003")
        student, created, error = get_or_attach_student("Ikki Xil", "+998900007009")
        self.assertIsNone(student)
        self.assertIsNotNone(error)

    def test_attach_groups_skips_existing_enrollment(self):
        st = Student.objects.create(full_name="Qayta Yozish", phone="+998900007004")
        Enrollment.objects.create(student=st, group=self.m1)
        added = attach_groups(st, [self.m1, self.e1])
        self.assertEqual(added, [self.e1])
        self.assertEqual(Enrollment.objects.filter(student=st, group=self.m1).count(), 1)

    def test_merge_same_group_moves_payment_to_keep(self):
        from core.models import Payment
        keep = Student.objects.create(full_name="Birlash Asosiy", phone="+998900007005")
        drop = Student.objects.create(full_name="Birlash Ortiqcha", phone="+998900007006")
        keep_enr = Enrollment.objects.create(student=keep, group=self.m1)
        drop_enr = Enrollment.objects.create(student=drop, group=self.m1)
        Payment.objects.create(enrollment=drop_enr, amount=Decimal("100000"), method="transfer")
        call_command("merge_students", "--keep", str(keep.id), "--drop", str(drop.id), "--apply",
                     stdout=io.StringIO())
        self.assertEqual(Enrollment.objects.filter(student=keep, group=self.m1).count(), 1)
        self.assertEqual(Payment.objects.filter(enrollment=keep_enr).count(), 1)
        self.assertFalse(Student.objects.filter(pk=drop.id).exists())


class FamilyPhoneTests(V84Base):
    def test_same_phone_different_name_creates_separate_profile(self):
        parent = Student.objects.create(full_name="Oila Birinchi", phone="+998900008001")
        student, created, error = get_or_attach_student("Oila Ikkinchi", "+998900008001")
        self.assertIsNone(error)
        self.assertTrue(created)
        self.assertNotEqual(student.pk, parent.pk)
        parent.refresh_from_db()
        self.assertEqual(parent.full_name, "Oila Birinchi")


class SearchQueryTests(V84Base):
    def test_query_matches_name_or_phone_in_any_format(self):
        from core.phones import student_matches_query
        st = Student.objects.create(full_name="Qidiruv Talaba", phone="+998936870104")
        self.assertTrue(student_matches_query(st, "qidiruv"))
        self.assertTrue(student_matches_query(st, "+998936870104"))
        self.assertTrue(student_matches_query(st, "93 687 01 04"))
        self.assertTrue(student_matches_query(st, "870104"))
        self.assertFalse(student_matches_query(st, "+998901111111"))
