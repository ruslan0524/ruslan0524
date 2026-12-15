"""Guruh jadvalidan rejalashtirilgan dars sanalari."""

import calendar
from datetime import date

from core.attendance_rules import DAY_CODES, parse_schedule


def _as_date(value):
    if value in (None, ""):
        return None
    return date.fromisoformat(value) if isinstance(value, str) else value


def schedule_weekdays(schedule: str):
    """'Du-Chor-Ju 18:00' -> ({0, 2, 4}, '18:00'). Kunlar yoki vaqt topilmasa — bo'sh."""
    days, time_str = parse_schedule(schedule)
    return {i for i, code in enumerate(DAY_CODES) if code in days}, time_str


def schedule_problem(schedule: str):
    """Jadval o'qilmasa — tushunarli sabab, aks holda None."""
    weekdays, time_str = schedule_weekdays(schedule)
    if not time_str:
        return "Dars vaqti yozilmagan (masalan: «Du-Chor-Ju 18:00»)."
    if not weekdays:
        return "Dars kunlari tanilmadi (masalan: «Du-Chor-Ju 18:00» yoki «Seshanba, Payshanba 10:00»)."
    return None


def planned_lesson_dates(group, month):
    """O'sha oydagi rejalashtirilgan dars sanalari (guruh boshlanishi va tugashi hisobga olinadi)."""
    weekdays, _ = schedule_weekdays(group.schedule)
    if not weekdays:
        return []
    start, end = _as_date(group.start_date), _as_date(group.end_date)
    last = calendar.monthrange(month.year, month.month)[1]
    out = []
    for day_no in range(1, last + 1):
        day = date(month.year, month.month, day_no)
        if day.weekday() in weekdays and (start is None or day >= start) and (end is None or day <= end):
            out.append(day)
    return out


def first_month_lessons(group, billing_start):
    """Birinchi oy: (to'liq oydagi jadval bo'yicha darslar, hisob boshlangan kundan keyin o'tiladigan darslar).

    Jami — guruh boshlanish/tugash sanasidan qat'i nazar to'liq oy (oy o'rtasida ochilgan guruhda ham narx
    to'liq oyga nisbatan bo'linadi). To'lanadigan — hisob boshlangan kundan va guruh ishlagan kunlardagi darslar.
    """
    billing_start = _as_date(billing_start)
    weekdays, _ = schedule_weekdays(group.schedule)
    month = billing_start.replace(day=1)
    last = calendar.monthrange(month.year, month.month)[1]
    total = sum(1 for d in range(1, last + 1) if date(month.year, month.month, d).weekday() in weekdays)
    billed = sum(1 for d in planned_lesson_dates(group, month) if d >= billing_start)
    return total, billed
