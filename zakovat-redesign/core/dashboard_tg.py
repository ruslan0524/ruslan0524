"""Telegramga ulanmagan o'quvchilar: kim ulanmagan, qarzi qancha, qanday taklif yuborish (moliya/admin)."""
import json
import logging
import urllib.request
from urllib.parse import quote

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.shortcuts import render
from django.utils import timezone

from .dashboard_forms import _deny, _is_finance
from .models import Enrollment, Student
from .notifications import fmt_money
from .reminders import debtors

logger = logging.getLogger(__name__)


def bot_username() -> str:
    """Bot nomi: BOT_USERNAME sozlamasi, bo'lmasa Telegram getMe (1 kun keshlanadi)."""
    name = getattr(settings, "BOT_USERNAME", "") or cache.get("tg_bot_username") or ""
    if name or not settings.BOT_TOKEN:
        return name.lstrip("@")
    try:
        with urllib.request.urlopen(f"https://api.telegram.org/bot{settings.BOT_TOKEN}/getMe", timeout=3) as r:
            name = (json.load(r).get("result") or {}).get("username") or ""
    except Exception:  # tarmoq yo'q bo'lsa sahifa baribir ochiladi
        logger.info("getMe olinmadi")
        return ""
    if name:
        cache.set("tg_bot_username", name, 86400)
    return name


def invite_text(student, link: str) -> str:
    who = "Ota-ona" if student.parent_phone else "Talaba"
    base = (f"Assalomu alaykum! Zakovat o'quv markazi: {student.full_name} uchun to'lov, davomat va dars jadvali "
            "Telegram orqali keladi. ")
    steps = (f"Botni oching{': ' + link if link else ''}, /start bosing, «{who}»ni tanlang va telefon raqamingizni "
             "yuboring.")
    return base + steps


@login_required
def tg_unlinked(request):
    if not _is_finance(request.user):
        return _deny()
    today = timezone.localdate()
    students = list(Student.objects.filter(status=Student.Status.ACTIVE, archived_at__isnull=True,
                                           enrollments__status=Enrollment.Status.ACTIVE).distinct().order_by("full_name"))
    linked = [s for s in students if s.telegram_id or s.parent_telegram_id]
    debt = {s.id: items for s, items in debtors(today).items()}
    only_debt = request.GET.get("k", "qarz") != "hammasi"
    groups = {}
    for e in Enrollment.objects.filter(status=Enrollment.Status.ACTIVE, student__in=students).select_related("group__course"):
        groups.setdefault(e.student_id, []).append(f"{e.group.course.name} · {e.group.name}")
    link = f"https://t.me/{bot_username()}" if bot_username() else ""
    rows = []
    for s in students:
        if s.telegram_id or s.parent_telegram_id:
            continue
        items = debt.get(s.id, [])
        if only_debt and not items:
            continue
        phone = s.parent_phone or s.phone
        text = invite_text(s, link)
        rows.append({"s": s, "phone": phone, "groups": groups.get(s.id, []), "text": text,
                     "sms": f"sms:{phone}?&body={quote(text)}" if phone else "",
                     "debt": sum((e.debt for e in items), 0), "has_debt": bool(items)})
    rows.sort(key=lambda r: (-r["debt"], r["s"].full_name))
    unlinked_total = len(students) - len(linked)
    return render(request, "dashboard/tg_unlinked.html", {
        "rows": rows, "only_debt": only_debt, "total": len(students), "linked": len(linked),
        "unlinked": unlinked_total, "pct": round(100 * len(linked) / len(students)) if students else 0,
        "debt_unlinked": sum(r["debt"] for r in rows if r["has_debt"]), "fmt_money": fmt_money, "link": link,
        "n_debt_unlinked": len([1 for s in students if not (s.telegram_id or s.parent_telegram_id) and s.id in debt]),
    })
