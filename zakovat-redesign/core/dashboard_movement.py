"""O'quvchilar harakati: oy bo'yicha kimlar qo'shildi, kimlar ketdi va nima uchun (CRM'dagi «oqim» hisoboti)."""
from datetime import date
from collections import Counter

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone

from .dashboard_forms import _deny, _is_finance
from .ledger import month_choices, parse_for_month
from .ledger_dates import add_months, month_label, month_start
from .models import Enrollment

NO_REASON = "Sabab ko'rsatilmagan"


def movement_data(month):
    """Berilgan oy uchun harakat: boshida, qo'shilganlar, ketganlar, ko'chirilganlar, sabablar, saqlab qolish foizi."""
    first = month_start(month)
    nxt = add_months(first, 1)
    base = Enrollment.objects.exclude(status=Enrollment.Status.CANCELLED).select_related("student", "group__course")
    at_start = base.filter(billing_start_date__lt=first).exclude(left_at__lt=first)
    joined = base.filter(billing_start_date__gte=first, billing_start_date__lt=nxt).order_by("billing_start_date")
    gone = (base.filter(left_at__gte=first, left_at__lt=nxt, status__in=[Enrollment.Status.LEFT, Enrollment.Status.COMPLETED])
            .order_by("left_at"))
    moved = [e for e in gone if e.left_reason == Enrollment.LeftReason.MOVED_GROUP]
    arrived_keys = {(e.student_id, e.left_at) for e in moved}   # ko'chirilgan o'quvchi yangi guruhda o'sha kuni boshlaydi
    arrivals = [e for e in joined if (e.student_id, e.billing_start_date) in arrived_keys]
    joined = [e for e in joined if (e.student_id, e.billing_start_date) not in arrived_keys]
    left = [e for e in gone if e.left_reason != Enrollment.LeftReason.MOVED_GROUP]
    labels = dict(Enrollment.LeftReason.choices)
    reasons = Counter(labels.get(e.left_reason, NO_REASON) if e.left_reason else NO_REASON for e in left)
    start_students = set(at_start.values_list("student_id", flat=True))
    left_from_start = {e.student_id for e in left if e.student_id in start_students}
    # Faqat ko'chirilgan (boshqa guruhga o'tgan) o'quvchi markazni tark etmagan: u «ketganlar»ga kirmaydi
    kept = (100 - round(len(left_from_start) * 100 / len(start_students))) if start_students else None
    return {
        "month": first, "label": month_label(first), "start_count": len(start_students),
        "joined": joined, "joined_count": len({e.student_id for e in joined}),
        "left": left, "left_count": len({e.student_id for e in left}),
        "moved": moved, "moved_count": len(moved), "arrived_count": len(arrivals),
        "reasons": sorted(reasons.items(), key=lambda kv: -kv[1]),
        "kept_percent": kept, "labels": labels,
    }


@login_required
def movement_page(request):
    if not _is_finance(request.user):
        return _deny()
    today = timezone.localdate()
    month = parse_for_month(request.GET.get("oy", "")) or month_start(today)
    month = min(month_start(month), month_start(today))
    data = movement_data(month)
    data.update({"months": month_choices(), "month_value": month.strftime("%Y-%m")})
    return render(request, "dashboard/movement.html", data)
