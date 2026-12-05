from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from core.models import User


class AdminRoleTests(TestCase):
    def test_superuser_becomes_admin_automatically(self):
        boss = User.objects.create_superuser(username="root_boss", email="", password="pass-123-xyz")
        self.assertEqual(boss.role, User.Role.ADMIN)
        self.assertTrue(boss.is_staff)

    def test_set_admin_command_sets_role_and_phone(self):
        user = User.objects.create_user(username="ruslan_test", password="pass-123-xyz")
        out = StringIO()
        call_command("set_admin", "ruslan_test", "+998901234567", stdout=out)
        user.refresh_from_db()
        self.assertEqual(user.role, User.Role.ADMIN)
        self.assertEqual(user.phone, "+998901234567")
        self.assertIn("rol=admin", out.getvalue())


class PanelLoginTests(TestCase):
    def setUp(self):
        User.objects.create_user(username="pan_admin", password="x-pass-123", role="admin", telegram_id=7777)

    def test_valid_token_logs_in_and_opens_dashboard(self):
        from core.telegram_login import make_panel_token
        token = make_panel_token(7777)
        response = self.client.get("/tg/login/", {"t": token})
        self.assertRedirects(response, "/dashboard/", fetch_redirect_response=False)
        self.assertEqual(self.client.get("/dashboard/").status_code, 200)

    def test_forged_token_is_rejected(self):
        response = self.client.get("/tg/login/", {"t": "7777:forged:sig"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.get("/dashboard/").status_code, 302)
