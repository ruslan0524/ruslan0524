"""Telegram bot menyusi: faqat 3 ta tugma va inline bo'limlar.

Pastki klaviatura (hamma rol uchun bir xil):
  🌐 Boshqaruv paneli        — veb panelga bir martalik havola
  📊 Hisobot / Statistika    — qisqa ko'rsatkichlar matn ko'rinishida
  ⚙️ Sozlamalar / Yordam     — yordam va menyu

/start va /menu: ro'yxatdan o'tgan foydalanuvchiga inline tugmali menyu chiqadi.
Ota-onaning kelmaslik sababi («Tobim yo'q», «Oilaviy sabab», «Boshqa sabab») ham shu yerda qabul qilinadi.
"""

from urllib.parse import quote

from aiogram import F, Router
from aiogram.filters import BaseFilter, Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    MenuButtonWebApp,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    WebAppInfo,
)
from asgiref.sync import sync_to_async
from django.conf import settings

from core import bot_queries as q
from core import password_reset
from core.models import Attendance
from core.notifications import absence_for_telegram, record_absence_reason, reason_reply_text
from core.models import Student
from core.telegram_login import make_panel_token

router = Router()

STUDENT_ROLES = ("student", "parent")

BTN_PANEL = "🌐 Boshqaruv paneli"
BTN_REPORT = "📊 Hisobot / Statistika"
BTN_HELP = "⚙️ Sozlamalar / Yordam"
BTN_CHILD = "📊 Farzandimning natijalari"
BTN_ATTEND = "📋 Davomat"
BTN_PAY = "💳 To'lov qilish"
MENU_TEXTS = {BTN_PANEL, BTN_REPORT, BTN_HELP, BTN_PAY}


class AbsenceAnswer(StatesGroup):
    awaiting_text = State()


class IsRegistered(BaseFilter):
    """Telefon raqami bilan bog'langan foydalanuvchi (xodim, talaba yoki ota-ona)."""

    async def __call__(self, message: Message) -> bool:
        return await _role(message.from_user.id) is not None


@sync_to_async
def _role(telegram_id):
    return q.role_of(telegram_id)


def _menu_rows(role, has_children=False, pay=False):
    """Har rol uchun aynan 3 ta tugma (har biri alohida qatorda). Ota-ona uchun hisobot o'rniga farzand natijalari.

    pay=True (Payme/Click sozlangan) bo'lsa, ota-ona va o'quvchiga «To'lov qilish» tugmasi qo'shiladi."""
    if role == "parent":
        rows = [[BTN_PANEL], [BTN_CHILD], [BTN_HELP]]
        return rows[:2] + ([[BTN_PAY]] if pay else []) + rows[2:]
    if role == "teacher":  # ustoz dars paytida botda davomat belgilaydi
        rows = [[BTN_PANEL], [BTN_ATTEND], [BTN_REPORT]]
    else:
        rows = [[BTN_PANEL], [BTN_REPORT]]
        if pay and role == "student":
            rows.append([BTN_PAY])
    if has_children:  # xodim ayni paytda ota-ona bo'lsa: farzandining natijalari alohida
        rows.append([BTN_CHILD])
    return rows + [[BTN_HELP]]


@sync_to_async
def _keyboard(role, has_children=False):
    if role is None:
        return ReplyKeyboardRemove()
    from core import online_pay
    rows = _menu_rows(role, has_children, pay=online_pay.enabled())
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=text) for text in row] for row in rows],
        resize_keyboard=True,
    )


async def menu_for(telegram_id):
    """Ro'yxatdan o'tgandan keyin chiqadigan pastki klaviatura (3 ta tugma)."""
    role = await _role(telegram_id)
    has_children = await sync_to_async(lambda: Student.objects.filter(parent_telegram_id=telegram_id).exists())()
    return await _keyboard(role, has_children)


def _webapp_url() -> str | None:
    """Telegram Mini App kirish nuqtasi (/tg/): initData orqali avtomatik kirish."""
    base = settings.PORTAL_URL.split("/tg/")[0].split("/portal")[0].rstrip("/")
    return f"{base}/tg/" if base else None


async def _set_menu_button(bot, telegram_id) -> None:
    """Chatning pastki chap menyu tugmasi «Kabinet» bo'ladi (Telegram ichida ochiladi). Xato bo'lsa jim o'tadi."""
    url = _webapp_url()
    if not url:
        return
    try:
        await bot.set_chat_menu_button(chat_id=telegram_id,
                                       menu_button=MenuButtonWebApp(text="📱 Kabinet", web_app=WebAppInfo(url=url)))
    except Exception:  # menyu tugmasi qo'shimcha qulaylik, asosiy ishga to'sqinlik qilmasin
        pass


@sync_to_async
def _panel_url(telegram_id) -> str | None:
    base = settings.PORTAL_URL.split("/tg/")[0].rstrip("/")
    if not base:
        return None
    token = make_panel_token(telegram_id)
    return f"{base}/tg/login/?t={quote(token)}"


@sync_to_async
def _statistics_text(telegram_id, role) -> str:
    if role in ("admin", "finance"):
        return q.report_text()
    if role == "teacher":
        return q.groups_text(telegram_id, role)
    students = q.my_students(telegram_id)
    return q.my_subjects_text(students)


def _help_text(role) -> str:
    if role in STUDENT_ROLES:
        body = "Kabinetda fanlaringiz, natijalaringiz, guruhdagi o'rningiz va davomatingiz ko'rinadi."
    else:
        body = ("Boshqaruv paneli: o'quvchi, guruh, to'lov, davomat va testlar shu yerda.\n"
                "Davomat dars vaqtida ochiladi, ustoz uni bir marta «Yuborish» qiladi.")
    return (
        "ℹ️ Yordam\n\n"
        f"{body}\n\n"
        "/menu — asosiy menyu\n"
        "Telefon raqamingiz o'zgarsa, administrator bilan bog'laning."
    )


async def _inline_menu(telegram_id) -> InlineKeyboardMarkup:
    url = await _panel_url(telegram_id)
    app = _webapp_url()
    rows = []
    if app:  # Telegram ichida avtomatik kirish
        rows.append([InlineKeyboardButton(text="📱 Kabinetni ochish", web_app=WebAppInfo(url=app))])
    if url:
        rows.append([InlineKeyboardButton(text="🌐 Brauzerda ochish", url=url)])
    if not rows:
        rows.append([InlineKeyboardButton(text="🌐 Boshqaruv paneli", callback_data="mn:panel")])
    if await _role(telegram_id) not in STUDENT_ROLES:
        rows.append([InlineKeyboardButton(text="🔑 Parolni tiklash", callback_data="mn:parol")])
    rows.append([
        InlineKeyboardButton(text="📊 Hisobot", callback_data="mn:report"),
        InlineKeyboardButton(text="⚙️ Yordam", callback_data="mn:help"),
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


MENU_TITLE = "🏠 Asosiy menyu\n\nKerakli bo'limni tanlang:"


async def send_home(message: Message, telegram_id: int, welcome: str | None = None):
    """Pastki klaviaturani o'rnatadi va inline menyuni yuboradi."""
    if welcome:
        await message.answer(welcome, reply_markup=await menu_for(telegram_id))
    await message.answer(MENU_TITLE, reply_markup=await _inline_menu(telegram_id))
    await _set_menu_button(message.bot, telegram_id)


@router.message(CommandStart(), IsRegistered())
async def cmd_start_registered(message: Message, state: FSMContext):
    await state.clear()
    await send_home(message, message.from_user.id, welcome="Xush kelibsiz! Quyidagi tugmalardan foydalaning.")


@router.message(Command("menu"))
async def cmd_menu(message: Message, state: FSMContext):
    await state.clear()
    if await _role(message.from_user.id) is None:
        await message.answer("Avval /start yozib, telefon raqamingizni yuboring.")
        return
    await send_home(message, message.from_user.id)


@router.message(F.text == BTN_PANEL)
async def open_web_panel(message: Message):
    """Veb panelga bir martalik (5 daqiqalik) havola. Telegram ma'lumotiga bog'liq emas."""
    if await _role(message.from_user.id) is None:
        await message.answer("Avval /start yozib, telefon raqamingizni yuboring.")
        return
    url = await _panel_url(message.from_user.id)
    app = _webapp_url()
    if url is None or app is None:
        await message.answer("Veb panel manzili sozlanmagan (PORTAL_URL).")
        return
    await message.answer(
        "🌐 Kabinet. Telegram ichida ochsangiz, avtomatik kirasiz (havola yoki parol kerak emas):",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📱 Telegram ichida ochish", web_app=WebAppInfo(url=app))],
            [InlineKeyboardButton(text="🌐 Brauzerda ochish (5 daqiqalik havola)", url=url)],
        ]),
    )
    await _set_menu_button(message.bot, message.from_user.id)


@router.message(F.text == BTN_REPORT)
async def statistics(message: Message):
    role = await _role(message.from_user.id)
    if role is None:
        await message.answer("Avval /start yozib, telefon raqamingizni yuboring.")
        return
    await message.answer(await _statistics_text(message.from_user.id, role))


@router.message(F.text == BTN_CHILD)
async def child_results(message: Message):
    """Ota-ona: farzandining guruhi, davomati, test ballari va to'lov holati."""
    children = await sync_to_async(q.children_of)(message.from_user.id)
    if not children:
        await message.answer("Sizga bog'langan farzand topilmadi. Administrator bilan bog'laning.")
        return
    for student in children:
        await message.answer(await sync_to_async(q.child_results_text)(student))


@sync_to_async
def _pay_blocks(telegram_id):
    """[(matn, klaviatura)] — har bir o'quvchi/yozilish uchun summa va Payme/Click havolalari."""
    from core import online_pay
    blocks = []
    for student in q.my_students(telegram_id):
        for o in online_pay.student_pay_options(student):
            text = f"💳 {student.full_name}\n📚 {o['title']}\nTo'lov summasi: {o['amount']:,} so'm".replace(",", " ")
            blocks.append((text, online_pay.telegram_keyboard([o])))
    return blocks


@router.message(Command("tolov"))
@router.message(F.text == BTN_PAY)
async def pay_message(message: Message):
    """Payme yoki Click to'lov sahifasiga havola (summa avtomatik: qarz yoki oylik narx)."""
    from core import online_pay
    role = await _role(message.from_user.id)
    if role is None:
        await message.answer("Avval /start yozib, telefon raqamingizni yuboring.")
        return
    if not online_pay.enabled():
        await message.answer("Onlayn to'lov hozircha yoqilmagan. To'lov uchun markaz xodimiga murojaat qiling.")
        return
    blocks = await _pay_blocks(message.from_user.id)
    if not blocks:
        await message.answer("To'lov qilinadigan faol guruh topilmadi.")
        return
    for text, keyboard in blocks:
        await message.answer(text, reply_markup=InlineKeyboardMarkup.model_validate(keyboard))
    await message.answer(online_pay.pay_note())


@router.message(F.text == BTN_HELP)
async def help_message(message: Message):
    role = await _role(message.from_user.id)
    if role is None:
        await message.answer("Avval /start yozib, telefon raqamingizni yuboring.")
        return
    await message.answer(_help_text(role))


@router.callback_query(F.data == "mn:report")
async def cb_report(callback: CallbackQuery):
    role = await _role(callback.from_user.id)
    if role is None:
        await callback.answer("Avval /start yozing.", show_alert=True)
        return
    await callback.message.answer(await _statistics_text(callback.from_user.id, role))
    await callback.answer()


@router.message(Command("parol"))
async def cmd_password(message: Message, state: FSMContext):
    await state.clear()
    await _send_reset_link(message, message.from_user.id)


@router.callback_query(F.data == "mn:parol")
async def cb_password(callback: CallbackQuery):
    await callback.answer()
    await _send_reset_link(callback.message, callback.from_user.id)


async def _send_reset_link(message: Message, telegram_id: int):
    """Xodimga parol tiklash havolasi (10 daqiqa, bir marta). Faqat shaxsiy chatda."""
    if message.chat.type != "private":
        await message.answer("Parolni tiklash faqat bot bilan shaxsiy chatda ishlaydi.")
        return
    found = await sync_to_async(password_reset.reset_link)(telegram_id)
    if found is None:
        await message.answer("Parol faqat xodimlar uchun tiklanadi. Xodim bo'lsangiz, /start yozib telefon raqamingizni yuboring.")
        return
    login_name, url = found
    await message.answer(
        f"🔑 Login: {login_name}\nYangi parol qo'yish havolasi 10 daqiqa va bir marta ishlaydi. Uni hech kimga yubormang.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔑 Yangi parol qo'yish", url=url)]]),
    )


@router.callback_query(F.data == "mn:help")
async def cb_help(callback: CallbackQuery):
    role = await _role(callback.from_user.id)
    if role is None:
        await callback.answer("Avval /start yozing.", show_alert=True)
        return
    await callback.message.answer(_help_text(role))
    await callback.answer()


@router.callback_query(F.data == "mn:panel")
async def cb_panel(callback: CallbackQuery):
    await callback.answer("Veb panel manzili sozlanmagan (PORTAL_URL).", show_alert=True)


@router.callback_query(F.data.startswith("ab:"))
async def cb_absence(callback: CallbackQuery, state: FSMContext):
    """Ota-ona kelmaslik sababini tanlaydi: ab:<davomat_id>:<sick|family|other>."""
    try:
        _, raw_id, code = callback.data.split(":")
        attendance_id = int(raw_id)
    except ValueError:
        await callback.answer()
        return

    owner_ok = await sync_to_async(absence_for_telegram)(attendance_id, callback.from_user.id)
    if owner_ok is None:
        await callback.answer("Bu xabar sizga tegishli emas.", show_alert=True)
        return

    if code == Attendance.AbsenceReason.OTHER:
        await state.set_state(AbsenceAnswer.awaiting_text)
        await state.update_data(attendance_id=attendance_id)
        await callback.message.answer("✍️ Kelmaslik sababini bitta xabar qilib yozib yuboring:")
        await callback.answer()
        return

    if code not in (Attendance.AbsenceReason.SICK, Attendance.AbsenceReason.FAMILY):
        await callback.answer()
        return

    attendance = await sync_to_async(record_absence_reason)(attendance_id, code)
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except Exception:  # eski xabar tahrirlanmasa ham sabab baribir saqlangan
        pass
    await callback.message.answer(reason_reply_text(attendance))
    await callback.answer()


@router.message(AbsenceAnswer.awaiting_text, F.text, ~F.text.startswith("/"))
async def absence_free_text(message: Message, state: FSMContext):
    data = await state.get_data()
    attendance_id = data.get("attendance_id")
    if attendance_id is None or await sync_to_async(absence_for_telegram)(attendance_id, message.from_user.id) is None:
        await state.clear()
        await message.answer("Bu so'rov eskirgan. Iltimos, xabardagi tugmalardan foydalaning.")
        return
    attendance = await sync_to_async(record_absence_reason)(
        attendance_id, Attendance.AbsenceReason.OTHER, message.text,
    )
    await state.clear()
    await message.answer(reason_reply_text(attendance))


# ---------- Ustoz davomati (bot): bir bosish bilan kelmagan o'quvchi ----------
from aiogram.types import CallbackQuery  # noqa: E402
from core.models import Lesson as _Lesson  # noqa: E402


@sync_to_async
def _lesson_group_id(lesson_id):
    return _Lesson.objects.get(id=lesson_id).group_id


def _current_status(lesson, enrollment_id):
    from core.models import Attendance
    return Attendance.objects.filter(lesson=lesson, enrollment_id=enrollment_id).values_list("status", flat=True).first()


@sync_to_async
def _attendance_markup(lesson_id, teacher):
    lesson = _Lesson.objects.select_related("group").get(id=lesson_id)
    board = q.attendance_board(lesson)
    rows = []
    for enrollment_id, name, status in board:
        mark = "❌" if status == "absent" else ("✅" if status in ("present", "late", "excused") else "⬜")
        rows.append([InlineKeyboardButton(text=f"{mark} {name}", callback_data=f"ak:{lesson_id}:{enrollment_id}")])
    if not lesson.attendance_submitted_at:
        rows.append([InlineKeyboardButton(text="📨 Yuborish (bir marta)", callback_data=f"as:{lesson_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


@router.message(F.text == BTN_ATTEND)
async def attendance_groups(message: Message):
    role = await _role(message.from_user.id)
    if role not in ("teacher", "admin", "finance"):
        return await _deny(message)
    groups = await sync_to_async(q.group_rows)(message.from_user.id, role)
    open_rows = []
    for gid, course, name in groups:
        gate = await sync_to_async(q.attendance_gate)(message.from_user.id, gid)
        if gate["ok"] and gate["editable"]:
            open_rows.append([InlineKeyboardButton(text=f"{course} · {name}", callback_data=f"ag:{gid}")])
    if not open_rows:
        await message.answer("Hozir davomat ochiq guruh yo'q. Davomat dars kuni ochiladi va kun oxirigacha ochiq turadi.")
        return
    await message.answer("📋 Davomat: guruhni tanlang. Kelmagan o'quvchini bosing.",
                         reply_markup=InlineKeyboardMarkup(inline_keyboard=open_rows))


@router.callback_query(F.data.startswith("ag:"))
async def attendance_open(callback: CallbackQuery):
    gid = int(callback.data.split(":")[1])
    gate = await sync_to_async(q.attendance_gate)(callback.from_user.id, gid)
    if not gate["ok"] or not gate["editable"]:
        await callback.answer(gate["msg"], show_alert=True)
        return
    markup = await _attendance_markup(gate["lesson_id"], gate["teacher"])
    await callback.message.answer(f"{gate['header']}\n{gate['msg']}", reply_markup=markup)
    await callback.answer()


@router.callback_query(F.data.startswith("ak:"))
async def attendance_toggle(callback: CallbackQuery):
    _, lesson_id, enrollment_id = callback.data.split(":")
    gate = await sync_to_async(q.attendance_gate)(callback.from_user.id, await _lesson_group_id(int(lesson_id)))
    if not gate["editable"]:
        await callback.answer(gate["msg"], show_alert=True)
        return
    lesson = await sync_to_async(_Lesson.objects.get)(id=int(lesson_id))
    current = await sync_to_async(_current_status)(lesson, int(enrollment_id))
    code = "p" if current == "absent" else "a"
    result = await sync_to_async(q.set_attendance)(int(lesson_id), int(enrollment_id), code, callback.from_user.id)
    if result is None:
        await callback.answer("Bu o'quvchi bu darsning guruhida emas.", show_alert=True)
        return
    await callback.message.edit_reply_markup(reply_markup=await _attendance_markup(int(lesson_id), gate["teacher"]))
    await callback.answer("❌ Kelmadi — ota-onaga xabar yuborildi" if code == "a" else "✅ Keldi")


@router.callback_query(F.data.startswith("as:"))
async def attendance_submit(callback: CallbackQuery):
    lesson_id = int(callback.data.split(":")[1])
    ok, text = await sync_to_async(q.submit_attendance)(lesson_id, callback.from_user.id)
    if not ok:
        await callback.answer(text, show_alert=True)
        return
    await callback.message.edit_reply_markup(reply_markup=await _attendance_markup(lesson_id, True))
    await callback.message.answer(text)
    await callback.answer()
