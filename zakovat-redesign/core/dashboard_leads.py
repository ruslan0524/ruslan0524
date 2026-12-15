"""Lidlar voronkasi (faqat admin/moliya): qo'shish, bosqichni o'zgartirish, yozilishga aylantirish."""
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .dashboard_forms import _is_finance
from .models import Group, Lead, LeadNote, User
from .phones import canonical_phone
from .students_service import enroll, get_or_attach_student

INPUT = {"class": "zk-input"}


def _deny():
    return HttpResponseForbidden("Ruxsat yo'q.")


class LeadForm(forms.ModelForm):
    trial_at = forms.DateTimeField(label="Sinov darsi vaqti", required=False, input_formats=["%Y-%m-%dT%H:%M"],
                                   widget=forms.DateTimeInput(format="%Y-%m-%dT%H:%M", attrs={**INPUT, "type": "datetime-local"}))

    class Meta:
        model = Lead
        fields = ["full_name", "phone", "course", "source", "stage", "assigned_to", "next_contact", "trial_at", "note"]
        widgets = {"full_name": forms.TextInput(attrs=INPUT), "phone": forms.TextInput(attrs={**INPUT, "inputmode": "tel"}),
                   "course": forms.Select(attrs=INPUT), "source": forms.Select(attrs=INPUT), "stage": forms.Select(attrs=INPUT),
                   "assigned_to": forms.Select(attrs=INPUT),
                   "next_contact": forms.DateInput(attrs={**INPUT, "type": "date"}), "note": forms.TextInput(attrs=INPUT)}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["assigned_to"].queryset = User.objects.filter(role__in=["admin", "finance"], is_active=True).order_by("first_name", "username")
        self.fields["assigned_to"].label_from_instance = lambda u: u.get_full_name() or u.username
        self.fields["assigned_to"].empty_label = "Biriktirilmagan"

    def clean_phone(self):
        phone = canonical_phone(self.cleaned_data["phone"])
        if not phone:
            raise forms.ValidationError("Telefon raqamini to'g'ri kiriting, masalan +998901234567.")
        return phone


@login_required
def leads_board(request):
    if not _is_finance(request.user):
        return _deny()
    q = (request.GET.get("q") or "").strip()
    qs = Lead.objects.select_related("course", "assigned_to")
    mine = request.GET.get("m") == "1"
    if mine:
        qs = qs.filter(assigned_to=request.user)
    if q:
        from .student_search import name_matches, digits
        ids = [l.id for l in Lead.objects.only("id", "full_name", "phone")
               if name_matches(l.full_name, q) or (len(digits(q)) >= 3 and digits(q) in digits(l.phone))]
        qs = qs.filter(id__in=ids)
    today = timezone.localdate()
    cols = []
    for code, label in Lead.Stage.choices:
        items = list(qs.filter(stage=code)[:100])
        for l in items:
            l.due = bool(l.next_contact and l.next_contact <= today and code in ("new", "contacted", "trial"))
        cols.append({"code": code, "label": label, "items": items, "count": qs.filter(stage=code).count()})
    total = Lead.objects.count()
    enrolled = Lead.objects.filter(stage="enrolled").count()
    conv = int(round(enrolled * 100 / total)) if total else 0
    open_stages = ["new", "contacted", "trial"]
    tasks = list(Lead.objects.filter(next_contact__lte=today, stage__in=open_stages).select_related("assigned_to")
                 .order_by("next_contact")[:12])
    due = Lead.objects.filter(next_contact__lte=today, stage__in=open_stages).count()
    return render(request, "dashboard/leads.html", {"cols": cols, "q": q, "total": total, "conv": conv, "due": due,
                                                    "tasks": tasks, "mine": mine, "today": today})


@login_required
def lead_form(request, lead_id=None):
    if not _is_finance(request.user):
        return _deny()
    lead = get_object_or_404(Lead, pk=lead_id) if lead_id else None
    form = LeadForm(request.POST or None, instance=lead)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        if not lead:
            obj.created_by = request.user
        obj.save()
        messages.success(request, "Lid saqlandi.")
        return redirect("dashboard_leads")
    groups = []
    if lead and lead.stage != "enrolled":
        groups = list(Group.objects.filter(is_active=True).select_related("course"))
    notes = list(lead.notes.select_related("created_by")[:30]) if lead else []
    return render(request, "dashboard/lead_form.html", {"form": form, "lead": lead, "groups": groups, "notes": notes,
                                                         "kinds": LeadNote.Kind.choices,
                                                         "title": "Lidni tahrirlash" if lead else "Yangi lid"})


@login_required
def lead_stage(request, lead_id):
    if request.method != "POST" or not _is_finance(request.user):
        return _deny()
    lead = get_object_or_404(Lead, pk=lead_id)
    stage = request.POST.get("stage", "")
    if stage in {c for c, _ in Lead.Stage.choices} and stage != "enrolled":
        lead.stage = stage
        if stage == "lost":
            lead.lost_reason = (request.POST.get("reason") or "")[:200]
        lead.save()
    return redirect("dashboard_leads")


@login_required
def lead_convert(request, lead_id):
    """Lidni o'quvchiga aylantiradi va tanlangan guruhga yozadi."""
    if request.method != "POST" or not _is_finance(request.user):
        return _deny()
    lead = get_object_or_404(Lead, pk=lead_id)
    group = get_object_or_404(Group, pk=request.POST.get("group") or 0, is_active=True)
    student, _new, err = get_or_attach_student(lead.full_name, lead.phone)
    if err:
        messages.error(request, err)
        return redirect("dashboard_lead_edit", lead_id=lead.id)
    enroll(student, group, joined_on=timezone.localdate(), user=request.user)
    lead.stage = Lead.Stage.ENROLLED
    lead.student = student
    lead.save()
    messages.success(request, f"{student.full_name} «{group}» guruhiga yozildi.")
    return redirect("dashboard_student_profile", student_id=student.id)


@login_required
def lead_note(request, lead_id):
    """Aloqa tarixiga yozuv qo'shadi. «Yangi» lid avtomatik «Aloqa qilindi» bo'ladi; keyingi aloqa sanasi ixtiyoriy."""
    if request.method != "POST" or not _is_finance(request.user):
        return _deny()
    lead = get_object_or_404(Lead, pk=lead_id)
    text = " ".join((request.POST.get("text") or "").split())[:300]
    kind = request.POST.get("kind", "")
    if len(text) < 2:
        messages.error(request, "Aloqa natijasini yozing.")
        return redirect("dashboard_lead_edit", lead_id=lead.id)
    LeadNote.objects.create(lead=lead, kind=kind if kind in {c for c, _ in LeadNote.Kind.choices} else "note",
                            text=text, created_by=request.user)
    nxt = request.POST.get("next_contact", "")
    try:
        lead.next_contact = timezone.datetime.fromisoformat(nxt).date() if nxt else None
    except ValueError:
        pass
    if lead.stage == Lead.Stage.NEW:
        lead.stage = Lead.Stage.CONTACTED
    if not lead.assigned_to_id:
        lead.assigned_to = request.user
    lead.save()
    messages.success(request, "Aloqa qayd etildi.")
    return redirect("dashboard_lead_edit", lead_id=lead.id)
