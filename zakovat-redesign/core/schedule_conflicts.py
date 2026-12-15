"""Dars jadvali to'qnashuvi: bir ustoz yoki bir xona bir vaqtda ikki guruhga band bo'lmasin."""
from datetime import datetime, timedelta

from .attendance_rules import DAY_CODES, parse_schedule

DEFAULT_MINUTES = 90


def _interval(time_str: str, minutes: int):
    """'18:00', 90 -> (1080, 1170) daqiqa hisobida."""
    try:
        t = datetime.strptime(time_str, "%H:%M")
    except ValueError:
        return None
    start = t.hour * 60 + t.minute
    return start, start + max(int(minutes or DEFAULT_MINUTES), 1)


def _dates_overlap(a_start, a_end, b_start, b_end) -> bool:
    if a_end and b_start and a_end < b_start:
        return False
    if b_end and a_start and b_end < a_start:
        return False
    return True


def slots_overlap(schedule_a, minutes_a, schedule_b, minutes_b):
    """Ikki jadval bir kunda bir vaqtda kesishsa — kesishgan kunlar ro'yxati (bo'sh bo'lsa to'qnashmaydi)."""
    days_a, time_a = parse_schedule(schedule_a)
    days_b, time_b = parse_schedule(schedule_b)
    common = days_a & days_b
    ia, ib = _interval(time_a, minutes_a), _interval(time_b, minutes_b)
    if not common or not ia or not ib or ia[0] >= ib[1] or ib[0] >= ia[1]:
        return []
    return [code for code in DAY_CODES if code in common]


def find_conflicts(*, schedule, minutes, teacher_id, room="", start_date=None, end_date=None, exclude_pk=None):
    """Mavjud faol guruhlar bilan to'qnashuvlar matnlari: ustoz va xona bo'yicha."""
    from .models import Group
    problems = []
    others = Group.objects.filter(is_active=True).select_related("course", "teacher")
    if exclude_pk:
        others = others.exclude(pk=exclude_pk)
    room_key = (room or "").strip().lower()
    for g in others:
        same_teacher = g.teacher_id == teacher_id
        same_room = bool(room_key) and (g.room or "").strip().lower() == room_key
        if not (same_teacher or same_room):
            continue
        if not _dates_overlap(start_date, end_date, g.start_date, g.end_date):
            continue
        if not slots_overlap(schedule, minutes, g.schedule, g.lesson_minutes):
            continue
        what = "Ustoz" if same_teacher else f"«{room}» xonasi"
        if same_teacher and same_room:
            what = f"Ustoz va «{room}» xonasi"
        problems.append(f"{what} shu vaqtda band: «{g.course.name} · {g.name}» ({g.schedule}).")
    return problems


def end_time(time_str: str, minutes: int) -> str:
    """'18:00', 90 -> '19:30' (jadvalda ko'rsatish uchun)."""
    try:
        return (datetime.strptime(time_str, "%H:%M") + timedelta(minutes=int(minutes or DEFAULT_MINUTES))).strftime("%H:%M")
    except ValueError:
        return ""
