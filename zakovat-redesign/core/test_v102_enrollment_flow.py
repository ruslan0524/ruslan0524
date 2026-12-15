from datetime import date, timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from core.billing import services
from core.dashboard_movement import movement_data
from core.models import Course, Enrollment, Group, Student, User


class Base(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("ef_admin", password="x", role="admin", is_staff=True)
        self.teacher = User.objects.create_user("ef_t", password="x", role="teacher")
        self.t2 = User.objects.create_user("ef_t2", password="x", role="teacher")
        self.today = timezone.localdate()
        self.first = self.today.replace(day=1) - timedelta(days=40)
        course = Course.objects.create(name="Kimyo", price=Decimal("250000"))
        self.g1 = Group.objects.create(course=course, name="K1", teacher=self.teacher, price=250000, schedule="Du-Chor 10:00",
                                       start_date=self.first)
        self.g2 = Group.objects.create(course=course, name="K2", teacher=self.t2, price=250000, schedule="Se-Pay 10:00",
                                       start_date=self.first)
        self.g_clash = Group.objects.create(course=course, name="K3", teacher=self.t2, price=250000, schedule="Du-Chor 10:00",
                                            start_date=self.first)
        self.student = Student.objects.create(full_name="Ali Valiyev", phone="+998901234567", parent_phone="+998931112233")
        self.enr, _ = services.enroll(self.student, self.g1, source="panel", billing_start=self.first)
        self.client.force_login(self.admin)


class LeaveTests(Base):
    def _leave(self, **extra):
        data = {"left_on": self.today.isoformat(), "reason": "price"}
        data.update(extra)
        return self.client.post(reverse("dashboard_group_remove_student", args=[self.g1.id, self.student.id]), data)

    def test_leave_records_reason_and_keeps_history(self):
        self._leave()
        e = Enrollment.objects.get(pk=self.enr.pk)
        self.assertEqual((e.status, e.left_reason, e.left_at), ("left", "price", self.today))

    def test_leave_without_reason_still_works(self):
        self._leave(reason="")
        self.assertEqual(Enrollment.objects.get(pk=self.enr.pk).status, "left")

    def test_bad_reason_is_refused(self):
        self._leave(reason="hacked")
        self.assertEqual(Enrollment.objects.get(pk=self.enr.pk).status, "active")

    def test_rejoining_clears_the_reason(self):
        self._leave()
        services.enroll(self.student, self.g1, source="panel", billing_start=self.today)
        self.assertEqual(Enrollment.objects.get(pk=self.enr.pk).left_reason, "")


class TransferTests(Base):
    def _transfer(self, to, **extra):
        data = {"to_group": to.id, "effective_on": self.today.isoformat()}
        data.update(extra)
        return self.client.post(reverse("dashboard_group_transfer_student", args=[self.g1.id, self.student.id]), data)

    def test_transfer_moves_student_in_one_step(self):
        r = self._transfer(self.g2)
        self.assertRedirects(r, reverse("dashboard_group_detail", args=[self.g2.id]), fetch_redirect_response=False)
        old = Enrollment.objects.get(student=self.student, group=self.g1)
        new = Enrollment.objects.get(student=self.student, group=self.g2)
        self.assertEqual((old.status, old.left_reason), ("left", "moved_group"))
        self.assertEqual((new.status, new.billing_start_date), ("active", self.today))

    def test_clashing_schedule_is_blocked_and_nothing_changes(self):
        other = Group.objects.create(course=self.g1.course, name="K4", teacher=self.t2, price=250000, schedule="Se-Pay 10:00",
                                     start_date=self.first)
        services.enroll(self.student, other, source="panel", billing_start=self.first)   # boshqa faol guruh Se-Pay 10:00
        self._transfer(self.g2)                                                           # g2 ham Se-Pay 10:00
        self.assertEqual(Enrollment.objects.get(student=self.student, group=self.g1).status, "active")
        self.assertFalse(Enrollment.objects.filter(student=self.student, group=self.g2).exists())

    def test_same_group_and_unknown_group(self):
        self._transfer(self.g1)
        self._transfer(self.g2, to_group="9999")
        self.assertEqual(Enrollment.objects.get(student=self.student, group=self.g1).status, "active")

    def test_group_without_price_is_refused_atomically(self):
        free = Group.objects.create(course=self.g1.course, name="K0", teacher=self.t2, price=0, schedule="Se-Pay 12:00",
                                    start_date=self.first)
        self._transfer(free)
        self.assertEqual(Enrollment.objects.get(student=self.student, group=self.g1).status, "active")

    def test_teacher_cannot_transfer(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self._transfer(self.g2).status_code, 403)

    def test_service_rolls_back_on_error(self):
        with self.assertRaises(ValidationError):
            services.transfer_student(self.enr, self.g1, self.today, user=self.admin)
        self.assertEqual(Enrollment.objects.get(pk=self.enr.pk).status, "active")


class AddStudentFlowTests(Base):
    def test_search_finds_by_parent_phone_and_marks_returning(self):
        services.leave_group(self.enr, self.today, "other", user=self.admin)
        data = self.client.get(reverse("dashboard_student_search"), {"q": "93 111 22 33", "group": self.g1.id}).json()["results"]
        self.assertEqual([r["name"] for r in data], ["Ali Valiyev"])
        self.assertTrue(data[0]["returning"])
        self.assertEqual(data[0]["parent_phone"], "+998931112233")

    def test_one_click_add_uses_the_date_field(self):
        other = Student.objects.create(full_name="Yangi Bola", phone="+998900001111")
        d = self.today - timedelta(days=3)
        self.client.post(reverse("dashboard_group_add_student", args=[self.g2.id]),
                         {"mode": "existing", "student_ids": other.id, "joined_on": d.isoformat()})
        self.assertEqual(Enrollment.objects.get(student=other, group=self.g2).billing_start_date, d)

    def test_new_student_uses_the_shared_date_field(self):
        d = self.today - timedelta(days=2)
        self.client.post(reverse("dashboard_group_add_student", args=[self.g2.id]),
                         {"mode": "new", "full_name": "Butunlay Yangi", "phone": "+998907778899", "parent_phone": "",
                          "joined_on": d.isoformat()})
        e = Enrollment.objects.get(student__full_name="Butunlay Yangi", group=self.g2)
        self.assertEqual(e.billing_start_date, d)

    def test_group_without_price_does_not_crash_the_page(self):
        free = Group.objects.create(course=self.g1.course, name="K0", teacher=self.t2, price=0, schedule="Se-Pay 12:00",
                                    start_date=self.first)
        other = Student.objects.create(full_name="Narxsiz Bola", phone="+998900002222")
        r = self.client.post(reverse("dashboard_group_add_student", args=[free.id]),
                             {"mode": "existing", "student_ids": other.id}, follow=True)
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Enrollment.objects.filter(student=other, group=free).exists())

    def test_add_page_renders(self):
        html = self.client.get(reverse("dashboard_group_add_student", args=[self.g1.id])).content.decode()
        self.assertIn("live-search", html)
        self.assertIn("Ro'yxatda yo'q", html)


class MovementTests(Base):
    def test_counts_reasons_and_transfers(self):
        month = self.today.replace(day=1)
        base = month - timedelta(days=5)
        s2 = Student.objects.create(full_name="Ketadi", phone="+998900003333")
        e2, _ = services.enroll(s2, self.g2, source="panel", billing_start=base)
        s3 = Student.objects.create(full_name="Yangi", phone="+998900004444")
        services.enroll(s3, self.g2, source="panel", billing_start=month)
        services.leave_group(e2, month, "price", user=self.admin)
        services.transfer_student(self.enr, self.g2, month, user=self.admin)
        d = movement_data(month)
        self.assertEqual(d["start_count"], 2)
        self.assertEqual(d["joined_count"], 1)        # faqat haqiqiy yangi o'quvchi; ko'chirilgan «qo'shildi»ga kirmaydi
        self.assertEqual(d["left_count"], 1)
        self.assertEqual(d["moved_count"], 1)
        self.assertEqual(d["reasons"], [("Narx to'g'ri kelmadi", 1)])
        self.assertEqual(d["kept_percent"], 50)       # boshidagi 2 tadan 1 tasi ketdi (ko'chirilgan ketgan emas)

    def test_page_and_access(self):
        self.assertContains(self.client.get(reverse("dashboard_movement")), "O'quvchilar harakati")
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse("dashboard_movement")).status_code, 403)


class AddPageMarkupTests(Base):
    def test_search_buttons_skip_hidden_form_validation(self):
        """Yopiq «yangi o'quvchi» maydonlari (required) qidiruv natijasidagi «Qo'shish» tugmasini bloklamasligi kerak."""
        html = self.client.get(reverse("dashboard_group_add_student", args=[self.g1.id])).content.decode()
        self.assertIn("formNoValidate = true", html)
