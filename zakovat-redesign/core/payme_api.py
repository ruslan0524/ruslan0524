"""Payme Merchant API (JSON-RPC 2.0): CheckPerformTransaction, CreateTransaction, PerformTransaction,
CancelTransaction, CheckTransaction, GetStatement.

Auth: `Authorization: Basic base64("Paycom:<PAYME_SECRET_KEY>")`. Kalit bo'sh bo'lsa endpoint yopiq (404).
Hisob: account.<PAYME_ACCOUNT_FIELD> (standart enrollment_id). Summa Payme'da tiyinda (so'm * 100).
"""
import base64
import hmac
import json
import logging
import time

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
TX_TIMEOUT_MS = 12 * 3600 * 1000  # Payme: yaratilgan tranzaksiya 12 soat ichida bajarilishi kerak
State = OnlineTransaction.State

ERR_AUTH, ERR_METHOD, ERR_JSON, ERR_SYSTEM = -32504, -32601, -32700, -32400
ERR_AMOUNT, ERR_NO_TX, ERR_CANT_PERFORM, ERR_CANT_CANCEL, ERR_ACCOUNT, ERR_BUSY = -31001, -31003, -31008, -31007, -31050, -31099
MESSAGES = {
    ERR_AUTH: "Avtorizatsiya xatosi", ERR_METHOD: "Metod topilmadi", ERR_JSON: "JSON xato", ERR_SYSTEM: "Tizim xatosi",
    ERR_AMOUNT: "Noto'g'ri summa", ERR_NO_TX: "Tranzaksiya topilmadi", ERR_CANT_PERFORM: "Amalni bajarib bo'lmaydi",
    ERR_CANT_CANCEL: "Bekor qilib bo'lmaydi", ERR_ACCOUNT: "Hisob topilmadi", ERR_BUSY: "Hisobda boshqa tranzaksiya kutilmoqda",
}


class RpcError(Exception):
    def __init__(self, code, data=None):
        self.code, self.data = code, data


def _msg(code):
    text = MESSAGES.get(code, "Xato")
    return {"uz": text, "ru": text, "en": text}


def _authorized(request) -> bool:
    header = request.META.get("HTTP_AUTHORIZATION", "")
    if not header.startswith("Basic "):
        return False
    try:
        got = base64.b64decode(header[6:].strip(), validate=True)
    except Exception:
        return False
    return hmac.compare_digest(got, b"Paycom:" + settings.PAYME_SECRET_KEY.encode())


def _ms(dt):
    return int(dt.timestamp() * 1000) if dt else 0


def _state_code(tx):
    if tx.state == State.CREATED:
        return 1
    if tx.state == State.PERFORMED:
        return 2
    return -2 if tx.performed_at else -1


def _account(tx):
    return {settings.PAYME_ACCOUNT_FIELD: str(tx.enrollment_id)}


def _check_account(params):
    """(enrollment, so'm) yoki RpcError. Hisob, faol yozilish va summa tekshiriladi."""
    amount = params.get("amount")
    if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0 or amount % 100 or amount // 100 < MIN_AMOUNT:
        raise RpcError(ERR_AMOUNT)
    account = params.get("account") or {}
    enrollment = online_tx.find_enrollment(account.get(settings.PAYME_ACCOUNT_FIELD))
    if enrollment is None:
        raise RpcError(ERR_ACCOUNT, settings.PAYME_ACCOUNT_FIELD)
    return enrollment, amount // 100


def _get_tx(params):
    tx = OnlineTransaction.objects.filter(provider="payme", external_id=str(params.get("id", ""))).first()
    if tx is None:
        raise RpcError(ERR_NO_TX)
    return tx


def _expired(tx):
    return tx.state == State.CREATED and int(time.time() * 1000) - tx.provider_time_ms > TX_TIMEOUT_MS


def _create_result(tx):
    return {"create_time": tx.provider_time_ms, "transaction": str(tx.pk), "state": _state_code(tx)}


def check_perform(params):
    _check_account(params)
    return {"allow": True}


def create(params):
    external = str(params.get("id", ""))
    if not external:
        raise RpcError(ERR_SYSTEM)
    tx = OnlineTransaction.objects.filter(provider="payme", external_id=external).first()
    if tx is not None:
        if tx.state != State.CREATED:
            raise RpcError(ERR_CANT_PERFORM)
        if _expired(tx):
            online_tx.cancel(tx.pk, 4)
            raise RpcError(ERR_CANT_PERFORM)
        return _create_result(tx)
    enrollment, som = _check_account(params)
    if OnlineTransaction.objects.filter(provider="payme", enrollment=enrollment, state=State.CREATED).exists():
        raise RpcError(ERR_BUSY)
    try:
        with transaction.atomic():
            tx = OnlineTransaction.objects.create(provider="payme", external_id=external, enrollment=enrollment, amount=som,
                                                  provider_time_ms=int(params.get("time") or time.time() * 1000))
    except IntegrityError:  # bir vaqtda kelgan ikkinchi so'rov: mavjudini qaytaramiz
        tx = OnlineTransaction.objects.get(provider="payme", external_id=external)
    return _create_result(tx)


def perform(params):
    tx = _get_tx(params)
    if tx.state == State.PERFORMED:
        return {"transaction": str(tx.pk), "perform_time": _ms(tx.performed_at), "state": 2}
    if tx.state != State.CREATED:
        raise RpcError(ERR_CANT_PERFORM)
    if _expired(tx):
        online_tx.cancel(tx.pk, 4)
        raise RpcError(ERR_CANT_PERFORM)
    tx = online_tx.perform(tx.pk)
    return {"transaction": str(tx.pk), "perform_time": _ms(tx.performed_at), "state": _state_code(tx)}


def cancel(params):
    tx = _get_tx(params)
    try:
        reason = int(params.get("reason"))
    except (TypeError, ValueError):
        reason = 5
    tx = online_tx.cancel(tx.pk, reason)
    return {"transaction": str(tx.pk), "cancel_time": _ms(tx.cancelled_at), "state": _state_code(tx)}


def _info(tx):
    return {"create_time": tx.provider_time_ms, "perform_time": _ms(tx.performed_at), "cancel_time": _ms(tx.cancelled_at),
            "transaction": str(tx.pk), "state": _state_code(tx), "reason": tx.reason}


def check(params):
    return _info(_get_tx(params))


def statement(params):
    try:
        start, end = int(params.get("from")), int(params.get("to"))
    except (TypeError, ValueError):
        raise RpcError(ERR_SYSTEM)
    rows = OnlineTransaction.objects.filter(provider="payme", provider_time_ms__gte=start, provider_time_ms__lte=end).order_by("provider_time_ms")
    return {"transactions": [dict(_info(t), id=t.external_id, time=t.provider_time_ms, amount=int(t.amount) * 100, account=_account(t))
                             for t in rows]}


METHODS = {
    "CheckPerformTransaction": check_perform, "CreateTransaction": create, "PerformTransaction": perform,
    "CancelTransaction": cancel, "CheckTransaction": check, "GetStatement": statement,
}


@csrf_exempt
@require_POST
def payme_endpoint(request):
    if not settings.PAYME_SECRET_KEY:
        raise Http404()
    try:
        payload = json.loads(request.body.decode("utf-8"))
        rpc_id, method, params = payload.get("id"), payload.get("method"), payload.get("params") or {}
        if not isinstance(params, dict):
            raise ValueError
    except (ValueError, AttributeError, UnicodeDecodeError):
        return _error(None, RpcError(ERR_JSON))
    if not _authorized(request):
        logger.warning("Payme: avtorizatsiya rad etildi (method=%s)", method)
        return _error(rpc_id, RpcError(ERR_AUTH))
    handler = METHODS.get(method)
    if handler is None:
        return _error(rpc_id, RpcError(ERR_METHOD))
    try:
        result = handler(params)
    except RpcError as exc:
        logger.info("Payme: %s -> xato %s", method, exc.code)
        return _error(rpc_id, exc)
    except Exception:
        logger.exception("Payme: %s tizim xatosi", method)
        return _error(rpc_id, RpcError(ERR_SYSTEM))
    logger.info("Payme: %s ok id=%s", method, params.get("id"))
    return JsonResponse({"jsonrpc": "2.0", "id": rpc_id, "result": result})


def _error(rpc_id, exc):
    return JsonResponse({"jsonrpc": "2.0", "id": rpc_id, "error": {"code": exc.code, "message": _msg(exc.code), "data": exc.data}})
