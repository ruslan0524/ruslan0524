from django.test import TestCase

from core.models import User


def _link():
    import bot  # bot.py loyiha ildizida; import vaqtida django.setup() chaqiriladi

    return bot.link_user_by_phone.func


class StaffLinkTests(TestCase):
    def setUp(self):
        self.link = _link()
        self.roles_teacher_btn = [User.Role.TEACHER, User.Role.ADMIN, User.Role.FINANCE]
        self.roles_admin_btn = [User.Role.ADMIN, User.Role.FINANCE]

    def test_admin_can_link_through_teacher_button(self):
        admin = User.objects.create_user("boss", password="x", role=User.Role.ADMIN, phone="+998901112233")
        user, reason = self.link(111, "998901112233", self.roles_teacher_btn)
        self.assertEqual(user.pk, admin.pk)
        self.assertIsNone(reason)

    def test_teacher_cannot_link_through_admin_button(self):
        User.objects.create_user("t", password="x", role=User.Role.TEACHER, phone="+998901112233")
        user, reason = self.link(111, "998901112233", self.roles_admin_btn)
        self.assertIsNone(user)
        self.assertEqual(reason, "not_found")

    def test_same_telegram_can_repeat_without_error(self):
        User.objects.create_user("boss", password="x", role=User.Role.ADMIN, phone="+998901112233", telegram_id=111)
        user, reason = self.link(111, "998901112233", self.roles_admin_btn)
        self.assertIsNotNone(user)
        self.assertIsNone(reason)

    def test_taken_by_other_telegram_is_reported(self):
        User.objects.create_user("boss", password="x", role=User.Role.ADMIN, phone="+998901112233", telegram_id=999)
        user, reason = self.link(111, "998901112233", self.roles_admin_btn)
        self.assertIsNone(user)
        self.assertEqual(reason, "taken")
