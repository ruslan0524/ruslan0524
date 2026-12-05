"""v79: panel tuzatishlari (xabar ranglari, chiqish, menyu, ikonkalar)."""

from django.contrib.messages import constants as msg
from django.test import TestCase
from django.urls import reverse

from .models import User


class QuickFixTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("a79", password="x", role="admin", is_staff=True)

    def test_message_colors_follow_level(self):
        from django.template.loader import render_to_string
        from django.contrib.messages.storage.base import Message
        for level, css in ((msg.SUCCESS, "emerald"), (msg.ERROR, "rose"), (msg.WARNING, "amber"), (msg.INFO, "sky")):
            m = Message(level, "Matn")
            html = render_to_string("dashboard/_messages.html", {"messages": [m]})
            self.assertIn(f"bg-{css}-50", html, level)
            self.assertNotIn("bg-emerald-50" if css != "emerald" else "bg-rose-50", html)

    def test_logout_requires_post_and_clears_session(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("dashboard_logout")).status_code, 405)
        response = self.client.post(reverse("dashboard_logout"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.get(reverse("dashboard_home")).status_code, 302)  # qayta kirish talab qilinadi

    def test_logout_button_visible(self):
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse("dashboard_home")), reverse("dashboard_logout"))
        self.assertContains(self.client.get(reverse("dashboard_me")), "Paneldan chiqish")

    def test_logout_anonymous_redirects_to_login(self):
        response = self.client.post(reverse("dashboard_logout"))
        self.assertEqual(response.status_code, 302)

    def test_menu_icons_are_unique(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("dashboard_menu")).status_code, 200)
        from .templatetags.zk_ui import ICONS
        for name in ("expense", "inbox", "upload", "logout"):
            self.assertIn(name, ICONS)


class DesignSystemTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("d79", password="x", role="admin", is_staff=True)

    def test_panel_has_no_external_assets(self):
        self.client.force_login(self.admin)
        html = self.client.get(reverse("dashboard_home")).content.decode()
        for host in ("cdn.tailwindcss.com", "fonts.googleapis.com", "fonts.gstatic.com"):
            self.assertNotIn(host, html)
        self.assertIn("core/tw.css", html)

    def test_built_css_contains_brand_and_dynamic_subject_colors(self):
        from pathlib import Path
        css = (Path(__file__).parent / "static/core/tw.css").read_text()
        for needle in (".bg-brand-800", ".text-brand-800", ".bg-sky-50", ".text-violet-700", ".from-amber-400", ".ring-rose-200"):
            self.assertIn(needle, css)

    def test_primary_color_is_brand_green_not_indigo(self):
        self.client.force_login(self.admin)
        html = self.client.get(reverse("dashboard_home")).content.decode()
        self.assertNotIn("indigo-6", html)
        self.assertIn('content="#166534"', html)

    def test_logo_is_used_in_panel_header(self):
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse("dashboard_home")), "core/logo-mark.png")


from django.test import override_settings  # noqa: E402
from .tests import TOKEN  # noqa: E402


@override_settings(BOT_TOKEN=TOKEN)
class PortalMonthsTests(TestCase):
    def setUp(self):
        from datetime import date
        from decimal import Decimal
        from .models import Course, Enrollment, EnrollmentDiscount, Group, Payment, Student
        self.today = __import__("django.utils.timezone", fromlist=["x"]).localdate()
        self.start = date(self.today.year, self.today.month, 1)
        teacher = User.objects.create_user("t79", password="x", role="teacher")
        course = Course.objects.create(name="Kimyo", price=0, duration_months=12)
        self.group = Group.objects.create(course=course, name="K1", teacher=teacher, schedule="Du-Chor-Ju 18:00",
                                          start_date=self.start, price=Decimal("300000"))
        self.kid1 = Student.objects.create(full_name="Bola Bir", phone="+998907900001", parent_telegram_id=555)
        self.kid2 = Student.objects.create(full_name="Bola Ikki", phone="+998907900002", parent_telegram_id=555)
        self.other = Student.objects.create(full_name="Begona", phone="+998907900003", parent_telegram_id=777)
        self.e1 = Enrollment.objects.create(student=self.kid1, group=self.group, billing_start_date=self.start)
        self.e2 = Enrollment.objects.create(student=self.kid2, group=self.group, billing_start_date=self.start)
        Enrollment.objects.create(student=self.other, group=self.group, billing_start_date=self.start)
        Payment.objects.create(enrollment=self.e1, amount=Decimal("100000"), method="cash", for_month=self.start)

    def _api(self, tg_id, student=None):
        from .tests import make_init_data
        url = "/portal/api/me/" + (f"?student={student}" if student else "")
        return self.client.get(url, HTTP_X_TELEGRAM_INIT_DATA=make_init_data(tg_id))

    def test_months_list_shows_status_and_amounts(self):
        data = self._api(555).json()
        rows = {m["month"]: m for m in data["groups"][0]["months"]}
        current = rows[self.start.strftime("%Y-%m")]
        self.assertEqual(current["status"], "debt")
        self.assertEqual(current["due"], 300000.0)
        self.assertEqual(current["paid"], 100000.0)
        self.assertEqual(current["left"], 200000.0)
        self.assertEqual(data["groups"][0]["payments"][0]["for_month"], self.start.strftime("%Y-%m"))

    def test_discount_is_visible_in_month_row(self):
        from decimal import Decimal
        from .models import EnrollmentDiscount
        EnrollmentDiscount.objects.create(enrollment=self.e1, kind="fixed", value=Decimal("50000"), recurring=True,
                                          start_month=self.start, created_by=User.objects.get(username="t79"))
        data = self._api(555, self.kid1.id).json()
        row = next(m for m in data["groups"][0]["months"] if m["month"] == self.start.strftime("%Y-%m"))
        self.assertEqual((row["price"], row["discount"], row["due"]), (300000.0, 50000.0, 250000.0))

    def test_parent_with_two_children_can_switch(self):
        data = self._api(555).json()
        self.assertEqual({c["id"] for c in data["children"]}, {self.kid1.id, self.kid2.id})
        second = self._api(555, self.kid2.id).json()
        self.assertEqual(second["student_id"], self.kid2.id)
        self.assertEqual(second["name"], "Bola Ikki")

    def test_cannot_open_someone_elses_child(self):
        data = self._api(555, self.other.id).json()
        self.assertIn(data["student_id"], (self.kid1.id, self.kid2.id))  # begona talaba tanlanmaydi
        self.assertNotEqual(data["name"], "Begona")

    def test_single_child_has_no_switcher_and_student_role_unchanged(self):
        data = self._api(777).json()
        self.assertEqual(data["children"], [])
        self.assertEqual(data["role"], "parent")

    def test_page_markup_has_tabs_and_refresh(self):
        html = self.client.get("/portal/").content.decode()
        for needle in ('role", "tablist"', "monthsCard", 'id="refresh"', "core/logo-mark.png"):
            self.assertIn(needle, html)

    def test_months_stop_at_next_month(self):
        from .ledger_dates import add_months, month_start
        rows = self._api(555, self.kid1.id).json()["groups"][0]["months"]
        horizon = add_months(month_start(self.today), 1).strftime("%Y-%m")
        self.assertTrue(rows)
        self.assertLessEqual(max(r["month"] for r in rows), horizon)
        self.assertEqual(rows[0]["month"], horizon)  # yangisi birinchi


from datetime import date as _date  # noqa: E402
from unittest import mock  # noqa: E402


class TeacherWorkflowTests(TestCase):
    TODAY = _date(2026, 12, 9)  # chorshanba

    def setUp(self):
        from decimal import Decimal
        from .models import Course, Enrollment, Group, Student
        self.teacher = User.objects.create_user("tw_t", password="x", role="teacher", first_name="Ali")
        self.other_teacher = User.objects.create_user("tw_t2", password="x", role="teacher")
        self.admin = User.objects.create_user("tw_a", password="x", role="admin", is_staff=True)
        self.fin = User.objects.create_user("tw_f", password="x", role="finance")
        course = Course.objects.create(name="Fizika", price=0, duration_months=12)
        self.group = Group.objects.create(course=course, name="F1", teacher=self.teacher, schedule="Du-Chor-Ju 18:00",
                                          start_date=_date(2026, 1, 1), price=Decimal("300000"))
        st = Student.objects.create(full_name="Talaba T", phone="+998907900111")
        Enrollment.objects.create(student=st, group=self.group, billing_start_date=_date(2026, 11, 1))

    def _patch(self):
        return mock.patch("core.dashboard_teacher.local_today", return_value=self.TODAY)

    def test_missed_lessons_exclude_submitted_cancelled_and_requested(self):
        from .dashboard_teacher import missed_lessons
        from .models import AttendanceRequest, Lesson
        from django.utils import timezone as tz
        Lesson.objects.create(group=self.group, date=_date(2026, 12, 7), attendance_submitted_at=tz.now())
        Lesson.objects.create(group=self.group, date=_date(2026, 12, 4), status="cancelled")
        AttendanceRequest.objects.create(group=self.group, lesson_date=_date(2026, 12, 2), kind="missed", reason="x",
                                         requested_by=self.teacher)
        dates = {m["date"] for m in missed_lessons([self.group], self.TODAY)}
        self.assertEqual(dates, {_date(2026, 11, 30), _date(2026, 11, 27), _date(2026, 11, 25)})
        self.assertNotIn(self.TODAY, dates)  # bugun "qoldirilgan" emas

    def test_teacher_home_has_blocks_and_no_money(self):
        self.client.force_login(self.teacher)
        html = self.client.get(reverse("dashboard_home")).content.decode()
        self.assertIn("Bugungi darslarim", html)
        self.assertNotIn("Shu oy tushumi", html)
        self.assertIn("Salom, Ali", html)

    def test_request_missed_lesson_notifies_staff(self):
        from .models import AttendanceRequest, Notification
        self.client.force_login(self.teacher)
        with self._patch():
            r = self.client.post(reverse("attendance_request_create", args=[self.group.id]),
                                 {"sana": "2026-12-07", "reason": "Telefon o'chib qoldi"})
        self.assertEqual(r.status_code, 302)
        req = AttendanceRequest.objects.get()
        self.assertEqual((req.kind, req.status, req.requested_by_id), ("missed", "open", self.teacher.id))
        self.assertEqual(Notification.objects.filter(recipient=self.admin).count(), 1)
        self.assertEqual(Notification.objects.filter(recipient=self.fin).count(), 1)
        self.assertEqual(Notification.objects.filter(recipient=self.teacher).count(), 0)

    def test_request_fix_for_submitted_lesson(self):
        from .models import AttendanceRequest, Lesson
        from django.utils import timezone as tz
        Lesson.objects.create(group=self.group, date=_date(2026, 12, 7), attendance_submitted_at=tz.now())
        self.client.force_login(self.teacher)
        with self._patch():
            self.client.post(reverse("attendance_request_create", args=[self.group.id]),
                             {"sana": "2026-12-07", "reason": "Xato belgilandi"})
        self.assertEqual(AttendanceRequest.objects.get().kind, "fix")

    def test_invalid_requests_are_rejected(self):
        from .models import AttendanceRequest
        self.client.force_login(self.teacher)
        url = reverse("attendance_request_create", args=[self.group.id])
        with self._patch():
            for data in ({"sana": "2026-12-08", "reason": "Dars yo'q kuni"},   # seshanba — dars yo'q
                         {"sana": "2026-12-11", "reason": "kelajak"},           # kelajak
                         {"sana": "2026-10-01", "reason": "juda eski"},         # 30 kundan eski
                         {"sana": "2026-12-07", "reason": "x"},                 # sabab qisqa
                         {"sana": "", "reason": "sanasiz"}):
                self.client.post(url, data)
        self.assertEqual(AttendanceRequest.objects.count(), 0)

    def test_duplicate_open_request_blocked(self):
        from .models import AttendanceRequest
        self.client.force_login(self.teacher)
        url = reverse("attendance_request_create", args=[self.group.id])
        with self._patch():
            for _ in range(2):
                self.client.post(url, {"sana": "2026-12-07", "reason": "Sabab bor"})
        self.assertEqual(AttendanceRequest.objects.count(), 1)

    def test_teacher_cannot_request_for_other_teachers_group(self):
        from .models import AttendanceRequest
        self.client.force_login(self.other_teacher)
        with self._patch():
            r = self.client.post(reverse("attendance_request_create", args=[self.group.id]),
                                 {"sana": "2026-12-07", "reason": "Begona guruh"})
        self.assertEqual(r.status_code, 404)
        self.assertEqual(AttendanceRequest.objects.count(), 0)

    def test_staff_resolves_and_teacher_is_notified(self):
        from .models import AttendanceRequest, Notification
        req = AttendanceRequest.objects.create(group=self.group, lesson_date=_date(2026, 12, 7), kind="missed",
                                               reason="Sabab", requested_by=self.teacher)
        self.client.force_login(self.fin)
        self.client.post(reverse("attendance_request_resolve", args=[req.id]), {"action": "done", "note": "Kiritildi"})
        req.refresh_from_db()
        self.assertEqual((req.status, req.resolved_by_id), ("done", self.fin.id))
        self.assertIn("bajarildi", Notification.objects.get(recipient=self.teacher).message)
        # qayta hal qilib bo'lmaydi
        self.client.post(reverse("attendance_request_resolve", args=[req.id]), {"action": "rejected"})
        req.refresh_from_db()
        self.assertEqual(req.status, "done")

    def test_teacher_cannot_resolve(self):
        from .models import AttendanceRequest
        req = AttendanceRequest.objects.create(group=self.group, lesson_date=_date(2026, 12, 7), kind="missed",
                                               reason="Sabab", requested_by=self.teacher)
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.post(reverse("attendance_request_resolve", args=[req.id]),
                                          {"action": "done"}).status_code, 403)

    def test_admin_home_lists_open_requests(self):
        from .models import AttendanceRequest
        AttendanceRequest.objects.create(group=self.group, lesson_date=_date(2026, 12, 7), kind="missed",
                                         reason="Sababim shu", requested_by=self.teacher)
        self.client.force_login(self.admin)
        html = self.client.get(reverse("dashboard_home")).content.decode()
        self.assertIn("Davomat so'rovlari (1)", html)
        self.assertIn("Sababim shu", html)


from datetime import timedelta as _td  # noqa: E402


@override_settings(OUTBOX_INLINE=False, BOT_TOKEN="x")
class OutboxTests(TestCase):
    def test_enqueue_does_not_call_telegram(self):
        from .models import OutboxMessage
        from .notifications import enqueue_telegram
        with mock.patch("core.notifications.send_telegram") as send:
            enqueue_telegram(555, "Salom", reply_markup={"a": 1})
        send.assert_not_called()
        msg = OutboxMessage.objects.get()
        self.assertEqual((msg.chat_id, msg.status, msg.attempts, msg.reply_markup), (555, "pending", 0, {"a": 1}))

    def test_deliver_marks_sent_once(self):
        from .models import OutboxMessage
        from .notifications import deliver_outbox, enqueue_telegram
        enqueue_telegram(555, "Salom")
        with mock.patch("core.notifications.send_telegram", return_value=True) as send:
            self.assertEqual(deliver_outbox(), 1)
            self.assertEqual(deliver_outbox(), 0)  # ikkinchi marta yuborilmaydi
        self.assertEqual(send.call_count, 1)
        msg = OutboxMessage.objects.get()
        self.assertEqual((msg.status, msg.attempts), ("sent", 1))
        self.assertIsNotNone(msg.sent_at)

    def test_failure_backs_off_then_gives_up(self):
        from django.utils import timezone as tz
        from .models import OutboxMessage
        from .notifications import OUTBOX_BACKOFF_MINUTES, OUTBOX_MAX_ATTEMPTS, deliver_outbox, enqueue_telegram
        enqueue_telegram(555, "Salom")
        now = tz.now()
        with mock.patch("core.notifications.send_telegram", return_value=False) as send:
            deliver_outbox(now=now)
            msg = OutboxMessage.objects.get()
            self.assertEqual((msg.status, msg.attempts), ("pending", 1))
            self.assertAlmostEqual((msg.next_attempt_at - now).total_seconds(), OUTBOX_BACKOFF_MINUTES[0] * 60, delta=2)
            deliver_outbox(now=now)  # vaqti kelmagan — urinilmaydi
            self.assertEqual(send.call_count, 1)
            for i in range(1, OUTBOX_MAX_ATTEMPTS):
                now += _td(hours=4)
                deliver_outbox(now=now)
        msg.refresh_from_db()
        self.assertEqual((msg.status, msg.attempts), ("failed", OUTBOX_MAX_ATTEMPTS))
        with mock.patch("core.notifications.send_telegram", return_value=True) as send:
            deliver_outbox(now=now + _td(days=1))
        send.assert_not_called()  # yuborilmadi deb belgilangan xabar qayta urinilmaydi

    def test_concurrent_claim_cannot_double_send(self):
        from .models import OutboxMessage
        from .notifications import deliver_message, enqueue_telegram
        enqueue_telegram(555, "Salom")
        stale = OutboxMessage.objects.get()
        with mock.patch("core.notifications.send_telegram", return_value=True) as send:
            self.assertTrue(deliver_message(stale))
            self.assertFalse(deliver_message(stale))  # boshqa jarayon allaqachon oldi
        self.assertEqual(send.call_count, 1)

    def test_attendance_absence_is_queued_not_sent_inline(self):
        from decimal import Decimal
        from .models import Attendance, Course, Enrollment, Group, Lesson, OutboxMessage, Student
        from .notifications import notify_absent_parents
        teacher = User.objects.create_user("ob_t", password="x", role="teacher")
        course = Course.objects.create(name="Mat", price=0, duration_months=3)
        group = Group.objects.create(course=course, name="M1", teacher=teacher, schedule="Du 18:00",
                                     start_date=_date(2026, 1, 1), price=Decimal("300000"))
        st = Student.objects.create(full_name="Kelmagan", phone="+998907900222", parent_telegram_id=901)
        enr = Enrollment.objects.create(student=st, group=group, billing_start_date=_date(2026, 11, 1))
        lesson = Lesson.objects.create(group=group, date=_date(2026, 12, 7))
        att = Attendance.objects.create(lesson=lesson, enrollment=enr, status="absent")
        with mock.patch("core.notifications.send_telegram") as send:
            self.assertEqual(notify_absent_parents(lesson), 1)
            self.assertEqual(notify_absent_parents(lesson), 0)  # ikki marta navbatga tushmaydi
        send.assert_not_called()
        att.refresh_from_db()
        self.assertIsNotNone(att.parent_notified_at)
        self.assertEqual(OutboxMessage.objects.filter(chat_id=901, status="pending").count(), 1)

    def test_staff_home_shows_failed_messages(self):
        from .models import OutboxMessage
        OutboxMessage.objects.create(chat_id=1, text="x", status="failed")
        admin = User.objects.create_user("ob_a", password="x", role="admin", is_staff=True)
        self.client.force_login(admin)
        self.assertContains(self.client.get(reverse("dashboard_home")), "Yuborilmagan xabarlar: 1")


class SingleUseLoginTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("su_t", password="x", role="teacher", telegram_id=31337)

    def test_token_works_once(self):
        from .telegram_login import make_panel_token
        token = make_panel_token(31337)
        first = self.client.get("/tg/login/", {"t": token})
        self.assertEqual(first.status_code, 302)
        self.assertEqual(first.url, "/dashboard/")
        self.client.logout()
        second = self.client.get("/tg/login/", {"t": token})
        self.assertEqual(second.status_code, 400)
        self.assertIn("allaqachon ishlatilgan", second.content.decode())
        self.assertEqual(self.client.get("/dashboard/").status_code, 302)  # kirmagan

    def test_each_token_is_unique_and_old_format_rejected(self):
        from django.core.signing import TimestampSigner
        from .telegram_login import PANEL_SALT, make_panel_token
        self.assertNotEqual(make_panel_token(31337), make_panel_token(31337))
        legacy = TimestampSigner(salt=PANEL_SALT).sign("31337")
        self.assertEqual(self.client.get("/tg/login/", {"t": legacy}).status_code, 400)
        self.assertEqual(self.client.get("/tg/login/", {"t": "buzuq"}).status_code, 400)


class StaffLoginPageTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user("Ali Valiyev", password="parol-12345", role="teacher")
        self.client_user = User.objects.create_user("no_role", password="parol-12345", role="")

    def test_teacher_can_log_in_with_password(self):
        r = self.client.post("/kirish/", {"username": "ali valiyev", "password": "parol-12345"})  # katta-kichik harf farqi yo'q
        self.assertRedirects(r, "/dashboard/", fetch_redirect_response=False)
        self.assertEqual(self.client.get("/dashboard/").status_code, 200)

    def test_wrong_password_shows_generic_error(self):
        r = self.client.post("/kirish/", {"username": "Ali Valiyev", "password": "xato"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Login yoki parol noto'g'ri")
        self.assertEqual(self.client.get("/dashboard/").status_code, 302)

    def test_user_without_panel_role_is_rejected(self):
        r = self.client.post("/kirish/", {"username": "no_role", "password": "parol-12345"})
        self.assertContains(r, "Login yoki parol noto'g'ri")

    def test_next_is_limited_to_dashboard(self):
        r = self.client.post("/kirish/?next=https://evil.example/", {"username": "Ali Valiyev", "password": "parol-12345"})
        self.assertRedirects(r, "/dashboard/", fetch_redirect_response=False)
        self.client.logout()
        r = self.client.post("/kirish/?next=/dashboard/menu/", {"username": "Ali Valiyev", "password": "parol-12345"})
        self.assertRedirects(r, "/dashboard/menu/", fetch_redirect_response=False)

    def test_anonymous_dashboard_redirects_to_branded_login(self):
        r = self.client.get("/dashboard/")
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r.url.startswith("/kirish/"))
        page = self.client.get("/kirish/")
        self.assertContains(page, "Xodimlar uchun kirish")
        self.assertContains(page, "core/tw.css")

    @override_settings(RATELIMIT_ENABLED=True)
    def test_login_is_rate_limited(self):
        from django.core.cache import cache
        cache.clear()
        codes = [self.client.post("/kirish/", {"username": "Ali Valiyev", "password": "x"}).status_code for _ in range(17)]
        self.assertEqual(codes[:15], [200] * 15)
        self.assertEqual(codes[15], 429)
        cache.clear()

    def test_logout_returns_to_login(self):
        self.client.post("/kirish/", {"username": "Ali Valiyev", "password": "parol-12345"})
        r = self.client.post(reverse("dashboard_logout"))
        self.assertRedirects(r, "/kirish/", fetch_redirect_response=False)


class ProfilePasswordAndErrorPagesTests(TestCase):
    def test_teacher_without_password_can_set_one_then_log_in(self):
        teacher = User.objects.create_user("Ustoz Yangi", password=None, role="teacher", telegram_id=555111)
        self.assertFalse(teacher.has_usable_password())
        self.client.force_login(teacher)
        page = self.client.get(reverse("dashboard_me"))
        self.assertContains(page, "Parol o'rnatish")
        self.assertNotContains(page, "old_password")  # eski parol so'ralmaydi
        r = self.client.post(reverse("dashboard_me"), {"section": "password", "new_password1": "Yangi-parol-2026!",
                                                       "new_password2": "Yangi-parol-2026!"})
        self.assertEqual(r.status_code, 302)
        self.client.logout()
        r = self.client.post("/kirish/", {"username": "ustoz yangi", "password": "Yangi-parol-2026!"})
        self.assertRedirects(r, "/dashboard/", fetch_redirect_response=False)

    def test_user_with_password_still_needs_old_password(self):
        user = User.objects.create_user("Ustoz Eski", password="Eski-parol-2026!", role="teacher")
        self.client.force_login(user)
        self.assertContains(self.client.get(reverse("dashboard_me")), "old_password")
        self.client.post(reverse("dashboard_me"), {"section": "password", "new_password1": "Boshqa-parol-2026!",
                                                   "new_password2": "Boshqa-parol-2026!"})
        user.refresh_from_db()
        self.assertTrue(user.check_password("Eski-parol-2026!"))  # eski parolsiz o'zgarmaydi

    @override_settings(DEBUG=False)
    def test_branded_error_pages(self):
        client = self.client_class(raise_request_exception=False)
        r = client.get("/bunday-sahifa-yoq/")
        self.assertContains(r, "Sahifa topilmadi", status_code=404)
        from django.template.loader import render_to_string
        self.assertIn("Serverda xatolik", render_to_string("500.html"))
        self.assertIn("Ruxsat yo'q", render_to_string("403.html"))
