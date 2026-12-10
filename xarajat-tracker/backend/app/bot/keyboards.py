import uuid

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup

from app.core.services.users import DEFAULT_CATEGORIES

BTN_TODAY = "Bugungi hisobot"
BTN_MONTH = "Oylik hisobot"
BTN_UNDO = "Oxirgi amalni bekor qilish"


def main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BTN_TODAY), KeyboardButton(text=BTN_MONTH)], [KeyboardButton(text=BTN_UNDO)]],
        resize_keyboard=True,
    )


def tx_keyboard(tx_id: uuid.UUID, tx_type: str, current_slug: str | None = None) -> InlineKeyboardMarkup:
    """Kategoriyani o'zgartirish tugmalari + bekor qilish.

    callback_data: 'cat:<tx_uuid>:<slug>' (<= 64 bayt) yoki 'del:<tx_uuid>'
    """
    wanted = ("income", "both") if tx_type == "income" else ("expense", "both")
    buttons = [
        InlineKeyboardButton(
            text=("✅ " if slug == current_slug else "") + f"{icon} {name}",
            callback_data=f"cat:{tx_id}:{slug}",
        )
        for slug, name, kind, icon in DEFAULT_CATEGORIES
        if kind in wanted
    ]
    rows = [buttons[i:i + 2] for i in range(0, len(buttons), 2)]
    rows.append([InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"del:{tx_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
