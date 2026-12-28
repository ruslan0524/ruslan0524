"""v110.1: xodim parolini Telegram botning o'zida almashtirish."""
from types import SimpleNamespace
from unittest.mock import AsyncMock

from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.base import StorageKey
from aiogram.fsm.storage.memory import MemoryStorage
from django.test import TestCase

import bot_panels
from .models import User


def message(text, uid=555, chat_type="private"):
    return SimpleNamespace(text=text, from_user=SimpleNamespace(id=uid), chat=SimpleNamespace(type=chat_type),
                           answer=AsyncMock(), delete=AsyncMock())


def said(msg):
    return " ".join(call.args[0] for call in msg.answer.await_args_list)


class PasswordInBotTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("Ali Valiyev", password="Eski-parol-99", role="admin", telegram_id=555)
        self.state = FSMContext(MemoryStorage(), StorageKey(bot_id=1, chat_id=555, user_id=555))

    async def check(self, password):
        await self.user.arefresh_from_db()
        return await self.user.acheck_password(password)

    async def test_full_flow_compares_saves_and_deletes_messages(self):
        start = message("/parol")
        await bot_panels.cmd_password(start, self.state)
        self.assertIn("Ali Valiyev", said(start))
        first = message("Yangi-parol-77")
        await bot_panels.password_first(first, self.state)
        first.delete.assert_awaited_once()
        self.assertNotIn("Yangi-parol-77", str(await self.state.get_data()))  # ochiq matn saqlanmaydi
        second = message("Yangi-parol-77")
        await bot_panels.password_repeat(second, self.state)
        second.delete.assert_awaited_once()
        self.assertIn("Parol almashtirildi", said(second))
        self.assertTrue(await self.check("Yangi-parol-77"))
        self.assertIsNone(await self.state.get_state())

    async def test_mismatch_does_not_change_password(self):
        await bot_panels.cmd_password(message("/parol"), self.state)
        await bot_panels.password_first(message("Yangi-parol-77"), self.state)
        other = message("Boshqa-parol-88")
        await bot_panels.password_repeat(other, self.state)
        self.assertIn("bir xil emas", said(other))
        self.assertTrue(await self.check("Eski-parol-99"))

    async def test_weak_password_is_rejected_in_uzbek(self):
        await bot_panels.cmd_password(message("/parol"), self.state)
        weak = message("123")
        await bot_panels.password_first(weak, self.state)
        self.assertIn("kamida 8", said(weak))
        self.assertEqual(await self.state.get_state(), bot_panels.PasswordChange.first.state)

    async def test_menu_button_cancels(self):
        await bot_panels.cmd_password(message("/parol"), self.state)
        tap = message(bot_panels.BTN_REPORT)
        await bot_panels.password_first(tap, self.state)
        self.assertIn("bekor", said(tap))
        tap.delete.assert_not_awaited()
        self.assertIsNone(await self.state.get_state())
        self.assertTrue(await self.check("Eski-parol-99"))

    async def test_strangers_and_groups_are_refused(self):
        stranger = message("/parol", uid=999)
        await bot_panels.cmd_password(stranger, self.state)
        self.assertIn("faqat xodimlar", said(stranger))
        group = message("/parol", chat_type="group")
        await bot_panels.cmd_password(group, self.state)
        self.assertIn("shaxsiy chat", said(group))
        self.assertIsNone(await self.state.get_state())

    def test_help_has_button_only_for_staff(self):
        self.assertEqual(bot_panels._settings_keyboard("admin").inline_keyboard[0][0].text, bot_panels.BTN_PASSWORD)
        self.assertIsNone(bot_panels._settings_keyboard("parent"))

    def test_website_has_no_password_page(self):
        self.assertEqual(self.client.get(f"/parol/{self.user.pk}/x/").status_code, 404)
        self.assertContains(self.client.get("/kirish/"), "/parol")
