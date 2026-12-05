"""V76 Bosqich 1 testlari: Organization/Branch, Telegram replay/auth_date, rate limit, Payment cheklovi."""

import time

from django.core.cache import cache
from django.db import IntegrityError, models
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from core.models import Branch, Organization, Payment, TelegramAuthNonce, User
from core.ratelimit import rate_limit
from core.telegram_auth import consume_init_data, verify_init_data
from core.tests import TOKEN, make_init_data


class OrganizationBranchTests(TestCase):
    def test_default_branch_name_unique_per_organization(self):
        org = Organization.objects.create(name="A", slug="a")
        Branch.objects.create(organization=org, name="Markaz")
        with self.assertRaises(IntegrityError):
            Branch.objects.create(organization=org, name="Markaz")

    def test_same_branch_name_allowed_in_other_organization(self):
        a = Organization.objects.create(name="A", slug="a")
        b = Organization.objects.create(name="B", slug="b")
        Branch.objects.create(organization=a, name="Markaz")
        Branch.objects.create(organization=b, name="Markaz")
        self.assertEqual(Branch.objects.filter(name="Markaz").count(), 2)


class PaymentConstraintTests(TestCase):
    def test_payment_amount_positive_constraint_declared(self):
        names = [c.name for c in Payment._meta.constraints if isinstance(c, models.CheckConstraint)]
        self.assertIn("payment_amount_positive", names)


class TelegramReplayTests(TestCase):
    def test_init_data_consumed_once(self):
        data = make_init_data(555, token=TOKEN)
        self.assertIsNotNone(verify_init_data(data, bot_token=TOKEN))
        self.assertTrue(consume_init_data(data))
        self.assertFalse(consume_init_data(data))  # replay rad etiladi
        self.assertEqual(TelegramAuthNonce.objects.count(), 1)

    def test_future_auth_date_rejected(self):
        data = make_init_data(555, token=TOKEN, auth_date=int(time.time()) + 3600)
        self.assertIsNone(verify_init_data(data, bot_token=TOKEN))

    def test_slightly_future_auth_date_within_skew_accepted(self):
        data = make_init_data(555, token=TOKEN, auth_date=int(time.time()) + 60)
        self.assertIsNotNone(verify_init_data(data, bot_token=TOKEN))

    @override_settings(BOT_TOKEN=TOKEN)
    def test_tg_auth_endpoint_rejects_replay(self):
        User.objects.create_user(username="tg_replay", password="pass-123-xyz", role="teacher", telegram_id=555)
        data = make_init_data(555, token=TOKEN)
        first = self.client.post(reverse("tg_auth"), {"init_data": data})
        reload_same_session = self.client.post(reverse("tg_auth"), {"init_data": data})
        other_device = self.client_class().post(reverse("tg_auth"), {"init_data": data})
        self.assertEqual(first.status_code, 200)
        self.assertEqual(reload_same_session.status_code, 200)  # o'z sessiyasida sahifa yangilanishi
        self.assertEqual(other_device.status_code, 401)  # boshqa joydan qayta ishlatish rad etiladi


@override_settings(RATELIMIT_ENABLED=True)
class RateLimitTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_limit_returns_429_after_threshold(self):
        @rate_limit("unit_test", limit=2, window=60)
        def view(request):
            from django.http import HttpResponse
            return HttpResponse("ok")

        rf = RequestFactory()
        req = rf.post("/x/", REMOTE_ADDR="10.0.0.1")
        self.assertEqual(view(req).status_code, 200)
        self.assertEqual(view(req).status_code, 200)
        third = view(req)
        self.assertEqual(third.status_code, 429)
        self.assertIn("Retry-After", third)

    def test_different_ip_has_own_counter(self):
        @rate_limit("unit_test_ip", limit=1, window=60)
        def view(request):
            from django.http import HttpResponse
            return HttpResponse("ok")

        rf = RequestFactory()
        self.assertEqual(view(rf.post("/x/", REMOTE_ADDR="10.0.0.2")).status_code, 200)
        self.assertEqual(view(rf.post("/x/", REMOTE_ADDR="10.0.0.3")).status_code, 200)
