"""Payme va Click orqali to'lash havolalari (ota-ona yoki o'quvchi botdan bosadi).

Havola to'lov sahifasini summa va yozilish raqami bilan ochadi. To'lov markaz hisobiga tushgach, uni xodim
«To'lov qabul qilish» orqali qayd etadi (Payme/Click kabinetidagi tushum bilan solishtirib).
Sozlamalar (.env): PAYME_MERCHANT_ID; CLICK_SERVICE_ID va CLICK_MERCHANT_ID. Hech biri yo'q bo'lsa tugmalar chiqmaydi.
"""
import base64
from decimal import Decimal
from urllib.parse import urlencode

from django.conf import settings

MIN_AMOUNT = 1000  # so'm: Payme va Click juda kichik summalarni qabul qilmaydi


def _so_m(amount) -> int:
    return int(Decimal(amount).to_integral_value())


def payme_enabled() -> bool:
    return bool(getattr(settings, "PAYME_MERCHANT_ID", ""))


def click_enabled() -> bool:
    return bool(getattr(settings, "CLICK_SERVICE_ID", "") and getattr(settings, "CLICK_MERCHANT_ID", ""))


def enabled() -> bool:
    return payme_enabled() or click_enabled()


def payme_url(enrollment_id: int, amount) -> str:
    """https://checkout.paycom.uz/<base64: m=...;ac.<maydon>=<id>;a=<tiyin>;l=uz>"""
    field = getattr(settings, "PAYME_ACCOUNT_FIELD", "enrollment_id")
    raw = f"m={settings.PAYME_MERCHANT_ID};ac.{field}={enrollment_id};a={_so_m(amount) * 100};l=uz"
    return "https://checkout.paycom.uz/" + base64.b64encode(raw.encode()).decode()


def click_url(enrollment_id: int, amount) -> str:
    query = urlencode({
        "service_id": settings.CLICK_SERVICE_ID, "merchant_id": settings.CLICK_MERCHANT_ID,
        "amount": _so_m(amount), "transaction_param": enrollment_id,
    })
    return "https://my.click.uz/services/pay?" + query


def amount_to_pay(enrollment):
    """Qarz bo'lsa — qarz, aks holda bir oylik narx."""
    from .ledger import monthly_due
    debt = enrollment.account.debt
    return debt if debt > 0 else monthly_due(enrollment)


def pay_options(enrollment):
    """Bitta yozilish uchun: {'title', 'amount', 'links': [(nom, url), ...]} yoki None (sozlanmagan / summa kichik)."""
    amount = _so_m(amount_to_pay(enrollment))
    if not enabled() or amount < MIN_AMOUNT:
        return None
    links = []
    if payme_enabled():
        links.append(("Payme", payme_url(enrollment.id, amount)))
    if click_enabled():
        links.append(("Click", click_url(enrollment.id, amount)))
    return {"title": f"{enrollment.group.course.name} · {enrollment.group.name}", "amount": amount, "links": links}


def student_pay_options(student):
    """O'quvchining barcha faol yozilishlari uchun to'lov variantlari."""
    from .billing.engine import attach_accounts
    from .models import Enrollment
    qs = (Enrollment.objects.filter(student=student, status=Enrollment.Status.ACTIVE)
          .select_related("group__course").order_by("group__course__name", "group__name"))
    return [o for o in (pay_options(e) for e in attach_accounts(qs)) if o]


def telegram_keyboard(options, limit=6):
    """Telegram inline klaviatura (JSON): har bir yozilish uchun Payme / Click tugmalari."""
    rows = []
    for o in options[:limit]:
        label = f"{o['amount']:,}".replace(",", " ")
        rows.append([{"text": f"{name} · {label} so'm", "url": url} for name, url in o["links"]])
    return {"inline_keyboard": rows} if rows else None


def pay_note() -> str:
    return ("To'lov markaz hisobiga tushgach xodim uni qayd etadi va kvitansiya yuboradi "
            "(odatda bir ish kuni ichida).")
