"""Click SHOP-API: Prepare (action=0) va Complete (action=1). Bitta URL, action maydoni farqlaydi.

sign_string = md5(click_trans_id + service_id + CLICK_SECRET_KEY + merchant_trans_id + [merchant_prepare_id] + amount + action + sign_time)
(merchant_prepare_id faqat Complete da). merchant_trans_id — yozilish (Enrollment) raqami. Kalit bo'sh bo'lsa endpoint yopiq (404).
"""
import hashlib
import hmac
import logging

from django.conf import settings
from django.db import IntegrityError, transaction
from django.http import Http404, JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from . import online_tx
from .models import OnlineTransaction
from .online_pay import MIN_AMOUNT

logger = logging.getLogger("zakovat.online_pay")
State = OnlineTransaction.State

OK, E_SIGN, E_AMOUNT, E_ACTION, E_PAID, E_NO_USER, E_NO_TX, E_UPDATE, E_REQUEST, E_CANCELLED = 0, -1, -2, -3, -4, -5, -6, -7, -8, -9
NOTES = {OK: "Success", E_SIGN: "SIGN CHECK FAILED!", E_AMOUNT: "Incorrect parameter amount", E_ACTION: "Action not found",
         E_PAID: "Already paid", E_NO_USER: "User does not exist", E_NO_TX: "Transaction does not exist",
         E_UPDATE: "Failed to update user", E_REQUEST: "Error in request from click", E_CANCELLED: "Transaction cancelled"}


def _sign(p, with_prepare):
    parts = [p.get("click_trans_id", ""), p.get("service_id", ""), settings.CLICK_SECRET_KEY, p.get("merchant_trans_id", "")]
    if with_prepare:
        parts.append(p.get("merchant_prepare_id", ""))
    parts += [p.get("amount", ""), p.get("action", ""), p.get("sign_time", "")]
    return hashlib.md5("".join(parts).encode("utf-8")).hexdigest()


def _reply(p, code, **extra):
    data = {"click_trans_id": p.get("click_trans_id"), "merchant_trans_id": p.get("merchant_trans_id"),
            "error": code, "error_note": NOTES.get(code, "Error")}
    data.update(extra)
    return JsonResponse(data)


def _amount_ok(p, tx=None):
    amount = online_tx.to_decimal(p.get("amount"))
    if amount is None or amount != amount.to_integral_value() or amount < MIN_AMOUNT:
        return None
    if tx is not None and tx.amount != amount:
        return None
    return amount


def prepare(p):
    enrollment = online_tx.find_enrollment(p.get("merchant_trans_id"))
    if enrollment is None:
        return _reply(p, E_NO_USER)
    external = p.get("click_trans_id", "")
    tx = OnlineTransaction.objects.filter(provider="click", external_id=external).first()
    if tx is not None:
        if tx.state == State.PERFORMED:
            return _reply(p, E_PAID)
        if tx.state == State.CANCELLED:
            return _reply(p, E_CANCELLED)
        if _amount_ok(p, tx) is None or tx.enrollment_id != enrollment.pk:
            return _reply(p, E_AMOUNT)
        return _reply(p, OK, merchant_prepare_id=tx.pk)  # takroriy Prepare: o'sha javob
    amount = _amount_ok(p)
    if amount is None:
        return _reply(p, E_AMOUNT)
    try:
        with transaction.atomic():
            tx = OnlineTransaction.objects.create(provider="click", external_id=external, enrollment=enrollment, amount=amount,
                                                  provider_time_ms=int(timezone.now().timestamp() * 1000))
    except IntegrityError:
        tx = OnlineTransaction.objects.get(provider="click", external_id=external)
    return _reply(p, OK, merchant_prepare_id=tx.pk)


def complete(p):
    tx = OnlineTransaction.objects.filter(provider="click", external_id=p.get("click_trans_id", "")).first()
    prepare_id = str(p.get("merchant_prepare_id", ""))
    if tx is None or str(tx.pk) != prepare_id:
        return _reply(p, E_NO_TX)
    if str(tx.enrollment_id) != str(p.get("merchant_trans_id", "")).strip():
        return _reply(p, E_NO_USER)
    try:
        err = int(p.get("error", 0) or 0)
    except ValueError:
        return _reply(p, E_REQUEST)
    if tx.state == State.PERFORMED:
        return _reply(p, E_PAID, merchant_confirm_id=tx.pk)
    if tx.state == State.CANCELLED:
        return _reply(p, E_CANCELLED, merchant_confirm_id=tx.pk)
    if err < 0:  # Click to'lov bo'lmadi dedi: to'lov yaratilmaydi, tranzaksiya bekor
        online_tx.cancel(tx.pk, err)
        return _reply(p, E_CANCELLED, merchant_confirm_id=tx.pk)
    if _amount_ok(p, tx) is None:
        return _reply(p, E_AMOUNT)
    if online_tx.find_enrollment(tx.enrollment_id) is None:
        return _reply(p, E_NO_USER)
    tx = online_tx.perform(tx.pk)
    return _reply(p, OK, merchant_confirm_id=tx.pk)


@csrf_exempt
@require_POST
def click_endpoint(request):
    if not settings.CLICK_SECRET_KEY:
        raise Http404()
    p = {k: v for k, v in request.POST.items()}
    action = p.get("action")
    if action not in ("0", "1"):
        return _reply(p, E_ACTION)
    if not p.get("click_trans_id") or not p.get("sign_string"):
        return _reply(p, E_REQUEST)
    if not hmac.compare_digest(_sign(p, action == "1"), p["sign_string"].lower()):
        logger.warning("Click: imzo rad etildi (action=%s)", action)
        return _reply(p, E_SIGN)
    if settings.CLICK_SERVICE_ID and p.get("service_id") != settings.CLICK_SERVICE_ID:
        return _reply(p, E_REQUEST)
    try:
        response = prepare(p) if action == "0" else complete(p)
    except Exception:
        logger.exception("Click: tizim xatosi")
        return _reply(p, E_UPDATE)
    logger.info("Click: action=%s trans=%s ok", action, p.get("click_trans_id"))
    return response
