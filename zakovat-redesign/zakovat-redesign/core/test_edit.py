from decimal import Decimal

from django.test import Client, TestCase

from core import bot_queries as q
from core.models import Course, Enrollment, Group, Student, User


class EditBase(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("adm", password="x", role=User.Role.ADMIN, phone="+998901110001")
        self.finance = User.objects.create_user("fin", password="x", role=User.Role.FINANCE, phone="+998901110002")
        self.teacher = User.objects.create_user("tch", password="x", role=User.Role.TEACHER, phone="+998901110003")
        self.course = Course.objects.create(name="Nemis tili", price=Decimal("500000"), duration_months=6)
        self.group = Group.objects.create(price=300000, 
            course=self.course, name="G1", teacher=self.teacher, schedule="Du-Cho 18:00", start_date="2026-09-01",
        )
        self.student = Student.objects.create(
            full_name="Ali Valiyev", phone="+998900000001", telegram_id=555, parent_telegram_id=666,
        )
        Enrollment.objects.create(student=self.student, group=self.group)

    def client_for(self, user):
        c = Client()
        c.force_login(user)
        return c


class StudentEditTests(EditBase):
    def url(self):
        return f"/dashboard/oquvchi/{self.student.id}/tahrirlash/"

    def payload(self, **extra):
        data = {"full_name": "Ali  Valiyev Yangi", "phone": "+998900000009", "parent_phone": "", "status": "paused"}
        data.update(extra)
        return data

    def test_admin_edits_student(self):
        r = self.client_for(self.admin).post(self.url(), self.payload())
        self.assertEqual(r.status_code, 302)
        self.student.refresh_from_db()
        self.assertEqual(self.student.full_name, "Ali Valiyev Yangi")
        self.assertEqual(self.student.phone, "+998900000009")
        self.assertEqual(self.student.status, "paused")
        self.assertEqual(self.student.telegram_id, 555)  # belgilanmasa Telegram tegilmaydi

    def test_reset_telegram_clears_both_ids(self):
        self.client_for(self.admin).post(self.url(), self.payload(reset_telegram="on"))
        self.student.refresh_from_db()
        self.assertIsNone(self.student.telegram_id)
        self.assertIsNone(self.student.parent_telegram_id)

    def test_short_phone_rejected(self):
        r = self.client_for(self.admin).post(self.url(), self.payload(phone="123"))
        self.assertEqual(r.status_code, 200)
        self.student.refresh_from_db()
        self.assertEqual(self.student.phone, "+998900000001")

    def test_finance_and_teacher_denied(self):
        self.assertEqual(self.client_for(self.finance).get(self.url()).status_code, 403)
        self.assertEqual(self.client_for(self.teacher).get(self.url()).status_code, 403)

    def test_student_without_group_is_reachable_by_admin(self):
        lone = Student.objects.create(full_name="Guruhsiz Talaba", phone="+998900000002")
        c = self.client_for(self.admin)
        self.assertEqual(c.get(f"/dashboard/oquvchilar/{lone.id}/").status_code, 200)
        self.assertIn("Guruhsiz Talaba", c.get("/dashboard/oquvchilar/").content.decode())
        # ustoz uchun hech narsa o'zgarmaydi
        t = self.client_for(self.teacher)
        self.assertEqual(t.get(f"/dashboard/oquvchilar/{lone.id}/").status_code, 404)
        self.assertNotIn("Guruhsiz Talaba", t.get("/dashboard/oquvchilar/").content.decode())


class CourseGroupEditTests(EditBase):
    def course_payload(self, **extra):
        data = {"name": "Nemis tili A1", "price": "500000", "duration_months": "6", "description": "", "is_active": "on"}
        data.update(extra)
        return data

    def test_course_rename_without_price_change(self):
        r = self.client_for(self.admin).post(f"/dashboard/fan/{self.course.id}/tahrirlash/", self.course_payload())
        self.assertEqual(r.status_code, 302)
        self.course.refresh_from_db()
        self.assertEqual(self.course.name, "Nemis tili A1")

    def test_course_edit_has_no_price_and_course_price_is_not_billed(self):
        # v77 dan: pul summasi faqat guruh narxidan. Fan narxi formada yo'q va hisobga ta'sir qilmaydi.
        url = f"/dashboard/fan/{self.course.id}/tahrirlash/"
        c = self.client_for(self.admin)
        self.assertNotIn('name="price"', c.get(url).content.decode())
        r = c.post(url, self.course_payload(price="600000"))
        self.assertEqual(r.status_code, 302)
        self.course.refresh_from_db()
        self.assertEqual(self.course.price, Decimal("500000"))

    def test_group_edit_keeps_course_and_validates(self):
        url = f"/dashboard/guruh/{self.group.id}/tahrirlash/"
        base = {"name": "G1-yangi", "teacher": self.teacher.id, "schedule": "Du-Cho 19:00",
                "start_date": "2026-09-01", "end_date": "", "is_active": "on", "price": "300000"}
        c = self.client_for(self.admin)
        self.assertEqual(c.post(url, {**base, "schedule": "Du-Cho"}).status_code, 200)  # vaqt yo'q
        self.assertEqual(c.post(url, {**base, "end_date": "2026-08-01"}).status_code, 200)  # tugash < boshlanish
        self.assertEqual(c.post(url, base).status_code, 302)
        self.group.refresh_from_db()
        self.assertEqual((self.group.name, self.group.schedule, self.group.course_id),
                         ("G1-yangi", "Du-Cho 19:00", self.course.id))

    def test_admin_can_make_himself_teacher(self):
        url = f"/dashboard/guruh/{self.group.id}/tahrirlash/"
        r = self.client_for(self.admin).post(url, {
            "name": "G1", "teacher": self.admin.id, "schedule": "Du-Cho 18:00",
            "start_date": "2026-09-01", "end_date": "", "is_active": "on", "price": "300000",
        })
        self.assertEqual(r.status_code, 302)
        self.group.refresh_from_db()
        self.assertEqual(self.group.teacher_id, self.admin.id)

    def test_non_admin_denied_and_buttons_visible_only_for_admin(self):
        for path in (f"/dashboard/fan/{self.course.id}/tahrirlash/", f"/dashboard/guruh/{self.group.id}/tahrirlash/"):
            self.assertEqual(self.client_for(self.finance).get(path).status_code, 403)
            self.assertEqual(self.client_for(self.teacher).get(path).status_code, 403)
        html = self.client_for(self.admin).get("/dashboard/fanlar/").content.decode()
        self.assertIn(f"/dashboard/fan/{self.course.id}/tahrirlash/", html)
        self.assertIn(f"/dashboard/guruh/{self.group.id}/tahrirlash/", html)
        html = self.client_for(self.finance).get("/dashboard/fanlar/").content.decode()
        self.assertNotIn("tahrirlash", html)


class BotEditTests(EditBase):
    def test_format_phone(self):
        self.assertEqual(q.format_phone("90 123 45 67"), "+998901234567")
        self.assertEqual(q.format_phone("+998 90 123-45-67"), "+998901234567")
        self.assertIsNone(q.format_phone("12345"))

    def test_update_name_and_phone(self):
        self.assertEqual(q.update_student_field(self.student.id, "name", "  Yangi   Ism ")[0], True)
        self.assertEqual(q.update_student_field(self.student.id, "phone", "901234567")[0], True)
        self.student.refresh_from_db()
        self.assertEqual((self.student.full_name, self.student.phone), ("Yangi Ism", "+998901234567"))

    def test_invalid_values_rejected(self):
        self.assertFalse(q.update_student_field(self.student.id, "phone", "abc")[0])
        self.assertFalse(q.update_student_field(self.student.id, "name", "A")[0])
        self.assertFalse(q.update_student_field(999999, "name", "Biror kim")[0])
        self.student.refresh_from_db()
        self.assertEqual(self.student.full_name, "Ali Valiyev")

    def test_parent_phone_can_be_cleared(self):
        self.student.parent_phone = "+998901112233"
        self.student.save()
        self.assertTrue(q.update_student_field(self.student.id, "parent", "-")[0])
        self.student.refresh_from_db()
        self.assertEqual(self.student.parent_phone, "")

    def test_status_change(self):
        self.assertTrue(q.set_student_status(self.student.id, "paused"))
        self.assertFalse(q.set_student_status(self.student.id, "nonsense"))
        self.assertFalse(q.set_student_status(self.student.id, "left"))  # «ketgan» faqat arxivlash orqali
        self.student.refresh_from_db()
        self.assertEqual(self.student.status, "paused")

    def test_panel_module_imports(self):
        import bot_panels  # noqa: F401  (handlerlar to'g'ri ro'yxatdan o'tadi)
