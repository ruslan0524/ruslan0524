from django.test import TestCase, override_settings

from core.models import Student, User
from core.tests import TOKEN, make_init_data


@override_settings(BOT_TOKEN=TOKEN)
class TelegramLoginTests(TestCase):
    def setUp(self):
        User.objects.create_user(username="tg_teacher", password="pass-123-xyz", role="teacher", telegram_id=555)
        Student.objects.create(full_name="Tg Talaba", phone="+998900000010", telegram_id=666)

    def test_teacher_logs_in_and_reaches_dashboard(self):
        response = self.client.post("/tg/auth/", {"init_data": make_init_data(555)})
        self.assertEqual(response.json()["role"], "staff")
        self.assertEqual(self.client.get("/dashboard/").status_code, 200)

    def test_student_is_sent_to_portal(self):
        response = self.client.post("/tg/auth/", {"init_data": make_init_data(666)})
        self.assertEqual(response.json()["role"], "student")
        self.assertEqual(response.json()["redirect"], "/portal/")

    def test_unknown_user_is_rejected(self):
        response = self.client.post("/tg/auth/", {"init_data": make_init_data(999)})
        self.assertEqual(response.status_code, 404)

    def test_forged_signature_is_rejected(self):
        response = self.client.post("/tg/auth/", {"init_data": make_init_data(555, token="1:forged")})
        self.assertEqual(response.status_code, 401)
        self.assertEqual(self.client.get("/dashboard/").status_code, 302)

    def test_tg_page_loads(self):
        self.assertContains(self.client.get("/tg/"), "Zakovat")
