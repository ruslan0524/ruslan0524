from datetime import date
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.urls import reverse
from .billing import engine, services
from .models import EnrollmentDiscount, FinancialAdjustment
from .test_v80 import Base


class GiveDiscountTests(Base):
    def test_future_month_is_plain_discount(self):
        services.give_discount(self.e, kind="percent", value=100, start_month=self.month, months=None,
                               user=self.admin, reason="Ustoz farzandi", today=self.today)
        self.assertEqual(EnrollmentDiscount.objects.filter(enrollment=self.e).count(), 1)
        self.assertFalse(FinancialAdjustment.objects.filter(enrollment=self.e).exists())

    def test_past_months_get_automatic_adjustment(self):
        from core.ledger_dates import add_months, month_start
        past = add_months(month_start(self.today), -1)
        self.e.billing_start_date = add_months(month_start(self.today), -2)
        self.e.save(update_fields=["billing_start_date"])
        rows = {r["month"]: r for r in engine.account(self.e, self.today).rows}
        self.assertIn(past, rows)
        due = rows[past]["due"]
        services.give_discount(self.e, kind="percent", value=100, start_month=past, months=1,
                               user=self.admin, reason="Butun kurs", today=self.today)
        adj = FinancialAdjustment.objects.get(enrollment=self.e, month=past)
        self.assertEqual(adj.amount, -due)
        self.assertFalse(EnrollmentDiscount.objects.filter(enrollment=self.e).exists())
        again = {r["month"]: r for r in engine.account(self.e, self.today).rows}[past]
        self.assertEqual(again["due"], 0)

    def test_validation_and_atomicity(self):
        with self.assertRaises(ValidationError):
            services.give_discount(self.e, kind="percent", value=150, start_month=self.month, months=None,
                                   user=self.admin, reason="xato", today=self.today)
        with self.assertRaises(ValidationError):
            services.give_discount(self.e, kind="percent", value=10, start_month=self.month, months="abc",
                                   user=self.admin, reason="xato", today=self.today)
        self.assertFalse(EnrollmentDiscount.objects.filter(enrollment=self.e).exists())
        self.assertFalse(FinancialAdjustment.objects.filter(enrollment=self.e).exists())

    def test_only_admin_and_view_works(self):
        self.client.force_login(self.teacher)
        r = self.client.post(reverse("finance_discount_add", args=[self.e.id]),
                             {"kind": "percent", "value": 10, "start": self.today.strftime("%Y-%m"),
                              "months": "", "reason": "sinov"})
        self.assertEqual(r.status_code, 403)
        self.client.force_login(self.admin)
        r = self.client.post(reverse("finance_discount_add", args=[self.e.id]),
                             {"kind": "percent", "value": 10, "start": self.today.strftime("%Y-%m"),
                              "months": "", "reason": "sinov"}, follow=True)
        self.assertEqual(EnrollmentDiscount.objects.filter(enrollment=self.e).count(), 1)
        page = self.client.get(reverse("dashboard_student_profile", args=[self.s.id])).content.decode()
        self.assertIn("data-fin-pick", page)
        self.assertIn("Butun kurs davomida", page)


class SearchTests(Base):
    def test_name_variants_match(self):
        from .student_search import name_matches
        self.assertTrue(name_matches("Ўринбоев Али", "ўринбоев"))
        self.assertTrue(name_matches("Ўринбоев Али", "orinbo"))
        for stored in ("Oʻrinboyev Ali", "O'rinboyev Ali", "O’rinboyev Ali"):
            for q in ("o'rinboyev", "orinboyev", "ALI orinboyev", "  ali   o‘rinboyev ", "Oʻrinboyev"):
                self.assertTrue(name_matches(stored, q), (stored, q))
        self.assertFalse(name_matches("Valiyev Anvar", "karimov"))

    def test_payment_search_finds_apostrophe_and_word_order(self):
        from .models import Student
        Student.objects.create(full_name="Gʻaniyev Sardor", phone="+998901112233")
        self.client.force_login(self.admin)
        for q in ("g'aniyev", "sardor ganiyev", "Gʻaniyev"):
            data = self.client.get(reverse("payment_search"), {"q": q}).json()
            self.assertEqual([r["name"] for r in data["results"]], ["Gʻaniyev Sardor"], q)
        data = self.client.get(reverse("payment_search"), {"q": "9011122"}).json()
        self.assertEqual(len(data["results"]), 1)

    def test_students_list_search(self):
        from .models import Student
        Student.objects.create(full_name="Toʻraqulov Jasur", phone="+998905550000")
        self.client.force_login(self.admin)
        page = self.client.get(reverse("dashboard_students"), {"q": "to'raqulov"}).content.decode()
        self.assertIn("Toʻraqulov Jasur", page)


class LeaveOneSubjectTests(Base):
    def test_leaving_one_group_keeps_other_subjects(self):
        from .models import Enrollment, Group, Student
        other = Group.objects.exclude(pk=self.group.pk).first() or Group.objects.create(
            name="Boshqa", course=self.group.course, teacher=self.group.teacher, schedule="Du-Chor-Ju 16:00",
            price=300000, is_active=True, start_date=self.today)
        e2 = Enrollment.objects.create(student=self.s, group=other, billing_start_date=self.today)
        self.client.force_login(self.admin)
        r = self.client.post(reverse("dashboard_group_remove_student", args=[self.group.id, self.s.id]),
                             {"left_on": self.today.isoformat(), "next": "profile"})
        self.assertEqual(r.status_code, 302)
        self.assertIn(f"/oquvchilar/{self.s.id}/", r["Location"])
        self.e.refresh_from_db(); e2.refresh_from_db(); self.s.refresh_from_db()
        self.assertEqual(self.e.status, Enrollment.Status.LEFT)
        self.assertEqual(e2.status, Enrollment.Status.ACTIVE)
        self.assertIsNone(self.s.archived_at)

    def test_profile_has_per_subject_button_and_archive_warning(self):
        self.client.force_login(self.admin)
        page = self.client.get(reverse("dashboard_student_profile", args=[self.s.id])).content.decode()
        self.assertIn("Faqat shu fandan chiqarish", page)
        self.assertIn("Arxivlash (barcha fanlardan)", page)
        warn = self.client.get(reverse("dashboard_student_archive", args=[self.s.id])).content.decode()
        self.assertIn("BARCHA fanlardan", warn)


class ScheduleParseTests(Base):
    def test_variants(self):
        from .attendance_rules import parse_schedule
        for text, days, t in (
            ("Du-Chor-Ju 18:00", {"du", "chor", "ju"}, "18:00"),
            ("Du–Chor–Ju 18:00", {"du", "chor", "ju"}, "18:00"),
            ("Dush, Chor, Juma 8:00", {"du", "chor", "ju"}, "8:00"),
            ("Se-Pay-Sha 16.30", {"se", "pay", "sha"}, "16:30"),
            ("18:00 Du Ch Ju", {"du", "chor", "ju"}, "18:00"),
            ("Du Ch Ju 18:00 Yangi guruh Sharq", {"du", "chor", "ju"}, "18:00"),
            ("Пн-Ср-Пт 17:00", {"du", "chor", "ju"}, "17:00"),
            ("Se Pa Sh 10:00", {"se", "pay", "sha"}, "10:00"),
        ):
            self.assertEqual(parse_schedule(text), (days, t), text)


class LooseSearchTests(Base):
    def test_spelling_variants(self):
        from .student_search import name_matches
        self.assertTrue(name_matches("Muxammad Karimov", "muhammad"))
        self.assertTrue(name_matches("Muhammad Karimov", "mukhammad"))
        self.assertTrue(name_matches("Qodirov Ali", "kodirov"))
        self.assertFalse(name_matches("Valiyev Ali", "karimov"))


class PanelBackButtonTests(Base):
    def test_panel_wires_telegram_back_button(self):
        self.client.force_login(self.admin)
        page = self.client.get(reverse("dashboard_students")).content.decode()
        self.assertIn("telegram-web-app.js", page)
        self.assertIn("BackButton", page)


class GhostLessonTests(Base):
    def _off_day(self):
        from datetime import timedelta
        from .billing.schedule import schedule_weekdays
        days = schedule_weekdays(self.group.schedule)[0]
        d = self.today
        for _ in range(7):
            d = d - timedelta(days=1)
            if d.weekday() not in days:
                return d
        self.fail("jadvalsiz kun topilmadi")

    def test_opening_attendance_on_off_day_creates_nothing(self):
        from .models import Lesson
        off = self._off_day()
        self.client.force_login(self.admin)
        r = self.client.get(reverse("attendance", args=[self.group.id]), {"sana": off.isoformat()})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Lesson.objects.filter(group=self.group, date=off).exists())

    def test_saving_on_off_day_creates_lesson_and_calendar_shows_it(self):
        from .models import Attendance, Lesson
        from .dashboard_calendar import build
        off = self._off_day()
        self.client.force_login(self.admin)
        self.client.post(reverse("attendance", args=[self.group.id]) + f"?sana={off.isoformat()}",
                         {f"status_{self.e.id}": "present"})
        lesson = Lesson.objects.get(group=self.group, date=off)
        self.assertTrue(Attendance.objects.filter(lesson=lesson).exists())

    def test_empty_off_day_lesson_is_hidden_in_calendar(self):
        from .models import Lesson
        from .dashboard_calendar import build
        off = self._off_day()
        Lesson.objects.create(group=self.group, date=off, topic="")
        data = build(self.admin, off.replace(day=1), today=self.today)
        cell = [c for w in data["weeks"] for c in w if c["date"] == off][0]
        self.assertEqual(cell["events"], [])


class PaymentsBackTests(Base):
    def _back_href(self, html):
        import re
        return re.search(r'<a href="([^"]+)" data-zk-back', html).group(1)

    def test_profile_from_payments_keeps_payments_context(self):
        self.client.force_login(self.admin)
        url = reverse("dashboard_student_profile", args=[self.s.id])
        self.assertEqual(self._back_href(self.client.get(url + "?dan=tolov").content.decode()),
                         reverse("dashboard_payment_status"))
        self.assertEqual(self._back_href(self.client.get(url).content.decode()), reverse("dashboard_students"))
