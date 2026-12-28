"""Markazni tanishtiruvchi ochiq sahifa (/) va «Kursga yozilish» arizasi (CRM'dagi «Lidlar»ga tushadi).

Sahifada faqat fan nomlari, tavsif va oylik narx ko'rinadi: o'quvchi, ustoz va moliya ma'lumotlari chiqmaydi.
Tizimga kirgan xodim "/" ni ochsa, avvalgidek panelga o'tadi.
"""
import re
from datetime import timedelta

from django.conf import settings
from django.db.models import Max, Min, Q
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST, require_safe

from .models import Course, Group, Lead
from .sms import normalize_phone


def _money(value) -> str:
    return f"{value:,.0f}".replace(",", " ")


# Fan nomidagi kalit so'z -> ikonka (templates/site/landing.html dagi <symbol id="i-...">).
ICONS = (("til", "chat"), ("matem", "math"), ("arifm", "math"), ("fizik", "atom"), ("kimyo", "flask"),
         ("biolog", "leaf"), ("tarix", "clock"), ("huquq", "scale"), ("informat", "code"), ("dastur", "code"))


def _icon(name) -> str:
    low = name.lower()
    return next((icon for key, icon in ICONS if key in low), "book")


def _phone_label(phone) -> str:
    """+998941516566 -> +998 94 151 65 66; boshqa ko'rinishdagisi o'zgarmaydi."""
    n = normalize_phone(phone)
    return f"+{n[:3]} {n[3:5]} {n[5:8]} {n[8:10]} {n[10:]}" if n else phone


DAY_NAMES = ("Du", "Se", "Chor", "Pay", "Ju", "Shan", "Yak")
DAY_ALIASES = {"du": 0, "dush": 0, "se": 1, "sesh": 1, "chor": 2, "pay": 3, "pa": 3, "ju": 4, "juma": 4,
               "shan": 5, "sha": 5, "yak": 6, "yaksh": 6}


def _parse_schedule(text):
    """'Se-Pa-Sha. 14:00' -> ((1, 3, 5), '14:00'); tanib bo'lmasa None."""
    match = re.fullmatch(r"\s*([A-Za-z\s.,/-]+?)[\s.,:]*(\d{1,2})[:.](\d{2})\s*", text or "")
    if not match:
        return None
    words = [w.lower() for w in re.split(r"[\s.,/-]+", match[1]) if w]
    if not words or any(w not in DAY_ALIASES for w in words):
        return None
    return tuple(sorted({DAY_ALIASES[w] for w in words})), f"{int(match[2]):02d}:{match[3]}"


def schedule_rows(schedules):
    """Dars jadvallari ro'yxati -> [{'days': 'Se–Pay–Shan', 'hours': '13:00, 14:00'}]. Faqat ko'rsatish uchun:
    bazadagi yozuv o'zgarmaydi. Tanib bo'lmagan yozuv o'z holicha chiqadi."""
    grouped, other = {}, []
    for text in schedules:
        parsed = _parse_schedule(text)
        if parsed:
            grouped.setdefault(parsed[0], set()).add(parsed[1])
        else:
            text = " ".join((text or "").split())
            if text and text not in other:
                other.append(text)
    rows = []
    for days, hours in sorted(grouped.items()):
        if len(days) > 3 and days[-1] - days[0] == len(days) - 1:  # ketma-ket kunlar: Du–Shan
            label = f"{DAY_NAMES[days[0]]}–{DAY_NAMES[days[-1]]}"
        else:
            label = "–".join(DAY_NAMES[d] for d in days)
        rows.append({"days": label, "hours": ", ".join(sorted(hours))})
    return rows + [{"days": text, "hours": ""} for text in other]


def courses():
    """Faol guruhi bor faol fanlar; narx — shu guruhlardagi eng kichik va eng katta oylik narx.
    Guruhsiz fanlar (masalan, oldindan kiritilgan ro'yxatdagi, lekin o'tilmaydiganlari) ko'rsatilmaydi."""
    priced = Q(groups__is_active=True, groups__price__gt=0)
    rows = (Course.objects.filter(is_active=True, groups__is_active=True)
            .annotate(low=Min("groups__price", filter=priced), high=Max("groups__price", filter=priced))
            .order_by("name", "id"))
    times = {}
    for course_id, schedule in Group.objects.filter(is_active=True).values_list("course_id", "schedule"):
        times.setdefault(course_id, []).append(schedule)
    out = []
    for c in rows:
        if c.low is None:
            price = ""
        elif c.low == c.high:
            price = _money(c.low)
        else:
            price = f"{_money(c.low)} – {_money(c.high)}"
        out.append({"id": c.id, "name": c.name, "description": c.description, "price": price,
                    "icon": _icon(c.name), "times": schedule_rows(times.get(c.id, []))})
    return out


def _page(request, **extra):
    context = {
        "courses": courses(),
        "address": settings.SITE_ADDRESS, "landmark": settings.SITE_LANDMARK, "map_url": settings.SITE_MAP_URL,
        "phone": settings.SITE_PHONE, "phone_label": _phone_label(settings.SITE_PHONE), "telegram": settings.SITE_TELEGRAM, "instagram": settings.SITE_INSTAGRAM,
        "sent": request.GET.get("yuborildi") == "1",
        "form": {"course": request.GET.get("fan", "")},  # fan kartasidagi «Yozilish» fanni oldindan tanlaydi
    }
    context.update(extra)
    return render(request, "site/landing.html", context, status=400 if context.get("errors") else 200)


@require_safe
def landing(request):
    if request.user.is_authenticated:
        return redirect("dashboard_home")
    return _page(request)


@require_POST
def apply(request):
    done = redirect(reverse("site_landing") + "?yuborildi=1#yozilish")
    if request.POST.get("website"):  # yashirin maydonni faqat botlar to'ldiradi
        return done
    name = " ".join(request.POST.get("full_name", "").split())[:150]
    raw_phone = request.POST.get("phone", "").strip()[:30]
    course_id = request.POST.get("course", "")
    number = normalize_phone(raw_phone)
    errors = []
    if len(name) < 3:
        errors.append("Ism va familiyangizni yozing.")
    if not number:
        errors.append("Telefon raqamini to'liq yozing, masalan +998 90 123 45 67.")
    if errors:
        return _page(request, errors=errors, form={"full_name": name, "phone": raw_phone, "course": course_id})
    phone = "+" + number
    course = Course.objects.filter(pk=course_id, is_active=True).first() if course_id.isdigit() else None
    # Tugma ikki marta bosilsa yoki sahifa qayta yuborilsa, bir kunda ikkinchi lid yaratilmaydi
    recent = Lead.objects.filter(phone=phone, course=course, full_name__iexact=name,
                                 created_at__gte=timezone.now() - timedelta(days=1))
    if not recent.exists():
        Lead.objects.create(full_name=name, phone=phone, course=course, source=Lead.Source.WEBSITE)
    return done
