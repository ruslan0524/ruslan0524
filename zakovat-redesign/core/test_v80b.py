from datetime import date
from decimal import Decimal

from django.test import TestCase

from core.models import AuditLog, Expense, User


class ExpenseDeleteAuditTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="exp_admin", password="x-pass-123", role="admin")
        self.fin = User.objects.create_user(username="exp_fin", password="x-pass-123", role="finance")
        self.expense = Expense.objects.create(category="rent", title="Mart ijarasi", amount=Decimal("1500000"),
                                              spent_on=date(2026, 3, 5), recorded_by=self.fin)

    def test_delete_leaves_a_trace_in_the_audit_log(self):
        self.client.force_login(self.admin)
        r = self.client.post(f"/dashboard/chiqimlar/{self.expense.id}/ochirish/")
        self.assertEqual(r.status_code, 302)
        self.assertFalse(Expense.objects.filter(pk=self.expense.pk).exists())
        log = AuditLog.objects.get(action=AuditLog.Action.EXPENSE_DELETE)
        self.assertEqual(log.user, self.admin)
        self.assertIn("Mart ijarasi", log.reason)
        self.assertIn("1500000", log.reason)
        self.assertIn("05.03.2026", log.reason)

    def test_finance_cannot_delete_and_nothing_is_logged(self):
        self.client.force_login(self.fin)
        r = self.client.post(f"/dashboard/chiqimlar/{self.expense.id}/ochirish/")
        self.assertEqual(r.status_code, 403)
        self.assertTrue(Expense.objects.filter(pk=self.expense.pk).exists())
        self.assertFalse(AuditLog.objects.filter(action=AuditLog.Action.EXPENSE_DELETE).exists())
