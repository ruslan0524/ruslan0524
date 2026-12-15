import re
from datetime import date, timedelta
from decimal import Decimal

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Q, Sum
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .dashboard import FINANCE_ROLES, _can_use_panel
from .dashboard_people import _visible_enrollments
from .ledger_dates import month_label
from .models import Course, Enrollment, Group, Payment, Student, User
from .students_service import enroll

INPUT = {"class": "zk-input"}


def _is_finance(user):
    return user.is_superuser or user.role in FINANCE_ROLES


def _is_admin(user):
    return user.is_superuser or user.role == User.Role.ADMIN


def _deny():
    return HttpResponseForbidden("Ruxsat yo'q.")


class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ["enrollment", "amount", "method", "note"]
        labels = {"enrollment": "Talaba", "amount": "Summa (so'm)", "method": "To'lov usuli", "note": "Izoh"}
        widgets = {
            "enrollment": forms.Select(attrs=INPUT),
            "amount": forms.NumberInput(attrs={**INPUT, "inputmode": "numeric"}),
            "method": forms.Select(attrs=INPUT),
            "note": forms.TextInput(attrs=INPUT),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["enrollment"].queryset = _visible_enrollments(user).filter(status=Enrollment.Status.ACTIVE)
        self.fields["enrollment"].label_from_instance = (
            lambda e: f"{e.student.full_name} · {e.group.course.name} · {e.group.name}"
        )


class PaymentEditForm(forms.Form):
    """Qayd etilgan to'lovni tuzatish. Sabab majburiy: kim, nima uchun o'zgartirgani tarixda qoladi."""

    enrollment = forms.ModelChoiceField(label="Talaba", queryset=Enrollment.objects.none(), widget=forms.Select(attrs=INPUT))
    amount = forms.DecimalField(
        label="Summa (so'm)", max_digits=12, decimal_places=2, min_value=Decimal("1"),
        widget=forms.NumberInput(attrs={**INPUT, "inputmode": "numeric"}),
    )
    method = forms.ChoiceField(label="To'lov usuli", choices=Payment.Method.choices, widget=forms.Select(attrs=INPUT))
    note = forms.CharField(label="Izoh", max_length=200, required=False, widget=forms.TextInput(attrs=INPUT))
    paid_on = forms.DateField(label="To'lov sanasi", required=False, widget=forms.DateInput(attrs={**INPUT, "type": "date"}, format="%Y-%m-%d"),
                              help_text="Pul haqiqatda qachon olingan. O'zgartirsangiz, kassa hisobotlari shu sanaga ko'chadi.")
    reason = forms.CharField(
        label="Tahrirlash sababi", min_length=3, max_length=200, widget=forms.TextInput(attrs=INPUT),
        help_text="Masalan: summa 400 000 o'rniga 480 000 deb yozilgan edi",
    )

    def __init__(self, *args, user=None, payment=None, **kwargs):
        super().__init__(*args, **kwargs)
        # Joriy yozilish har doim ro'yxatda bo'ladi, hatto u endi faol bo'lmasa ham
        self.fields["enrollment"].queryset = _visible_enrollments(user).filter(
            Q(status=Enrollment.Status.ACTIVE) | Q(pk=payment.enrollment_id)
        )
        self.fields["enrollment"].label_from_instance = (
            lambda e: f"{e.student.full_name} · {e.group.course.name} · {e.group.name}"
        )


def parse_schedule(schedule: str):
    """Admin yozgan jadvalni tushunadi: 'Du-Chor-Ju 18:00', 'Du, Chor, Ju 18:00' va hokazo.

    Qaytaradi: (kunlar to'plami, vaqt). Vaqt topilmasa ((), "").
    """
    match = re.search(r"(\d{1,2}:\d{2})", schedule or "")
    if not match:
        return set(), ""
    days = {d.lower() for d in re.split(r"[\s,\-/]+", schedule[:match.start()]) if d}
    return days, match.group(1)


def schedules_overlap(a: str, b: str) -> bool:
    days_a, time_a = parse_schedule(a)
    days_b, time_b = parse_schedule(b)
    return bool(days_a & days_b) and time_a == time_b


def check_groups(groups, existing=()):
    """Talabaga yangi guruhlar qo'shishdan oldin qoidalarni tekshiradi.

    Bir fanning bir nechta guruhiga yozilish mumkin (masalan, haftada ikki marta ikki guruh).
    Yagona qoida: dars vaqtlari to'qnashmasligi kerak (bir kunda, bir soatda).
    """
    from .billing.services import check_group_billable
    errors = []
    placed = list(existing)
    for g in groups:
        try:
            check_group_billable(g)  # narxsiz yoki jadvali o'qilmaydigan guruhga yozilmaydi
        except ValidationError as exc:
            errors.extend(exc.messages)
        for other in placed:
            if schedules_overlap(g.schedule, other.schedule):
                errors.append(
                    f"«{g.course.name} · {g.name}» ({g.schedule}) va «{other.course.name} · {other.name}» "
                    f"({other.schedule}) dars vaqti to'qnashadi."
                )
        placed.append(g)
    return errors


def _check_slot_conflicts(form, data, exclude_pk=None):
    """Ustoz yoki xona shu vaqtda boshqa guruhga band bo'lsa, formada xato ko'rsatadi."""
    from .schedule_conflicts import find_conflicts
    if form.errors.get("schedule") or not data.get("schedule") or not data.get("teacher"):
        return
    for text in find_conflicts(
        schedule=data["schedule"], minutes=data.get("lesson_minutes") or 90, teacher_id=data["teacher"].pk,
        room=data.get("room", ""), start_date=data.get("start_date"), end_date=data.get("end_date"), exclude_pk=exclude_pk,
    ):
        form.add_error("schedule", text)


def _group_label(g):
    return f"{g.course.name} · {g.name} ({g.schedule})"


class StudentCreateForm(forms.Form):
    """Yangi talaba: faqat zarur maydonlar. Qo'shimcha fanlar «Fan qo'shish» orqali qo'shiladi."""

    full_name = forms.CharField(
        label="F.I.Sh.", max_length=150,
        widget=forms.TextInput(attrs={**INPUT, "placeholder": "Masalan: Ali Valiyev", "autocomplete": "off"}),
    )
    phone = forms.CharField(
        label="Telefon raqam", max_length=20,
        widget=forms.TextInput(attrs={**INPUT, "inputmode": "tel", "placeholder": "+998901234567"}),
    )
    parent_phone = forms.CharField(
        label="Ota-ona telefoni", max_length=20, required=False,
        widget=forms.TextInput(attrs={**INPUT, "inputmode": "tel", "placeholder": "Ixtiyoriy"}),
    )
    joined_on = forms.DateField(
        label="Hisob boshlanish sanasi", required=False,
        widget=forms.DateInput(attrs={**INPUT, "type": "date"}),
        help_text="Bo'sh qolsa — bugun. Birinchi oy qolgan darslar soniga qarab hisoblanadi.",
    )
    group = forms.ModelMultipleChoiceField(
        label="Guruhlar (bir nechta tanlash mumkin)", queryset=Group.objects.none(),
        widget=forms.CheckboxSelectMultiple,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["group"].queryset = (
            Group.objects.filter(is_active=True).select_related("course").order_by("course__name", "name")
        )
        self.fields["group"].label_from_instance = _group_label

    def clean(self):
        data = super().clean()
        from .names import normalize_username
        from .phones import canonical_phone, find_student_by_phone_and_name
        name, phone = data.get("full_name") or "", canonical_phone(data.get("phone") or "")
        if phone:
            data["phone"] = phone
        if not name and not phone:
            return data
        by_phone = find_student_by_phone_and_name(phone, name) if phone else None
        by_name = None
        if name:
            key = normalize_username(name)
            matches = [s for s in Student.objects.all() if normalize_username(s.full_name) == key]
            if len(matches) > 1 and by_phone is None:
                raise ValidationError(
                    f"Bu F.I.Sh. bilan {len(matches)} ta profil bor. Avval ularni birlashtiring (merge_students) "
                    "yoki telefon raqamini kiriting."
                )
            by_name = matches[0] if len(matches) == 1 else None
        if by_phone is not None and by_name is not None and by_phone.pk != by_name.pk:
            raise ValidationError(
                f"Telefon «{by_phone.full_name}» profiliga, F.I.Sh. esa «{by_name.full_name}» profiliga tegishli. "
                "Qo'lda tekshiring."
            )
        data["existing_student"] = by_phone or by_name
        return data

    def clean_phone(self):
        # Bitta oila bir raqamda bir nechta farzand bo'lishi mumkin: takrorlanish cheklanmaydi
        return self.cleaned_data["phone"].strip()

    def clean_group(self):
        groups = list(self.cleaned_data["group"])
        errors = check_groups(groups)  # bir fanning ikki guruhi va vaqt to'qnashuvi
        if errors:
            raise forms.ValidationError(errors)
        return groups

    def clean_groups(self):
        groups = list(self.cleaned_data["groups"])
        errors = check_groups(groups)
        if errors:
            raise forms.ValidationError(errors)
        return groups


class EnrollForm(forms.Form):
    """Mavjud talabaga yangi fan (guruh) qo'shish."""
    fan = forms.ModelChoiceField(label="Fan (guruhlarni filtrlash)", queryset=Course.objects.filter(is_active=True),
                                 required=False, empty_label="Barcha fanlar")
    groups = forms.ModelMultipleChoiceField(label="Yangi fan va guruh", queryset=Group.objects.none(),
                                            widget=forms.CheckboxSelectMultiple)
    discount = forms.DecimalField(label="Oylik chegirma (so'm)", required=False, min_value=0, initial=0,
                                  widget=forms.NumberInput(attrs={**INPUT, "inputmode": "numeric"}),
                                  help_text="Har oy narxdan ayriladi. Faqat admin belgilaydi.")

    def __init__(self, *args, student=None, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.student = student
        if not (user and (user.is_superuser or getattr(user, "role", "") == "admin")):
            del self.fields["discount"]
        self.existing = list(
            Enrollment.objects.filter(student=student, status=Enrollment.Status.ACTIVE)
            .select_related("group__course").values_list("group", flat=True)
        )
        self.existing_groups = list(
            Group.objects.filter(id__in=self.existing).select_related("course")
        )
        self.fields["groups"].queryset = (
            Group.objects.filter(is_active=True).exclude(id__in=self.existing)
            .select_related("course").order_by("course__name", "name")
        )
        self.fields["groups"].label_from_instance = _group_label

    def clean_groups(self):
        groups = list(self.cleaned_data["groups"])
        errors = check_groups(groups, existing=self.existing_groups)
        if errors:
            raise forms.ValidationError(errors)
        return groups


class TeacherChoiceSelect(forms.Select):
    """Har bir ustoz <option> ida data-subject=<fan id> bo'ladi: forma ustoz fanini avtomatik tanlay oladi."""

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex=subindex, attrs=attrs)
        instance = getattr(value, "instance", None)
        if instance is not None and getattr(instance, "subject_id", None):
            option["attrs"]["data-subject"] = str(instance.subject_id)
        return option


class GroupForm(forms.Form):
    course = forms.ModelChoiceField(label="Fan", queryset=Course.objects.filter(is_active=True),
                                    widget=forms.Select(attrs=INPUT))
    name = forms.CharField(label="Guruh nomi", max_length=100,
                           widget=forms.TextInput(attrs={**INPUT, "placeholder": "Masalan: M1"}))
    teacher = forms.ModelChoiceField(label="Ustoz", queryset=User.objects.filter(role__in=[User.Role.TEACHER, User.Role.ADMIN]),
                                     widget=TeacherChoiceSelect(attrs=INPUT))
    schedule = forms.CharField(label="Dars kunlari va vaqti", max_length=100,
                               widget=forms.TextInput(attrs={**INPUT, "placeholder": "Du-Chor-Ju 18:00"}))
    lesson_minutes = forms.IntegerField(label="Dars davomiyligi (daqiqa)", min_value=15, max_value=360, initial=90,
                                        required=False, widget=forms.NumberInput(attrs={**INPUT, "inputmode": "numeric"}))
    room = forms.CharField(label="Xona", max_length=40, required=False,
                           widget=forms.TextInput(attrs={**INPUT, "placeholder": "Masalan: 2-xona (ixtiyoriy)"}))
    start_date = forms.DateField(label="Boshlanish sanasi", initial=timezone.localdate,
                                 widget=forms.DateInput(attrs={**INPUT, "type": "date"}))
    price = forms.DecimalField(
        label="Guruh narxi (so'm / oy)", min_value=1, max_digits=12, decimal_places=2,
        widget=forms.NumberInput(attrs={**INPUT, "inputmode": "numeric", "placeholder": "Masalan: 300000"}),
        help_text="Har oy uchun to'lov. O'quvchining oylik qarzi shu narx bo'ladi.",
    )

    def clean_schedule(self):
        from .billing.schedule import schedule_problem
        value = " ".join(self.cleaned_data["schedule"].split())
        problem = schedule_problem(value)
        if problem:
            raise forms.ValidationError(problem)
        return value

    def clean(self):
        data = super().clean()
        data["lesson_minutes"] = data.get("lesson_minutes") or 90
        _check_slot_conflicts(self, data)
        return data


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ["name", "duration_months", "description"]
        labels = {"name": "Fan nomi", "duration_months": "Davomiyligi (oy)",
                  "description": "Tavsif"}
        widgets = {
            "name": forms.TextInput(attrs=INPUT),
            "duration_months": forms.NumberInput(attrs={**INPUT, "inputmode": "numeric"}),
            "description": forms.Textarea(attrs={**INPUT, "rows": 3}),
        }


def _digits(value: str) -> str:
    return "".join(ch for ch in (value or "") if ch.isdigit())


class StudentEditForm(forms.ModelForm):
    reset_telegram = forms.BooleanField(
        label="Telegram bog'lanishini tozalash", required=False,
        help_text="Talaba va ota-ona Telegram akkauntlarini uzadi. Ular botda telefon raqami bilan qayta kiradi.",
    )

    class Meta:
        model = Student
        fields = ["full_name", "phone", "parent_phone", "status"]
        labels = {"full_name": "F.I.Sh.", "phone": "Telefon", "parent_phone": "Ota-ona telefoni", "status": "Holat"}
        widgets = {
            "full_name": forms.TextInput(attrs=INPUT),
            "phone": forms.TextInput(attrs={**INPUT, "inputmode": "tel"}),
            "parent_phone": forms.TextInput(attrs={**INPUT, "inputmode": "tel"}),
            "status": forms.Select(attrs=INPUT),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk and self.instance.is_archived:
            self.fields["status"].disabled = True
            self.fields["status"].help_text = "Arxivdagi talabaning holatini o'zgartirib bo'lmaydi. Avval arxivdan qaytaring."
        else:
            # «Chiqib ketgan» holati faqat arxivlash orqali qo'yiladi (u yozilishlarni ham yopadi)
            allowed = {Student.Status.ACTIVE, Student.Status.PAUSED}
            if self.instance.status == Student.Status.LEFT:
                allowed.add(Student.Status.LEFT)
            self.fields["status"].choices = [(v, l) for v, l in Student.Status.choices if v in allowed]

    def clean_full_name(self):
        return " ".join(self.cleaned_data["full_name"].split())

    def clean_phone(self):
        value = self.cleaned_data["phone"].strip()
        if len(_digits(value)) < 9:
            raise forms.ValidationError("Telefon raqami kamida 9 ta raqamdan iborat bo'lsin.")
        from .phones import canonical_phone, find_student_by_phone
        value = canonical_phone(value)
        return value

    def clean_parent_phone(self):
        value = self.cleaned_data["parent_phone"].strip()
        if value and len(_digits(value)) < 9:
            raise forms.ValidationError("Telefon raqami kamida 9 ta raqamdan iborat bo'lsin.")
        return value


class CourseEditForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ["name", "duration_months", "description", "is_active"]
        labels = {"name": "Fan nomi", "duration_months": "Davomiyligi (oy)",
                  "description": "Tavsif", "is_active": "Faol"}
        widgets = {
            "name": forms.TextInput(attrs=INPUT),
            "duration_months": forms.NumberInput(attrs={**INPUT, "inputmode": "numeric"}),
            "description": forms.Textarea(attrs={**INPUT, "rows": 3}),
        }

class GroupEditForm(forms.ModelForm):
    """Guruhning fani o'zgartirilmaydi: fan o'zgarsa yozilgan talabalarning narxi ham o'zgarib ketadi."""

    class Meta:
        model = Group
        fields = ["name", "teacher", "schedule", "lesson_minutes", "room", "price", "start_date", "end_date", "is_active"]
        labels = {"name": "Guruh nomi", "teacher": "Ustoz", "schedule": "Dars kunlari va vaqti",
                  "lesson_minutes": "Dars davomiyligi (daqiqa)", "room": "Xona",
                  "price": "Guruh narxi (so'm / oy)",
                  "start_date": "Boshlanish sanasi", "end_date": "Tugash sanasi", "is_active": "Faol"}
        widgets = {
            "name": forms.TextInput(attrs=INPUT),
            "teacher": forms.Select(attrs=INPUT),
            "schedule": forms.TextInput(attrs=INPUT),
            "lesson_minutes": forms.NumberInput(attrs={**INPUT, "inputmode": "numeric"}),
            "room": forms.TextInput(attrs={**INPUT, "placeholder": "Masalan: 2-xona (ixtiyoriy)"}),
            "price": forms.NumberInput(attrs={**INPUT, "inputmode": "numeric", "placeholder": "Masalan: 300000"}),
            "start_date": forms.DateInput(attrs={**INPUT, "type": "date"}, format="%Y-%m-%d"),
            "end_date": forms.DateInput(attrs={**INPUT, "type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["teacher"].queryset = User.objects.filter(role__in=[User.Role.TEACHER, User.Role.ADMIN])
        self.fields["lesson_minutes"].required = False
        self.fields["room"].required = False
        price = self.initial.get("price")
        if price is not None and price == price.to_integral_value():
            self.initial["price"] = int(price)  # «300000.00» o'rniga «300000»

    def clean_lesson_minutes(self):
        return self.cleaned_data.get("lesson_minutes") or 90

    def clean_price(self):
        price = self.cleaned_data.get("price")
        if price is None or price <= 0:
            raise ValidationError("Guruh narxi 0 dan katta bo'lishi kerak.")
        return price

    def clean_schedule(self):
        from .billing.schedule import schedule_problem
        value = " ".join(self.cleaned_data["schedule"].split())
        problem = schedule_problem(value)
        if problem:
            raise forms.ValidationError(problem)
        return value

    def clean(self):
        data = super().clean()
        start, end = data.get("start_date"), data.get("end_date")
        if start and end and end < start:
            self.add_error("end_date", "Tugash sanasi boshlanish sanasidan oldin bo'lmasligi kerak.")
        if data.get("is_active", True):
            _check_slot_conflicts(self, data, exclude_pk=self.instance.pk)
        return data


class ReasonForm(forms.Form):
    reason = forms.CharField(label="Sabab", min_length=3, max_length=200, widget=forms.TextInput(attrs=INPUT))


class ArchiveForm(ReasonForm):
    confirm_debt = forms.BooleanField(required=False, label="Qarzi borligini bilaman, baribir arxivlayman")

    def __init__(self, *args, debt=Decimal("0"), **kwargs):
        super().__init__(*args, **kwargs)
        self.debt = debt
        if not debt:
            del self.fields["confirm_debt"]

    def clean(self):
        data = super().clean()
        if self.debt and not data.get("confirm_debt"):
            self.add_error("confirm_debt", f"Talabaning {self.debt:,.0f} so'm qarzi bor. Davom etish uchun belgilang.")
        return data


@login_required
def payment_create(request):
    if not _is_finance(request.user):
        return _deny()
    if request.method == "POST":
        form = PaymentForm(request.POST, user=request.user)
        if form.is_valid():
            payment = form.save(commit=False)
            payment.recorded_by = request.user
            payment.save()
            messages.success(request, f"To'lov qayd etildi: {payment.amount:,.0f} so'm")
            return redirect("dashboard_payment")
    else:
        form = PaymentForm(user=request.user)
    recent = Payment.objects.select_related("enrollment__student", "enrollment__group").order_by("-entered_at")[:15]
    return render(request, "dashboard/form.html", {
        "form": form, "title": "To'lov qo'shish", "submit": "To'lovni saqlash", "recent": recent,
    })


@login_required
def student_create(request):
    if not _is_finance(request.user):
        return _deny()
    if request.method == "POST":
        form = StudentCreateForm(request.POST)
        if form.is_valid():
            d = form.cleaned_data
            existing = d.get("existing_student")
            if existing is not None:
                # Profil allaqachon bor: yangi profil ochilmaydi, yozilishlar mavjud profilga qo'shiladi
                student = existing
                if not student.phone:
                    student.phone = d["phone"]
                    student.save(update_fields=["phone"])
                already = set(Enrollment.objects.filter(student=student, status=Enrollment.Status.ACTIVE)
                              .values_list("group_id", flat=True))
                added = [g for g in d["group"] if g.id not in already]
                for group in added:
                    enroll(student, group, joined_on=d.get("joined_on"), user=request.user)
                if added:
                    labels = ", ".join(_group_label(g) for g in added)
                    messages.success(request, f"Mavjud profilga qo'shildi: {student.full_name} — {labels}.")
                else:
                    messages.warning(request, f"{student.full_name} tanlangan guruhlarga allaqachon yozilgan.")
                return redirect("dashboard_students")
            student = Student.objects.create(
                full_name=d["full_name"], phone=d["phone"], parent_phone=d["parent_phone"],
            )
            for group in d["group"]:  # har bir tanlangan guruhga alohida yozilish (har biri o'z oylik qarzi bilan)
                enroll(student, group, joined_on=d.get("joined_on"), user=request.user)
            labels = ", ".join(_group_label(g) for g in d["group"])
            messages.success(request, f"{student.full_name} qo'shildi: {labels}.")
            return redirect("dashboard_students")
    else:
        preset = request.GET.get("group")  # guruh sahifasidan kelganda guruh oldindan belgilanadi
        form = StudentCreateForm(initial={"group": [preset] if preset else []})
    return render(request, "dashboard/form.html", {
        "form": form, "title": "O'quvchi qo'shish", "submit": "Saqlash",
    })


@login_required
def course_create(request):
    if not _is_admin(request.user):
        return _deny()
    if request.method == "POST":
        form = CourseForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Fan qo'shildi.")
            return redirect("dashboard_courses")
    else:
        form = CourseForm()
    return render(request, "dashboard/form.html", {"form": form, "title": "Fan qo'shish", "submit": "Saqlash"})


@login_required
def group_create(request):
    if not _is_admin(request.user):
        return _deny()
    if request.method == "POST":
        form = GroupForm(request.POST)
        if form.is_valid():
            d = form.cleaned_data
            Group.objects.create(
                course=d["course"], name=d["name"], teacher=d["teacher"], schedule=d["schedule"],
                lesson_minutes=d["lesson_minutes"], room=d["room"].strip(), start_date=d["start_date"], price=d["price"],
            )
            messages.success(request, "Guruh qo'shildi.")
            return redirect("dashboard_courses")
    else:
        form = GroupForm()
    return render(request, "dashboard/form.html", {"form": form, "title": "Guruh qo'shish", "submit": "Saqlash"})


def _natural_key(text):
    """A2 < A10 bo'lishi uchun raqamlarni son sifatida taqqoslash."""
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", text)]


@login_required
def courses_list(request):
    if not _can_use_panel(request.user):
        return _deny()
    show_all = _is_finance(request.user)
    rows = []
    for course in Course.objects.prefetch_related("groups__teacher").order_by("name"):
        groups = []
        for g in course.groups.all():
            if not show_all and g.teacher_id != request.user.id:
                continue
            groups.append({
                "id": g.id,
                "name": g.name,
                "teacher": g.teacher.get_full_name() or g.teacher.username,
                "schedule": g.schedule,
                "students": g.enrollments.filter(status=Enrollment.Status.ACTIVE).count(),
                "active": g.is_active,
            })
        groups.sort(key=lambda row: _natural_key(row["name"]))
        if groups or show_all:
            rows.append({"id": course.id, "name": course.name, "price": course.price,
                         "duration": course.duration_months, "groups": groups})
    return render(request, "dashboard/courses.html", {"courses": rows, "can_manage": _is_admin(request.user),
                                                     "show_finance": show_all})


@login_required
def report(request):
    if not _is_finance(request.user):
        return _deny()
    try:
        year, month = (int(x) for x in request.GET.get("oy", "").split("-"))
        start = date(year, month, 1)
    except (ValueError, TypeError):
        from django.conf import settings
        from .ledger_dates import focus_month
        start = focus_month(timezone.localdate(), settings.MONTH_CLOSE_DAY)   # 10-sanagacha o'tgan oy hali yig'ilmoqda
    end = (start + timedelta(days=32)).replace(day=1)

    from .ledger import portfolio

    def _percent(paid, due):
        # Yig'ilish foizi: tushgan / kutilgan * 100 (0..100); kutilgan 0 bo'lsa 0
        if not due or due <= 0:
            return 0
        return min(100, int(round(paid * 100 / due)))

    from .billing.engine import accounts
    enrollments = list(
        Enrollment.objects.exclude(status=Enrollment.Status.CANCELLED)
        .select_related("student", "group__course", "group__teacher")
    )
    today = timezone.localdate()
    accs = accounts(enrollments, today)

    def _p(members):
        return portfolio(members, start, today, accs={e.id: accs[e.id] for e in members})

    # Hisobot ikki alohida ko'rinishga bo'lingan (avval aralash edi):
    #   1) SHU OY HISOBI — shu oy uchun hisoblangan, shu oy uchun to'langan (to'lov qachon kiritilganidan qat'i nazar) va qolgan;
    #   2) KASSA — shu oyda qabul qilingan pul (boshqa oylar uchun kiritilganlari ham, alohida ko'rsatiladi);
    #   3) BUGUNGI HOLAT — barcha oylar bo'yicha hozirgi kutilayotgan to'lov.
    rows = []
    for group in Group.objects.filter(is_active=True).select_related("course", "teacher"):
        members = [e for e in enrollments if e.group_id == group.id]
        p = _p(members)
        rows.append({
            "course": group.course.name, "group": group.name,
            "teacher": group.teacher.get_full_name() or group.teacher.username,
            "students": sum(1 for e in members if e.status == Enrollment.Status.ACTIVE),
            "due": p["due"], "paid_month": p["paid"], "debt": p["month_debt"],
            "paid_percent": _percent(p["paid"], p["due"]),
        })

    by_course = {}
    for e in enrollments:
        by_course.setdefault(e.group.course_id, (e.group.course.name, []))[1].append(e)
    subjects = []
    for course_id, (name, members) in by_course.items():
        p = _p(members)
        if not p["due"] and not p["paid"]:
            continue  # shu oyda hisobi yo'q fan ro'yxatni to'ldirmasin
        subjects.append({
            "course": name,
            "students": len({e.student_id for e in members if e.status == Enrollment.Status.ACTIVE}),
            "due": p["due"], "paid_month": p["paid"], "debt": p["month_debt"],
            "paid_percent": _percent(p["paid"], p["due"]),
        })
    subjects.sort(key=lambda x: x["course"])

    total = portfolio(enrollments, start, today, accs=accs)
    # Oy yopilishi: yopilgan (muzlatilgan) qatorlar / jami; muddat — keyingi oyning MONTH_CLOSE_DAY-si
    from django.conf import settings
    from .ledger_dates import add_months
    month_rows_ = [r for acc in accs.values() for r in acc.rows if r["month"] == start and r["rule"] != "adjustment"]
    close_total = len(month_rows_)
    close_done = sum(1 for r in month_rows_ if r["closed"])
    deadline = add_months(start, 1).replace(day=min(settings.MONTH_CLOSE_DAY, 28))
    current_month = today.replace(day=1)
    adjust_total = sum(
        (r["adjustment"] for acc in accs.values() for r in acc.rows if r["month"] == start), Decimal("0"))
    # Kassa: shu oyda (qabul qilingan sana bo'yicha) kiritilgan pul
    month_payments = Payment.objects.valid().filter(paid_at__date__gte=start, paid_at__date__lt=end)
    cash_total = month_payments.aggregate(t=Sum("amount"))["t"] or Decimal("0")
    cash_this = month_payments.filter(for_month=start).aggregate(t=Sum("amount"))["t"] or Decimal("0")
    cash_other = cash_total - cash_this
    methods = [
        {"label": label, "total": month_payments.filter(method=value).aggregate(t=Sum("amount"))["t"] or Decimal("0")}
        for value, label in Payment.Method.choices
    ]
    return render(request, "dashboard/report.html", {
        "methods": methods, "subjects": subjects, "rows": rows,
        "month": start.strftime("%Y-%m"), "month_label": month_label(start),
        "total_due": total["due"], "total_paid_for_month": total["paid"], "month_left": total["month_debt"],
        "paid_percent": _percent(total["paid"], total["due"]), "adjust_total": adjust_total,
        "cash_total": cash_total, "cash_this": cash_this, "cash_other": cash_other,
        "total_debt": total["total_debt"],
        "close_total": close_total, "close_done": close_done, "close_deadline": deadline,
        "close_is_open": start < current_month and close_done < close_total,
        "close_overdue": start < current_month and close_done < close_total and today > deadline,
        "can_close": _is_admin(request.user) and start < current_month and close_done < close_total,
        "month_closed": close_total > 0 and close_done == close_total,
    })


@login_required
def student_enroll(request, student_id):
    if not _is_finance(request.user):
        return _deny()
    student = get_object_or_404(Student, pk=student_id)
    if request.method == "POST":
        form = EnrollForm(request.POST, student=student, user=request.user)
        if form.is_valid():
            discount = form.cleaned_data.get("discount") or Decimal("0")
            for group in form.cleaned_data["groups"]:
                enroll(student, group, discount=discount, user=request.user)
            messages.success(request, f"{student.full_name}: {len(form.cleaned_data['groups'])} ta fan qo'shildi.")
            return redirect("dashboard_student_profile", student_id=student.id)
    else:
        form = EnrollForm(student=student, user=request.user)
    return render(request, "dashboard/form.html", {
        "form": form, "title": f"{student.full_name}: fan qo'shish", "submit": "Qo'shish",
    })


@login_required
def student_edit(request, student_id):
    if not _is_admin(request.user):
        return _deny()
    student = get_object_or_404(Student, pk=student_id)
    if request.method == "POST":
        form = StudentEditForm(request.POST, instance=student)
        if form.is_valid():
            student = form.save()
            if form.cleaned_data["reset_telegram"]:
                student.telegram_id = None
                student.parent_telegram_id = None
                student.save(update_fields=["telegram_id", "parent_telegram_id"])
            messages.success(request, f"{student.full_name} ma'lumotlari saqlandi.")
            return redirect("dashboard_student_profile", student_id=student.id)
    else:
        form = StudentEditForm(instance=student)
    return render(request, "dashboard/form.html", {
        "form": form, "title": f"{student.full_name}: tahrirlash", "submit": "Saqlash",
        "back_url": "dashboard_student_profile", "back_arg": student.id, "back_text": "← Profil",
    })


@login_required
def course_edit(request, course_id):
    if not _is_admin(request.user):
        return _deny()
    course = get_object_or_404(Course, pk=course_id)
    if request.method == "POST":
        form = CourseEditForm(request.POST, instance=course)
        if form.is_valid():
            form.save()
            messages.success(request, "Fan saqlandi.")
            return redirect("dashboard_courses")
    else:
        form = CourseEditForm(instance=course)
    return render(request, "dashboard/form.html", {
        "form": form, "title": f"{course.name}: tahrirlash", "submit": "Saqlash",
        "back_url": "dashboard_courses", "back_text": "← Fanlar",
    })


@login_required
def group_edit(request, group_id):
    if not _is_admin(request.user):
        return _deny()
    group = get_object_or_404(Group.objects.select_related("course"), pk=group_id)
    if request.method == "POST":
        form = GroupEditForm(request.POST, instance=group)
        if form.is_valid():
            form.save()
            messages.success(request, "Guruh saqlandi.")
            return redirect("dashboard_courses")
    else:
        form = GroupEditForm(instance=group)
    return render(request, "dashboard/form.html", {
        "form": form, "title": f"{group.course.name} · {group.name}: tahrirlash", "submit": "Saqlash",
        "back_url": "dashboard_courses", "back_text": "← Fanlar",
    })


@login_required
def payment_cancel(request, payment_id):
    if not _is_admin(request.user):
        return _deny()
    payment = get_object_or_404(Payment.objects.select_related("enrollment__student", "enrollment__group__course"),
                                pk=payment_id)
    student = payment.enrollment.student
    if payment.is_cancelled:
        messages.info(request, "Bu to'lov allaqachon bekor qilingan.")
        return redirect("dashboard_student_profile", student_id=student.id)
    if request.method == "POST":
        form = ReasonForm(request.POST)
        if form.is_valid():
            try:
                payment.cancel(request.user, form.cleaned_data["reason"])
            except ValidationError as exc:
                messages.error(request, exc.messages[0])
            else:
                messages.success(request, f"To'lov bekor qilindi: {payment.amount:,.0f} so'm.")
            return redirect("dashboard_student_profile", student_id=student.id)
    else:
        form = ReasonForm()
    notice = (f"{student.full_name} · {payment.enrollment.group.course.name} · "
              f"{payment.amount:,.0f} so'm · {timezone.localtime(payment.paid_at):%d.%m.%Y}. "
              "To'lov o'chirilmaydi: u «bekor qilingan» deb belgilanadi va hisob-kitobdan chiqariladi.")
    return render(request, "dashboard/form.html", {
        "form": form, "title": "To'lovni bekor qilish", "submit": "Bekor qilish", "notice": notice,
        "back_url": "dashboard_student_profile", "back_arg": student.id, "back_text": "← Profil",
    })


@login_required
def payment_edit(request, payment_id):
    if not _is_admin(request.user):
        return _deny()
    payment = get_object_or_404(
        Payment.objects.select_related("enrollment__student", "enrollment__group__course"), pk=payment_id,
    )
    if payment.is_cancelled:
        messages.info(request, "Bekor qilingan to'lovni tahrirlab bo'lmaydi.")
        return redirect("dashboard_student_profile", student_id=payment.enrollment.student_id)

    student = payment.enrollment.student
    if request.method == "POST":
        form = PaymentEditForm(request.POST, user=request.user, payment=payment)
        if form.is_valid():
            data = form.cleaned_data
            try:
                payment.correct(
                    request.user,
                    enrollment=data["enrollment"],
                    amount=data["amount"],
                    method=data["method"],
                    note=data["note"],
                    reason=data["reason"],
                    paid_on=data.get("paid_on") if (data.get("paid_on") and data["paid_on"] <= timezone.localdate()) else None,
                )
            except ValidationError as exc:
                form.add_error(None, exc.messages[0])
            else:
                messages.success(request, f"To'lov tahrirlandi: {payment.amount:,.0f} so'm.")
                return redirect("dashboard_student_profile", student_id=payment.enrollment.student_id)
    else:
        form = PaymentEditForm(
            user=request.user, payment=payment,
            initial={
                "enrollment": payment.enrollment_id,
                "amount": payment.amount,
                "method": payment.method,
                "note": payment.note,
                "paid_on": timezone.localtime(payment.paid_at).date(),
            },
        )

    notice = (f"{student.full_name} · {payment.enrollment.group.course.name} · "
              f"{timezone.localtime(payment.paid_at):%d.%m.%Y}. "
              "Oldingi qiymatlar tarixda saqlanadi va profilda ko'rinadi.")
    return render(request, "dashboard/form.html", {
        "form": form, "title": "To'lovni tahrirlash", "submit": "Saqlash", "notice": notice,
        "back_url": "dashboard_student_profile", "back_arg": student.id, "back_text": "← Profil",
    })


@login_required
def student_archive(request, student_id):
    if not _is_admin(request.user):
        return _deny()
    student = get_object_or_404(Student, pk=student_id)
    if student.is_archived:
        return redirect("dashboard_student_profile", student_id=student.id)
    debt = student.debt
    if request.method == "POST":
        form = ArchiveForm(request.POST, debt=debt)
        if form.is_valid():
            try:
                student.archive(request.user, form.cleaned_data["reason"])
            except ValidationError as exc:
                messages.error(request, exc.messages[0])
            else:
                messages.success(request, f"{student.full_name} arxivga o'tkazildi.")
            return redirect("dashboard_student_profile", student_id=student.id)
    else:
        form = ArchiveForm(debt=debt)
    active = student.enrollments.filter(status=Enrollment.Status.ACTIVE).count()
    notice = (f"Diqqat: talaba BARCHA fanlardan ({active} ta) chiqadi, ro'yxat va dars jadvalidan ham. "
              "Faqat bitta fandan chiqarish kerak bo'lsa, bekor qilib, profildagi shu fan kartasidagi "
              "«Faqat shu fandan chiqarish» tugmasidan foydalaning. To'lovlar va davomat tarixi saqlanadi, "
              "xohlagan payt arxivdan qaytarish mumkin.")
    return render(request, "dashboard/form.html", {
        "form": form, "title": f"{student.full_name}: arxivlash", "submit": "Arxivlash", "notice": notice,
        "back_url": "dashboard_student_profile", "back_arg": student.id, "back_text": "← Profil",
    })


@login_required
@require_POST
def student_restore(request, student_id):
    if not _is_admin(request.user):
        return _deny()
    student = get_object_or_404(Student, pk=student_id)
    try:
        student.restore(request.user)
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
    else:
        messages.success(request, f"{student.full_name} arxivdan qaytarildi.")
    return redirect("dashboard_student_profile", student_id=student.id)
