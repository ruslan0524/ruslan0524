"""V76.1 testlari: migratsiya forward/reverse, Payment DB cheklovi, Organization/Branch mosligi.

DIQQAT: bu testlar sandbox'da ishga tushirilmagan. Serverda: docker compose exec web python manage.py test core --noinput
"""

import importlib
from datetime import date

from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase

from core.models import Branch, Course, Enrollment, Group, Organization, Payment, Student, User
from core.tenancy import check_group_tenancy

BEFORE = [("core", "0022_normalize_student_phones")]
MID = [("core", "0023_enterprise_foundation_schema")]
AFTER = [("core", "0024_default_organization_backfill")]


class MigrationForwardReverseTests(TransactionTestCase):
    """0023 -> 0024 forward va 0024 -> 0023 reverse: ma'lumot yo'qolmasligi, idempotentlik."""

    def _migrate(self, targets):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(targets)
        return MigrationExecutor(connection).loader.project_state(targets).apps

    def tearDown(self):
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())

    def test_forward_backfills_only_unassigned_rows_and_keeps_existing_org(self):
        apps = self._migrate(MID)
        Org = apps.get_model("core", "Organization")
        Stud = apps.get_model("core", "Student")
        other = Org.objects.create(name="Boshqa markaz", slug="boshqa")
        Stud.objects.create(full_name="Yangi Talaba", phone="+998900000101")
        Stud.objects.create(full_name="Boshqa Talaba", phone="+998900000102", organization=other)

        apps = self._migrate(AFTER)
        Org = apps.get_model("core", "Organization")
        Stud = apps.get_model("core", "Student")
        Branch = apps.get_model("core", "Branch")

        default = Org.objects.get(slug="zakovat")
        self.assertEqual(default.name, "Zakovat markazi")
        self.assertTrue(Branch.objects.filter(organization=default, name="Asosiy filial").exists())
        self.assertEqual(Stud.objects.get(full_name="Yangi Talaba").organization_id, default.id)
        # Oldindan biriktirilgan tashkilot o'zgarmagan
        self.assertEqual(Stud.objects.get(full_name="Boshqa Talaba").organization_id, other.id)
        self.assertTrue(Org.objects.filter(slug="boshqa").exists())

    def test_forward_is_idempotent(self):
        apps = self._migrate(MID)
        apps.get_model("core", "Student").objects.create(full_name="Idem Talaba", phone="+998900000103")
        apps = self._migrate(AFTER)
        counts_first = (apps.get_model("core", "Organization").objects.count(),
                        apps.get_model("core", "Branch").objects.count())
        # Qayta chaqirish: funksiyani to'g'ridan-to'g'ri ishga tushiramiz
        module = importlib.import_module("core.migrations.0024_default_organization_backfill")
        module.forwards(apps, connection.schema_editor())
        counts_second = (apps.get_model("core", "Organization").objects.count(),
                         apps.get_model("core", "Branch").objects.count())
        self.assertEqual(counts_first, counts_second)
        self.assertEqual(apps.get_model("core", "Organization").objects.filter(slug="zakovat").count(), 1)

    def test_reverse_deletes_no_business_or_tenant_rows(self):
        apps = self._migrate(MID)
        apps.get_model("core", "Student").objects.create(full_name="Rev Talaba", phone="+998900000104")
        apps = self._migrate(AFTER)
        Stud = apps.get_model("core", "Student")
        default_id = apps.get_model("core", "Organization").objects.get(slug="zakovat").id
        org_count = apps.get_model("core", "Organization").objects.count()
        branch_count = apps.get_model("core", "Branch").objects.count()
        student_count = Stud.objects.count()

        self._migrate(MID)  # 0024 reverse
        apps = MigrationExecutor(connection).loader.project_state(MID).apps
        self.assertEqual(apps.get_model("core", "Organization").objects.count(), org_count)
        self.assertEqual(apps.get_model("core", "Branch").objects.count(), branch_count)
        self.assertEqual(apps.get_model("core", "Student").objects.count(), student_count)
        self.assertEqual(
            apps.get_model("core", "Student").objects.get(full_name="Rev Talaba").organization_id, default_id
        )


class PaymentConstraintDbTests(TestCase):
    def setUp(self):
        teacher = User.objects.create_user(username="pay_teacher", password="pass-123-xyz", role="teacher")
        course = Course.objects.create(name="Ingliz tili")
        group = Group.objects.create(price=300000, course=course, name="A1", teacher=teacher, schedule="Du-Chor 18:00",
                                     start_date=date(2026, 1, 1))
        student = Student.objects.create(full_name="Pay Talaba", phone="+998900000201")
        self.enrollment = Enrollment.objects.create(student=student, group=group)

    def test_zero_amount_rejected_by_database(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Payment.objects.create(enrollment=self.enrollment, amount=0)

    def test_negative_amount_rejected_by_database(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Payment.objects.create(enrollment=self.enrollment, amount=-1000)

    def test_positive_amount_saved(self):
        p = Payment.objects.create(enrollment=self.enrollment, amount=150000)
        self.assertEqual(Payment.objects.get(pk=p.pk).amount, 150000)


class GroupTenancyTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user(username="ten_teacher", password="pass-123-xyz", role="teacher")
        self.org_a = Organization.objects.create(name="A", slug="ten-a")
        self.org_b = Organization.objects.create(name="B", slug="ten-b")
        self.branch_a = Branch.objects.create(organization=self.org_a, name="Markaz A")
        self.branch_b = Branch.objects.create(organization=self.org_b, name="Markaz B")
        self.course_a = Course.objects.create(name="Kurs A", organization=self.org_a)
        self.course_b = Course.objects.create(name="Kurs B", organization=self.org_b)

    def _group(self, **kw):
        base = dict(course=self.course_a, name="G", teacher=self.teacher, schedule="x", start_date=date(2026, 1, 1))
        base.update(kw)
        return Group(**base)

    def test_legacy_group_without_tenant_is_allowed(self):
        self._group().save()

    def test_matching_org_course_branch_allowed(self):
        self._group(organization=self.org_a, branch=self.branch_a).save()

    def test_course_from_other_org_rejected(self):
        with self.assertRaises(ValidationError):
            self._group(organization=self.org_a, course=self.course_b).save()

    def test_branch_from_other_org_rejected(self):
        with self.assertRaises(ValidationError):
            self._group(organization=self.org_a, branch=self.branch_b).save()

    def test_branch_without_organization_rejected(self):
        with self.assertRaises(ValidationError):
            self._group(branch=self.branch_a).save()

    def test_clean_reports_same_errors(self):
        g = self._group(organization=self.org_b, branch=self.branch_a)
        with self.assertRaises(ValidationError):
            g.clean()

    def test_check_function_accepts_course_without_org(self):
        legacy_course = Course.objects.create(name="Eski kurs")
        g = self._group(course=legacy_course, organization=self.org_a)
        check_group_tenancy(g)  # xato bermasligi kerak
