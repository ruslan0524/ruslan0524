"""Chiqimlar: ijara, kommunal, oylik va boshqalar. Sof foyda uchun asos."""

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .dashboard import _sees_finance
from .dashboard_forms import INPUT, _is_admin
from .models import AuditLog, Expense


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ["category", "title", "amount", "spent_on", "note"]
        labels = {"category": "Turi", "title": "Nomi", "amount": "Summa (so'm)", "spent_on": "Sana", "note": "Qo'shimcha"}
        widgets = {
            "category": forms.Select(attrs=INPUT),
            "title": forms.TextInput(attrs={**INPUT, "placeholder": "Masalan: Mart oyi ijarasi"}),
            "amount": forms.NumberInput(attrs={**INPUT, "inputmode": "numeric"}),
            "spent_on": forms.DateInput(attrs={**INPUT, "type": "date"}, format="%Y-%m-%d"),
            "note": forms.TextInput(attrs=INPUT),
        }


@login_required
def expenses_view(request):
    if not _sees_finance(request.user):
        return HttpResponseForbidden("Ruxsat yo'q.")
    if request.method == "POST":
        form = ExpenseForm(request.POST)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.recorded_by = request.user
            expense.save()
            messages.success(request, "Chiqim saqlandi.")
            return redirect("dashboard_expenses")
    else:
        form = ExpenseForm(initial={"spent_on": timezone.localdate()})
    month = timezone.localdate().replace(day=1)
    rows = Expense.objects.order_by("-spent_on", "-id")[:100]
    month_total = sum((e.amount for e in Expense.objects.filter(spent_on__gte=month)), 0)
    return render(request, "dashboard/chiqimlar.html", {"form": form, "rows": rows, "month_total": month_total})


@login_required
@require_POST
def expense_delete(request, expense_id):
    if not _is_admin(request.user):
        return HttpResponseForbidden("Faqat administrator o'chira oladi.")
    expense = get_object_or_404(Expense, pk=expense_id)
    # Chiqim o'chirilgach iz qolmasligi uchun nima o'chirilgani jurnalga yoziladi.
    AuditLog.objects.create(
        user=request.user, action=AuditLog.Action.EXPENSE_DELETE,
        reason=f"{expense.get_category_display()}: {expense.title} — {expense.amount:.0f} so'm, {expense.spent_on:%d.%m.%Y}"[:200],
    )
    expense.delete()
    messages.success(request, "Chiqim o'chirildi.")
    return redirect("dashboard_expenses")
