"""Veb paneldagi testlar: ro'yxat, yaratish, tahrirlash va ball kiritish.

Ruxsat: admin, moliya xodimi — hamma guruh; ustoz — faqat o'ziga biriktirilgan guruhlar.
Boshqa ustozning guruhi topilmaydi (404), shuning uchun ID bilan ham ko'rib bo'lmaydi.
"""

from decimal import Decimal, InvalidOperation

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .dashboard import _can_use_panel, _visible_groups
from .models import Enrollment, Test, TestResult
from .rankings import group_standings

INPUT = {"class": "zk-input"}


def _deny():
    return HttpResponseForbidden("Ruxsat yo'q.")


class TestForm(forms.ModelForm):
    class Meta:
        model = Test
        fields = ["group", "title", "date", "max_score"]
        labels = {"group": "Guruh", "title": "Test nomi", "date": "Sana", "max_score": "Maksimal ball"}
        widgets = {
            "group": forms.Select(attrs=INPUT),
            "title": forms.TextInput(attrs=INPUT),
            "date": forms.DateInput(attrs={**INPUT, "type": "date"}),
            "max_score": forms.NumberInput(attrs={**INPUT, "inputmode": "numeric"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["group"].queryset = _visible_groups(user)
        self.fields["group"].label_from_instance = lambda g: f"{g.course.name} · {g.name}"
        if self.instance.pk:
            # Natijalar guruhga bog'liq: test yaratilgandan keyin guruhini o'zgartirib bo'lmaydi
            del self.fields["group"]


@login_required
def tests_overview(request):
    """Guruhlar bo'yicha testlar, so'nggi testlar va guruh reytingi."""
    if not _can_use_panel(request.user):
        return _deny()
    groups = list(_visible_groups(request.user))
    sections = [
        {"group": g, "tests": g.tests.all()[:10], "standings": group_standings(g)}
        for g in groups
    ]
    return render(request, "dashboard/tests.html", {"sections": sections, "can_create": bool(groups)})


@login_required
def test_create(request):
    if not _can_use_panel(request.user):
        return _deny()
    if request.method == "POST":
        form = TestForm(request.POST, user=request.user)
        if form.is_valid():
            test = form.save()
            messages.success(request, "Test yaratildi. Endi ballarni kiriting.")
            return redirect("dashboard_test_results", test_id=test.id)
    else:
        form = TestForm(user=request.user, initial={"date": timezone.localdate(), "max_score": 100})
    return render(request, "dashboard/form.html", {
        "form": form, "title": "Yangi test", "submit": "Saqlash",
        "back_url": "dashboard_tests", "back_text": "← Testlar",
    })


def _editable_test(user, test_id):
    return get_object_or_404(
        Test.objects.select_related("group__course"),
        pk=test_id, group_id__in=_visible_groups(user).values("id"),
    )


@login_required
def test_edit(request, test_id):
    if not _can_use_panel(request.user):
        return _deny()
    test = _editable_test(request.user, test_id)
    if request.method == "POST":
        form = TestForm(request.POST, instance=test, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Test ma'lumotlari saqlandi.")
            return redirect("dashboard_test_results", test_id=test.id)
    else:
        form = TestForm(instance=test, user=request.user)
    return render(request, "dashboard/form.html", {
        "form": form, "title": f"{test.title}: tahrirlash", "submit": "Saqlash",
        "notice": "Guruhni o'zgartirib bo'lmaydi. Ballarni «Natijalar» sahifasida tahrirlang.",
        "back_url": "dashboard_test_results", "back_arg": test.id, "back_text": "← Natijalar",
    })


@login_required
def test_results(request, test_id):
    """Guruhdagi har bir talaba uchun ball kiritish va tahrirlash.

    Bo'sh maydon — natija yo'q (agar avval bo'lsa, o'chiriladi). Xato bo'lsa, hech narsa saqlanmaydi.
    """
    if not _can_use_panel(request.user):
        return _deny()
    test = _editable_test(request.user, test_id)
    enrollments = list(
        Enrollment.objects.filter(group=test.group, status=Enrollment.Status.ACTIVE)
        .select_related("student").order_by("student__full_name")
    )
    existing = {r.enrollment_id: r for r in test.results.all()}
    errors = {}
    posted = {}

    if request.method == "POST":
        parsed = {}
        for enrollment in enrollments:
            raw = request.POST.get(f"score_{enrollment.id}", "").strip()
            posted[enrollment.id] = raw
            if raw == "":
                parsed[enrollment.id] = None
                continue
            try:
                value = Decimal(raw.replace(",", "."))
            except InvalidOperation:
                errors[enrollment.id] = "Raqam kiriting"
                continue
            if not value.is_finite() or value < 0 or value > test.max_score:
                errors[enrollment.id] = f"0 dan {test.max_score} gacha bo'lishi kerak"
                continue
            parsed[enrollment.id] = value.quantize(Decimal("0.1"))

        if not errors:
            with transaction.atomic():
                for enrollment in enrollments:
                    value = parsed[enrollment.id]
                    old = existing.get(enrollment.id)
                    if value is None:
                        if old:
                            old.delete()
                    elif old is None:
                        TestResult.objects.create(
                            test=test, enrollment=enrollment, score=value, recorded_by=request.user,
                        )
                    elif old.score != value:
                        old.score = value
                        old.recorded_by = request.user
                        old.save(update_fields=["score", "recorded_by", "updated_at"])
            messages.success(request, "Natijalar saqlandi.")
            return redirect("dashboard_test_results", test_id=test.id)

    rows = []
    for enrollment in enrollments:
        if request.method == "POST":
            value = posted.get(enrollment.id, "")
        else:
            old = existing.get(enrollment.id)
            value = str(old.score) if old else ""
        rows.append({
            "enrollment_id": enrollment.id,
            "name": enrollment.student.full_name,
            "value": value,
            "error": errors.get(enrollment.id),
        })

    return render(request, "dashboard/test_results.html", {
        "test": test,
        "rows": rows,
        "errors": bool(errors),
        "standings": group_standings(test.group),
    })
