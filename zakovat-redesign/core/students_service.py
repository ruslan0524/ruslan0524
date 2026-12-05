"""Talaba yaratishning yagona yo'li.

Qoida: telefon ham, F.I.Sh. ham mos kelsa — mavjud profil. Faqat ism yagona mos kelsa — o'sha profil.
Faqat telefon mos kelib, ism boshqa bo'lsa — oila a'zosi, yangi profil ochiladi.
"""

from .models import Enrollment, Student
from .names import normalize_username
from .phones import canonical_phone, find_student_by_phone_and_name


def get_or_attach_student(full_name, phone, parent_phone=""):
    """Qaytaradi: (student | None, yangi_yaratildimi, xato | None)."""
    name = " ".join((full_name or "").split())[:150]
    phone = canonical_phone(phone)
    key = normalize_username(name)
    exact = find_student_by_phone_and_name(phone, name) if phone else None
    matches = [s for s in Student.objects.all() if key and normalize_username(s.full_name) == key]
    if exact is None and len(matches) > 1:
        return None, False, f"Bu F.I.Sh. bilan {len(matches)} ta profil bor. Avval ularni birlashtiring."
    existing = exact or (matches[0] if len(matches) == 1 else None)
    if existing is not None:
        if not existing.phone and phone:
            existing.phone = phone
            existing.save(update_fields=["phone"])
        return existing, False, None
    student = Student.objects.create(full_name=name, phone=phone, parent_phone=parent_phone or "")
    return student, True, None


def enroll(student, group, joined_on=None, discount=None, *, source="panel", user=None):
    """Talabani guruhga yozadi yoki chiqqan yozilishni qayta faollashtiradi (core.billing.services.enroll).

    joined_on — hisob boshlanish sanasi; berilmasa bugun (importda — oyning 1-kuni).
    Qaytaradi: (enrollment, o'zgardimi). Faol yozilish o'zgarmaydi (False).
    """
    from .billing.services import enroll as billing_enroll
    return billing_enroll(student, group, source=source, billing_start=joined_on, discount=discount or None,
                          user=user)


def attach_groups(student, groups, discount=None, joined_on=None, *, source="panel", user=None):
    """Talabani guruhlarga yozadi; faol yozilganlarini o'tkazib yuboradi. Qaytaradi: qo'shilganlar ro'yxati."""
    added = []
    for group in groups:
        _, changed = enroll(student, group, joined_on=joined_on, discount=discount, source=source, user=user)
        if changed:
            added.append(group)
    return added
