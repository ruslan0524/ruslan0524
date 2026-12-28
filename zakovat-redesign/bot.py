"""Zakovat Telegram boti.

Ishga tushirish: python bot.py
Talab: BOT_TOKEN va PORTAL_URL muhit o'zgaruvchilari.
"""

import asyncio
import logging
import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "zakovat.settings")
django.setup()

from aiogram import Bot, Dispatcher, F  # noqa: E402
from aiogram.filters import Command, CommandStart  # noqa: E402
from aiogram.fsm.context import FSMContext  # noqa: E402
from aiogram.fsm.state import State, StatesGroup  # noqa: E402
from aiogram.types import (  # noqa: E402
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    MenuButtonCommands,
    MenuButtonWebApp,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    WebAppInfo,
)
from asgiref.sync import sync_to_async  # noqa: E402
from django.db.models import Q  # noqa: E402
from django.conf import settings  # noqa: E402

from core.models import Enrollment, Payment, Student, ThemeSettings, User  # noqa: E402
from core import bot_queries as q  # noqa: E402
from aiogram.types import BotCommand  # noqa: E402
from asgiref.sync import sync_to_async  # noqa: E402
from bot_panels import _set_menu_button, menu_for, router as panels_router  # noqa: E402
from bot_register import router as register_router  # noqa: E402
from decimal import Decimal, InvalidOperation  # noqa: E402
from aiogram.types import CallbackQuery  # noqa: E402

logging.basicConfig(level=logging.INFO)
MAX_LINES = 50


def normalize_phone(phone: str) -> str:
    """Faqat oxirgi 9 ta raqam qoladi (+998 yoki 998 farqi yo'qoladi)."""
    digits = "".join(ch for ch in phone if ch.isdigit())
    return digits[-9:]


@sync_to_async
def link_user_by_phone(telegram_id: int, phone: str, roles: list):
    """Xodimni telefon bo'yicha Telegram ID ga bog'laydi.

    Qaytaradi: (user, sabab). Muvaffaqiyatli bo'lsa sabab=None, aks holda
    sabab: "not_found" (raqam topilmadi) yoki "taken" (boshqa Telegram akkauntga bog'langan).
    """
    key = normalize_phone(phone)
    # Bu Telegram akkaunt allaqachon shu xodimga bog'langan bo'lsa, qayta so'ralmaydi.
    current = User.objects.filter(telegram_id=telegram_id, role__in=roles).first()
    if current is not None:
        return current, None
    taken = False
    for user in User.objects.filter(role__in=roles).exclude(phone=""):
        if normalize_phone(user.phone) != key:
            continue
        if user.telegram_id and user.telegram_id != telegram_id:
            taken = True
            continue
        if User.objects.filter(telegram_id=telegram_id).exclude(pk=user.pk).exists():
            taken = True  # bu Telegram boshqa xodimga bog'langan (telegram_id unikal)
            continue
        user.telegram_id = telegram_id
        user.save(update_fields=["telegram_id"])
        return user, None
    return None, ("taken" if taken else "not_found")


@sync_to_async
def link_student_by_phone(telegram_id: int, phone: str, as_parent: bool):
    """Ota-ona: telefon mos keladigan BARCHA farzandlar bog'lanadi. Talaba: o'zi bog'lanadi.

    Qaytaradi: (talabalar ro'yxati, "parent" | "student") yoki None.
    """
    key = normalize_phone(phone)
    if as_parent:
        linked = []
        for student in Student.objects.filter(parent_phone__gt="").order_by("full_name"):
            if normalize_phone(student.parent_phone) != key:
                continue
            if student.parent_telegram_id and student.parent_telegram_id != telegram_id:
                continue  # boshqa ota-onaga bog'langan farzand
            if student.parent_telegram_id != telegram_id:
                student.parent_telegram_id = telegram_id
                student.save(update_fields=["parent_telegram_id"])
            linked.append(student)
        return (linked, "parent") if linked else None
    for student in Student.objects.all():
        if normalize_phone(student.phone) == key:
            if student.telegram_id and student.telegram_id != telegram_id:
                return None
            student.telegram_id = telegram_id
            student.save(update_fields=["telegram_id"])
            return [student], "student"
    return None


@sync_to_async
def get_staff(telegram_id: int) -> User | None:
    return User.objects.filter(
        telegram_id=telegram_id,
        role__in=[User.Role.ADMIN, User.Role.FINANCE],
    ).first()


@sync_to_async
def has_access(telegram_id: int) -> bool:
    """Xodim, talaba yoki ota-ona bo'lsa, kabinetga kirish huquqi bor."""
    return (
        User.objects.filter(telegram_id=telegram_id).exists()
        or Student.objects.filter(Q(telegram_id=telegram_id) | Q(parent_telegram_id=telegram_id)).exists()
    )


@sync_to_async
def get_student(telegram_id: int) -> Student | None:
    return Student.objects.filter(Q(telegram_id=telegram_id) | Q(parent_telegram_id=telegram_id)).first()


@sync_to_async
def build_debtors_report() -> str:
    rows = []
    enrollments = (
        Enrollment.objects.filter(status=Enrollment.Status.ACTIVE)
        .select_related("student", "group")
        .order_by("student__full_name")
    )
    for enrollment in enrollments:
        if enrollment.debt > 0:
            rows.append(
                f"• {enrollment.student.full_name} ({enrollment.group.name}): "
                f"{enrollment.debt:,.0f} so'm"
            )
    if not rows:
        return "Hozircha qarzdor talaba yo'q."
    text = "Qarzdorlar ro'yxati:\n\n" + "\n".join(rows[:MAX_LINES])
    if len(rows) > MAX_LINES:
        text += f"\n\n...va yana {len(rows) - MAX_LINES} ta talaba. Batafsil ma'lumot veb-panelda."
    return text



def parse_amount(text: str) -> Decimal | None:
    cleaned = text.replace(" ", "").replace(",", "").replace("so'm", "").replace("sum", "").strip()
    try:
        value = Decimal(cleaned)
    except (InvalidOperation, ValueError):
        return None
    return value if value > 0 else None


def fmt(value) -> str:
    return f"{float(value):,.0f}".replace(",", " ") + " so'm"


@sync_to_async
def search_students(query: str) -> list:
    digits = "".join(ch for ch in query if ch.isdigit())
    cond = Q(full_name__icontains=query)
    if len(digits) >= 4:
        cond |= Q(phone__icontains=digits[-9:])
    return [(s.id, s.full_name) for s in Student.objects.filter(cond).order_by("full_name")[:10]]


@sync_to_async
def student_enrollments(student_id: int) -> list:
    qs = (
        Enrollment.objects.filter(student_id=student_id, status=Enrollment.Status.ACTIVE)
        .select_related("group__course")
        .order_by("group__course__name")
    )
    return [(e.id, f"{e.group.course.name} · {e.group.name}") for e in qs]


@sync_to_async
def enrollment_summary(enrollment_id: int) -> tuple:
    e = Enrollment.objects.select_related("student", "group__course").get(pk=enrollment_id)
    return e.student.full_name, f"{e.group.course.name} · {e.group.name}", e.balance


@sync_to_async
def create_payment(enrollment_id: int, amount: Decimal, method: str, staff_id: int):
    enrollment = Enrollment.objects.select_related("student", "group__course").get(pk=enrollment_id)
    Payment.objects.create(enrollment=enrollment, amount=amount, method=method, recorded_by_id=staff_id)
    enrollment.refresh_from_db()
    return enrollment.student.full_name, f"{enrollment.group.course.name} · {enrollment.group.name}", enrollment.balance


@sync_to_async
def get_payment_card() -> tuple:
    cfg = ThemeSettings.load()
    return cfg.card_display, cfg.card_holder


def portal_keyboard() -> InlineKeyboardMarkup | None:
    if not settings.PORTAL_URL:
        return None
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📱 Kabinet", web_app=WebAppInfo(url=settings.PORTAL_URL))]
        ]
    )


dp = Dispatcher()
dp.include_router(panels_router)
dp.include_router(register_router)


STAFF_REASONS = {
    "not_found": "Bu raqam xodimlar ro'yxatida topilmadi. Administrator raqamingizni "
                 "foydalanuvchi profiliga kiritganini tekshiring.",
    "taken": "Bu xodim akkaunti boshqa Telegram profilga bog'langan. Administrator uni "
             "qayta ulashi kerak (set_admin --reset-telegram).",
}


class Registration(StatesGroup):
    choosing_role = State()
    sharing_phone = State()


ROLE_BUTTONS = {
    "Talaba": "student",
    "Ota-ona": "parent",
    "Ustoz": "teacher",
    "Admin": "admin",
}


BOT_COMMANDS = [
    BotCommand(command="start", description="Botni yangilash va bosh menyu"),
    BotCommand(command="menu", description="Asosiy menyu"),
    BotCommand(command="kabinet", description="Boshqaruv paneli / kabinet"),
    BotCommand(command="parol", description="Xodimlar: parolni almashtirish"),
    BotCommand(command="register", description="Ro'yxatdan o'tish (kunlik kod kerak)"),
    BotCommand(command="cancel", description="Joriy amalni bekor qilish"),
]


@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    """/start: eskirgan holatlar tozalanadi, bazadagi so'nggi ma'lumot bilan menyu darhol chiqadi."""
    await state.clear()
    await message.bot.set_my_commands(BOT_COMMANDS)
    role = await sync_to_async(q.role_of)(message.from_user.id)
    if role is not None:
        await message.answer("🔄 Bot yangilandi. Asosiy menyu:", reply_markup=await menu_for(message.from_user.id))
        await _set_menu_button(message.bot, message.from_user.id)  # pastki chapda «📱 Kabinet» (Telegram ichida ochiladi)
        return
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Talaba"), KeyboardButton(text="Ota-ona")],
            [KeyboardButton(text="Ustoz"), KeyboardButton(text="Admin")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
    await message.answer("Assalomu alaykum! Zakovat tizimiga kim sifatida kirasiz?", reply_markup=keyboard)
    await state.set_state(Registration.choosing_role)


@dp.message(Registration.choosing_role, F.text.in_(list(ROLE_BUTTONS)))
async def choose_role(message: Message, state: FSMContext):
    role = ROLE_BUTTONS[message.text]
    await state.update_data(role=role)
    keyboard = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📱 Telefon raqamimni yuborish", request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
    await message.answer(
        f"«{message.text}» sifatida ulanish uchun telefon raqamingizni yuboring.",
        reply_markup=keyboard,
    )
    await state.set_state(Registration.sharing_phone)


@dp.message(Registration.choosing_role)
async def wrong_role(message: Message):
    await message.answer("Iltimos, tugmalardan birini tanlang yoki /start yozing.")


@dp.message(Registration.sharing_phone, F.contact)
async def handle_contact(message: Message, state: FSMContext):
    data = await state.get_data()
    role = data.get("role")
    if role is None:
        await message.answer("Avval /start yozing.")
        await state.clear()
        return

    contact = message.contact
    # Faqat o'zining raqamini yuborgan foydalanuvchini qabul qilamiz.
    if contact.user_id != message.from_user.id:
        await message.answer("Iltimos, o'zingizning telefon raqamingizni yuboring.")
        return

    telegram_id = message.from_user.id
    phone = contact.phone_number
    reason = None

    if role in ("teacher", "admin"):
        # Admin va moliya xodimi ham dars bera oladi, shuning uchun «Ustoz» tugmasi barcha xodimlarni qabul qiladi.
        roles = (
            [User.Role.TEACHER, User.Role.ADMIN, User.Role.FINANCE]
            if role == "teacher"
            else [User.Role.ADMIN, User.Role.FINANCE]
        )
        user, reason = await link_user_by_phone(telegram_id, phone, roles)
        if user is not None:
            await state.clear()
            staff_role = await sync_to_async(lambda: user.role)()
            title = {"admin": "Admin", "finance": "Moliya xodimi"}.get(staff_role, "Ustoz")
            await message.answer(
                f"Xush kelibsiz, {user.get_full_name() or user.username}! "
                f"{title} sifatida akkauntingiz ulandi.\n"
                "Boshqaruv menyusi pastda. Kerakli bo'limni tanlang.",
                reply_markup=await menu_for(telegram_id),
            )
            return
    else:
        linked = await link_student_by_phone(telegram_id, phone, as_parent=(role == "parent"))
        if linked is not None:
            students, kind = linked
            await state.clear()
            names = ", ".join(st.full_name for st in students)
            if kind == "parent":
                text = (
                    f"Xush kelibsiz! Ota-ona sifatida ulandingiz: {names}.\n"
                    f"{'Har bir farzandingiz uchun alohida' if len(students) > 1 else ''} "
                    "«📊 Farzandimning natijalari» tugmasini bosing."
                ).replace("  ", " ")
            else:
                text = (
                    f"Xush kelibsiz, {names}! Akkauntingiz ulandi.\n"
                    "Shaxsiy kabinetni ochish uchun /kabinet buyrug'ini yuboring."
                )
            await message.answer(text, reply_markup=await menu_for(telegram_id))
            return

    await state.clear()
    await message.answer(
        STAFF_REASONS.get(reason) if role in ("teacher", "admin") and reason else
        "Bu raqam tanlangan turda tizimda topilmadi yoki boshqa akkauntga bog'langan. "
        "Administrator bilan bog'laning.",
        reply_markup=ReplyKeyboardRemove(),
    )


@dp.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Bekor qilindi.", reply_markup=ReplyKeyboardRemove())


@dp.message(Command("kabinet"))
async def cmd_portal(message: Message):
    if not await has_access(message.from_user.id):
        await message.answer("Avval telefon raqamingizni yuboring: /start")
        return
    await message.answer("Menyu:", reply_markup=await menu_for(message.from_user.id))


async def main():
    token = settings.BOT_TOKEN
    if not token:
        raise SystemExit("BOT_TOKEN topilmadi. Uni muhit o'zgaruvchisi sifatida o'rnating.")
    bot = Bot(token=token)
    await bot.set_my_commands(BOT_COMMANDS)  # buyruqlar ro'yxati Telegram serveriga yuboriladi
    # Oldingi versiyadan qolgan web app menyusini bekor qilamiz: endi hamma narsa botning o'zida
    await bot.set_chat_menu_button(menu_button=MenuButtonCommands())
    asyncio.create_task(_outbox_loop())  # Telegram'ga chiquvchi xabarlar navbati (davomat xabarlari va h.k.)
    await dp.start_polling(bot)


async def _outbox_loop():
    from asgiref.sync import sync_to_async
    from core import sms
    from core.notifications import deliver_outbox
    while True:
        try:
            await sync_to_async(deliver_outbox)()
            await sync_to_async(sms.deliver_queue)()  # Eskiz SMS navbati (sozlanmagan bo'lsa hech narsa qilmaydi)
        except Exception:  # navbat to'xtab qolmasligi kerak
            logging.getLogger("zakovat.bot").exception("Chiquvchi xabarlar navbatida xato")
        await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(main())
