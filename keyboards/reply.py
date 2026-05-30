from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder

def get_main_menu() -> ReplyKeyboardMarkup:
    """Returns the main persistent keyboard menu."""
    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text="📈 [Рынки и Аналитика]"),
        KeyboardButton(text="💼 [Личный кабинет]")
    )
    builder.row(
        KeyboardButton(text="🚀 [Открыть счет / Онбординг]"),
        KeyboardButton(text="❓ [Поддержка и FAQ]")
    )
    builder.row(
        KeyboardButton(text="🔔 [Настройки уведомлений]")
    )
    return builder.as_markup(resize_keyboard=True, keep_placeholder=True)

def get_contact_keyboard() -> ReplyKeyboardMarkup:
    """Returns keyboard asking for phone number sharing."""
    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text="🔐 Отправить номер телефона", request_contact=True)
    )
    builder.row(
        KeyboardButton(text="❌ Отмена")
    )
    return builder.as_markup(resize_keyboard=True, one_time_keyboard=True)
