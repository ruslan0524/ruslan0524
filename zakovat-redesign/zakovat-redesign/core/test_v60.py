import io
from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone

from core import registration as reg
from core.ledger import enrollment_ledger, month_start
from core.models import Course, DailyCode, Enrollment, Group, Payment, RegistrationRequest, Student, User


class DebtSyncTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="v60_adm", password="x-pass-123", role="admin")
        self.t = User.objects.create_user(username="v60_t", password="x-pass-123", role="teacher")
        self.course = Course.objects.create(name="Huquq", price=Decimal("600000"), duration_months=3)
        self.group = Group.objects.create(course=self.course, name="H1", teacher=self.t, schedule="Du 18:00",
                                          start_date=date(2026, 1, 1), price=Decimal("300000"))
        st = Student.objects.create(full_name="Sinxron Talaba", phone="+998900001001")
        self.e = Enrollment.objects.create(student=st, group=self.group)
        self.client.force_login(self.admin)

    def test_group_price_change_does_not_change_existing_students(self):
        # v78 qarori: guruh narxi o'zgarsa, mavjud o'quvchining narxi va qarzi o'zgarmaydi (narx tarixi saqlanadi);
        # yangi qo'shilgan o'quvchi yangi narxda.
        self.assertEqual(self.client.get("/dashboard/").context["debt_total"], Decimal("300000"))
        self.group.price = Decimal("450000")
        self.group.save()
        self.assertEqual(self.client.get("/dashboard/").context["debt_total"], Decimal("300000"))
        self.assertEqual(enrollment_ledger(self.e)[0]["due"], Decimal("300000"))
        newcomer = Enrollment.objects.create(student=Student.objects.create(full_name="Yangi", phone="+998900001002"),
                                             group=self.group)
        self.assertEqual(enrollment_ledger(newcomer)[0]["due"], Decimal("450000"))

    def test_paid_current_month_clears_debt_and_counts_revenue(self):
        Payment.objects.create(enrollment=self.e, amount=Decimal("300000"), for_month=month_start(timezone.localdate()))
        ctx = self.client.get("/dashboard/").context
        self.assertEqual(ctx["debtor_count"], 0)
        self.assertEqual(ctx["month_revenue"], Decimal("300000"))


class MultiGroupAddTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="v60_m", password="x-pass-123", role="admin")
        t = User.objects.create_user(username="v60_t2", password="x-pass-123", role="teacher")
        self.math = Course.objects.create(name="Matematika", price=Decimal("500000"))
        self.eng = Course.objects.create(name="Ingliz tili", price=Decimal("500000"))
        self.m1 = Group.objects.create(course=self.math, name="M1", teacher=t, schedule="Du 18:00",
                                       start_date=date(2026, 1, 1), price=Decimal("250000"))
        self.e1 = Group.objects.create(course=self.eng, name="I1", teacher=t, schedule="Se 18:00",
                                       start_date=date(2026, 1, 1), price=Decimal("250000"))
        self.student = Student.objects.create(full_name="Karim Zahid", phone="+998900001011")
        self.client.force_login(self.admin)

    def test_live_search_api_excludes_group_members(self):
        Enrollment.objects.create(student=self.student, group=self.m1)
        other = Student.objects.create(full_name="Karim Boshqa", phone="+998900001012")
        r = self.client.get("/dashboard/api/oquvchi-qidirish/", {"q": "Karim", "group": self.m1.id})
        names = [x["name"] for x in r.json()["results"]]
        self.assertIn("Karim Boshqa", names)
        self.assertNotIn("Karim Zahid", names)

    def test_add_existing_student_to_several_groups_at_once(self):
        self.client.post(f"/dashboard/guruh/{self.m1.id}/oquvchi/", {
            "mode": "existing", "student_ids": [self.student.id], "groups": [self.m1.id, self.e1.id],
        })
        self.assertEqual(Enrollment.objects.filter(student=self.student, status="active").count(), 2)

    def test_same_subject_second_group_is_allowed_when_times_differ(self):  # v77
        m2 = Group.objects.create(price=300000, course=self.math, name="M2", teacher=self.m1.teacher, schedule="Se 10:00",
                                  start_date=date(2026, 1, 1))
        Enrollment.objects.create(student=self.student, group=self.m1)
        self.client.post(f"/dashboard/guruh/{m2.id}/oquvchi/", {
            "mode": "existing", "student_ids": [self.student.id], "groups": [m2.id],
        })
        self.assertTrue(Enrollment.objects.filter(student=self.student, group=m2).exists())

    def test_new_student_form_adds_to_chosen_groups(self):
        self.client.post(f"/dashboard/guruh/{self.m1.id}/oquvchi/", {
            "mode": "new", "full_name": "Yangi Anketa", "phone": "+998900001021", "parent_phone": "",
            "groups": [self.m1.id, self.e1.id], "discount": "0",
        })
        st = Student.objects.get(full_name="Yangi Anketa")
        self.assertEqual(Enrollment.objects.filter(student=st).count(), 2)


class RegistrationGateTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="v60_gate", password="x-pass-123", role="admin", telegram_id=901)
        self.t = User.objects.create_user(username="v60_gt", password="x-pass-123", role="teacher")
        course = Course.objects.create(name="Biologiya", price=Decimal("400000"))
        self.group = Group.objects.create(course=course, name="B1", teacher=self.t, schedule="Chor 18:00",
                                          start_date=date(2026, 1, 1), price=Decimal("200000"))

    def test_code_is_valid_only_today(self):
        code = reg.today_code()
        self.assertTrue(reg.code_is_valid(code.code))
        self.assertFalse(reg.code_is_valid("000000"))
        DailyCode.objects.filter(pk=code.pk).update(valid_on=date(2020, 1, 1))
        self.assertFalse(reg.code_is_valid(code.code))

    def test_request_is_not_a_student_until_approved(self):
        req = reg.create_request(777, "Yangi Abituriyent", "+998900001031")
        self.assertFalse(Student.objects.filter(full_name="Yangi Abituriyent").exists())
        with patch("core.registration._notify"):
            student, err = reg.approve(req, self.admin, self.group)
        self.assertIsNone(err)
        self.assertEqual(student.telegram_id, 777)
        self.assertTrue(Enrollment.objects.filter(student=student, group=self.group).exists())
        req.refresh_from_db()
        self.assertEqual(req.status, RegistrationRequest.Status.APPROVED)

    def test_reject_adds_nobody(self):
        req = reg.create_request(778, "Rad Etilgan", "+998900001032")
        with patch("core.registration._notify"):
            self.assertTrue(reg.reject(req, self.admin))
        self.assertFalse(Student.objects.filter(full_name="Rad Etilgan").exists())
        self.assertEqual(RegistrationRequest.objects.get(pk=req.pk).status, RegistrationRequest.Status.REJECTED)

    def test_approval_page_is_admin_only(self):
        self.client.force_login(self.t)
        self.assertEqual(self.client.get("/dashboard/tasdiqlar/").status_code, 403)
        self.client.force_login(self.admin)
        page = self.client.get("/dashboard/tasdiqlar/")
        self.assertContains(page, "kunlik kod")

    def test_bot_register_command_registered(self):
        import bot
        self.assertIn("register", [c.command for c in bot.BOT_COMMANDS])


class CsvImportTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="v60_csv", password="x-pass-123", role="admin")
        t = User.objects.create_user(username="v60_csv_t", password="x-pass-123", role="teacher")
        self.course = Course.objects.create(name="Fizika", price=Decimal("400000"))
        self.group = Group.objects.create(course=self.course, name="F1", teacher=t, schedule="Du 18:00",
                                          start_date=date(2026, 1, 1), price=Decimal("200000"))
        self.client.force_login(self.admin)

    def test_bulk_import_creates_students_and_enrollments(self):
        csv_text = ("full_name,phone,group,parent_phone\n"
                    "Import Bir,+998900001041,F1,+998900001099\n"
                    "Import Ikki,+998900001042,F1,\n"
                    "Import Xato,+998900001043,YOQ-GURUH,\n")
        f = io.BytesIO(csv_text.encode("utf-8"))
        f.name = "oquvchilar.csv"
        r = self.client.post("/dashboard/oquvchilar/import/", {"file": f})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Student.objects.filter(full_name__startswith="Import").count(), 2)
        self.assertEqual(Enrollment.objects.filter(group=self.group, student__full_name__startswith="Import").count(), 2)
        self.assertContains(r, "YOQ-GURUH")

    def test_missing_columns_are_reported(self):
        from core.dashboard_import import import_rows
        created, enrolled, errors = import_rows("ism,tel\nX,Y\n".encode("utf-8"))
        self.assertEqual((created, enrolled), (0, 0))
        self.assertTrue(errors)
