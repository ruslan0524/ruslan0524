"""Xodimlarga lid eslatmalari: sinov darsi (kun boshida) va qayta aloqa vazifalari. Bir lid uchun kuniga bir marta."""
from collections import defaultdict

from django.utils import timezone

from .models import Lead, User
from .notifications import enqueue_telegram

OPEN = ["new", "contacted", "trial"]


def _recipients(lead, staff):
    """Mas'ul menejer (Telegrami bo'lsa), bo'lmasa barcha admin/moliya xodimlari."""
    if lead.assigned_to_id and lead.assigned_to.telegram_id:
        return [lead.assigned_to]
    return staff


def send_lead_reminders(today=None, dry_run=False):
    """Natija: {'trial': n, 'callback': n, 'recipients': n}. Xabarlar xodim bo'yicha bitta yig'ma matnga jamlanadi."""
    today = today or timezone.localdate()
    staff = list(User.objects.filter(role__in=["admin", "finance"], is_active=True, telegram_id__isnull=False))
    lines = defaultdict(list)  # xodim.id -> [matn]
    users = {u.id: u for u in staff}
    sent_trial, sent_cb = [], []

    trials = Lead.objects.filter(stage="trial", trial_at__date=today).exclude(trial_reminded_on=today).select_related("assigned_to")
    for lead in trials.order_by("trial_at"):
        at = timezone.localtime(lead.trial_at)
        for u in _recipients(lead, staff):
            users[u.id] = u
            lines[u.id].append(f"🎓 {at:%H:%M} sinov darsi: {lead.full_name}, {lead.phone}")
        sent_trial.append(lead)

    callbacks = (Lead.objects.filter(stage__in=OPEN, next_contact__lte=today).exclude(callback_reminded_on=today)
                 .select_related("assigned_to").order_by("next_contact"))
    for lead in callbacks:
        late = " (kechikkan)" if lead.next_contact < today else ""
        for u in _recipients(lead, staff):
            users[u.id] = u
            lines[u.id].append(f"📞 Aloqa{late}: {lead.full_name}, {lead.phone}")
        sent_cb.append(lead)

    if not dry_run:
        for uid, items in lines.items():
            enqueue_telegram(users[uid].telegram_id, f"🗓 Lidlar — {today:%d.%m.%Y}\n\n" + "\n".join(items[:25])
                             + (f"\n… yana {len(items) - 25} ta (panel: Lidlar)" if len(items) > 25 else ""))
        Lead.objects.filter(pk__in=[l.pk for l in sent_trial]).update(trial_reminded_on=today)
        Lead.objects.filter(pk__in=[l.pk for l in sent_cb]).update(callback_reminded_on=today)
    return {"trial": len(sent_trial), "callback": len(sent_cb), "recipients": len(lines), "lines": dict(lines)}
