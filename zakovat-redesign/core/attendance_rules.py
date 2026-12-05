"""Davomat qoidalari: dars kuni va vaqtida ochiladi, ustoz bir marta yuboradi.

- Ustoz: faqat bugungi dars kuni, dars boshlanishidan 15 daqiqa oldin dan 3 soat ichida.
- Ustoz yuborgach (attendance_submitted_at), faqat admin tahrirlaydi.
- Admin va moliya xodimi: istalgan vaqtda tahrirlaydi (xatolarni tuzatish uchun).
"""

import re
from datetime import datetime, time, timedelta

from django.utils import timezone

DAY_CODES = ["du", "se", "chor", "pay", "ju", "sha", "yak"]  # Monday = 0
DAY_LABEL = ["Du", "Se", "Chor", "Pay", "Ju", "Sha", "Yak"]
OPEN_BEFORE = timedelta(minutes=15)
OPEN_AFTER = timedelta(minutes=180)


# Kun kodlari va ularning to'liq nomlari. Foydalanuvchi qisqa (Se) yoki to'liq (Seshanba) yozishi mumkin.
DAY_PREFIXES = [("du", "du"), ("se", "se"), ("chor", "chor"), ("pay", "pay"), ("ju", "ju"), ("sha", "sha"), ("yak", "yak")]
DAY_FULL = ["Dushanba", "Seshanba", "Chorshanba", "Payshanba", "Juma", "Shanba", "Yakshanba"]


def day_code(token: str):
    """'Seshanba' -> 'se', 'Shanba' -> 'sha', 'Pay' -> 'pay'. Tanilmasa None."""
    text = (token or "").lower().strip()
    for prefix, code in DAY_PREFIXES:
        if text.startswith(prefix):
            return code
    return None


def parse_schedule(schedule: str):
    """'Se-Pay-Sha 18:00' yoki 'Seshanba, Payshanba, Shanba 18:00' -> ({'se','pay','sha'}, '18:00').

    Vaqt topilmasa ((), ""). Barcha sahifalar (jadval, davomat, bot) shu funksiyadan foydalanadi.
    """
    match = re.search(r"(\d{1,2}:\d{2})", schedule or "")
    if not match:
        return set(), ""
    days = set()
    for token in re.split(r"[\s,\-/]+", schedule[:match.start()]):
        code = day_code(token)
        if code:
            days.add(code)
    return days, match.group(1)


def schedule_days_full(schedule: str) -> str:
    """Dars kunlari to'liq nomda, hafta tartibida: 'Seshanba, Payshanba, Shanba'."""
    days, _ = parse_schedule(schedule)
    names = [DAY_FULL[i] for i, code in enumerate(DAY_CODES) if code in days]
    return ", ".join(names) if names else "—"


def _now():
    return timezone.now()


def local_now():
    return timezone.localtime(_now())


def local_today():
    return local_now().date()


def _today_override(group, day):
    """Bugungi dars bekor qilingan ('cancelled', ko'chirilgan sana) yoki ko'chirilgan dars ('makeup', None)."""
    from core.models import Lesson
    row = (Lesson.objects.filter(group=group, date=day).values("status", "makeup_for_id", "makeup__date").first())
    if not row:
        return None, None
    if row["status"] == Lesson.Status.CANCELLED:
        return "cancelled", row["makeup__date"]
    return ("makeup", None) if row["makeup_for_id"] else (None, None)


def schedule_state(group):
    """Guruhning bugungi holati: open | upcoming | closed | no_time, va matn.

    Bekor qilingan dars kuni — yopiq; boshqa kunga ko'chirilgan dars kuni — jadvaldagi vaqtda ochiladi.
    """
    now = local_now()
    days, time_str = parse_schedule(group.schedule)
    if not time_str:
        return {"state": "no_time", "text": "Dars vaqti jadvalda yozilmagan.", "open_at": None}

    try:
        lesson_time = datetime.strptime(time_str, "%H:%M").time()
    except ValueError:  # masalan «24:00» — sahifa qulamasin, jadvalni tuzatish so'raladi
        return {"state": "no_time", "text": "Dars vaqti noto'g'ri yozilgan (masalan: 18:00).", "open_at": None}
    prefix = "Bugun dars yo'q."
    override, moved_to = _today_override(group, now.date())
    if override == "cancelled":
        moved = f" Ko'chirildi: {moved_to:%d.%m.%Y} {time_str}." if moved_to else ""
        return {"state": "closed", "text": f"Bugungi dars bekor qilingan.{moved}", "open_at": None}
    if override == "makeup" or DAY_CODES[now.weekday()] in days:
        start = timezone.make_aware(datetime.combine(now.date(), lesson_time))
        opens = start - OPEN_BEFORE
        closes = timezone.make_aware(datetime.combine(now.date(), time(23, 59, 59)))  # kun oxirigacha
        if now < opens:
            return {"state": "upcoming", "text": f"Bugun {time_str} da dars. Davomat {opens:%H:%M} dan ochiladi.",
                    "open_at": opens}
        if now <= closes:
            return {"state": "open", "text": f"Dars vaqti {time_str}. Davomat kun oxirigacha ochiq.", "open_at": opens}
        prefix = "Bugungi dars vaqti tugagan."

    for offset in range(1, 8):
        day = now.date() + timedelta(days=offset)
        if DAY_CODES[day.weekday()] in days:
            return {"state": "closed",
                    "text": f"{prefix} Keyingi dars: {DAY_LABEL[day.weekday()]} {time_str}.", "open_at": None}
    return {"state": "closed", "text": f"{prefix} Dars jadvali noto'g'ri.", "open_at": None}


def teacher_can_mark(group, lesson) -> bool:
    if lesson is not None and lesson.attendance_submitted_at:
        return False
    return schedule_state(group)["state"] == "open"
