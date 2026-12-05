"""Veb paneldagi xodimlar: ustoz qo'shish/tahrirlash va shaxsiy profil."""

from django import forms
from django.contrib import messages
from django.contrib.auth import logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm, SetPasswordForm
from django.http import HttpResponseForbidden
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404, redirect, render

from .dashboard import _sees_finance
from .models import Course, User

INPUT = {"class": "zk-input"}


def _is_admin(user):
    return user.is_superuser or user.role == User.Role.ADMIN


class TeacherForm(forms.ModelForm):
    """Ustoz: F.I.Sh., telefon va fani. Ustoz botga shu telefon raqami bilan kiradi."""

    username = forms.CharField(
        label="F.I.Sh.", max_length=150,
        widget=forms.TextInput(attrs={**INPUT, "placeholder": "Masalan: Karimov Jasur", "autocomplete": "off"}),
    )
    phone = forms.CharField(
        label="Telefon raqam", max_length=20,
        widget=forms.TextInput(attrs={**INPUT, "inputmode": "tel", "placeholder": "+998901234567"}),
    )
    subject = forms.ModelChoiceField(
        label="Fani", queryset=Course.objects.filter(is_active=True), empty_label="Fanni tanlang",
        widget=forms.Select(attrs=INPUT),
    )

    class Meta:
        model = User
        fields = ["username", "phone", "subject"]


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["username", "phone"]
        labels = {"username": "Ism va familiya", "phone": "Telefon"}
        widgets = {
            "username": forms.TextInput(attrs=INPUT),
            "phone": forms.TextInput(attrs=INPUT),
        }


@login_required
def teacher_create(request):
    if not _is_admin(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")
    user = User(role=User.Role.TEACHER)
    if request.method == "POST":
        form = TeacherForm(request.POST, instance=user)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_unusable_password()  # ustoz parolsiz, Telegram orqali kiradi
            user.save()
            messages.success(request, f"Ustoz qo'shildi: {user.username}")
            return redirect("dashboard_teachers")
    else:
        form = TeacherForm(instance=user)
    return render(request, "dashboard/form.html", {
        "form": form, "title": "Yangi ustoz", "submit": "Saqlash",
        "notice": "Ustoz botga /start yozib, shu telefon raqamini yuboradi. Keyin unga guruh biriktiriladi.",
        "back_url": "dashboard_teachers", "back_text": "← Ustozlar",
    })


@login_required
def teacher_edit(request, user_id):
    if not _is_admin(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")
    teacher = get_object_or_404(User, pk=user_id, role__in=[User.Role.TEACHER, User.Role.ADMIN])
    if request.method == "POST":
        form = TeacherForm(request.POST, instance=teacher)
        if form.is_valid():
            form.save()
            messages.success(request, "Ustoz ma'lumotlari saqlandi.")
            return redirect("dashboard_teachers")
    else:
        form = TeacherForm(instance=teacher)
    return render(request, "dashboard/form.html", {
        "form": form, "title": f"{teacher.username}: tahrirlash", "submit": "Saqlash",
        "back_url": "dashboard_teachers", "back_text": "← Ustozlar",
    })


@login_required
def my_profile(request):
    """Har qanday xodim o'z ism, telefon va parolini o'zgartiradi."""
    user = request.user
    # Ustoz parolsiz yaratiladi (bot havolasi bilan kiradi): birinchi marta eski parolsiz o'rnatadi, keyin /kirish/ dan kira oladi
    has_password = user.has_usable_password()
    PasswordForm = PasswordChangeForm if has_password else SetPasswordForm
    if request.method == "POST" and request.POST.get("section") == "password":
        info_form = ProfileForm(instance=user)
        password_form = PasswordForm(user, request.POST)
        if password_form.is_valid():
            password_form.save()
            update_session_auth_hash(request, user)  # parol o'zgargach sessiya uzilmasin
            messages.success(request, "Parol yangilandi.")
            return redirect("dashboard_me")
    elif request.method == "POST":
        info_form = ProfileForm(request.POST, instance=user)
        password_form = PasswordForm(user)
        if info_form.is_valid():
            info_form.save()
            messages.success(request, "Profil saqlandi.")
            return redirect("dashboard_me")
    else:
        info_form = ProfileForm(instance=user)
        password_form = PasswordForm(user)

    labels = {"old_password": "Eski parol", "new_password1": "Yangi parol (kamida 8 belgi)",
              "new_password2": "Yangi parolni takrorlang"}
    for name, field in password_form.fields.items():
        field.label = labels.get(name, field.label)
        field.help_text = ""
        field.widget.attrs.pop("autofocus", None)  # telefonda sahifa ochilganda klaviatura chiqib ketmasin
        field.widget.attrs.update({"class": "zk-input w-full", "autocomplete": "current-password" if name == "old_password" else "new-password"})

    return render(request, "dashboard/me.html", {
        "info_form": info_form,
        "password_form": password_form,
        "has_password": has_password,
        "is_finance": _sees_finance(user),
        "role_label": user.get_role_display() if hasattr(user, "get_role_display") else user.role,
    })


@login_required
@require_POST
def logout_view(request):
    """Paneldan chiqish: sessiya to'liq tozalanadi (umumiy telefonda ham xavfsiz)."""
    logout(request)
    return redirect("staff_login")
