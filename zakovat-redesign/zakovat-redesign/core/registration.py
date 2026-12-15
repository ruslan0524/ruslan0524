"""Ro'yxatdan o'tish: kunlik kod, so'rov, admin tasdiqlashi (approval gate)."""

import secrets

from django.db import transaction
from django.utils import timezone

from .dashboard_forms import check_groups
from .models import DailyCode, Enrollment, Group, RegistrationRequest, Student, User
from .students_service import enroll
from .names import normalize_username
from .phones import find_student_by_phone, find_student_by_phone_and_name


def _new_code() -> str:
    return f"{secrets.randbelow(900000) + 100000}"


def today_code(create: bool = True):
    today = timezone.localdate()
    obj = DailyCode.objects.filter(valid_on=today).first()
    if obj is None and create:
        obj = DailyCode.objects.create(valid_on=today, code=_new_code())
    return obj


def regenerate_today_code():
    obj, _ = DailyCode.objects.update_or_create(valid_on=timezone.localdate(), defaults={"code": _new_code()})
    return obj


def code_is_valid(text: str) -> bool:
    """Faqat bugungi kod amal qiladi. Eski kunlarning kodlari ishlamaydi."""
    obj = today_code(create=False)
    return bool(obj) and secrets.compare_digest(obj.code, (text or "").strip())


def create_request(telegram_id, full_name, phone, parent_phone="", group_ids=()):
    req = RegistrationRequest.objects.create(
        telegram_id=telegram_id, full_name=full_name.strip()[:150], phone=phone,
        parent_phone=parent_phone or "",
    )
    if group_ids:
        req.groups.set(Group.objects.filter(id__in=list(group_ids), is_active=True))
    return req


def request_summary(req) -> str:
    """Admin uchun so'rov xulosasi (bot xabari)."""
    groups = ", ".join(f"{g.course.name} · {g.name}" for g in req.groups.select_related("course"))
    return (
        f"🆕 Yangi o'quvchi so'rovi #{req.id}\n"
        f"👤 {req.full_name}\n"
        f"📞 {req.phone}\n"
        f"👨‍👩‍👧 Ota-ona: {req.parent_phone or '—'}\n"
        f"📚 {groups or '—'}"
    )


def admin_telegram_ids():
    return list(User.objects.filter(role=User.Role.ADMIN, telegram_id__isnull=False)
                .values_list("telegram_id", flat=True))


def name_match_count(full_name) -> int:
    key = normalize_username(full_name or "")
    if not key:
        return 0
    return sum(1 for s in Student.objects.all() if normalize_username(s.full_name) == key)


def find_student_by_name(full_name):
    """Ism bo'yicha FAQAT bitta mos profil bo'lsa qaytaradi. Ikkita yoki undan ko'p bo'lsa — None (xavfli birlashtirmaslik)."""
    key = normalize_username(full_name or "")
    if not key:
        return None
    matches = [s for s in Student.objects.all().order_by("id") if normalize_username(s.full_name) == key]
    return matches[0] if len(matches) == 1 else None


def link_existing_student(student, telegram_id) -> bool:
    """Mavjud o'quvchi profiliga Telegram ID bog'laydi. Boshqa akkauntga bog'langan bo'lsa — False."""
    if student.telegram_id and student.telegram_id != telegram_id:
        return False
    if Student.objects.filter(telegram_id=telegram_id).exclude(pk=student.pk).exists():
        return False
    if student.telegram_id != telegram_id:
        student.telegram_id = telegram_id
        student.save(update_fields=["telegram_id"])
    return True


@transaction.atomic
def approve(request_obj, reviewer, extra_group=None):
    """Tasdiqlash: so'rovda tanlangan guruhlarga yoziladi.

    Telefon raqami bazada bor bo'lsa, yangi profil ochilmaydi: mavjud profilga Telegram ID bog'lanadi.
    extra_group — admin qo'shimcha guruh biriktirsa (ixtiyoriy). Qaytaradi: (student | None, xato | None).
    """
    req = RegistrationRequest.objects.select_for_update().get(pk=request_obj.pk)
    if req.status != RegistrationRequest.Status.PENDING:
        return None, "Bu so'rov allaqachon ko'rib chiqilgan."
    if Student.objects.filter(telegram_id=req.telegram_id).exists():
        return None, "Bu Telegram akkaunt allaqachon boshqa o'quvchiga bog'langan."
    groups = list(req.groups.select_related("course").all())
    if extra_group is not None and extra_group not in groups:
        groups.append(extra_group)
    if not groups:
        return None, "So'rovda guruh tanlanmagan. Qo'shimcha guruh tanlang."

    existing = find_student_by_phone_and_name(req.phone, req.full_name)
    if existing is None:
        by_name = find_student_by_name(req.full_name)
        if by_name is not None and by_name.telegram_id is None:
            existing = by_name
    if existing is None and name_match_count(req.full_name) > 1:
        return None, "Bir xil F.I.Sh. bilan bir nechta profil bor. Ularni tekshirib birlashtiring, so'ng qayta tasdiqlang."
    if existing is not None:
        if existing.telegram_id and existing.telegram_id != req.telegram_id:
            return None, "Bu telefon raqami boshqa Telegram akkauntga bog'langan."
        groups = [g for g in groups if not Enrollment.objects.filter(
            student=existing, group=g, status=Enrollment.Status.ACTIVE).exists()]
        if not groups:
            return None, "Bu o'quvchi tanlangan guruhlarning hammasiga allaqachon yozilgan."
    errors = check_groups(groups)
    if errors:
        return None, errors[0]

    if existing is not None:
        student = existing
        if student.telegram_id != req.telegram_id:
            student.telegram_id = req.telegram_id
            student.save(update_fields=["telegram_id"])
    else:
        student = Student.objects.create(full_name=req.full_name, phone=req.phone, parent_phone=req.parent_phone,
                                         telegram_id=req.telegram_id)
    for g in groups:
        enroll(student, g, source="registration", user=reviewer)  # hisob tasdiqlangan kundan
    req.status = RegistrationRequest.Status.APPROVED
    req.reviewed_at = timezone.now()
    req.reviewed_by = reviewer
    req.student = student
    req.save(update_fields=["status", "reviewed_at", "reviewed_by", "student"])
    names = ", ".join(f"{g.course.name} · {g.name}" for g in groups)
    _notify(req.telegram_id, f"✅ Ro'yxatdan o'tish tasdiqlandi, {student.full_name}.\n📚 {names}\n/menu yozing.")
    return student, None


def reject(request_obj, reviewer):
    req = RegistrationRequest.objects.get(pk=request_obj.pk)
    if req.status != RegistrationRequest.Status.PENDING:
        return False
    req.status = RegistrationRequest.Status.REJECTED
    req.reviewed_at = timezone.now()
    req.reviewed_by = reviewer
    req.save(update_fields=["status", "reviewed_at", "reviewed_by"])
    _notify(req.telegram_id, "❌ Ro'yxatdan o'tish so'rovingiz rad etildi. Savollar uchun administratorga murojaat qiling.")
    return True


def _notify(chat_id, text):
    from .notifications import enqueue_telegram
    try:
        enqueue_telegram(chat_id, text)
    except Exception:  # xabar yuborilmasa ham tasdiqlash saqlanadi
        pass
