"""Telefon raqami bo'yicha o'quvchini topish (dublikat profillarning oldini olish uchun)."""


def phone_key(raw) -> str:
    """Raqamning oxirgi 9 ta raqami: +998, 998, 0 va bo'shliqlardan qat'i nazar bir xil kalit."""
    digits = "".join(ch for ch in (raw or "") if ch.isdigit())
    return digits[-9:] if len(digits) >= 9 else ""


def find_student_by_phone(raw, exclude_id=None):
    from .models import Student
    key = phone_key(raw)
    if not key:
        return None
    for student in Student.objects.filter(phone__contains=key).order_by("id"):
        if student.id != exclude_id and phone_key(student.phone) == key:
            return student
    return None


def canonical_phone(raw) -> str:
    """Yagona ko'rinish: +998XXXXXXXXX. Yaroqsiz bo'lsa — asl matn (bo'shliqsiz)."""
    digits = "".join(ch for ch in (raw or "") if ch.isdigit())
    if len(digits) == 9:
        digits = "998" + digits
    if 11 <= len(digits) <= 15:
        return "+" + digits
    return (raw or "").strip()


def find_student_by_phone_and_name(raw, full_name, exclude_id=None):
    """Telefon ham, F.I.Sh. ham mos keladigan profil. Faqat telefon mos kelsa — oila a'zosi bo'lishi mumkin, qaytarmaydi."""
    from .models import Student
    from .names import normalize_username
    key = phone_key(raw)
    name_key = normalize_username(full_name or "")
    if not key or not name_key:
        return None
    for student in Student.objects.filter(phone__contains=key).order_by("id"):
        if student.id != exclude_id and phone_key(student.phone) == key \
                and normalize_username(student.full_name) == name_key:
            return student
    return None


def digits(raw) -> str:
    return "".join(ch for ch in (raw or "") if ch.isdigit())


def student_matches_query(student, query) -> bool:
    """Qidiruv: F.I.Sh. (apostrof, lotin/kirill, so'z tartibi farqisiz) yoki telefon bo'yicha (kamida 3 raqam)."""
    from .student_search import student_matches
    return student_matches(student, query, ("phone", "parent_phone"))
