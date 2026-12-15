import hashlib
import hmac
import json
import time
from datetime import date
from decimal import Decimal
from urllib.parse import urlencode

from django.test import TestCase, override_settings

from core.models import Course, Enrollment, Group, Lesson, Attendance, Payment, Student, User
from core.telegram_auth import verify_init_data

TOKEN = "123456:TEST-TOKEN"


def make_init_data(user_id: int, token: str = TOKEN, auth_date: int | None = None) -> str:
    """Telegram'ning rasmiy algoritmi bo'yicha imzolangan initData yasaydi."""
    fields = {
        "auth_date": str(auth_date if auth_date is not None else int(time.time())),
        "user": json.dumps({"id": user_id, "first_name": "Test"}, separators=(",", ":")),
    }
    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    fields["hash"] = hmac.new(secret, data_check_string.encode(), hashlib.sha256).hexdigest()
    return urlencode(fields)


class TelegramAuthTests(TestCase):
    def test_valid_signature_returns_user(self):
        init_data = make_init_data(42)
        user = verify_init_data(init_data, bot_token=TOKEN)
        self.assertIsNotNone(user)
        self.assertEqual(user["id"], 42)

    def test_wrong_token_is_rejected(self):
        init_data = make_init_data(42, token="999:OTHER")
        self.assertIsNone(verify_init_data(init_data, bot_token=TOKEN))

    def test_tampered_user_is_rejected(self):
        init_data = make_init_data(42).replace("%22id%22%3A42", "%22id%22%3A43")
        self.assertIsNone(verify_init_data(init_data, bot_token=TOKEN))

    def test_expired_data_is_rejected(self):
        old = int(time.time()) - 2 * 24 * 60 * 60
        init_data = make_init_data(42, auth_date=old)
        self.assertIsNone(verify_init_data(init_data, bot_token=TOKEN))

    def test_missing_hash_is_rejected(self):
        self.assertIsNone(verify_init_data("auth_date=1&user=%7B%7D", bot_token=TOKEN))

    def test_empty_input_is_rejected(self):
        self.assertIsNone(verify_init_data("", bot_token=TOKEN))


@override_settings(BOT_TOKEN=TOKEN)
class PortalApiTests(TestCase):
    def setUp(self):
        teacher = User.objects.create(username="ustoz", first_name="Ali", last_name="Valiyev", role="teacher")
        course = Course.objects.create(name="Nemis tili A1", price=Decimal("1000000"))
        self.group = Group.objects.create(price=300000, 
            course=course, name="A1-1", teacher=teacher,
            schedule="Du-Chor-Juma 18:00", start_date=date(2026, 1, 1),
        )
        self.student = Student.objects.create(full_name="Test Talaba", phone="+998901112233", telegram_id=42)
        self.enrollment = Enrollment.objects.create(student=self.student, group=self.group)
        Payment.objects.create(enrollment=self.enrollment, amount=Decimal("400000"), method="transfer")

        lesson1 = Lesson.objects.create(group=self.group, date=date(2026, 1, 5), topic="Salomlashish")
        lesson2 = Lesson.objects.create(group=self.group, date=date(2026, 1, 7), topic="Raqamlar")
        Attendance.objects.create(lesson=lesson1, enrollment=self.enrollment, status="present")
        Attendance.objects.create(lesson=lesson2, enrollment=self.enrollment, status="absent")

    def test_unauthorized_without_init_data(self):
        response = self.client.get("/portal/api/me/")
        self.assertEqual(response.status_code, 401)

    def test_unknown_telegram_user_is_unauthorized(self):
        response = self.client.get("/portal/api/me/", HTTP_X_TELEGRAM_INIT_DATA=make_init_data(999))
        self.assertEqual(response.status_code, 401)

    def test_student_gets_own_data(self):
        response = self.client.get("/portal/api/me/", HTTP_X_TELEGRAM_INIT_DATA=make_init_data(42))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["name"], "Test Talaba")
        group = data["groups"][0]
        self.assertEqual(group["group"], "A1-1")
        self.assertEqual((group["monthly_price"], group["debt"], group["balance"]), (300000, 0, -100000))  # keyingi oy uchun oldindan
        self.assertEqual(group["attendance_total"], 2)
        self.assertEqual(group["attendance_present"], 1)
        self.assertEqual(len(group["payments"]), 1)

    def test_portal_page_loads(self):
        response = self.client.get("/portal/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Zakovat")
