"""Markazni tanishtiruvchi ochiq sahifa (/) va «Kursga yozilish» arizasi (CRM'dagi «Lidlar»ga tushadi).

Sahifada faqat fan nomlari, tavsif va oylik narx ko'rinadi: o'quvchi, ustoz va moliya ma'lumotlari chiqmaydi.
Tizimga kirgan xodim "/" ni ochsa, avvalgidek panelga o'tadi.
"""
import re
from datetime import timedelta
from functools import lru_cache
from pathlib import Path

from django.conf import settings
from django.templatetags.static import static
from django.db.models import Count, Max, Min, Q
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST, require_safe

from .models import Course, Enrollment, Group, Lead, Student, User
from .sms import normalize_phone


def _money(value) -> str:
    return f"{value:,.0f}".replace(",", " ")


# Fan nomidagi kalit so'z -> ikonka (templates/site/landing.html dagi <symbol id="i-...">).
ICONS = (("til", "chat"), ("matem", "math"), ("arifm", "math"), ("fizik", "atom"), ("kimyo", "flask"),
         ("biolog", "leaf"), ("tarix", "clock"), ("huquq", "scale"), ("informat", "code"), ("dastur", "code"))


def _icon(name) -> str:
    low = name.lower()
    return next((icon for key, icon in ICONS if key in low), "book")


# Fan nomi -> kartadagi animatsiya va rang (static/core/reels.js dagi ART kalitlari)
ARTS = (("ingliz", "english", "#e8503a"), ("nemis", "german", "#1b1d33"), ("ona tili", "uzbek", "#f3b52f"), ("matem", "math", "#2340c8"),
        ("fizik", "physics", "#f58fb0"), ("kimyo", "chemistry", "#0c8f9e"), ("biolog", "biology", "#7a44c9"))
REELS_DIR = Path(__file__).resolve().parent / "static" / "core" / "reels"


def _art(name):
    low = name.lower()
    return next(((art, color) for key, art, color in ARTS if key in low), ("star", "#3a4a8c"))


def _slug(text) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower().replace("'", "").replace("ʻ", "").replace("’", "")).strip("-")


@lru_cache(maxsize=1)
def _videos():
    """reels/ papkasidagi videolar: {"matematika": ("core/reels/matematika.mp4", poster yoki "")}. Yangi video deploy bilan keladi."""
    out = {}
    for f in sorted(REELS_DIR.glob("*.mp4")):
        poster = f.with_suffix(".webp")
        out[f.stem] = (f"core/reels/{f.name}", f"core/reels/{poster.name}" if poster.exists() else "")
    return out


def reels(listed):
    """Aylanma kartalar: har fan uchun bitta; videosi bo'lsa video, bo'lmasa animatsiya. Fanga tegishli bo'lmagan videolar oxirida."""
    left, cards = dict(_videos()), []
    for c in listed:
        art, color = _art(c["name"])
        key = next((k for k in left if _slug(k).startswith(_slug(c["name"]))), None)
        video, poster = left.pop(key) if key else ("", "")
        cards.append({"title": c["name"], "course": c["id"], "art": art, "color": color, "video": static(video) if video else "", "poster": static(poster) if poster else ""})
    for key, (video, poster) in left.items():
        cards.append({"title": key.replace("-", " ").replace("_", " ").capitalize(), "course": "", "art": "star", "color": "#2340c8", "video": static(video), "poster": static(poster) if poster else ""})
    return cards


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
    """Faol guruhi bor faol fanlar. Narx — shu guruhlardagi eng kichik oylik narx (har xil bo'lsa «dan»).
    Eng ko'p faol o'quvchisi bor fan birinchi turadi va «Ommabop» bo'ladi.
    Guruhsiz fanlar (masalan, oldindan kiritilgan ro'yxatdagi, lekin o'tilmaydiganlari) ko'rsatilmaydi."""
    priced = Q(groups__is_active=True, groups__price__gt=0)
    rows = (Course.objects.filter(is_active=True, groups__is_active=True)
            .annotate(low=Min("groups__price", filter=priced), high=Max("groups__price", filter=priced))
            .order_by("name", "id"))
    times = {}
    for course_id, schedule in Group.objects.filter(is_active=True).values_list("course_id", "schedule"):
        times.setdefault(course_id, []).append(schedule)
    pupils = dict(Enrollment.objects.filter(status=Enrollment.Status.ACTIVE, group__is_active=True)
                  .values_list("group__course_id").annotate(n=Count("student_id", distinct=True)))
    out = []
    for c in rows:
        schedule = schedule_rows(times.get(c.id, []))
        out.append({
            "id": c.id, "name": c.name, "icon": _icon(c.name), "color": _art(c.name)[1],
            "price": "" if c.low is None else _money(c.low), "price_from": c.low != c.high,
            "times": schedule,
            "groups": len(times.get(c.id, [])), "pupils": pupils.get(c.id, 0), "featured": False,
        })
    out.sort(key=lambda item: (-item["pupils"], item["name"]))
    if out:
        out[0]["featured"] = True
    return out


def stats(listed):
    """Sahifadagi raqamlar bazadan: faqat umumiy sonlar, shaxsiy ma'lumot yo'q."""
    students = Student.objects.filter(status=Student.Status.ACTIVE).count()
    groups = Group.objects.filter(is_active=True, course__is_active=True)
    weekly = 0
    for schedule in groups.values_list("schedule", flat=True):
        parsed = _parse_schedule(schedule)
        weekly += len(parsed[0]) if parsed else 0
    return {
        "students": f"{students // 10 * 10}+" if students >= 10 else "",
        "subjects": len(listed), "weekly": weekly, "groups": groups.count(),
        "teachers": User.objects.filter(is_active=True, teaching_groups__in=groups).distinct().count(),
    }


def _page(request, **extra):
    listed = courses()
    context = {
        "courses": listed, "stats": stats(listed), "reels": reels(listed),
        "address": settings.SITE_ADDRESS, "landmark": settings.SITE_LANDMARK, "map_url": settings.SITE_MAP_URL,
        "phone": settings.SITE_PHONE, "phone_label": _phone_label(settings.SITE_PHONE), "telegram": settings.SITE_TELEGRAM, "instagram": settings.SITE_INSTAGRAM,
        "sent": request.GET.get("yuborildi") == "1",
        "form": {"course": request.GET.get("fan", "")},  # fan kartasidagi «Yozilish» fanni oldindan tanlaydi
    }
    context.update(extra)
    # JavaScript'siz ham ishlashi uchun: fan tanlangan, xato yoki muvaffaqiyat bo'lsa ariza oynasi ochiq keladi
    context["open_form"] = bool(context["sent"] or context.get("errors") or context["form"].get("course"))
    return render(request, "site/landing.html", context, status=400 if context.get("errors") else 200)


@require_safe
def landing(request):
    if request.user.is_authenticated:
        return redirect("dashboard_home")
    return _page(request)


@require_POST
def apply(request):
    wants_json = "application/json" in request.headers.get("Accept", "")
    done = JsonResponse({"ok": True}) if wants_json else redirect(reverse("site_landing") + "?yuborildi=1")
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
        if wants_json:
            return JsonResponse({"ok": False, "errors": errors}, status=400)
        return _page(request, errors=errors, form={"full_name": name, "phone": raw_phone, "course": course_id})
    phone = "+" + number
    course = Course.objects.filter(pk=course_id, is_active=True).first() if course_id.isdigit() else None
    # Tugma ikki marta bosilsa yoki sahifa qayta yuborilsa, bir kunda ikkinchi lid yaratilmaydi
    recent = Lead.objects.filter(phone=phone, course=course, full_name__iexact=name,
                                 created_at__gte=timezone.now() - timedelta(days=1))
    if not recent.exists():
        Lead.objects.create(full_name=name, phone=phone, course=course, source=Lead.Source.WEBSITE)
    return done
