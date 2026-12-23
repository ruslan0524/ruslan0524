from django.test import Client, TestCase

from core.models import Course, Enrollment, Group, Payment, Student, User


class AdminRoleAccessTests(TestCase):
    def setUp(self):
        self.student = Student.objects.create(full_name="Test Talaba", phone="+998900000001")
        self.course = Course.objects.create(name="Nemis tili", price=500000, duration_months=6)
        self.admin = User.objects.create_user("adm", password="x", role=User.Role.ADMIN, phone="+998901110001")
        self.finance = User.objects.create_user("fin", password="x", role=User.Role.FINANCE, phone="+998901110002")
        self.teacher = User.objects.create_user("tch", password="x", role=User.Role.TEACHER, phone="+998901110003")
        self.boss = User.objects.create_superuser("boss", password="x", phone="+998901110004")
        group = Group.objects.create(price=300000, course=self.course, name="G1", teacher=self.teacher, schedule="Du-Cho 18:00", start_date="2026-09-01")
        Enrollment.objects.create(student=self.student, group=group)  # profil sahifasi yozilishsiz 404 beradi

    def get(self, user, url):
        c = Client()
        c.force_login(user)
        return c.get(url).status_code

    def test_admin_can_view_and_edit_students_courses_groups(self):
        for url in (
            "/admin/core/student/", f"/admin/core/student/{self.student.id}/change/", "/admin/core/student/add/",
            "/admin/core/course/", f"/admin/core/course/{self.course.id}/change/", "/admin/core/course/add/",
            "/admin/core/group/", "/admin/core/group/add/",
        ):
            self.assertEqual(self.get(self.admin, url), 200, url)

    def test_admin_cannot_delete(self):
        self.assertEqual(self.get(self.admin, f"/admin/core/student/{self.student.id}/delete/"), 403)
        self.assertEqual(self.get(self.admin, f"/admin/core/course/{self.course.id}/delete/"), 403)

    def test_admin_cannot_touch_payments(self):
        self.assertEqual(self.get(self.admin, "/admin/core/payment/"), 403)
        self.assertFalse(Payment.objects.exists())

    def test_admin_can_save_student_edit(self):
        c = Client()
        c.force_login(self.admin)
        r = c.post(
            f"/admin/core/student/{self.student.id}/change/",
            {
                "full_name": "Yangi Ism", "phone": self.student.phone, "parent_phone": "", "status": self.student.status,
                "enrollments-TOTAL_FORMS": "0", "enrollments-INITIAL_FORMS": "0",
                "enrollments-MIN_NUM_FORMS": "0", "enrollments-MAX_NUM_FORMS": "1000",
            },
        )
        self.assertEqual(r.status_code, 302)
        self.student.refresh_from_db()
        self.assertEqual(self.student.full_name, "Yangi Ism")

    def test_finance_and_teacher_still_blocked(self):
        # v107: moliya xodimi endi is_staff emas, shuning uchun admin kirish sahifasiga yo'naltiriladi (oldin 403)
        self.assertIn(self.get(self.finance, "/admin/core/student/"), (302, 403))
        # ustoz xodim emas (is_staff=False), shuning uchun admin kirish sahifasiga yo'naltiriladi
        self.assertIn(self.get(self.teacher, "/admin/core/student/"), (302, 403))

    def test_boss_cannot_delete_student_history(self):
        # v77.1 (24.11.2026 qarori): o'quvchini o'chirish CASCADE bilan davomat va test natijalarini ham
        # o'chiradi, shuning uchun admin panelda o'chirish hamma uchun yopiq; o'rniga arxivlash.
        # Oldingi talab (rahbar o'chira oladi) ataylab bekor qilindi.
        self.assertEqual(self.get(self.boss, f"/admin/core/student/{self.student.id}/delete/"), 403)

    def test_edit_button_only_for_admin_roles(self):
        for user, shown in ((self.admin, True), (self.boss, True), (self.finance, False)):
            c = Client()
            c.force_login(user)
            html = c.get(f"/dashboard/oquvchilar/{self.student.id}/").content.decode()
            self.assertEqual("Tahrirlash" in html, shown, user.username)
