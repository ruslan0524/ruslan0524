"""Bot orqali o'quvchi ro'yxatdan o'tishi: kunlik kod -> ma'lumot -> bir nechta guruh -> admin tasdig'i."""

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from asgiref.sync import sync_to_async

from core import bot_queries as q
from core import registration as reg
from core.models import RegistrationRequest, User
from core.notifications import send_telegram

router = Router()


class Register(StatesGroup):
    code = State()
    name = State()
    phone = State()
    parent = State()
    groups = State()


@router.message(Command("register"))
async def register_start(message: Message, state: FSMContext):
    await state.clear()
    if await sync_to_async(q.role_of)(message.from_user.id) is not None:
        await message.answer("Siz allaqachon ro'yxatdan o'tgansiz. /menu yozing.")
        return
    await state.set_state(Register.code)
    await message.answer("🔐 Ro'yxatdan o'tish. Administrator bergan BUGUNGI kodni kiriting:")


@router.message(Register.code, F.text)
async def register_code(message: Message, state: FSMContext):
    if not await sync_to_async(reg.code_is_valid)(message.text):
        await message.answer("❌ Kod noto'g'ri yoki bugun amal qilmaydi. Administratordan bugungi kodni so'rang.")
        return
    await state.set_state(Register.name)
    await message.answer("F.I.Sh. ni yozing:")


@router.message(Register.name, F.text)
async def register_name(message: Message, state: FSMContext):
    name = " ".join(message.text.split())
    if len(name) < 3:
        await message.answer("F.I.Sh. juda qisqa. Qayta yozing.")
        return
    await state.update_data(name=name)
    await state.set_state(Register.phone)
    await message.answer("Telefon raqamingiz (masalan: +998901234567):")


@router.message(Register.phone, F.text)
async def register_phone(message: Message, state: FSMContext):
    phone = q.format_phone(message.text)
    if phone is None:
        await message.answer("Raqam noto'g'ri. Masalan: +998901234567")
        return
    name = (await state.get_data()).get("name", "")
    existing = await sync_to_async(reg.find_student_by_phone_and_name)(phone, name)
    if existing is None:
        candidate = await sync_to_async(reg.find_student_by_name)(name)
        if candidate is not None and candidate.telegram_id is None:
            existing = candidate
    if existing is not None:
        linked = await sync_to_async(reg.link_existing_student)(existing, message.from_user.id)
        await state.clear()
        if linked:
            await message.answer("Siz allaqachon ro'yxatdan o'tgansiz. Shaxsiy kabinetingizga kirish uchun /kabinet buyrug'ini bosing.")
        else:
            await message.answer("Bu telefon raqami boshqa Telegram akkauntga bog'langan. Administratorga murojaat qiling.")
        return
    await state.update_data(phone=phone)
    await state.set_state(Register.parent)
    await message.answer("Ota-ona telefoni (yo'q bo'lsa «-» yozing):")


async def _groups_keyboard(selected):
    rows = await sync_to_async(q.group_choice_rows)()
    buttons = []
    for gid, course, name, schedule in rows:
        mark = "✅ " if gid in selected else "⬜ "
        buttons.append([InlineKeyboardButton(text=f"{mark}{course} · {name} ({schedule})",
                                             callback_data=f"rg:t:{gid}")])
    buttons.append([InlineKeyboardButton(text="📨 Tayyor — so'rov yuborish", callback_data="rg:done")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


@router.message(Register.parent, F.text)
async def register_parent(message: Message, state: FSMContext):
    raw = message.text.strip()
    parent = ""
    if raw not in ("-", ""):
        parent = q.format_phone(raw) or ""
        if not parent:
            await message.answer("Ota-ona raqami noto'g'ri. Qayta yozing yoki «-».")
            return
    await state.update_data(parent=parent, selected=[])
    await state.set_state(Register.groups)
    await message.answer(
        "📚 Qaysi fanlarga yozilmoqchisiz? Bir nechtasini belgilang, so'ng «Tayyor» ni bosing:",
        reply_markup=await _groups_keyboard([]),
    )


@router.callback_query(Register.groups, F.data.startswith("rg:t:"))
async def register_toggle(callback: CallbackQuery, state: FSMContext):
    gid = int(callback.data.split(":")[2])
    data = await state.get_data()
    selected = list(data.get("selected", []))
    if gid in selected:
        selected.remove(gid)
    else:
        selected.append(gid)
    await state.update_data(selected=selected)
    await callback.message.edit_reply_markup(reply_markup=await _groups_keyboard(selected))
    await callback.answer()


@router.callback_query(Register.groups, F.data == "rg:done")
async def register_done(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    selected = list(data.get("selected", []))
    if not selected:
        await callback.answer("Kamida bitta guruh tanlang", show_alert=True)
        return
    req = await sync_to_async(reg.create_request)(callback.from_user.id, data["name"], data["phone"],
                                                  data.get("parent", ""), selected)
    await state.clear()
    await callback.message.answer("✅ So'rovingiz adminga yuborildi. Tasdiqlangach xabar olasiz.")
    text = await sync_to_async(reg.request_summary)(req)
    markup = {"inline_keyboard": [[
        {"text": "✅ Tasdiqlash", "callback_data": f"rq:ok:{req.id}"},
        {"text": "❌ Rad etish", "callback_data": f"rq:no:{req.id}"},
    ]]}
    for admin_id in await sync_to_async(reg.admin_telegram_ids)():
        await sync_to_async(send_telegram)(admin_id, text, reply_markup=markup)
    await callback.answer()


def _review(admin_telegram_id, action, req_id):
    """Admin tugmasini qayta ishlaydi. Qaytaradi: (natija matni, xabar tugmalari olib tashlansinmi)."""
    admin = User.objects.filter(telegram_id=admin_telegram_id, role=User.Role.ADMIN).first()
    if admin is None:
        return "⛔ Faqat administrator tasdiqlay oladi.", False
    req = RegistrationRequest.objects.filter(pk=req_id).first()
    if req is None:
        return "So'rov topilmadi.", True
    if action == "ok":
        student, error = reg.approve(req, admin)
        if error:
            return f"⚠️ {error}", True
        return f"✅ Tasdiqlandi: {student.full_name}. Barcha tanlangan guruhlarga yozildi.", True
    if reg.reject(req, admin):
        return "❌ Rad etildi.", True
    return "Bu so'rov allaqachon ko'rib chiqilgan.", True


@router.callback_query(F.data.startswith("rq:"))
async def registration_review(callback: CallbackQuery):
    try:
        _, action, raw_id = callback.data.split(":")
        req_id = int(raw_id)
    except ValueError:
        await callback.answer("Noto'g'ri so'rov", show_alert=True)
        return
    text, finished = await sync_to_async(_review)(callback.from_user.id, action, req_id)
    await callback.answer(text[:190], show_alert=True)
    if finished:
        base = callback.message.text or ""
        try:
            await callback.message.edit_text(f"{base}\n\n{text}")  # tugmalar olib tashlanadi
        except Exception:  # xabar allaqachon o'zgargan bo'lishi mumkin
            pass
