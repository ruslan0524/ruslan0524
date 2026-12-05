"""v91: navigatsiya (orqaga tugmasi, pastki menyu, kabinet tablari) va yetishmayotgan CSS."""
import re
from pathlib import Path

from django.urls import reverse

from .test_v80 import Base

STATIC = Path(__file__).parent / "static" / "core"


class NavigationTests(Base):
    def test_back_buttons_are_history_aware(self):
        self.client.force_login(self.admin)
        r = self.client.get(reverse("dashboard_student_profile", args=[self.s.id]))
        self.assertContains(r, "data-zk-back")
        self.assertContains(self.client.get(reverse("dashboard_payment_status")), "data-zk-back")
        self.assertIn("a[data-zk-back]", (STATIC / "zk-ui.js").read_text())

    def test_bottom_nav_boshqa_active_on_subpages(self):
        self.client.force_login(self.admin)
        for name in ("dashboard_leads", "dashboard_tests", "dashboard_menu"):
            html = self.client.get(reverse(name)).content.decode()
            nav = html[html.index("<nav"):]
            active = re.findall(r'zk-tab[^"]*active[^>]*>.*?zk-label[^>]*>([^<]+)<', nav, re.S)
            self.assertEqual([a.strip() for a in active], ["Boshqa"], name)

    def test_students_page_keeps_oquvchilar_active(self):
        self.client.force_login(self.admin)
        html = self.client.get(reverse("dashboard_students")).content.decode()
        nav = html[html.index("<nav"):]
        active = re.findall(r'zk-tab[^"]*active[^>]*>.*?zk-label[^>]*>([^<]+)<', nav, re.S)
        self.assertEqual([a.strip() for a in active], ["O'quvchilar"])

    def test_portal_tabs_use_history_and_telegram_back_button(self):
        html = self.client.get(reverse("portal")).content.decode()
        for needle in ("pushState", "popstate", "BackButton"):
            self.assertIn(needle, html)


class CssCoverageTests(Base):
    def test_utility_classes_used_in_templates_exist(self):
        css = (STATIC / "tw.css").read_text() + (STATIC / "zakovat.css").read_text()
        for cls in ("break-words", "gap-x-3", "inline-block", "ml-2", r"min-w-\[6\.5rem\]", r"sm\:w-auto", r"lg\:grid-cols-6"):
            self.assertIn("." + cls, css, cls)


class ProfileDetailTests(Base):
    def test_no_lessons_shows_dash_not_zero_percent(self):
        self.client.force_login(self.admin)
        r = self.client.get(reverse("dashboard_student_profile", args=[self.s.id]))
        self.assertContains(r, "Hali dars o'tilmagan")
        self.assertNotContains(r, "🗄")


class V92Tests(Base):
    def _active(self, name):
        html = self.client.get(reverse(name)).content.decode()
        nav = html[html.index("<nav"):]
        return [a.strip() for a in re.findall(r'zk-tab[^"]*active[^>]*>.*?zk-label[^>]*>([^<]+)<', nav, re.S)]

    def test_finance_roles_get_payments_tab_and_it_is_active(self):
        self.client.force_login(self.admin)
        self.assertEqual(self._active("dashboard_payment_status"), ["To'lovlar"])
        html = self.client.get(reverse("dashboard_home")).content.decode()
        self.assertIn("grid-cols-5", html)

    def test_teacher_has_no_payments_tab(self):
        self.client.force_login(self.teacher)
        html = self.client.get(reverse("dashboard_home")).content.decode()
        self.assertNotIn("To'lovlar</span>", html)
        self.assertIn("grid-cols-4", html)

    def test_no_emoji_in_dashboard_templates(self):
        emoji = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50]")
        for f in (Path(__file__).parent / "templates" / "dashboard").glob("*.html"):
            for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
                self.assertFalse(emoji.search(line), f"{f.name}:{n} emoji: ikonka ishlating")

    def test_no_low_contrast_text_class(self):
        for f in (Path(__file__).parent / "templates" / "dashboard").glob("*.html"):
            text = f.read_text(encoding="utf-8")
            self.assertNotIn("text-slate-400", text.replace('<span class="text-slate-400">›</span>', ""), f.name)
