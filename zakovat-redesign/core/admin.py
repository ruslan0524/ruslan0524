from .phones import student_matches_query as _smq
from django import forms as _forms
from django.core.exceptions import ValidationError as _VErr
from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group as AuthGroup
from django.urls import reverse
from django.utils.html import format_html

from .models import (
    AuditLog, Attendance, Course, Enrollment, EnrollmentDiscount, EnrollmentPrice, FinancialAdjustment, Group, Lesson,
    AttendanceRequest, MonthlyCharge, OutboxMessage, Payment, PaymentRevision, Student, Test, TestResult, ThemeSettings, User,
)

admin.site.site_header = "Zakovat boshqaruvi"
admin.site.site_title = "Zakovat"
admin.site.index_title = "Boshqaruv"
admin.site.index_template = "admin/zakovat_index.html"
admin.site.unregister(AuthGroup)


def money_text(value) -> str:
    """1500000 -> '1 500 000 so'm'"""
    return f"{value:,.0f}".replace(",", " ") + " so'm"


def badge(text, kind="muted"):
    """Rangli holat belgisi: ok, warn, bad, info, muted."""
    return format_html('<span class="zk-badge zk-{}">{}</span>', kind, text)


def balance_badge(balance):
    if balance > 0:
        return format_html('<b style="color:#dc2626">Qarz: {}</b>', money_text(balance))
    if balance < 0:
        return format_html('<b style="color:#16a34a">Ortiqcha: {}</b>', money_text(-balance))
    return format_html('<b style="color:#16a34a">To\'liq to\'langan</b>')


class DebtFilter(admin.SimpleListFilter):
    title = "Qarzdorlik"
    parameter_name = "debt"

    def lookups(self, request, model_admin):
        return [
            ("debtor", "Qarzdorlar"),
            ("paid", "To'liq to'langan"),
            ("extra", "Ortiqcha to'lov"),
        ]

    def queryset(self, request, queryset):
        value = self.value()
        if value is None:
            return queryset
        from .billing.engine import accounts
        matched = []
        for eid, acc in accounts(queryset).items():  # bitta hisob: so'rovlar soni yozilishlar soniga bog'liq emas
            if value == "debtor" and acc.debt > 0:
                matched.append(eid)
            elif value == "paid" and acc.debt == 0 and acc.unallocated == 0:
                matched.append(eid)
            elif value == "extra" and acc.unallocated > 0:
                matched.append(eid)
        return queryset.filter(id__in=matched)


def _is_admin_role(request) -> bool:
    user = request.user
    return bool(user.is_active and (user.is_superuser or getattr(user, "role", None) == User.Role.ADMIN))


class AdminRoleAccess:
    """«Admin» roli talaba, fan, guruh va yozilishlarni ko'ra, qo'sha va tahrirlay oladi.

    O'chirish bundan mustasno: u faqat «Rahbar» (superuser) uchun qoladi, chunki
    talabani o'chirish uning davomat va yozilish tarixini ham o'chiradi.
    Moliya xodimi va ustoz uchun hech narsa o'zgarmaydi.
    """

    def has_module_permission(self, request):
        return _is_admin_role(request) or super().has_module_permission(request)

    def has_view_permission(self, request, obj=None):
        return _is_admin_role(request) or super().has_view_permission(request, obj)

    def has_add_permission(self, request, *args, **kwargs):
        return _is_admin_role(request) or super().has_add_permission(request, *args, **kwargs)

    def has_change_permission(self, request, obj=None):
        return _is_admin_role(request) or super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        # v77.1: o'quvchi, fan, guruh, yozilish va test o'chirilmaydi — CASCADE davomat va test natijalarini
        # ham olib ketadi. O'rniga: o'quvchini arxivlash, yozilishni bekor qilish, guruhni nofaol qilish.
        return False


ROLE_CHOICES = [
    ("teacher", "Ustoz"),
    ("admin", "Admin"),
    ("finance", "Moliya xodimi"),
    ("rahbar", "Rahbar"),
]


def _apply_role(user, rol):
    """Tanlangan rolga qarab rol va huquqlarni belgilaydi."""
    if rol == "rahbar":
        user.role = User.Role.ADMIN
        user.is_superuser = True
        user.is_staff = True
    else:
        user.role = rol
        user.is_superuser = False
        user.is_staff = rol == User.Role.ADMIN   # moliya xodimi Django admin'iga kirmaydi (panel orqali ishlaydi)


class _RoleMixin:
    def _initial_role(self, instance):
        if instance.pk and instance.is_superuser:
            return "rahbar"
        return instance.role or "teacher"

    def save(self, commit=True):
        user = super().save(commit=False)
        _apply_role(user, self.cleaned_data["rol"])
        if commit:
            user.save()
            self.save_m2m()
        return user


class UserChangeRoleForm(_RoleMixin, forms.ModelForm):
    rol = forms.ChoiceField(label="Rol", choices=ROLE_CHOICES)

    class Meta:
        model = User
        fields = ["username", "phone", "is_active"]
        labels = {"username": "Ism va familiya", "phone": "Telefon"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["rol"].initial = self._initial_role(self.instance)


class UserCreateRoleForm(_RoleMixin, UserCreationForm):
    rol = forms.ChoiceField(label="Rol", choices=ROLE_CHOICES)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ["username", "phone"]
        labels = {"username": "Ism va familiya", "phone": "Telefon"}


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    form = UserChangeRoleForm
    add_form = UserCreateRoleForm

    add_fieldsets = (
        (None, {"fields": ("username", "phone", "rol", "password1", "password2")}),
    )
    fieldsets = (
        (None, {"fields": ("username", "phone", "rol", "is_active", "parol_havolasi")}),
    )
    readonly_fields = ("parol_havolasi",)
    save_on_top = True  # Saqlash va O'chirish tugmalari sahifa tepasida ham chiqadi
    list_display = ("username", "role", "phone", "is_active")
    list_filter = ("role", "is_active")
    search_fields = ("username", "first_name", "last_name", "phone")
    list_per_page = 30

    def parol_havolasi(self, obj):
        if not obj or not obj.pk:
            return "-"
        url = reverse("admin:auth_user_password_change", args=[obj.pk])
        return format_html('<a href="{}">Parolni o\'zgartirish</a>', url)

    parol_havolasi.short_description = "Parol"



class _EnrollmentInlineBase(AdminRoleAccess, admin.TabularInline):
    """Yozilish faqat ko'rsatiladi: qo'shish «Yozilishlar» bo'limida yoki veb panelda (narx va jadval tekshiruvi
    bilan), o'chirish yo'q."""
    model = Enrollment
    extra = 0
    can_delete = False
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


class EnrollmentInline(_EnrollmentInlineBase):
    fields = ("group", "status", "billing_start_date", "left_at")
    readonly_fields = fields


class StudentAdminForm(_forms.ModelForm):
    class Meta:
        model = Student
        fields = "__all__"

    def clean(self):
        from .names import normalize_username
        from .phones import canonical_phone, find_student_by_phone
        data = super().clean()
        phone = canonical_phone(data.get("phone") or "")
        data["phone"] = phone
        key = normalize_username(data.get("full_name") or "")
        if key and any(s.pk != self.instance.pk and normalize_username(s.full_name) == key for s in Student.objects.all()):
            raise _VErr("Bu F.I.Sh. bilan profil allaqachon bor. Uni tahrirlang yoki birlashtiring.")
        return data


@admin.register(Student)
class StudentAdmin(AdminRoleAccess, admin.ModelAdmin):
    form = StudentAdminForm
    search_help_text = "Ism yoki telefon raqam bo'yicha qidiring (format farqi yo'q)"

    def get_search_results(self, request, queryset, search_term):
        if not search_term:
            return queryset, False
        ids = [s.id for s in queryset if _smq(s, search_term)]
        return queryset.filter(pk__in=ids), False
    list_display = ("full_name", "phone", "parent_phone", "status_badge", "created_at")
    list_filter = ("status",)
    search_fields = ("full_name", "phone", "parent_phone")
    readonly_fields = ("archived_at", "archived_by", "archive_reason")
    list_per_page = 30
    inlines = [EnrollmentInline]

    @admin.display(description="Holat")
    def status_badge(self, obj):
        kinds = {Student.Status.ACTIVE: "ok", Student.Status.PAUSED: "warn", Student.Status.LEFT: "muted"}
        return badge(obj.get_status_display(), kinds.get(obj.status, "muted"))


@admin.register(Course)
class CourseAdmin(AdminRoleAccess, admin.ModelAdmin):
    list_display = ("name", "price_display", "duration_months", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)

    @admin.display(description="Narxi")
    def price_display(self, obj):
        return money_text(obj.price)


class GroupEnrollmentInline(_EnrollmentInlineBase):
    fields = ("student", "status", "billing_start_date", "left_at")
    readonly_fields = fields


@admin.register(Group)
class GroupAdmin(AdminRoleAccess, admin.ModelAdmin):
    list_display = ("name", "course", "teacher", "schedule", "students_count", "is_active")
    list_filter = ("is_active", "course", "teacher")
    search_fields = ("name", "course__name")
    list_per_page = 30
    inlines = [GroupEnrollmentInline]

    @admin.display(description="Talabalar")
    def students_count(self, obj):
        return obj.enrollments.filter(status=Enrollment.Status.ACTIVE).count()


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    can_delete = False
    fields = ("amount", "method", "note", "recorded_by", "paid_at", "cancelled_at", "cancel_reason")
    readonly_fields = ("recorded_by", "paid_at", "cancelled_at", "cancel_reason")

    def has_change_permission(self, request, obj=None):
        return False  # mavjud to'lov o'zgartirilmaydi: xato bo'lsa bekor qilinib, yangisi kiritiladi

    def has_delete_permission(self, request, obj=None):
        return False


class _ReadonlyInline(admin.TabularInline):
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


class PriceHistoryInline(_ReadonlyInline):
    model = EnrollmentPrice
    fields = ("effective_month", "monthly_price", "source", "reason", "created_by", "created_at")
    readonly_fields = fields


class DiscountInline(_ReadonlyInline):
    model = EnrollmentDiscount
    fields = ("kind", "value", "start_month", "end_month", "reason", "created_by", "stopped_at", "stop_reason")
    readonly_fields = fields


class AdjustmentInline(_ReadonlyInline):
    model = FinancialAdjustment
    fields = ("month", "amount", "reason", "created_by", "created_at")
    readonly_fields = fields


class ClosedMonthInline(_ReadonlyInline):
    model = MonthlyCharge
    fields = ("month", "base_price", "lessons_billed", "lessons_total", "discount_amount", "amount", "rule",
              "closed_at")
    readonly_fields = fields


class EnrollmentAdminForm(forms.ModelForm):
    class Meta:
        model = Enrollment
        fields = "__all__"

    def clean(self):
        from .billing.services import check_group_billable
        data = super().clean()
        if self.instance.pk is None:
            group = data.get("group")
            if group is not None:
                try:
                    check_group_billable(group)
                except _VErr as exc:
                    raise _VErr(exc.messages)
        elif self.instance.status != Enrollment.Status.ACTIVE and data.get("status") == Enrollment.Status.ACTIVE:
            raise _VErr("Qayta faollashtirish veb panelda «Guruhga qo'shish» orqali bajariladi "
                        "(eski davr hisobi yopiladi, yangi davr to'g'ri boshlanadi).")
        return data


@admin.register(Enrollment)
class EnrollmentAdmin(AdminRoleAccess, admin.ModelAdmin):
    form = EnrollmentAdminForm
    list_display = ("student", "group", "status_badge", "price", "paid", "finance")
    list_filter = (DebtFilter, "status", "group__course", "group")
    search_fields = ("student__full_name", "group__name")
    list_per_page = 30
    inlines = [PaymentInline, PriceHistoryInline, DiscountInline, AdjustmentInline, ClosedMonthInline]

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("student", "group__course")

    def get_readonly_fields(self, request, obj=None):
        base = ("entered_at", "source", "amount_due", "amount_paid", "balance", "cancelled_at", "cancelled_by",
                "cancel_reason", "discount")
        if obj is not None:  # hisob boshlanish sanasi va guruh o'zgarsa o'tgan oylar qayta yoziladi
            return ("student", "group", "billing_start_date") + base
        return base

    def get_changelist(self, request, **kwargs):
        from django.contrib.admin.views.main import ChangeList

        class AccountChangeList(ChangeList):
            def get_results(self, *args, **kw):
                super().get_results(*args, **kw)
                from .billing.engine import attach_accounts
                attach_accounts(self.result_list)  # sahifadagi barcha qatorlar bitta hisobda
        return AccountChangeList

    def save_model(self, request, obj, form, change):
        if not change:
            obj.source = Enrollment.Source.ADMIN
        super().save_model(request, obj, form, change)

    @admin.display(description="Holat")
    def status_badge(self, obj):
        kinds = {Enrollment.Status.ACTIVE: "ok", Enrollment.Status.COMPLETED: "info", Enrollment.Status.LEFT: "muted",
                 Enrollment.Status.CANCELLED: "bad"}
        return badge(obj.get_status_display(), kinds.get(obj.status, "muted"))

    @admin.display(description="Hisoblangan")
    def price(self, obj):
        return money_text(obj.amount_due)

    @admin.display(description="To'langan")
    def paid(self, obj):
        return money_text(obj.amount_paid)

    @admin.display(description="Moliya")
    def finance(self, obj):
        if obj.debt > 0:
            return format_html('<b style="color:#dc2626">Qarz: {}</b>', money_text(obj.debt))
        return balance_badge(obj.balance)


class AttendanceInline(admin.TabularInline):
    model = Attendance
    extra = 0
    can_delete = False  # davomat tarixi o'chirilmaydi; xato bo'lsa holati o'zgartiriladi
    fields = ("enrollment", "status", "marked_by")
    readonly_fields = ("marked_by",)


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ("group", "date", "topic")
    list_filter = ("group",)
    search_fields = ("topic", "group__name")
    date_hierarchy = "date"
    list_per_page = 30
    inlines = [AttendanceInline]

    def has_delete_permission(self, request, obj=None):
        return False  # dars o'chirilsa, uning davomati ham o'chadi


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ("enrollment", "lesson", "status_badge", "marked_by", "marked_at")
    list_filter = ("status", "lesson__group")
    search_fields = ("enrollment__student__full_name",)
    readonly_fields = ("marked_by", "marked_at")
    list_per_page = 50

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description="Holat")
    def status_badge(self, obj):
        kinds = {
            Attendance.Status.PRESENT: "ok",
            Attendance.Status.ABSENT: "bad",
            Attendance.Status.LATE: "warn",
            Attendance.Status.EXCUSED: "info",
        }
        return badge(obj.get_status_display(), kinds.get(obj.status, "muted"))

    def save_model(self, request, obj, form, change):
        if not obj.marked_by_id:
            obj.marked_by = request.user
        super().save_model(request, obj, form, change)


class PaymentRevisionInline(admin.TabularInline):
    """Tahrirlash tarixi: faqat o'qish uchun. Tahrirlash veb panelda («✏️») qilinadi."""

    model = PaymentRevision
    extra = 0
    can_delete = False
    fields = ("edited_at", "edited_by", "reason", "old_enrollment", "old_amount", "old_method", "old_note")
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("enrollment", "amount_display", "method", "recorded_by", "paid_at", "holat")
    list_filter = ("method", "paid_at")
    search_fields = ("enrollment__student__full_name", "note")
    date_hierarchy = "paid_at"
    list_per_page = 30
    inlines = [PaymentRevisionInline]

    def get_readonly_fields(self, request, obj=None):
        base = ("recorded_by", "paid_at", "cancelled_at", "cancelled_by", "cancel_reason")
        # Qayd etilgan to'lov o'zgartirilmaydi va o'chirilmaydi: xato bo'lsa panelda «bekor qilinadi»
        return base + ("enrollment", "amount", "method", "note") if obj else base

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description="Holat")
    def holat(self, obj):
        return badge("Bekor qilingan", "warn") if obj.is_cancelled else badge("Amalda", "ok")

    @admin.display(description="Summa")
    def amount_display(self, obj):
        return money_text(obj.amount)

    def save_model(self, request, obj, form, change):
        if not obj.recorded_by_id:
            obj.recorded_by = request.user
        super().save_model(request, obj, form, change)


class TestResultFormSet(forms.BaseInlineFormSet):
    """Talabalar faqat shu testning guruhidan bo'lishi kerak (yangi test qo'shishda ham tekshiriladi)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Talaba ro'yxatida faqat shu testning guruhidagi faol talabalar chiqadi
        group_id = self.instance.group_id
        if group_id:
            qs = Enrollment.objects.filter(group_id=group_id, status=Enrollment.Status.ACTIVE).select_related("student")
            for form in list(self.forms) + [self.empty_form]:
                if "enrollment" in form.fields:
                    form.fields["enrollment"].queryset = qs

    def clean(self):
        super().clean()
        group_id = self.instance.group_id
        if not group_id:
            return
        for form in self.forms:
            data = getattr(form, "cleaned_data", None) or {}
            enrollment = data.get("enrollment")
            if enrollment and not data.get("DELETE") and enrollment.group_id != group_id:
                raise forms.ValidationError(f"{enrollment.student.full_name} bu guruhga yozilmagan.")


class TestResultInline(admin.TabularInline):
    model = TestResult
    formset = TestResultFormSet
    extra = 0
    fields = ("enrollment", "score", "recorded_by")
    readonly_fields = ("recorded_by",)


@admin.register(Test)
class TestAdmin(AdminRoleAccess, admin.ModelAdmin):
    list_display = ("title", "group", "date", "max_score", "results_count")
    list_filter = ("group", "date")
    search_fields = ("title", "group__name")
    date_hierarchy = "date"
    list_per_page = 30
    inlines = [TestResultInline]

    @admin.display(description="Natijalar")
    def results_count(self, obj):
        return obj.results.count()

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)
        for obj in formset.deleted_objects:
            obj.delete()
        for obj in instances:
            if not obj.recorded_by_id:
                obj.recorded_by = request.user
            obj.save()
        formset.save_m2m()


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    """Faqat o'qish uchun: amallar tarixi o'zgartirilmaydi va o'chirilmaydi."""

    list_display = ("created_at", "action", "user", "student", "reason")
    list_filter = ("action", "created_at")
    search_fields = ("student__full_name", "reason", "user__username")
    date_hierarchy = "created_at"
    list_per_page = 30

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class ThemeSettingsForm(forms.ModelForm):
    class Meta:
        model = ThemeSettings
        fields = ["primary_color", "accent_color", "background_color", "payment_card", "card_holder"]
        widgets = {
            "primary_color": forms.TextInput(attrs={"type": "color", "style": "height:44px;width:90px;padding:2px"}),
            "accent_color": forms.TextInput(attrs={"type": "color", "style": "height:44px;width:90px;padding:2px"}),
            "background_color": forms.TextInput(attrs={"type": "color", "style": "height:44px;width:90px;padding:2px"}),
        }


@admin.register(ThemeSettings)
class ThemeSettingsAdmin(admin.ModelAdmin):
    form = ThemeSettingsForm
    list_display = ("__str__",)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        obj = ThemeSettings.get_or_create_default()
        from django.shortcuts import redirect
        from django.urls import reverse
        return redirect(reverse("admin:core_themesettings_change", args=[obj.pk]))


@admin.register(AttendanceRequest)
class AttendanceRequestAdmin(admin.ModelAdmin):
    list_display = ("group", "lesson_date", "kind", "status", "requested_by", "created_at", "resolved_by")
    list_filter = ("status", "kind")
    readonly_fields = [f.name for f in AttendanceRequest._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(OutboxMessage)
class OutboxMessageAdmin(admin.ModelAdmin):
    """Telegram navbati: faqat ko'rish (yuborilmagan xabarlarni topish uchun)."""
    list_display = ("chat_id", "short_text", "status", "attempts", "created_at", "sent_at")
    list_filter = ("status",)
    readonly_fields = [f.name for f in OutboxMessage._meta.fields]

    @admin.display(description="Matn")
    def short_text(self, obj):
        return obj.text[:60]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


from .models import Homework, Lead  # noqa: E402


@admin.register(Homework)
class HomeworkAdmin(admin.ModelAdmin):
    list_display = ("title", "group", "due_date", "created_by")
    list_filter = ("group",)
    search_fields = ("title",)


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ("full_name", "phone", "course", "stage", "source", "next_contact")
    list_filter = ("stage", "source", "course")
    search_fields = ("full_name", "phone")


from .models import PromoCode, PromoRedemption  # noqa: E402


@admin.register(PromoCode)
class PromoCodeAdmin(AdminRoleAccess, admin.ModelAdmin):
    list_display = ("code", "kind", "value", "months", "used_display", "max_uses", "valid_until", "is_active", "note")
    list_filter = ("is_active", "kind")
    search_fields = ("code", "note")

    @admin.display(description="Ishlatilgan")
    def used_display(self, obj):
        return obj.used


@admin.register(PromoRedemption)
class PromoRedemptionAdmin(AdminRoleAccess, admin.ModelAdmin):
    list_display = ("promo", "enrollment", "created_at", "created_by")
    readonly_fields = ("promo", "enrollment", "created_at", "created_by")

    def has_add_permission(self, request, *args, **kwargs):
        return False
