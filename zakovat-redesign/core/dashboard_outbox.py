"""Yuborilmagan Telegram xabarlari: kimga yetib bormagani va qayta yuborish (bosh sahifadagi ogohlantirishdan ochiladi)."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .dashboard_forms import _deny, _is_finance
from .models import OutboxMessage, Student, User


def _owners(chat_ids):
    """{chat_id: «Ism (ota-ona / o'quvchi / xodim)»} — xabar kimga mo'ljallangan edi."""
    out = {}
    for s in Student.objects.filter(parent_telegram_id__in=chat_ids):
        out[s.parent_telegram_id] = f"{s.full_name} (ota-ona)"
    for s in Student.objects.filter(telegram_id__in=chat_ids):
        out.setdefault(s.telegram_id, f"{s.full_name} (o'quvchi)")
    for u in User.objects.filter(telegram_id__in=chat_ids):
        out.setdefault(u.telegram_id, f"{u.get_full_name() or u.username} (xodim)")
    return out


@login_required
def outbox_page(request):
    if not _is_finance(request.user):
        return _deny()
    failed = list(OutboxMessage.objects.filter(status=OutboxMessage.Status.FAILED).order_by("-created_at")[:200])
    owners = _owners({m.chat_id for m in failed})
    rows = [{"m": m, "who": owners.get(m.chat_id, "Noma'lum chat")} for m in failed]
    return render(request, "dashboard/outbox.html", {
        "rows": rows, "total": OutboxMessage.objects.filter(status=OutboxMessage.Status.FAILED).count(),
        "pending": OutboxMessage.objects.filter(status=OutboxMessage.Status.PENDING).count(),
    })


@login_required
@require_POST
def outbox_retry(request):
    """Tanlangan (yoki barcha) yuborilmagan xabarlarni navbatga qaytaradi: bot jarayoni qayta urinadi."""
    if not _is_finance(request.user):
        return _deny()
    qs = OutboxMessage.objects.filter(status=OutboxMessage.Status.FAILED)
    one = request.POST.get("id", "")
    if one.isdigit():
        qs = qs.filter(pk=int(one))
    n = qs.update(status=OutboxMessage.Status.PENDING, attempts=0, next_attempt_at=timezone.now())
    messages.success(request, f"{n} ta xabar qayta yuborish navbatiga qo'yildi." if n else "Qayta yuboriladigan xabar topilmadi.")
    return redirect("dashboard_outbox")
