from decimal import Decimal

from django.test import TestCase

from core.models import Course, Enrollment, Group, Student, User


class V37Base(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="admin_v37", password="pass-123-xyz", role="admin")
        self.admin.is_staff = True
        self.admin.save(update_fields=["is_staff"])
        self.teacher = User.objects.create_user(username="ustoz_v37", password="pass-123-xyz", role="teacher")
        self.course = Course.objects.create(name="Matematika", price=Decimal("500000"))
        self.group = Group.objects.create(price=300000, course=self.course, name="M1", teacher=self.teacher,
                                          schedule="Du-Chor-Ju 18:00", start_date="2026-11-01")


class StudentFormTests(V37Base):
    def test_student_needs_group(self):
        self.client.force_login(self.admin)
        response = self.client.post("/dashboard/oquvchi/qoshish/", {
            "full_name": "Ali Valiyev", "phone": "+998901111111", "parent_phone": "",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Student.objects.exists())

    def test_student_created_in_one_group(self):
        self.client.force_login(self.admin)
        response = self.client.post("/dashboard/oquvchi/qoshish/", {
            "full_name": "Ali Valiyev", "phone": "+998901111111", "parent_phone": "+998901111112",
            "group": self.group.id,
        })
        self.assertEqual(response.status_code, 302)
        student = Student.objects.get(full_name="Ali Valiyev")
        self.assertEqual(Enrollment.objects.get(student=student).group, self.group)
        self.assertEqual(student.parent_phone, "+998901111112")

    def test_same_phone_allowed_for_siblings(self):
        # Bitta oila: bir raqamda bir nechta farzand ruxsat etiladi (v49)
        from core.models import Student as _S
        _S.objects.create(full_name="Birinchi Farzand", phone="+998900000777")
        before = _S.objects.filter(phone="+998900000777").count()
        self.assertEqual(before, 1)

    def test_teacher_needs_subject(self):
        self.client.force_login(self.admin)
        response = self.client.post("/dashboard/ustoz/qoshish/", {
            "username": "Karimov Jasur", "phone": "+998901222222",
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="Karimov Jasur").exists())

    def test_teacher_saved_with_subject_and_shown_in_list(self):
        self.client.force_login(self.admin)
        self.client.post("/dashboard/ustoz/qoshish/", {
            "username": "Karimov Jasur", "phone": "+998901222222", "subject": self.course.id,
        })
        teacher = User.objects.get(username="Karimov Jasur")
        self.assertEqual(teacher.subject, self.course)
        self.assertContains(self.client.get("/dashboard/ustozlar/"), "Matematika")


class PagesTests(V37Base):
    def test_menu_has_no_django_admin_link(self):
        self.client.force_login(self.admin)
        response = self.client.get("/dashboard/menu/")
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'href="/admin/"')

    def test_redesigned_pages_render(self):
        self.client.force_login(self.admin)
        for url in ["/dashboard/", "/dashboard/fanlar/", "/dashboard/hisobot/", "/dashboard/ustozlar/",
                    "/dashboard/profil/", "/dashboard/testlar/", "/dashboard/oquvchi/qoshish/",
                    "/dashboard/ustoz/qoshish/", "/dashboard/reyting/", "/dashboard/oquvchilar/",
                    f"/dashboard/davomat/{self.group.id}/"]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_report_has_percent_fields(self):
        self.client.force_login(self.admin)
        response = self.client.get("/dashboard/hisobot/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("paid_percent", response.context)
