from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from core.models import Course, Group, User
from core.schedule_conflicts import end_time, find_conflicts, slots_overlap


class SlotMathTests(TestCase):
    def test_overlap_needs_common_day_and_overlapping_time(self):
        self.assertEqual(slots_overlap("Du-Chor 18:00", 90, "Chor-Ju 18:30", 60), ["chor"])
        self.assertEqual(slots_overlap("Du-Chor 18:00", 90, "Du-Chor 19:30", 60), [])   # ketma-ket, to'qnashmaydi
        self.assertEqual(slots_overlap("Du 18:00", 90, "Se 18:00", 90), [])              # boshqa kun

    def test_end_time(self):
        self.assertEqual(end_time("18:00", 90), "19:30")
        self.assertEqual(end_time("xx", 90), "")


class GroupConflictTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("sc_admin", password="x", role="admin", is_staff=True)
        self.t1 = User.objects.create_user("sc_t1", password="x", role="teacher")
        self.t2 = User.objects.create_user("sc_t2", password="x", role="teacher")
        self.course = Course.objects.create(name="Fizika", price=Decimal("200000"))
        self.g = Group.objects.create(course=self.course, name="F1", teacher=self.t1, price=200000, room="2-xona",
                                      schedule="Du-Chor 18:00", lesson_minutes=90, start_date=date(2026, 1, 1))

    def test_same_teacher_conflicts(self):
        msgs = find_conflicts(schedule="Du 18:30", minutes=60, teacher_id=self.t1.pk, start_date=date(2026, 2, 1))
        self.assertEqual(len(msgs), 1)
        self.assertIn("Ustoz", msgs[0])

    def test_same_room_conflicts_for_other_teacher(self):
        msgs = find_conflicts(schedule="Du 18:00", minutes=60, teacher_id=self.t2.pk, room="2-XONA", start_date=date(2026, 2, 1))
        self.assertEqual(len(msgs), 1)
        self.assertIn("xonasi", msgs[0])

    def test_no_conflict_other_teacher_without_room(self):
        self.assertEqual(find_conflicts(schedule="Du 18:00", minutes=60, teacher_id=self.t2.pk, start_date=date(2026, 2, 1)), [])

    def test_finished_group_does_not_block(self):
        self.g.end_date = date(2026, 1, 31)
        self.g.save()
        self.assertEqual(find_conflicts(schedule="Du 18:00", minutes=60, teacher_id=self.t1.pk, start_date=date(2026, 3, 1)), [])

    def test_editing_a_group_does_not_conflict_with_itself(self):
        self.assertEqual(find_conflicts(schedule="Du-Chor 18:00", minutes=90, teacher_id=self.t1.pk,
                                        start_date=date(2026, 1, 1), exclude_pk=self.g.pk), [])

    def test_create_form_rejects_conflict_and_accepts_free_slot(self):
        self.client.force_login(self.admin)
        base = {"course": self.course.pk, "name": "F2", "teacher": self.t1.pk, "lesson_minutes": 60, "room": "",
                "start_date": "2026-02-01", "price": "200000"}
        r = self.client.post(reverse("dashboard_group_create"), {**base, "schedule": "Du 18:30"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "shu vaqtda band")
        self.assertEqual(Group.objects.count(), 1)
        r = self.client.post(reverse("dashboard_group_create"), {**base, "schedule": "Du 20:00", "room": "3-xona"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Group.objects.get(name="F2").room, "3-xona")

    def test_schedule_page_shows_end_time_and_room(self):
        self.client.force_login(self.admin)
        html = self.client.get(reverse("dashboard_schedule")).content.decode()
        self.assertIn("19:30", html)
        self.assertIn("2-xona", html)
