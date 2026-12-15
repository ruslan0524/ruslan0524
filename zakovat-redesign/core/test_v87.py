"""v87: Telegramga ulanmaganlar sahifasi, Mini App kirish, kabinet bo'sh holati."""
from django.test import override_settings
from django.urls import reverse

from .models import Student
from .test_v80 import Base


@override_settings(BOT_USERNAME="zakovat_test_bot")
class UnlinkedTests(Base):
    def setUp(self):
        super().setUp()
        self.s.parent_telegram_id = None
        self.s.parent_phone = "+998901112233"
        self.s.save()

    def test_lists_unlinked_debtor_with_invite(self):
        self.client.force_login(self.admin)
        r = self.client.get(reverse("dashboard_tg_unlinked"))
        self.assertContains(r, "Test Talaba")
        self.assertContains(r, "sms:+998901112233")
        self.assertContains(r, "t.me/zakovat_test_bot")
        self.assertEqual(r.context["unlinked"], 1)
        self.assertEqual(r.context["linked"], 0)

    def test_linked_student_not_listed(self):
        self.s.parent_telegram_id = 5
        self.s.save()
        self.client.force_login(self.admin)
        r = self.client.get(reverse("dashboard_tg_unlinked"), {"k": "hammasi"})
        self.assertNotContains(r, "sms:+998")
        self.assertEqual(r.context["linked"], 1)

    def test_debt_filter_hides_nondebtor(self):
        Student.objects.create(full_name="Qarzsiz Ismli", phone="+998900000009")
        self.client.force_login(self.admin)
        self.assertNotContains(self.client.get(reverse("dashboard_tg_unlinked")), "Qarzsiz Ismli")

    def test_teacher_forbidden_and_menu_link(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse("dashboard_tg_unlinked")).status_code, 403)
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse("dashboard_menu")), reverse("dashboard_tg_unlinked"))


class MiniAppTests(Base):
    @override_settings(PORTAL_URL="https://x.example.org/tg/")
    def test_webapp_url(self):
        import bot_panels
        self.assertEqual(bot_panels._webapp_url(), "https://x.example.org/tg/")

    @override_settings(PORTAL_URL="https://x.example.org/portal/")
    def test_webapp_url_from_portal(self):
        import bot_panels
        self.assertEqual(bot_panels._webapp_url(), "https://x.example.org/tg/")

    def test_portal_empty_attendance_wording(self):
        html = open("core/templates/portal/index.html", encoding="utf-8").read()
        self.assertIn("Hali dars o\\'tilmagan", html)
