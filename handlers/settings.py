import logging
from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from keyboards.inline import get_notification_settings_keyboard

router = Router()
logger = logging.getLogger(__name__)

# Default settings dictionary
DEFAULT_SETTINGS = {
    "margin_calls": True,
    "price_alerts": False,
    "reports": True
}

@router.message(F.text == "🔔 [Настройки уведомлений]")
async def start_settings_section(message: types.Message, state: FSMContext) -> None:
    """Triggered by clicking Settings reply button."""
    data = await state.get_data()
    
    # Retrieve or initialize settings in FSM context
    margin_calls = data.get("notify_margin_calls", DEFAULT_SETTINGS["margin_calls"])
    price_alerts = data.get("notify_price_alerts", DEFAULT_SETTINGS["price_alerts"])
    reports = data.get("notify_reports", DEFAULT_SETTINGS["reports"])
    
    text = (
        "🔔 **НАСТРОЙКИ УВЕДОМЛЕНИЙ**\n\n"
        "Управляйте типами системных оповещений, которые вы хотите получать от брокера:\n\n"
        "🚨 **Маржин-коллы:** Срочные предупреждения при критическом падении уровня маржи.\n"
        "📈 **Ценовые алерты:** Сигналы о сильных колебаниях курсов валют и акций.\n"
        "📋 **Отчеты по сделкам:** Ежедневная выписка по закрытым позициям."
    )
    
    await message.answer(
        text=text,
        reply_markup=get_notification_settings_keyboard(margin_calls, price_alerts, reports)
    )

@router.callback_query(F.data.startswith("notify_toggle:"))
async def toggle_notification_setting(callback: types.CallbackQuery, state: FSMContext) -> None:
    """Toggles the selected notification parameter and updates the keyboard inline markup."""
    setting_key = callback.data.split(":")[1]
    data = await state.get_data()
    
    # Map key to FSM variable name
    fsm_var = f"notify_{setting_key}"
    current_value = data.get(fsm_var, DEFAULT_SETTINGS.get(setting_key, True))
    new_value = not current_value
    
    await state.update_data({fsm_var: new_value})
    
    # Fetch updated configuration
    updated_data = await state.get_data()
    margin_calls = updated_data.get("notify_margin_calls", DEFAULT_SETTINGS["margin_calls"])
    price_alerts = updated_data.get("notify_price_alerts", DEFAULT_SETTINGS["price_alerts"])
    reports = updated_data.get("notify_reports", DEFAULT_SETTINGS["reports"])
    
    await callback.message.edit_markup(
        reply_markup=get_notification_settings_keyboard(margin_calls, price_alerts, reports)
    )
    
    status_str = "включено" if new_value else "выключено"
    await callback.answer(f"Оповещение '{setting_key}' {status_str}.", show_alert=False)
