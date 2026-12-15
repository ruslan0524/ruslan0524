from .students_service import enroll, get_or_attach_student
"""Ommaviy import: CSV fayl orqali o'quvchilar va ularning guruhlari (admin)."""

import csv
import io
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render

from .dashboard_forms import _is_admin, check_groups
from .models import Enrollment, Group, Student
from .bot_queries import format_phone

REQUIRED = ("full_name", "phone", "group")


def _parse(file_bytes):
    text = file_bytes.decode("utf-8-sig", errors="replace")
    sample = text[:2048]
    delimiter = ";" if sample.count(";") > sample.count(",") else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    reader.fieldnames = [(f or "").strip().lower() for f in (reader.fieldnames or [])]
    return reader


def import_rows(file_bytes, user=None):
    """Qaytaradi: (yaratilgan o'quvchilar, yozilishlar, xatolar ro'yxati). Har bir qator alohida tekshiriladi."""
    reader = _parse(file_bytes)
    missing = [c for c in REQUIRED if c not in reader.fieldnames]
    if missing:
        return 0, 0, [f"Ustunlar yetishmaydi: {', '.join(missing)}. Fayl: full_name, phone, group [, course, parent_phone, discount]"]
    students_created = enrollments = 0
    errors = []
    for n, row in enumerate(reader, start=2):
        name = " ".join((row.get("full_name") or "").split())
        phone = format_phone(row.get("phone") or "")
        group_name = (row.get("group") or "").strip()
        course_name = (row.get("course") or "").strip()
        if len(name) < 3 or not phone or not group_name:
            errors.append(f"{n}-qator: F.I.Sh., telefon yoki guruh noto'g'ri")
            continue
        groups = Group.objects.filter(name__iexact=group_name, is_active=True).select_related("course")
        if course_name:
            groups = groups.filter(course__name__iexact=course_name)
        if groups.count() != 1:
            errors.append(f"{n}-qator: «{group_name}» guruhi topilmadi yoki bir nechta (course ustunini qo'shing)")
            continue
        group = groups.first()
        try:
            discount = Decimal((row.get("discount") or "0").replace(" ", "") or "0")
        except InvalidOperation:
            errors.append(f"{n}-qator: chegirma noto'g'ri")
            continue
        student, created, error = get_or_attach_student(name, phone, format_phone(row.get("parent_phone") or "") or "")
        if error:
            errors.append(f"{n}-qator: {error}")
            continue
        if created:
            students_created += 1
        existing = [e.group for e in Enrollment.objects.filter(student=student, status=Enrollment.Status.ACTIVE)
                    .select_related("group__course")]
        conflict = check_groups([group], existing=existing)
        if conflict:
            errors.append(f"{n}-qator: {conflict[0]}")
            continue
        _, created = enroll(student, group, discount=discount, source="import", user=user)
        enrollments += int(created)
    return students_created, enrollments, errors


@login_required
def import_students(request):
    if not _is_admin(request.user):
        return HttpResponseForbidden("Faqat administrator uchun.")
    report = None
    if request.method == "POST" and request.FILES.get("file"):
        created, enrolled, errors = import_rows(request.FILES["file"].read(), user=request.user)
        report = {"students": created, "enrollments": enrolled, "errors": errors}
        if created or enrolled:
            messages.success(request, f"Import yakunlandi: {created} ta yangi o'quvchi, {enrolled} ta yozilish.")
    return render(request, "dashboard/import_students.html", {"report": report})
