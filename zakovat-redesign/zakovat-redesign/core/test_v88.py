"""v88: lid CRM (menejer, aloqa tarixi, sinov), lid eslatmalari, oylik hisobot, analitika oralig'i."""
import datetime

from django.urls import reverse
from django.utils import timezone

from .models import Lead, LeadNote, OutboxMessage, User
from .test_v80 import Base


class LeadCrmTests(Base):
    def setUp(self):
        super().setUp()
        self.admin.telegram_id = 9001
        self.admin.save()
        self.lead = Lead.objects.create(full_name="Yangi Lid", phone="+998901110000")
        self.client.force_login(self.admin)

    def test_note_moves_new_to_contacted_and_assigns(self):
        nxt = (self.today + datetime.timedelta(days=3)).isoformat()
        r = self.client.post(reverse("dashboard_lead_note", args=[self.lead.id]),
                             {"kind": "call", "text": "Qiziqdi, ertaga qaytaman", "next_contact": nxt})
        self.assertEqual(r.status_code, 302)
        self.lead.refresh_from_db()
        self.assertEqual(self.lead.stage, "contacted")
        self.assertEqual(self.lead.assigned_to, self.admin)
        self.assertEqual(self.lead.next_contact.isoformat(), nxt)
        self.assertEqual(LeadNote.objects.filter(lead=self.lead).count(), 1)
        self.assertContains(self.client.get(reverse("dashboard_lead_edit", args=[self.lead.id])), "Qiziqdi, ertaga")

    def test_empty_note_rejected_and_teacher_forbidden(self):
        self.client.post(reverse("dashboard_lead_note", args=[self.lead.id]), {"kind": "call", "text": " "})
        self.assertEqual(LeadNote.objects.count(), 0)
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.post(reverse("dashboard_lead_note", args=[self.lead.id]), {"text": "xx yy"}).status_code, 403)

    def test_form_saves_manager_and_trial(self):
        r = self.client.post(reverse("dashboard_lead_edit", args=[self.lead.id]), {
            "full_name": "Yangi Lid", "phone": "+998901110000", "source": "other", "stage": "trial",
            "assigned_to": self.admin.id, "trial_at": "2026-12-01T16:30", "next_contact": "", "note": "", "course": ""})
        self.assertEqual(r.status_code, 302)
        self.lead.refresh_from_db()
        self.assertEqual(self.lead.assigned_to, self.admin)
        self.assertEqual(timezone.localtime(self.lead.trial_at).strftime("%H:%M"), "16:30")

    def test_board_shows_tasks_and_mine_filter(self):
        self.lead.next_contact = self.today
        self.lead.assigned_to = self.admin
        self.lead.save()
        r = self.client.get(reverse("dashboard_leads"))
        self.assertContains(r, "Bugungi vazifalar")
        self.assertContains(self.client.get(reverse("dashboard_leads"), {"m": "1"}), "Yangi Lid")


class LeadReminderTests(Base):
    def setUp(self):
        super().setUp()
        self.admin.telegram_id = 9001
        self.admin.save()

    def test_callback_sent_once_per_day(self):
        from .lead_reminders import send_lead_reminders
        Lead.objects.create(full_name="Kechikkan", phone="+998901110001", next_contact=self.today - datetime.timedelta(days=1))
        r = send_lead_reminders(self.today)
        self.assertEqual(r["callback"], 1)
        msg = OutboxMessage.objects.get(chat_id=9001)
        self.assertIn("kechikkan", msg.text)
        self.assertEqual(send_lead_reminders(self.today)["callback"], 0)  # takror yuborilmaydi
        self.assertEqual(OutboxMessage.objects.filter(chat_id=9001).count(), 1)

    def test_trial_reminder_and_dry_run(self):
        from .lead_reminders import send_lead_reminders
        at = timezone.make_aware(datetime.datetime.combine(self.today, datetime.time(15, 0)))
        Lead.objects.create(full_name="Sinovchi", phone="+998901110002", stage="trial", trial_at=at)
        dry = send_lead_reminders(self.today, dry_run=True)
        self.assertEqual(dry["trial"], 1)
        self.assertEqual(OutboxMessage.objects.count(), 0)
        send_lead_reminders(self.today)
        self.assertIn("15:00 sinov darsi: Sinovchi", OutboxMessage.objects.get().text)

    def test_assigned_manager_gets_it_not_everyone(self):
        from .lead_reminders import send_lead_reminders
        other = User.objects.create_user("fin88", password="x", role="finance", telegram_id=9002)
        Lead.objects.create(full_name="Menda", phone="+998901110003", next_contact=self.today, assigned_to=other)
        send_lead_reminders(self.today)
        self.assertEqual(OutboxMessage.objects.filter(chat_id=9002).count(), 1)
        self.assertEqual(OutboxMessage.objects.filter(chat_id=9001).count(), 0)


class MonthlyReportAndAnalyticsTests(Base):
    def test_monthly_report_text(self):
        from .finance_overview import monthly_report_text
        t = monthly_report_text(self.month)
        self.assertIn("yakuni", t)
        self.assertIn("Test Talaba", t)

    def test_monthly_command_dry_run(self):
        from io import StringIO
        from django.core.management import call_command
        out = StringIO()
        call_command("send_monthly_report", "--dry-run", "--month", self.month.strftime("%Y-%m"), stdout=out)
        self.assertIn("Qabul qiluvchilar", out.getvalue())

    def test_analytics_presets_and_range(self):
        self.client.force_login(self.admin)
        for qs in ({"oy": "12"}, {"oy": "3"}, {"oy": "x"}, {"dan": "2026-01", "gacha": "2026-06"}, {"dan": "bad", "gacha": "bad"}):
            r = self.client.get(reverse("dashboard_analytics"), qs)
            self.assertEqual(r.status_code, 200, qs)
        r = self.client.get(reverse("dashboard_analytics"), {"oy": "12"})
        self.assertEqual(len(r.context["growth"]), 12)
        self.assertEqual(len(r.context["collect"]), 12)
        self.assertContains(r, "Davomat dinamikasi")
        r = self.client.get(reverse("dashboard_analytics"), {"dan": "2026-01", "gacha": "2026-03"})
        self.assertEqual(len(r.context["growth"]), 3)


class NoDuplicateTests(Base):
    """Cron ikki marta ishlasa ham bir xil xabar ikki marta ketmasligi kerak."""

    def _run(self, name, *args):
        from io import StringIO
        from django.core.management import call_command
        call_command(name, *args, stdout=StringIO())

    def test_lesson_reminder_goes_to_parent_once(self):
        # barcha kunlarda dars bo'lsin, shunda test haftaning kuniga bog'liq bo'lmaydi
        self.group.schedule = "Du-Se-Chor-Pay-Ju-Sha-Yak 16:00"
        self.group.save()
        self._run("send_lesson_reminders")
        self._run("send_lesson_reminders")  # ikkinchi marta: takror yo'q
        msgs = OutboxMessage.objects.filter(chat_id=777)  # ota-ona Telegrami
        self.assertEqual(msgs.count(), 1)
        self.assertIn("Test Talaba uchun", msgs.get().text)

    def test_monthly_report_not_sent_twice(self):
        self.admin.telegram_id = 9001
        self.admin.save()
        m = self.month.strftime("%Y-%m")
        self._run("send_monthly_report", "--month", m)
        self._run("send_monthly_report", "--month", m)
        self.assertEqual(OutboxMessage.objects.filter(chat_id=9001).count(), 1)
        self._run("send_monthly_report", "--month", m, "--force")
        self.assertEqual(OutboxMessage.objects.filter(chat_id=9001).count(), 2)
