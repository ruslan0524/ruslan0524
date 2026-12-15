"""Guruh ichiga o'quvchi qo'shish: jonli qidiruv, bir nechta guruh, yoki yangi anketa.
Shuningdek, guruhdan chiqarish (tarix saqlanadi) va xato qo'shilgan yozilishni o'chirish."""

from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .dashboard import _can_use_panel, _sees_finance, _visible_groups
from .dashboard_forms import StudentCreateForm, check_groups
from .billing import services as billing
from .models import Enrollment, Group, Student
from .students_service import attach_groups, enroll, get_or_attach_student


def _parse_date(raw):
    """Sana matnini oladi. Bo'sh, noto'g'ri yoki kelajak bo'lsa — bugungi sana."""
    today = timezone.localdate()
    try:
        d = date.fromisoformat((raw or "").strip())
    except ValueError:
        return today
    return d if d <= today else today


@login_required
@require_GET
def student_search_api(request):
    """Jonli qidiruv: ism bo'yicha o'quvchilar. Guruhga allaqachon yozilganlar chiqarilmaydi."""
    if not _sees_finance(request.user):
        return JsonResponse({"error": "forbidden"}, status=403)
    q = request.GET.get("q", "").strip()
    group_id = request.GET.get("group", "")
    if len(q) < 2:
        return JsonResponse({"results": []})
    from .student_search import find_students
    qs = Student.objects.all()
    if group_id.isdigit():
        qs = qs.exclude(enrollments__group_id=int(group_id), enrollments__status=Enrollment.Status.ACTIVE)
    rows = []
    returning = set(Enrollment.objects.filter(group_id=int(group_id), status=Enrollment.Status.LEFT)
                    .values_list("student_id", flat=True)) if group_id.isdigit() else set()
    for st in find_students(qs.order_by("full_name").distinct(), q, limit=15, phone_fields=("phone", "parent_phone")):
        rows.append({"id": st.id, "name": st.full_name, "phone": st.phone, "parent_phone": st.parent_phone,
                     "archived": st.is_archived, "returning": st.id in returning})
    return JsonResponse({"results": rows})


@login_required
def group_add_student(request, group_id):
    if not _sees_finance(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")
    group = get_object_or_404(Group.objects.select_related("course"), pk=group_id, is_active=True)
    all_groups = list(_visible_groups(request.user).select_related("course").order_by("course__name", "name"))

    if request.method == "POST":
        mode = request.POST.get("mode", "existing")
        chosen = [g for g in all_groups if str(g.id) in request.POST.getlist("groups")] or [group]
        if mode == "existing":
            return _add_existing(request, group, chosen)
        return _add_new(request, group, all_groups, chosen)

    form = StudentCreateForm(initial={"group": group.id, "joined_on": timezone.localdate()})
    return render(request, "dashboard/group_add_student.html", {
        "group": group, "all_groups": all_groups, "form": form, "today": timezone.localdate(),
    })


def _add_existing(request, group, chosen_groups):
    ids = [int(x) for x in request.POST.getlist("student_ids") if x.isdigit()]
    if not ids:
        messages.error(request, "Avval o'quvchini tanlang.")
        return redirect("dashboard_group_add_student", group_id=group.id)
    joined_on = _parse_date(request.POST.get("joined_on"))
    added, skipped = 0, []
    for student in Student.objects.filter(id__in=ids):
        existing = [e.group for e in Enrollment.objects.filter(student=student, status=Enrollment.Status.ACTIVE)
                    .select_related("group__course")]
        errors = check_groups(chosen_groups, existing=existing)
        if errors:
            skipped.append(f"{student.full_name}: {errors[0]}")
            continue
        try:
            for g in chosen_groups:
                enroll(student, g, joined_on=joined_on, user=request.user)
        except ValidationError as exc:
            skipped.append(f"{student.full_name}: {exc.messages[0]}")
            continue
        added += 1
    if added:
        messages.success(request, f"{added} ta o'quvchi qo'shildi ({len(chosen_groups)} ta guruhga).")
    for line in skipped:
        messages.error(request, line)
    return redirect("dashboard_group_detail", group_id=group.id)


def _add_new(request, group, all_groups, chosen):
    data = request.POST.copy()
    data.setlist("group", [str(g.id) for g in chosen])  # anketa endi ko'p guruhni qabul qiladi
    form = StudentCreateForm(data)
    if not form.is_valid():
        return render(request, "dashboard/group_add_student.html", {
            "group": group, "all_groups": all_groups, "form": form, "chosen_ids": [g.id for g in chosen],
        })
    d = form.cleaned_data
    student, created, error = get_or_attach_student(d["full_name"], d["phone"], d["parent_phone"])
    if error:
        messages.error(request, error)
        return redirect("dashboard_group_detail", group_id=group.id)
    attach_groups(student, chosen, joined_on=d.get("joined_on"), user=request.user)
    if created:
        messages.success(request, f"{student.full_name} yangi o'quvchi sifatida qo'shildi.")
    else:
        messages.success(request, f"Mavjud profilga qo'shildi: {student.full_name}.")
    return redirect("dashboard_group_detail", group_id=group.id)


@login_required
@require_POST
def group_remove_student(request, group_id, student_id):
    """O'quvchini guruhdan chiqaradi. Yozilish o'chirilmaydi: to'lov va davomat tarixi saqlanadi.
    Chiqqan oygacha bo'lgan qarz hisobda qoladi; qayta qo'shilsa, yozilish qayta ochiladi."""
    if not _sees_finance(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")
    group = get_object_or_404(Group, pk=group_id)
    enrollment = get_object_or_404(
        Enrollment.objects.select_related("student"),
        group=group, student_id=student_id, status=Enrollment.Status.ACTIVE,
    )
    try:
        billing.leave_group(enrollment, _parse_date(request.POST.get("left_on")), request.POST.get("reason", ""),
                            user=request.user)
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
        return redirect("dashboard_group_detail", group_id=group.id)
    messages.success(request, f"{enrollment.student.full_name} «{group.name}» guruhidan chiqarildi. "
                              "Boshqa fanlari saqlanadi, to'lov tarixi ham.")
    if request.POST.get("next") == "profile":
        return redirect("dashboard_student_profile", student_id=student_id)
    return redirect("dashboard_group_detail", group_id=group.id)


@login_required
@require_POST
def group_cancel_enrollment(request, group_id, student_id):
    """Xato qo'shilgan yozilishni BEKOR QILADI (o'chirmaydi).

    Davomat va test natijalari bazada qoladi; yozilish guruh ro'yxati, qarz va hisobotlardan chiqadi.
    Sabab majburiy, AuditLog'ga yoziladi. To'lovi bor yozilishni bekor qilib bo'lmaydi.
    """
    if not _sees_finance(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")
    enrollment = get_object_or_404(
        Enrollment.objects.select_related("student", "group"),
        group_id=group_id, student_id=student_id, status=Enrollment.Status.ACTIVE,
    )
    try:
        enrollment.cancel(request.user, request.POST.get("reason", ""))
    except ValidationError as exc:
        messages.error(request, f"{enrollment.student.full_name}: {exc.messages[0]}")
    else:
        messages.success(request, f"{enrollment.student.full_name} «{enrollment.group.name}» yozilishi bekor qilindi. "
                                  "Davomat va test natijalari saqlandi.")
    return redirect("dashboard_group_detail", group_id=group_id)


@login_required
@require_POST
def group_transfer_student(request, group_id, student_id):
    """Bitta amalda boshqa guruhga ko'chirish: eskisidan chiqaradi, yangisiga yozadi (tarix saqlanadi)."""
    if not _sees_finance(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")
    enrollment = get_object_or_404(
        Enrollment.objects.select_related("student", "group__course"),
        group_id=group_id, student_id=student_id, status=Enrollment.Status.ACTIVE,
    )
    to_id = request.POST.get("to_group", "")
    target = Group.objects.select_related("course").filter(pk=to_id, is_active=True).first() if to_id.isdigit() else None
    back = (redirect("dashboard_student_profile", student_id=student_id) if request.POST.get("next") == "profile"
            else redirect("dashboard_group_detail", group_id=group_id))
    if target is None:
        messages.error(request, "Yangi guruhni tanlang.")
        return back
    effective = max(_parse_date(request.POST.get("effective_on")), enrollment.billing_start_date)
    others = [e.group for e in Enrollment.objects.filter(student=enrollment.student, status=Enrollment.Status.ACTIVE)
              .exclude(pk=enrollment.pk).select_related("group__course")]
    errors = check_groups([target], existing=others)  # boshqa faol guruhlari bilan dars vaqti to'qnashmasin
    if errors:
        messages.error(request, errors[0])
        return back
    try:
        billing.transfer_student(enrollment, target, effective, user=request.user)
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
        return back
    messages.success(request, f"{enrollment.student.full_name}: «{enrollment.group.name}» dan «{target.course.name}, "
                              f"{target.name}» guruhiga ko'chirildi ({effective:%d.%m.%Y}).")
    return redirect("dashboard_group_detail", group_id=target.id) if request.POST.get("next") != "profile" else back
