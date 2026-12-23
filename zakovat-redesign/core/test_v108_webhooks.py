"""v108: Payme (JSON-RPC) va Click (Prepare/Complete) webhook'lari, Eskiz SMS navbati va token keshi."""
import base64
import hashlib
import json
from decimal import Decimal
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from . import sms
from .models import AuditLog, OnlineTransaction, Payment, SmsLog
from .test_v80 import Base

KEY = "payme-secret"
CKEY = "click-secret"
AUTH = "Basic " + base64.b64encode(f"Paycom:{KEY}".encode()).decode()


def _now_ms():
    return int(timezone.now().timestamp() * 1000)


@override_settings(PAYME_SECRET_KEY=KEY, PAYME_ACCOUNT_FIELD="enrollment_id")
class PaymeTests(Base):
    def rpc(self, method, params, auth=AUTH, rid=1):
        extra = {"HTTP_AUTHORIZATION": auth} if auth else {}
        r = self.client.post("/pay/payme/", data=json.dumps({"id": rid, "method": method, "params": params}),
                             content_type="application/json", **extra)
        return r.json()

    def acc(self, eid=None):
        return {"enrollment_id": str(eid or self.e.id)}

    def create(self, tid="t1", amount=30000000, eid=None):
        return self.rpc("CreateTransaction", {"id": tid, "time": _now_ms(), "amount": amount, "account": self.acc(eid)})

    def test_disabled_without_key_is_404(self):
        with override_settings(PAYME_SECRET_KEY=""):
            self.assertEqual(self.client.post("/pay/payme/", data="{}", content_type="application/json").status_code, 404)

    def test_get_not_allowed(self):
        self.assertEqual(self.client.get("/pay/payme/").status_code, 405)

    def test_wrong_or_missing_auth(self):
        bad = "Basic " + base64.b64encode(b"Paycom:wrong").decode()
        for auth in (bad, None, "Basic ???"):
            out = self.rpc("CheckPerformTransaction", {"amount": 30000000, "account": self.acc()}, auth=auth)
            self.assertEqual(out["error"]["code"], -32504)
        self.assertEqual(OnlineTransaction.objects.count(), 0)

    def test_check_perform_ok_unknown_account_and_wrong_amount(self):
        ok = self.rpc("CheckPerformTransaction", {"amount": 30000000, "account": self.acc()})
        self.assertEqual(ok["result"], {"allow": True})
        self.assertEqual(self.rpc("CheckPerformTransaction", {"amount": 30000000, "account": self.acc(99999)})["error"]["code"], -31050)
        for amount in (0, 5000, 30000050, "300", -1):
            self.assertEqual(self.rpc("CheckPerformTransaction", {"amount": amount, "account": self.acc()})["error"]["code"], -31001, amount)

    def test_inactive_enrollment_rejected(self):
        self.e.status = self.e.Status.CANCELLED
        self.e.save(update_fields=["status"])
        self.assertEqual(self.rpc("CheckPerformTransaction", {"amount": 30000000, "account": self.acc()})["error"]["code"], -31050)

    def test_unknown_method_and_bad_json(self):
        self.assertEqual(self.rpc("Nope", {})["error"]["code"], -32601)
        r = self.client.post("/pay/payme/", data="not json", content_type="application/json", HTTP_AUTHORIZATION=AUTH)
        self.assertEqual(r.json()["error"]["code"], -32700)

    def test_full_flow_creates_one_payment(self):
        out = self.create()
        self.assertEqual(out["result"]["state"], 1)
        out2 = self.create()  # takroriy Create: bir xil javob, ikkinchi yozuv yo'q
        self.assertEqual(out2["result"]["transaction"], out["result"]["transaction"])
        self.assertEqual(OnlineTransaction.objects.count(), 1)
        self.assertEqual(Payment.objects.count(), 0)
        p1 = self.rpc("PerformTransaction", {"id": "t1"})
        self.assertEqual(p1["result"]["state"], 2)
        p2 = self.rpc("PerformTransaction", {"id": "t1"})  # idempotent
        self.assertEqual(p2["result"]["state"], 2)
        self.assertEqual(p2["result"]["perform_time"], p1["result"]["perform_time"])
        self.assertEqual(Payment.objects.count(), 1)
        pay = Payment.objects.get()
        self.assertEqual(pay.amount, Decimal("300000"))
        self.assertEqual(pay.method, "transfer")
        self.assertEqual(pay.enrollment_id, self.e.id)
        self.assertTrue(AuditLog.objects.filter(action="online_payment", payment=pay).exists())
        chk = self.rpc("CheckTransaction", {"id": "t1"})["result"]
        self.assertEqual(chk["state"], 2)

    def test_second_open_transaction_for_same_account_is_busy(self):
        self.create("t1")
        self.assertEqual(self.create("t2")["error"]["code"], -31099)

    def test_perform_unknown_transaction(self):
        self.assertEqual(self.rpc("PerformTransaction", {"id": "zzz"})["error"]["code"], -31003)
        self.assertEqual(self.rpc("CheckTransaction", {"id": "zzz"})["error"]["code"], -31003)

    def test_cancel_before_perform_makes_no_payment(self):
        self.create()
        out = self.rpc("CancelTransaction", {"id": "t1", "reason": 3})
        self.assertEqual(out["result"]["state"], -1)
        self.assertEqual(Payment.objects.count(), 0)
        self.assertEqual(self.rpc("PerformTransaction", {"id": "t1"})["error"]["code"], -31008)

    def test_cancel_after_perform_cancels_payment_without_deleting(self):
        self.create()
        self.rpc("PerformTransaction", {"id": "t1"})
        out = self.rpc("CancelTransaction", {"id": "t1", "reason": 5})
        self.assertEqual(out["result"]["state"], -2)
        pay = Payment.objects.get()          # o'chirilmagan
        self.assertTrue(pay.is_cancelled)
        again = self.rpc("CancelTransaction", {"id": "t1", "reason": 5})  # idempotent
        self.assertEqual(again["result"]["state"], -2)
        self.assertEqual(Payment.objects.count(), 1)
        self.assertEqual(Payment.objects.valid().count(), 0)

    def test_expired_transaction_cannot_be_performed(self):
        self.create()
        OnlineTransaction.objects.update(provider_time_ms=_now_ms() - 13 * 3600 * 1000)
        self.assertEqual(self.rpc("PerformTransaction", {"id": "t1"})["error"]["code"], -31008)
        self.assertEqual(OnlineTransaction.objects.get().state, "cancelled")
        self.assertEqual(Payment.objects.count(), 0)

    def test_get_statement(self):
        self.create()
        self.rpc("PerformTransaction", {"id": "t1"})
        out = self.rpc("GetStatement", {"from": _now_ms() - 60000, "to": _now_ms() + 60000})["result"]["transactions"]
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["id"], "t1")
        self.assertEqual(out[0]["amount"], 30000000)
        self.assertEqual(out[0]["account"], {"enrollment_id": str(self.e.id)})
        self.assertEqual(self.rpc("GetStatement", {"from": 1, "to": 2})["result"]["transactions"], [])


@override_settings(CLICK_SECRET_KEY=CKEY, CLICK_SERVICE_ID="777")
class ClickTests(Base):
    def post(self, action, **kw):
        p = {"click_trans_id": "55", "service_id": "777", "click_paydoc_id": "9", "merchant_trans_id": str(self.e.id),
             "amount": "300000", "action": str(action), "error": "0", "error_note": "Success", "sign_time": "2026-12-01 10:00:00"}
        p.update(kw)
        if "sign_string" not in p:
            parts = [p["click_trans_id"], p["service_id"], CKEY, p["merchant_trans_id"]]
            if action == 1:
                parts.append(p.get("merchant_prepare_id", ""))
            parts += [p["amount"], p["action"], p["sign_time"]]
            p["sign_string"] = hashlib.md5("".join(parts).encode()).hexdigest()
        return self.client.post("/pay/click/", p).json()

    def prepared(self):
        out = self.post(0)
        self.assertEqual(out["error"], 0)
        return out["merchant_prepare_id"]

    def test_disabled_without_key_is_404(self):
        with override_settings(CLICK_SECRET_KEY=""):
            self.assertEqual(self.client.post("/pay/click/", {"action": "0"}).status_code, 404)

    def test_get_not_allowed(self):
        self.assertEqual(self.client.get("/pay/click/").status_code, 405)

    def test_bad_signature(self):
        self.assertEqual(self.post(0, sign_string="0" * 32)["error"], -1)
        self.assertEqual(OnlineTransaction.objects.count(), 0)

    def test_unknown_action(self):
        self.assertEqual(self.post(5)["error"], -3)

    def test_unknown_enrollment(self):
        self.assertEqual(self.post(0, merchant_trans_id="99999")["error"], -5)
        self.assertEqual(self.post(0, merchant_trans_id="abc")["error"], -5)

    def test_wrong_amount(self):
        for amount in ("0", "500", "300000.5", "abc"):
            self.assertEqual(self.post(0, amount=amount)["error"], -2, amount)
        self.assertEqual(OnlineTransaction.objects.count(), 0)

    def test_wrong_service_id(self):
        self.assertEqual(self.post(0, service_id="1")["error"], -8)

    def test_prepare_then_complete_creates_one_payment(self):
        pid = self.prepared()
        self.assertEqual(self.prepared(), pid)  # takroriy Prepare: o'sha id
        self.assertEqual(OnlineTransaction.objects.count(), 1)
        out = self.post(1, merchant_prepare_id=str(pid))
        self.assertEqual(out["error"], 0)
        pay = Payment.objects.get()
        self.assertEqual(pay.amount, Decimal("300000"))
        self.assertEqual(pay.method, "transfer")
        self.assertTrue(AuditLog.objects.filter(action="online_payment", payment=pay).exists())

    def test_repeated_complete_does_not_create_second_payment(self):
        pid = self.prepared()
        self.post(1, merchant_prepare_id=str(pid))
        again = self.post(1, merchant_prepare_id=str(pid))
        self.assertEqual(again["error"], -4)
        self.assertEqual(Payment.objects.count(), 1)

    def test_complete_without_prepare_or_wrong_prepare_id(self):
        self.assertEqual(self.post(1, merchant_prepare_id="1")["error"], -6)
        pid = self.prepared()
        self.assertEqual(self.post(1, merchant_prepare_id=str(pid + 100))["error"], -6)
        self.assertEqual(Payment.objects.count(), 0)

    def test_complete_with_different_amount_rejected(self):
        pid = self.prepared()
        self.assertEqual(self.post(1, merchant_prepare_id=str(pid), amount="250000")["error"], -2)
        self.assertEqual(Payment.objects.count(), 0)

    def test_complete_with_click_error_cancels_without_payment(self):
        pid = self.prepared()
        out = self.post(1, merchant_prepare_id=str(pid), error="-5017")
        self.assertEqual(out["error"], -9)
        self.assertEqual(Payment.objects.count(), 0)
        self.assertEqual(OnlineTransaction.objects.get().state, "cancelled")
        self.assertEqual(self.post(1, merchant_prepare_id=str(pid))["error"], -9)
        self.assertEqual(self.post(0)["error"], -9)


ON = dict(SMS_PROVIDER="eskiz", ESKIZ_EMAIL="a@b.c", ESKIZ_PASSWORD="x")


@override_settings(**ON, OUTBOX_INLINE=False)
class SmsQueueTests(Base):
    def setUp(self):
        super().setUp()
        sms.reset_token()

    def test_queue_creates_pending_and_deduplicates(self):
        with mock.patch.object(sms, "_post") as post:
            log = sms.queue_sms("+998901234567", "Matn", student=self.s)
            self.assertEqual(log.status, "pending")
            self.assertIsNone(sms.queue_sms("901234567", "Matn"))  # navbatdagi dublikat
        post.assert_not_called()  # request ichida yuborilmaydi
        self.assertEqual(SmsLog.objects.count(), 1)

    def test_deliver_queue_sends_and_marks_sent(self):
        sms.queue_sms("998901234567", "Matn")
        with mock.patch.object(sms, "_post", side_effect=[{"data": {"token": "t"}}, {"id": "1", "status": "waiting"}]):
            self.assertEqual(sms.deliver_queue(), 1)
        self.assertEqual(SmsLog.objects.get().status, "sent")
        self.assertIsNone(sms.queue_sms("998901234567", "Matn"))  # yuborilganidan keyin ham dublikat

    def test_failure_retries_with_backoff_then_fails(self):
        log = sms.queue_sms("998901234567", "Matn")
        future = timezone.now()
        with mock.patch.object(sms, "_post", side_effect=RuntimeError("boom")):
            for i in range(sms.MAX_ATTEMPTS):
                self.assertEqual(sms.deliver_queue(now=future), 0)
                log.refresh_from_db()
                if i < sms.MAX_ATTEMPTS - 1:
                    self.assertEqual(log.status, "pending")
                    self.assertGreater(log.next_attempt_at, future)
                future = log.next_attempt_at
        log.refresh_from_db()
        self.assertEqual(log.status, "failed")
        self.assertEqual(log.attempts, sms.MAX_ATTEMPTS)
        self.assertIn("boom", log.error)
        with mock.patch.object(sms, "_post") as post:
            sms.deliver_queue(now=timezone.now() + timezone.timedelta(days=1))
        post.assert_not_called()

    def test_not_due_is_skipped(self):
        log = sms.queue_sms("998901234567", "Matn")
        SmsLog.objects.filter(pk=log.pk).update(next_attempt_at=timezone.now() + timezone.timedelta(hours=1))
        with mock.patch.object(sms, "_post") as post:
            self.assertEqual(sms.deliver_queue(), 0)
        post.assert_not_called()

    def test_token_is_cached_and_refreshed_on_401(self):
        import urllib.error
        calls = []

        def fake(path, fields, token=None):
            calls.append((path, token))
            if path == "/auth/login":
                return {"data": {"token": f"T{len(calls)}"}}
            if token == "Told":
                raise urllib.error.HTTPError("u", 401, "unauth", {}, None)
            return {"id": "1"}

        from django.core.cache import cache
        cache.set(sms.TOKEN_CACHE_KEY, "Told", 100)
        with mock.patch.object(sms, "_post", side_effect=fake):
            self.assertTrue(sms.send_sms("998901234567", "Bir"))
            self.assertNotEqual(cache.get(sms.TOKEN_CACHE_KEY), "Told")      # yangilandi
            n = len(calls)
            self.assertTrue(sms.send_sms("998901234567", "Ikki"))
            self.assertEqual(len(calls), n + 1)                                # login qayta chaqirilmadi

    def test_disabled_does_nothing(self):
        with override_settings(SMS_PROVIDER=""):
            self.assertIsNone(sms.queue_sms("998901234567", "Matn"))
            self.assertEqual(sms.deliver_queue(), 0)
        self.assertEqual(SmsLog.objects.count(), 0)
