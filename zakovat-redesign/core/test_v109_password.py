"""v109.6: Telegram bot orqali xodim parolini tiklash."""
from unittest.mock import patch

from django.test import TestCase, override_settings

from . import password_reset
from .models import User


@override_settings(PORTAL_URL="https://zakovat.online/portal/")
class PasswordResetTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("Ali Valiyev", password="Eski-parol-99", role="admin", telegram_id=555)

    def path(self):
        login_name, url = password_reset.reset_link(555)
        self.assertEqual(login_name, "Ali Valiyev")
        self.assertTrue(url.startswith("https://zakovat.online/parol/"))
        return url.replace("https://zakovat.online", "")

    def test_link_sets_password_once(self):
        path = self.path()
        self.assertContains(self.client.get(path), "Ali Valiyev")
        data = {"new_password1": "Yangi-parol-77", "new_password2": "Yangi-parol-77"}
        self.assertRedirects(self.client.post(path, data), "/kirish/?yangilandi=1", fetch_redirect_response=False)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Yangi-parol-77"))
        self.assertEqual(self.client.post(path, data).status_code, 400)  # ikkinchi marta ishlamaydi

    def test_weak_password_and_bad_token_rejected(self):
        path = self.path()
        r = self.client.post(path, {"new_password1": "123", "new_password2": "123"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.get(f"/parol/{self.user.pk}/yolgon-token/").status_code, 400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Eski-parol-99"))

    def test_link_expires(self):
        path = self.path()
        from datetime import datetime, timedelta
        from django.contrib.auth.tokens import default_token_generator
        with patch.object(default_token_generator, "_now", return_value=datetime.now() + timedelta(minutes=11)):
            self.assertEqual(self.client.get(path).status_code, 400)

    def test_only_active_linked_staff_get_link(self):
        self.assertIsNone(password_reset.reset_link(999))
        self.assertIsNone(password_reset.reset_link(None))
        path = self.path()
        User.objects.filter(pk=self.user.pk).update(is_active=False)
        self.assertIsNone(password_reset.reset_link(555))
        self.assertEqual(self.client.get(path).status_code, 400)

    def test_login_page_mentions_bot(self):
        self.assertContains(self.client.get("/kirish/"), "/parol")
