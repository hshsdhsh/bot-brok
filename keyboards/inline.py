from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

def get_auth_start_keyboard() -> InlineKeyboardMarkup:
    """Returns the inline keyboard for starting authorization."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🔐 Войти в личный кабинет", callback_data="auth_start")
    )
    return builder.as_markup()

def get_resend_code_keyboard() -> InlineKeyboardMarkup:
    """Returns the inline keyboard for resending 2FA code."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🔄 Отправить код повторно", callback_data="auth_resend_code")
    )
    return builder.as_markup()

def get_account_type_keyboard() -> InlineKeyboardMarkup:
    """Returns the inline keyboard to select account type during onboarding."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🎮 Демо-счет", callback_data="acc_type:Demo")
    )
    builder.row(
        InlineKeyboardButton(text="💵 Реальный: Розничный", callback_data="acc_type:Real Retail")
    )
    builder.row(
        InlineKeyboardButton(text="📊 Реальный: Профессиональный", callback_data="acc_type:Real Professional")
    )
    return builder.as_markup()

def get_kyc_keyboard(kyc_url: str) -> InlineKeyboardMarkup:
    """Returns inline keyboard with verification link."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🛡️ Пройти верификацию KYC", url=kyc_url)
    )
    builder.row(
        InlineKeyboardButton(text="✅ Я завершил верификацию", callback_data="kyc_check")
    )
    return builder.as_markup()

def get_support_keyboard() -> InlineKeyboardMarkup:
    """Returns inline keyboard for support actions."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📖 База знаний (FAQ)", callback_data="faq_open")
    )
    builder.row(
        InlineKeyboardButton(text="👨‍💼 Связаться с менеджером", callback_data="support_chat_crm")
    )
    return builder.as_markup()

def get_notification_settings_keyboard(margin_calls: bool, price_alerts: bool, reports: bool) -> InlineKeyboardMarkup:
    """Returns inline keyboard with toggle buttons for settings."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text=f"🚨 Маржин-коллы: {'🟢 Вкл' if margin_calls else '🔴 Выкл'}", 
            callback_data="notify_toggle:margin_calls"
        )
    )
    builder.row(
        InlineKeyboardButton(
            text=f"📈 Ценовые алерты: {'🟢 Вкл' if price_alerts else '🔴 Выкл'}", 
            callback_data="notify_toggle:price_alerts"
        )
    )
    builder.row(
        InlineKeyboardButton(
            text=f"📋 Отчеты по сделкам: {'🟢 Вкл' if reports else '🔴 Выкл'}", 
            callback_data="notify_toggle:reports"
        )
    )
    return builder.as_markup()
