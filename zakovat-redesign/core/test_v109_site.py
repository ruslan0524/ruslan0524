"""v109: tanishtiruv sahifasi va saytdan ariza."""
from django.contrib.staticfiles import finders
from django.test import override_settings

from .models import Lead
from .test_v80 import Base


class LandingTests(Base):
    def test_anonymous_sees_courses_and_prices_without_private_data(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Ingliz tili")
        self.assertContains(r, "300 000")
        self.assertContains(r, "Muqimiy MFY idorasi oldida")
        self.assertContains(r, "goo.gl/maps/hpn9MrR8Qh83jx5z8")
        self.assertNotContains(r, self.s.full_name)

    def test_only_active_courses_with_active_groups_are_listed(self):
        def listed():
            return [c["name"] for c in self.client.get("/").context["courses"]]

        self.assertEqual(listed(), ["Ingliz tili"])  # guruhsiz fanlar chiqmaydi
        self.group.course.is_active = False
        self.group.course.save(update_fields=["is_active"])
        self.assertEqual(listed(), [])
        self.group.course.is_active = True
        self.group.course.save(update_fields=["is_active"])
        self.group.is_active = False
        self.group.save(update_fields=["is_active"])
        self.assertEqual(listed(), [])
        self.assertNotContains(self.client.get("/"), "300 000")

    def test_logged_in_user_goes_to_dashboard(self):
        self.client.force_login(self.admin)
        self.assertRedirects(self.client.get("/"), "/dashboard/", fetch_redirect_response=False)

    @override_settings(SITE_PHONE="+998901112233")
    def test_phone_shown_only_when_set(self):
        self.assertContains(self.client.get("/"), "tel:+998901112233")
        with override_settings(SITE_PHONE=""):
            self.assertNotContains(self.client.get("/"), "tel:")

    def test_application_creates_one_lead(self):
        data = {"full_name": "  Ali   Valiyev ", "phone": "90 123-45-67", "course": str(self.group.course_id)}
        r = self.client.post("/ariza/", data)
        self.assertEqual(r.status_code, 302)
        self.client.post("/ariza/", data)
        lead = Lead.objects.get()
        self.assertEqual((lead.full_name, lead.phone, lead.source, lead.stage), ("Ali Valiyev", "+998901234567", "website", "new"))
        self.assertEqual(lead.course_id, self.group.course_id)

    def test_bad_input_and_bot_create_nothing(self):
        r = self.client.post("/ariza/", {"full_name": "A", "phone": "123", "course": "x"})
        self.assertEqual(r.status_code, 400)
        self.client.post("/ariza/", {"full_name": "Bot Bot", "phone": "901234567", "website": "http://spam"})
        self.assertEqual(Lead.objects.count(), 0)
        self.assertEqual(self.client.get("/ariza/").status_code, 405)

    def test_text_is_escaped(self):
        r = self.client.post("/ariza/", {"full_name": "<script>x</script>", "phone": "1"})
        self.assertNotIn("<script>x</script>", r.content.decode())

    def test_schedule_and_staff_login_are_shown(self):
        r = self.client.get("/")
        self.assertContains(r, "Du–Chor–Ju")
        self.assertContains(r, "16:00")
        self.assertContains(r, ">Kirish</a>")
        self.assertContains(r, "Ingliz tili</h3>")
        self.assertContains(r, 'href="/dashboard/"')

    def test_default_contacts_are_shown(self):
        r = self.client.get("/")
        self.assertContains(r, "tel:+998941516566")
        self.assertContains(r, "+998 94 151 65 66")
        self.assertContains(r, "https://t.me/zakovatilm_maskani")
        self.assertContains(r, "https://www.instagram.com/zakovat_ilm_maskani")

    def test_head_request_is_allowed(self):
        self.assertEqual(self.client.head("/").status_code, 200)

    def test_schedules_are_grouped_and_normalised(self):
        from .site import schedule_rows
        self.assertEqual(schedule_rows(["Se-Pay-Shan 14:00", "Se-Pa-Sha 16:00", "Se-Pay-Shan. 13:00", "Se-Pay-Shan 14:00"]),
                         [{"days": "Se–Pay–Shan", "hours": "13:00, 14:00, 16:00"}])
        self.assertEqual(schedule_rows(["Du-Se-Chor-Pay-Ju-Shan 11:00", "Chor-Ju-Yak 8:00", "Kelishiladi"]),
                         [{"days": "Du–Shan", "hours": "11:00"}, {"days": "Chor–Ju–Yak", "hours": "08:00"},
                          {"days": "Kelishiladi", "hours": ""}])

    def test_card_link_preselects_course_and_no_arrows(self):
        cid = self.group.course_id
        r = self.client.get(f"/?fan={cid}")
        self.assertContains(r, f'<option value="{cid}" selected>')
        self.assertContains(r, f'href="?fan={cid}" data-apply')
        self.assertContains(r, '<dialog id="yozilish" aria-labelledby="form-title" open>')
        self.assertNotContains(r, "→")

    def test_json_application_for_the_modal(self):
        headers = {"HTTP_ACCEPT": "application/json"}
        bad = self.client.post("/ariza/", {"full_name": "A", "phone": "1"}, **headers)
        self.assertEqual(bad.status_code, 400)
        self.assertEqual(len(bad.json()["errors"]), 2)
        ok = self.client.post("/ariza/", {"full_name": "Ali Valiyev", "phone": "901234567"}, **headers)
        self.assertEqual(ok.json(), {"ok": True})
        self.assertEqual(Lead.objects.get().source, "website")

    def test_form_is_closed_by_default_and_numbers_come_from_database(self):
        r = self.client.get("/")
        self.assertContains(r, '<dialog id="yozilish" aria-labelledby="form-title">')
        self.assertEqual(r.context["stats"]["subjects"], 1)
        self.assertEqual(r.context["stats"]["weekly"], 3)
        self.assertEqual(r.context["stats"]["students"], "")  # 10 tadan kam bo'lsa ko'rsatilmaydi
        self.assertTrue(r.context["courses"][0]["featured"])

    def test_reels_carousel_and_videos(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        from . import site
        r = self.client.get("/")
        self.assertContains(r, "core/reels.js")
        self.assertContains(r, "core/reels/namuna/ingliz-tili.mp4")
        self.assertContains(r, "Videolar tasviriy")
        self.assertContains(r, f'id="fan-{self.group.course_id}"')
        self.assertIsNotNone(finders.find("core/reels.js"))
        with TemporaryDirectory() as d:
            for name in ("ingliz-tili.mp4", "ingliz-tili.webp", "markazga-kirish.mp4"):
                (Path(d) / name).touch()
            site._videos.cache_clear()
            with patch.object(site, "REELS_DIR", Path(d)):
                cards = site.reels(site.courses())
            site._videos.cache_clear()
        self.assertEqual([(c["title"], bool(c["video"]), bool(c["poster"]), c["sample"]) for c in cards],
                         [("Ingliz tili", True, True, False), ("Markazga kirish", True, False, False)])
