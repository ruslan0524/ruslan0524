"""Telegram bot uchun ma'lumot so'rovlari. Barcha matnlar shu yerda tayyorlanadi.

Bu modul Django ORM bilan ishlaydi, aiogram'ga bog'liq emas, shuning uchun testlanadi.
"""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db.models import Q, Sum
from django.utils import timezone

from .models import Attendance, Enrollment, Group, Lesson, Payment, Student, User

ZERO = Decimal("0")
STATUS_ORDER = [
    Attendance.Status.PRESENT,
    Attendance.Status.ABSENT,
    Attendance.Status.LATE,
    Attendance.Status.EXCUSED,
]
STATUS_LABEL = {
    Attendance.Status.PRESENT: "✅ Keldi",
    Attendance.Status.ABSENT: "❌ Kelmadi",
    Attendance.Status.LATE: "⏰ Kechikdi",
    Attendance.Status.EXCUSED: "📝 Sababli",
}
MAX_ROWS = 40


def money(value) -> str:
    return f"{value:,.0f}".replace(",", " ") + " so'm"


def balance_text(balance) -> str:
    if balance > 0:
        return f"Kutilayotgan to'lov: {money(balance)}"
    if balance < 0:
        return f"Ortiqcha: {money(-balance)}"
    return "To'liq to'langan"


def enrollment_status_text(e) -> str:
    """Guruh bo'yicha holat. «Qarz» faqat muddati o'tgan oylardan (ledger). Kurs bo'yicha butun summa qarz emas."""
    acc = e.account
    if acc.debt > 0:
        return f"Kutilayotgan to'lov: {money(acc.debt)}"
    if acc.unallocated > 0:
        return f"Ortiqcha: {money(acc.unallocated)}"
    if acc.balance < 0:
        return f"Oldindan to'langan: {money(-acc.balance)}"
    return "To'liq to'langan"


def teacher_name(user) -> str:
    return user.get_full_name() or user.username


# ---------- Rol va ruxsat ----------

def role_of(telegram_id):
    """admin | finance | teacher | student | parent | None"""
    user = User.objects.filter(telegram_id=telegram_id).first()
    if user is not None:
        if user.is_superuser or user.role == User.Role.ADMIN:
            return "admin"
        if user.role == User.Role.FINANCE:
            return "finance"
        if user.role == User.Role.TEACHER:
            return "teacher"
    if Student.objects.filter(telegram_id=telegram_id).exists():
        return "student"
    if Student.objects.filter(parent_telegram_id=telegram_id).exists():
        return "parent"
    return None


def is_money_role(role) -> bool:
    return role in ("admin", "finance")


def can_access_group(telegram_id, group_id) -> bool:
    role = role_of(telegram_id)
    if is_money_role(role):
        return True
    if role == "teacher":
        return Group.objects.filter(id=group_id, teacher__telegram_id=telegram_id).exists()
    return False


def my_students(telegram_id):
    return list(
        Student.objects.filter(Q(telegram_id=telegram_id) | Q(parent_telegram_id=telegram_id))
        .distinct().order_by("full_name")
    )


# ---------- Talaba ----------

def active_enrollments(student):
    return list(
        Enrollment.objects.filter(student=student, status=Enrollment.Status.ACTIVE)
        .select_related("group__course", "group__teacher")
        .order_by("group__course__name", "group__name")
    )


def attendance_stats(enrollments):
    present = total = 0
    for e in enrollments:
        for a in e.attendances.all():
            total += 1
            if a.status in (Attendance.Status.PRESENT, Attendance.Status.LATE):
                present += 1
    return present, total


def student_text(student, show_finance: bool) -> str:
    enrollments = active_enrollments(student)
    lines = [f"👤 {student.full_name}", f"📞 {student.phone}"]
    if student.parent_phone:
        lines.append(f"👪 Ota-ona: {student.parent_phone}")
    if student.is_archived:
        lines.append(f"🗄 Arxivda: {student.archived_at:%d.%m.%Y} — {student.archive_reason}")
        if student.debt > 0:
            lines.append(f"⚠️ Kutilayotgan to'lov: {money(student.debt)}")
    lines.append("")
    if not enrollments:
        lines.append("Faol fanlar yo'q.")
    for e in enrollments:
        lines.append(f"📚 {e.group.course.name} · {e.group.name} ({e.group.schedule})")
        lines.append(f"    👨‍🏫 {teacher_name(e.group.teacher)}")
        if show_finance:
            lines.append(f"    💰 {enrollment_status_text(e)}")
    present, total = attendance_stats(enrollments)
    percent = round(present * 100 / total) if total else 0
    lines.append("")
    lines.append(f"✅ Davomat: {percent}% ({present}/{total})")
    return "\n".join(lines)


def search_rows(query: str, limit: int = 25):
    from .student_search import find_students
    return [(st.id, st.full_name) for st in find_students(
        Student.objects.order_by("full_name").only("id", "full_name"), query, limit=limit, phone_fields=())]


def active_student_rows(limit: int = 25):
    return list(
        Student.objects.filter(enrollments__status=Enrollment.Status.ACTIVE)
        .distinct().order_by("full_name").values_list("id", "full_name")[:limit]
    )


def get_student(student_id):
    return Student.objects.filter(id=student_id).first()


# ---------- Talabani tahrirlash (faqat admin) ----------

EDIT_FIELDS = {
    "name": ("full_name", "Ism"),
    "phone": ("phone", "Telefon"),
    "parent": ("parent_phone", "Ota-ona telefoni"),
}
# «Chiqib ketgan» holati faqat arxivlash orqali qo'yiladi, chunki u yozilishlarni ham yopadi
STUDENT_STATUS_LABEL = {
    Student.Status.ACTIVE: "Faol",
    Student.Status.PAUSED: "To'xtatilgan",
}


def format_phone(raw: str):
    """Foydalanuvchi yozgan raqamni +998XXXXXXXXX ko'rinishiga keltiradi. Yaroqsiz bo'lsa None."""
    digits = "".join(ch for ch in raw if ch.isdigit())
    if len(digits) == 9:
        digits = "998" + digits
    if not 11 <= len(digits) <= 15:
        return None
    return "+" + digits


def current_value(student, key: str) -> str:
    return getattr(student, EDIT_FIELDS[key][0]) or "-"


def update_student_field(student_id, key: str, raw_value: str):
    """Talabaning ismi yoki telefonini o'zgartiradi. Qaytaradi: (muvaffaqiyat, xabar)."""
    student = Student.objects.filter(id=student_id).first()
    if student is None or key not in EDIT_FIELDS:
        return False, "Talaba topilmadi."
    field, label = EDIT_FIELDS[key]
    value = " ".join(raw_value.split())
    if key == "name":
        if not 2 <= len(value) <= 150:
            return False, "Ism 2 dan 150 gacha belgidan iborat bo'lsin. Qayta yozing."
    elif key == "parent" and value in ("-", "0"):
        value = ""  # ota-ona raqamini o'chirish
    else:
        formatted = format_phone(value)
        if formatted is None:
            return False, "Raqam noto'g'ri. Masalan: +998901234567. Qayta yozing."
        value = formatted
    setattr(student, field, value)
    student.save(update_fields=[field])
    return True, f"✅ {label} saqlandi."


def set_student_status(student_id, status: str):
    student = Student.objects.filter(id=student_id).first()
    if student is None or status not in STUDENT_STATUS_LABEL or student.is_archived:
        return False
    student.status = status
    student.save(update_fields=["status"])
    return True


# ---------- Arxivlash va to'lovni bekor qilish (faqat admin) ----------

def _staff(telegram_id):
    return User.objects.filter(telegram_id=telegram_id).first()


def archive_prompt(student_id):
    """Arxivlashdan oldin so'raladigan matn (qarzi bo'lsa ogohlantiradi). Talaba yo'q/arxivda bo'lsa None."""
    student = get_student(student_id)
    if student is None or student.is_archived:
        return None
    text = f"🗄 {student.full_name} arxivlanadi."
    debt = student.debt
    if debt > 0:
        text += f"\n⚠️ Qarzi bor: {money(debt)}. Qarz arxivdan keyin ham qarzdorlar ro'yxatida qoladi."
    return text + "\nArxivlash sababini yozing (masalan: kursni tugatdi). Bekor qilish: /menu"


def archive_student(student_id, staff_telegram_id, reason: str):
    """Qaytaradi: (muvaffaqiyat, xabar). Sabab qisqa bo'lsa False va xabar."""
    student = get_student(student_id)
    if student is None:
        return False, "Talaba topilmadi."
    try:
        student.archive(_staff(staff_telegram_id), reason)
    except ValidationError as exc:
        return False, exc.messages[0]
    return True, f"🗄 {student.full_name} arxivlandi."


def restore_student(student_id, staff_telegram_id):
    student = get_student(student_id)
    if student is None:
        return False, "Talaba topilmadi."
    try:
        student.restore(_staff(staff_telegram_id))
    except ValidationError as exc:
        return False, exc.messages[0]
    return True, f"↩️ {student.full_name} arxivdan qaytarildi."


def recent_payments(student_id, limit: int = 10):
    return list(
        Payment.objects.filter(enrollment__student_id=student_id)
        .select_related("enrollment__group__course").order_by("-paid_at")[:limit]
    )


def payment_line(p) -> str:
    when = timezone.localtime(p.paid_at)
    line = f"{when:%d.%m.%Y} · {p.enrollment.group.course.name} — {money(p.amount)} ({p.get_method_display()})"
    if p.is_cancelled:
        line += f"\n    ❌ Bekor qilingan: {p.cancel_reason}"
    return line


def payments_text(student_id):
    student = get_student(student_id)
    if student is None:
        return "Talaba topilmadi.", []
    payments = recent_payments(student_id)
    if not payments:
        return f"{student.full_name}: to'lovlar yo'q.", []
    text = f"💳 {student.full_name} — so'nggi to'lovlar:\n\n" + "\n".join(payment_line(p) for p in payments)
    cancellable = [p for p in payments if not p.is_cancelled]
    return text, cancellable


def payment_cancel_prompt(payment_id):
    p = Payment.objects.select_related("enrollment__student", "enrollment__group__course").filter(id=payment_id).first()
    if p is None or p.is_cancelled:
        return None
    return (f"❌ Bekor qilinadi: {p.enrollment.student.full_name}\n{payment_line(p)}\n"
            "To'lov o'chirilmaydi, «bekor qilingan» deb belgilanadi va hisobdan chiqariladi.\n"
            "Sababini yozing. Bekor qilish: /menu")


def cancel_payment(payment_id, staff_telegram_id, reason: str):
    """Qaytaradi: (muvaffaqiyat, xabar, student_id yoki None)."""
    p = Payment.objects.select_related("enrollment").filter(id=payment_id).first()
    if p is None:
        return False, "To'lov topilmadi.", None
    student_id = p.enrollment.student_id
    try:
        p.cancel(_staff(staff_telegram_id), reason)
    except ValidationError as exc:
        return False, exc.messages[0], student_id
    return True, f"❌ To'lov bekor qilindi: {money(p.amount)}.", student_id


# ---------- Moliya va hisobot (faqat admin/moliya) ----------

def debtors_text() -> str:
    """Qarzdor talabalar — har bir talaba bir marta sanaladi; summa — barcha guruhlar bo'yicha yig'indi."""
    from .billing.engine import attach_accounts
    per_student = {}
    # Guruhdan chiqqan yoki tugatgan o'quvchining to'lanmagan qarzi ham qarz (faqat bekor qilingan yozilish emas)
    rows_qs = (Enrollment.objects.exclude(status=Enrollment.Status.CANCELLED)
               .select_related("student", "group__course").order_by("student__full_name"))
    for e in attach_accounts(rows_qs):
        owed = e.account.debt
        if owed <= 0:
            continue
        s = per_student.setdefault(e.student_id, {"name": e.student.full_name, "debt": ZERO, "groups": [], "arxiv": False})
        s["debt"] += owed
        s["groups"].append(e.group.name)
        s["arxiv"] = s["arxiv"] or e.left_by_archive
    if not per_student:
        return "Hozircha qarzdor talaba yo'q."
    rows = sorted(per_student.values(), key=lambda s: s["debt"], reverse=True)
    total = sum((s["debt"] for s in rows), ZERO)
    lines = []
    for s in rows[:MAX_ROWS]:
        tag = " [arxiv]" if s["arxiv"] else ""
        lines.append(f"• {s['name']}{tag} ({', '.join(s['groups'])}): {money(s['debt'])}")
    text = f"⚠️ Qarzdorlar: {len(rows)} ta talaba\nJami qarz: {money(total)}\n\n" + "\n".join(lines)
    if len(rows) > MAX_ROWS:
        text += f"\n\n...va yana {len(rows) - MAX_ROWS} ta."
    return text


def _method_totals(start, end):
    """To'lov turlari bo'yicha summalar (bekor qilinmagan to'lovlar)."""
    rows = Payment.objects.valid().filter(paid_at__date__gte=start, paid_at__date__lte=end)
    return [(label, rows.filter(method=value).aggregate(t=Sum("amount"))["t"] or ZERO)
            for value, label in Payment.Method.choices]


def report_text() -> str:
    from .billing.engine import accounts
    from .ledger import portfolio
    today = timezone.localdate()
    start = today.replace(day=1)
    enrollments = list(
        Enrollment.objects.exclude(status=Enrollment.Status.CANCELLED).select_related("student", "group__course")
    )
    accs = accounts(enrollments, today)
    total = portfolio(enrollments, start, today, accs=accs)
    month_payments = Payment.objects.valid().filter(paid_at__date__gte=start, paid_at__date__lte=today)
    paid_month = month_payments.aggregate(total=Sum("amount"))["total"] or ZERO

    by_course = {}
    for e in enrollments:
        by_course.setdefault(e.group.course_id, (e.group.course.name, []))[1].append(e)

    lines = [
        f"📊 Hisobot — {today.strftime('%m.%Y')}",
        "",
        f"Jami kutilgan: {money(total['due'])}",
        f"Shu oy tushgan: {money(paid_month)}",
        f"Jami qarz: {money(total['total_debt'])}",
        "",
        "📚 Fanlar bo'yicha:",
    ]
    for course_id, (name, members) in sorted(by_course.items(), key=lambda kv: kv[1][0]):
        p = portfolio(members, start, today, accs={e.id: accs[e.id] for e in members})
        paid = month_payments.filter(enrollment__group__course_id=course_id).aggregate(t=Sum("amount"))["t"] or ZERO
        students = len({e.student_id for e in members})
        lines.append(f"• {name}: {students} ta o'quvchi · kutilgan {money(p['due'])} · tushgan {money(paid)} · qarz {money(p['total_debt'])}")
    lines += ["", "💳 To'lov turlari:"]
    lines += [f"• {label}: {money(amount)}" for label, amount in _method_totals(start, today)]
    return "\n".join(lines)


def teachers_text() -> str:
    rows = []
    for t in User.objects.filter(role=User.Role.TEACHER).order_by("first_name", "username"):
        groups = Group.objects.filter(teacher=t, is_active=True)
        students = (Enrollment.objects.filter(group__in=groups, status=Enrollment.Status.ACTIVE)
                    .values("student_id").distinct().count())
        rows.append(f"👩‍🏫 {teacher_name(t)}\n    📞 {t.phone or '-'} · {groups.count()} guruh · {students} talaba")
    return "Ustozlar:\n\n" + ("\n\n".join(rows) if rows else "Ustoz qo'shilmagan.")


# ---------- Guruh va davomat ----------

def group_rows(telegram_id, role):
    qs = Group.objects.filter(is_active=True).select_related("course", "teacher")
    if role == "teacher":
        qs = qs.filter(teacher__telegram_id=telegram_id)
    return list(qs.order_by("course__name", "name").values_list("id", "course__name", "name"))


def groups_text(telegram_id, role) -> str:
    qs = Group.objects.filter(is_active=True).select_related("course", "teacher")
    if role == "teacher":
        qs = qs.filter(teacher__telegram_id=telegram_id)
    qs = qs.order_by("course__name", "name")
    if not qs:
        return "Faol guruh yo'q."
    lines = ["📚 Guruhlar:", ""]
    for g in qs:
        count = g.enrollments.filter(status=Enrollment.Status.ACTIVE).count()
        lines.append(f"• {g.course.name} · {g.name} — {g.schedule}\n    👨‍🏫 {teacher_name(g.teacher)} · {count} talaba")
    return "\n".join(lines)


def open_lesson(group) -> Lesson:
    from .attendance_rules import local_today
    lesson, _ = Lesson.objects.get_or_create(group=group, date=local_today(), defaults={"topic": ""})
    return lesson


def attendance_board(lesson):
    """[(enrollment_id, ism, holat yoki None)] — guruhning faol talabalari."""
    enrollments = (Enrollment.objects.filter(group=lesson.group, status=Enrollment.Status.ACTIVE)
                   .select_related("student").order_by("student__full_name"))
    marks = {a.enrollment_id: a.status for a in Attendance.objects.filter(lesson=lesson)}
    return [(e.id, e.student.full_name, marks.get(e.id)) for e in enrollments]


def cycle_attendance(lesson, enrollment_id, staff_telegram_id):
    """Bosilganda holat navbat bilan o'zgaradi: keldi → kelmadi → kechikdi → sababli → keldi."""
    current = Attendance.objects.filter(lesson=lesson, enrollment_id=enrollment_id).first()
    if current and current.status in STATUS_ORDER:
        nxt = STATUS_ORDER[(STATUS_ORDER.index(current.status) + 1) % len(STATUS_ORDER)]
    else:
        nxt = STATUS_ORDER[0]
    Attendance.objects.update_or_create(
        lesson=lesson, enrollment_id=enrollment_id,
        defaults={"status": nxt, "marked_by": User.objects.filter(telegram_id=staff_telegram_id).first()},
    )
    return nxt


def mark_all_present(lesson, staff_telegram_id):
    staff = User.objects.filter(telegram_id=staff_telegram_id).first()
    for enrollment_id, _, status in attendance_board(lesson):
        if status is None:
            Attendance.objects.update_or_create(
                lesson=lesson, enrollment_id=enrollment_id,
                defaults={"status": Attendance.Status.PRESENT, "marked_by": staff},
            )


# ---------- Talaba / ota-ona uchun ----------

def my_subjects_text(students) -> str:
    if not students:
        return "Sizga bog'langan talaba yo'q."
    parts = []
    for s in students:
        block = [f"👤 {s.full_name}"]
        enrollments = active_enrollments(s)
        if not enrollments:
            block.append("    Faol fanlar yo'q.")
        for e in enrollments:
            block.append(f"📚 {e.group.course.name} · {e.group.name} — {e.group.schedule}")
            block.append(f"    👨‍🏫 {teacher_name(e.group.teacher)}")
            block.append(f"    💰 {enrollment_status_text(e)} (oylik {money(e.group.price)}, to'langan {money(e.amount_paid)})")
        parts.append("\n".join(block))
    return "\n\n".join(parts)


def my_attendance_text(students) -> str:
    if not students:
        return "Sizga bog'langan talaba yo'q."
    rows = []
    for s in students:
        for a in (Attendance.objects.filter(enrollment__student=s)
                  .select_related("lesson__group__course").order_by("-lesson__date")[:15]):
            rows.append((a.lesson.date, s.full_name, a))
    if not rows:
        return "Davomat ma'lumoti hali yo'q."
    rows.sort(key=lambda r: r[0], reverse=True)
    lines = ["✅ So'nggi davomat:", ""]
    for date_value, name, a in rows[:20]:
        lines.append(f"{date_value.strftime('%d.%m')} · {name} · {a.lesson.group.course.name} — {a.get_status_display()}")
    return "\n".join(lines)


def my_payments_text(students) -> str:
    if not students:
        return "Sizga bog'langan talaba yo'q."
    payments = list(
        Payment.objects.valid().filter(enrollment__student__in=students)
        .select_related("enrollment__student", "enrollment__group__course").order_by("-paid_at")[:20]
    )
    if not payments:
        return "To'lovlar hali qayd etilmagan."
    lines = ["💳 To'lovlar:", ""]
    for p in payments:
        lines.append(f"{p.paid_at:%d.%m.%Y} · {p.enrollment.student.full_name} · "
                     f"{p.enrollment.group.course.name} — {money(p.amount)} ({p.get_method_display()})")
    return "\n".join(lines)


# ---------- Botdan yaratish: o'quvchi, fan, guruh ----------

import re as _re
from datetime import date as _date, datetime as _datetime

from .dashboard_forms import check_groups as _check_groups


def parse_date(raw: str):
    """'bugun' yoki 'dd.mm.yyyy' -> date. Yaroqsiz bo'lsa None."""
    text = (raw or "").strip().lower()
    if text in ("bugun", "bugun."):
        return timezone.localdate()
    try:
        return _datetime.strptime(text, "%d.%m.%Y").date()
    except ValueError:
        return None


def parse_price(raw: str):
    digits = "".join(ch for ch in (raw or "") if ch.isdigit())
    if not digits:
        return None
    value = Decimal(digits)
    return value if value > 0 else None


def parse_months(raw: str):
    text = (raw or "").strip()
    if text in ("", "-"):
        return 3
    if text.isdigit() and 1 <= int(text) <= 60:
        return int(text)
    return None


def valid_schedule(raw: str):
    value = " ".join((raw or "").split())
    return value if _re.search(r"\d{1,2}:\d{2}", value) else None


def create_course(name: str, price: Decimal, months: int):
    from .models import Course as _Course
    return _Course.objects.create(name=name.strip()[:150], price=price, duration_months=months)


def create_group(course_id: int, name: str, teacher_id: int, schedule: str, start: _date, price=Decimal("0")):
    return Group.objects.create(
        course_id=course_id, name=name.strip()[:100], teacher_id=teacher_id,
        schedule=schedule[:100], start_date=start, price=price,
    )


def create_student(full_name: str, phone: str, parent_phone: str, group_ids):
    """Talabani yaratadi va tanlangan har bir guruhga yozadi.

    Qaytaradi: (student, xatolar). Xatolar bo'lsa hech narsa saqlanmaydi.
    """
    groups = list(Group.objects.filter(id__in=group_ids).select_related("course"))
    errors = _check_groups(groups)
    if not groups:
        errors = ["Kamida bitta fan (guruh) tanlang."]
    if errors:
        return None, errors
    from .models import Student as _Student, Enrollment as _Enrollment
    from .students_service import enroll, get_or_attach_student
    student, _created, error = get_or_attach_student(full_name, phone, parent_phone or "")
    if error:
        return None, [error]
    for group in groups:
        enroll(student, group, source="bot")
    return student, []


def course_rows():
    from .models import Course as _Course
    return list(_Course.objects.filter(is_active=True).order_by("name").values_list("id", "name"))


def teacher_rows():
    return list(User.objects.filter(role=User.Role.TEACHER).order_by("first_name", "username")
                .values_list("id", "first_name", "last_name", "username"))


def group_choice_rows():
    return list(Group.objects.filter(is_active=True).select_related("course")
                .order_by("course__name", "name").values_list("id", "course__name", "name", "schedule"))


def create_teacher(full_name: str, phone: str):
    """Ustoz akkauntini yaratadi. Qaytaradi: (user, xato)."""
    digits = "".join(ch for ch in phone if ch.isdigit())[-9:]
    username = f"ustoz_{digits}"
    if User.objects.filter(username=username).exists() or User.objects.filter(phone__contains=digits).exists():
        return None, "Bu telefon raqami bilan akkaunt allaqachon bor."
    parts = full_name.split()
    user = User(username=username, first_name=parts[0] if parts else "",
                last_name=" ".join(parts[1:]), role=User.Role.TEACHER, phone=phone)
    user.set_unusable_password()
    user.save()
    return user, None


# ---------- Davomat qoidalari (bot) ----------

def attendance_gate(telegram_id, group_id):
    """Guruh davomati ochiqmi va bu foydalanuvchi tahrirlay oladimi."""
    from .attendance_rules import local_today, schedule_state
    if not can_access_group(telegram_id, group_id):
        return {"ok": False, "editable": False, "teacher": False, "lesson_id": None,
                "msg": "Bu guruh sizga tegishli emas.", "header": ""}
    group = Group.objects.select_related("course").get(id=group_id)
    header = f"📋 {group.course.name} · {group.name} — {local_today():%d.%m.%Y}\n{group.schedule}"
    sched = schedule_state(group)
    role = role_of(telegram_id)
    lesson = Lesson.objects.filter(group=group, date=local_today()).first()
    if lesson is not None and lesson.status == Lesson.Status.CANCELLED:
        return {"ok": False, "editable": False, "teacher": not is_money_role(role), "lesson_id": None,
                "msg": sched["text"], "header": header}
    if is_money_role(role):
        lesson = open_lesson(group)
        return {"ok": True, "editable": True, "teacher": False, "lesson_id": lesson.id,
                "msg": sched["text"], "header": header}
    if lesson is not None and lesson.attendance_submitted_at:
        return {"ok": True, "editable": False, "teacher": True, "lesson_id": lesson.id,
                "msg": "✅ Davomat yuborilgan. Tahrirlash faqat admin uchun.", "header": header}
    if sched["state"] != "open":
        return {"ok": False, "editable": False, "teacher": True, "lesson_id": None,
                "msg": sched["text"], "header": header}
    lesson = lesson or open_lesson(group)
    return {"ok": True, "editable": True, "teacher": True, "lesson_id": lesson.id,
            "msg": sched["text"], "header": header}


def submit_attendance(lesson_id, telegram_id):
    """Ustoz davomatni yuboradi: hammasi belgilangan bo'lishi shart. Qaytaradi: (ok, xabar)."""
    lesson = Lesson.objects.select_related("group").get(id=lesson_id)
    gate = attendance_gate(telegram_id, lesson.group_id)
    if not gate["editable"] or not gate["teacher"]:
        return False, gate["msg"]
    total = lesson.group.enrollments.filter(status=Enrollment.Status.ACTIVE).count()
    marked = Attendance.objects.filter(lesson=lesson).count()
    if marked < total:
        return False, f"Hammasini belgilang: {total - marked} ta talaba belgilanmagan."
    lesson.attendance_submitted_at = timezone.now()
    lesson.save(update_fields=["attendance_submitted_at"])
    return True, "✅ Davomat yuborildi. Endi faqat admin tahrirlaydi."


STATUS_CODES = {"p": Attendance.Status.PRESENT, "a": Attendance.Status.ABSENT,
                "l": Attendance.Status.LATE, "e": Attendance.Status.EXCUSED}


def set_attendance(lesson_id, enrollment_id, code, telegram_id, note=""):
    """Holatni aniq belgilaydi (p/a/l/e). «Kelmadi» bo'lsa ota-onaga darhol xabar ketadi. Qaytaradi: holat.

    Yozilish shu darsning guruhiga tegishli va faol bo'lmasa — hech narsa yozilmaydi, xabar ketmaydi, None qaytadi
    (Telegram callback ma'lumotini o'zgartirilgan klient yuborishi mumkin).
    """
    from .notifications import notify_absent_one
    status = STATUS_CODES[code]
    lesson = Lesson.objects.get(id=lesson_id)
    if lesson.status == Lesson.Status.CANCELLED:
        return None  # bekor qilingan darsga davomat yozilmaydi
    if not Enrollment.objects.filter(pk=enrollment_id, group_id=lesson.group_id,
                                     status=Enrollment.Status.ACTIVE).exists():
        return None
    defaults = {"status": status, "note": note[:200],
                "marked_by": User.objects.filter(telegram_id=telegram_id).first()}
    if status != Attendance.Status.ABSENT:
        defaults["parent_notified_at"] = None
    attendance, _ = Attendance.objects.update_or_create(
        lesson=lesson, enrollment_id=enrollment_id, defaults=defaults,
    )
    notify_absent_one(attendance)
    return status


def group_students(lesson):
    return list(
        Enrollment.objects.filter(group=lesson.group, status=Enrollment.Status.ACTIVE)
        .select_related("student").order_by("student__full_name")
    )


def children_of(telegram_id):
    """Ota-onaning farzandlari (telefon bog'langan)."""
    return list(Student.objects.filter(parent_telegram_id=telegram_id).order_by("full_name"))


def child_results_text(student) -> str:
    """Ota-ona uchun: guruh, oylik davomat, o'rtacha ball/o'rin, oxirgi test ballari va to'lov holati."""
    from .models import TestResult
    from .rankings import enrollment_results

    def pct(part, whole):
        return f"{round(part * 100 / whole)}%" if whole else "—"

    present_codes = (Attendance.Status.PRESENT, Attendance.Status.LATE)
    enrollments = active_enrollments(student)
    lines = [f"👤 {student.full_name}", ""]
    if not enrollments:
        lines.append("Hozircha faol guruh yo'q.")
    month_start = timezone.localdate().replace(day=1)
    for e in enrollments:
        group = e.group
        marks = Attendance.objects.filter(enrollment=e)
        month = marks.filter(lesson__date__gte=month_start)
        total, present = marks.count(), marks.filter(status__in=present_codes).count()
        m_total, m_present = month.count(), month.filter(status__in=present_codes).count()
        info = enrollment_results(e)
        lines.append(f"📚 {group.course.name} · {group.name}")
        lines.append(f"    👨‍🏫 {teacher_name(group.teacher)} · 🕘 {group.schedule}")
        lines.append(f"    ✅ Shu oy davomati: {pct(m_present, m_total)} ({m_present}/{m_total}) · "
                     f"umumiy: {pct(present, total)}")
        if info["average"] is not None:
            avg = format(info["average"].normalize(), "f")
            lines.append(f"    🏅 O'rtacha ball: {avg}% · guruhda o'rin: {info['rank']}/{info['ranked_total']}")
        else:
            lines.append("    🏅 Test natijasi hali yo'q")
        from .ledger import monthly_due
        e._account = e.account
        lines.append(f"    💰 {enrollment_status_text(e)} (oylik {money(monthly_due(e))}, "
                     f"to'langan {money(e.account.paid_total)})")
        marks_line = " · ".join(
            f"{r['label']} {'✅' if r['status'] == 'paid' else '❌'}"
            for r in e.account.rows if r["status"] != "upcoming"
        )
        if marks_line:
            lines.append(f"    🗓 Oylar: {marks_line}")
        lines.append("")

    results = (TestResult.objects.filter(enrollment__student=student)
               .select_related("test__group__course").order_by("-test__date", "-id")[:5])
    lines.append("📝 Oxirgi test ballari:")
    rows = list(results)
    if not rows:
        lines.append("    Hozircha test yo'q.")
    for r in rows:
        lines.append(f"    • {r.test.date:%d.%m} · {r.test.group.course.name} — {r.test.title}: "
                     f"{format(r.score.normalize(), 'f')}/{r.test.max_score}")
    return "\n".join(lines).rstrip()
