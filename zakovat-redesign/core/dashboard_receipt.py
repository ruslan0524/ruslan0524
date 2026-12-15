"""To'lov kvitansiyasi: chop etishga qulay sahifa va Telegram orqali yuborish."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .dashboard_forms import _deny, _is_finance
from .ledger_dates import month_label, month_start
from .models import Payment

CENTER_NAME = "Zakovat o'quv markazi"


def receipt_number(payment) -> str:
    return f"{payment.id:06d}"


def _row(payment):
    e = payment.enrollment
    month = payment.for_month and month_label(month_start(payment.for_month))
    return {
        "p": payment, "number": receipt_number(payment), "student": e.student.full_name,
        "course": e.group.course.name, "group": e.group.name, "month": month,
        "when": timezone.localtime(payment.paid_at), "method": payment.get_method_display(),
        "by": (payment.recorded_by.get_full_name() or payment.recorded_by.username) if payment.recorded_by else "",
        "debt": e.account.debt if not payment.is_cancelled else None,
    }


def receipt_text(payment) -> str:
    """Telegram uchun qisqa kvitansiya matni."""
    r = _row(payment)
    from .notifications import fmt_money
    lines = [f"🧾 To'lov kvitansiyasi № {r['number']}", f"{CENTER_NAME}", "",
             f"O'quvchi: {r['student']}", f"Fan: {r['course']}, {r['group']}"]
    if r["month"]:
        lines.append(f"Oy: {r['month']}")
    lines += [f"Summa: {fmt_money(payment.amount)}", f"Usul: {r['method']}", f"Sana: {r['when']:%d.%m.%Y %H:%M}"]
    if r["debt"] is not None:
        lines.append("Qolgan to'lov: yo'q ✅" if r["debt"] <= 0 else f"Qolgan to'lov: {fmt_money(r['debt'])}")
    return "\n".join(lines)


def _payments(request):
    ids = [int(x) for x in request.GET.getlist("id") if x.isdigit()][:20]
    if not ids:
        raise Http404
    qs = (Payment.objects.filter(pk__in=ids)
          .select_related("enrollment__student", "enrollment__group__course", "recorded_by").order_by("id"))
    rows = [_row(p) for p in qs]
    if not rows:
        raise Http404
    return rows


@login_required
def receipt_view(request):
    """/kvitansiya/?id=1&id=2 — bir yoki bir nechta to'lov kvitansiyasi (A5 varaqqa sig'adi)."""
    if not _is_finance(request.user):
        return _deny()
    rows = _payments(request)
    first = rows[0]["p"].enrollment.student
    return render(request, "dashboard/receipt.html", {
        "rows": rows, "center": CENTER_NAME,
        "can_send": bool(first.parent_telegram_id or first.telegram_id), "ids": request.GET.getlist("id"),
    })


@login_required
@require_POST
def receipt_send(request):
    """Kvitansiyani o'quvchi yoki ota-onaning Telegramiga yuboradi (navbat orqali)."""
    if not _is_finance(request.user):
        return _deny()
    from .notifications import enqueue_telegram
    sent = 0
    for payment in (r["p"] for r in _payments_post(request)):
        if payment.is_cancelled:
            continue
        s = payment.enrollment.student
        for chat in {s.parent_telegram_id, s.telegram_id} - {None}:
            enqueue_telegram(chat, receipt_text(payment))
            sent += 1
    messages.success(request, "Kvitansiya Telegramga yuborildi." if sent else
                     "Telegramga ulangan ota-ona yoki o'quvchi yo'q: kvitansiyani chop eting yoki rasmga oling.")
    return redirect(request.POST.get("next") or "dashboard_payment")


def _payments_post(request):
    ids = [int(x) for x in request.POST.getlist("id") if x.isdigit()][:20]
    if not ids:
        raise Http404
    return [_row(p) for p in Payment.objects.filter(pk__in=ids)
            .select_related("enrollment__student", "enrollment__group__course", "recorded_by")]
