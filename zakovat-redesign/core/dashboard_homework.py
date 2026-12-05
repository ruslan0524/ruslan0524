"""Uy vazifalari: ro'yxat, berish va bajarilganini belgilash. Ustoz faqat o'z guruhlari bilan ishlaydi."""
from datetime import timedelta

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .dashboard import _can_use_panel, _visible_groups
from .models import Enrollment, Homework, HomeworkResult
from .notifications import enqueue_telegram

INPUT = {"class": "zk-input"}


def _deny():
    return HttpResponseForbidden("Ruxsat yo'q.")


class HomeworkForm(forms.ModelForm):
    notify = forms.BooleanField(label="O'quvchi va ota-onalarga Telegram orqali yuborish", required=False, initial=True)

    class Meta:
        model = Homework
        fields = ["group", "title", "description", "link", "due_date"]
        labels = {"group": "Guruh", "title": "Vazifa nomi", "description": "Tavsif", "link": "Havola (ixtiyoriy)",
                  "due_date": "Topshirish muddati"}
        widgets = {"group": forms.Select(attrs=INPUT), "title": forms.TextInput(attrs=INPUT),
                   "description": forms.Textarea(attrs={**INPUT, "rows": 4}),
                   "link": forms.URLInput(attrs=INPUT), "due_date": forms.DateInput(attrs={**INPUT, "type": "date"})}

    def __init__(self, *a, user=None, **k):
        super().__init__(*a, **k)
        self.fields["group"].queryset = _visible_groups(user)
        self.fields["group"].label_from_instance = lambda g: f"{g.course.name} · {g.name}"

    def clean_due_date(self):
        d = self.cleaned_data["due_date"]
        if d < timezone.localdate():
            raise forms.ValidationError("Muddat o'tib ketgan sana bo'lmasligi kerak.")
        return d


def _notify(hw):
    text = f"📚 Yangi uy vazifasi\n{hw.group.course.name} · {hw.group.name}\n\n{hw.title}"
    if hw.description:
        text += f"\n{hw.description}"
    if hw.link:
        text += f"\n{hw.link}"
    text += f"\n\nMuddat: {hw.due_date:%d.%m.%Y}"
    chats = set()
    for e in hw.group.enrollments.filter(status=Enrollment.Status.ACTIVE).select_related("student"):
        for c in (e.student.telegram_id, e.student.parent_telegram_id):
            if c:
                chats.add(c)
    for c in chats:
        enqueue_telegram(c, text)
    return len(chats)


@login_required
def homework_list(request):
    if not _can_use_panel(request.user):
        return _deny()
    groups = list(_visible_groups(request.user))
    today = timezone.localdate()
    items = []
    for hw in Homework.objects.filter(group__in=groups).select_related("group__course").order_by("-due_date", "-id")[:60]:
        total = hw.group.enrollments.filter(status=Enrollment.Status.ACTIVE).count()
        done = hw.results.filter(status=HomeworkResult.Status.DONE).count()
        marked = hw.results.count()
        items.append({"hw": hw, "total": total, "done": done, "marked": marked, "overdue": hw.due_date < today,
                      "name": f"{hw.group.course.name} · {hw.group.name}"})
    return render(request, "dashboard/homework_list.html", {"items": items, "can_create": bool(groups)})


@login_required
def homework_create(request):
    if not _can_use_panel(request.user):
        return _deny()
    if request.method == "POST":
        form = HomeworkForm(request.POST, user=request.user)
        if form.is_valid():
            hw = form.save(commit=False)
            hw.created_by = request.user
            hw.save()
            n = _notify(hw) if form.cleaned_data["notify"] else 0
            messages.success(request, "Vazifa berildi." + (f" Telegramga {n} ta xabar navbatga qo'yildi." if n else ""))
            return redirect("dashboard_homework_detail", hw_id=hw.id)
    else:
        form = HomeworkForm(user=request.user, initial={"due_date": timezone.localdate() + timedelta(days=2)})
    return render(request, "dashboard/form.html", {"form": form, "title": "Yangi uy vazifasi", "submit": "Vazifa berish",
                                                   "back_url": "dashboard_homework", "back_text": "Vazifalar"})


@login_required
def homework_detail(request, hw_id):
    if not _can_use_panel(request.user):
        return _deny()
    hw = get_object_or_404(Homework.objects.select_related("group__course"), pk=hw_id,
                           group__in=_visible_groups(request.user))
    enrollments = list(hw.group.enrollments.filter(status=Enrollment.Status.ACTIVE).select_related("student")
                       .order_by("student__full_name"))
    current = {r.enrollment_id: r for r in hw.results.all()}
    if request.method == "POST":
        valid = {c for c, _ in HomeworkResult.Status.choices}
        with transaction.atomic():
            for e in enrollments:
                st = request.POST.get(f"st_{e.id}", "")
                if st in valid:
                    HomeworkResult.objects.update_or_create(homework=hw, enrollment=e, defaults={"status": st})
                elif e.id in current and st == "":
                    current[e.id].delete()
        messages.success(request, "Natijalar saqlandi.")
        return redirect("dashboard_homework_detail", hw_id=hw.id)
    rows = [{"e": e, "name": e.student.full_name, "status": current[e.id].status if e.id in current else ""} for e in enrollments]
    return render(request, "dashboard/homework_detail.html", {"hw": hw, "rows": rows, "statuses": HomeworkResult.Status.choices,
                                                              "name": f"{hw.group.course.name} · {hw.group.name}"})


@login_required
def homework_delete(request, hw_id):
    if request.method != "POST" or not _can_use_panel(request.user):
        return _deny()
    hw = get_object_or_404(Homework, pk=hw_id, group__in=_visible_groups(request.user))
    hw.delete()
    messages.success(request, "Vazifa o'chirildi.")
    return redirect("dashboard_homework")
