import logging
from aiogram import Router, F, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import User
from services.broker_api import broker_api, BrokerAPIError

router = Router()
logger = logging.getLogger(__name__)

def get_cabinet_actions_keyboard() -> InlineKeyboardMarkup:
    """Returns inline keyboard with trade details and WebApp actions."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📊 Открытые позиции & PnL", callback_data="cabinet_positions"),
        InlineKeyboardButton(text="📜 История сделок", callback_data="cabinet_history")
    )
    # WebApp URL targets for deposit and withdrawals
    builder.row(
        InlineKeyboardButton(text="📥 Пополнить счет", web_app=WebAppInfo(url="https://pay.broker.example.com/deposit")),
        InlineKeyboardButton(text="📤 Вывести средства", web_app=WebAppInfo(url="https://pay.broker.example.com/withdraw"))
    )
    builder.row(
        InlineKeyboardButton(text="🔓 Выйти из кабинета", callback_data="cabinet_logout")
    )
    return builder.as_markup()

async def show_personal_cabinet(event: types.Message | types.CallbackQuery, user: User, session: AsyncSession) -> None:
    """Renders the main summary of the user's trading cabinet."""
    # Resolve message object target
    target_msg = event if isinstance(event, types.Message) else event.message
    
    try:
        # Retrieve latest dashboard details from Broker Backend API
        cabinet_data = await broker_api.get_cabinet_summary(user.client_id)
        
        accounts_text = ""
        for acc in cabinet_data["accounts"]:
            accounts_text += (
                f"🔹 **Счет: `{acc['account_number']}` ({acc['account_type']})**\n"
                f"  • Баланс: `{acc['balance']:,.2f} USD`\n"
                f"  • Средства (Equity): `{acc['equity']:,.2f} USD`\n"
                f"  • Свободная маржа: `{acc['free_margin']:,.2f} USD`\n\n"
            )
            
        summary_text = (
            f"💼 **ЛИЧНЫЙ КАБИНЕТ**\n\n"
            f"🆔 ID Клиента: `{user.client_id}`\n"
            f"📞 Телефон: `{user.phone}`\n\n"
            f"{accounts_text}"
            f"⚖️ **Общий баланс портфеля:** `{cabinet_data['total_balance']:,.2f} USD`"
        )
        
        if isinstance(event, types.CallbackQuery):
            await event.message.edit_text(text=summary_text, reply_markup=get_cabinet_actions_keyboard(), parse_mode="Markdown")
            await event.answer()
        else:
            await event.answer(text=summary_text, reply_markup=get_cabinet_actions_keyboard(), parse_mode="Markdown")
            
    except BrokerAPIError:
        error_msg = "⚠️ В данный момент сервис обновления данных временно недоступен. Пожалуйста, попробуйте позже или обратитесь в поддержку."
        if isinstance(event, types.CallbackQuery):
            await event.answer(error_msg, show_alert=True)
        else:
            await event.answer(error_msg)

@router.callback_query(F.data == "cabinet_positions")
async def show_cabinet_positions(callback: types.CallbackQuery, session: AsyncSession) -> None:
    """Displays user's currently open trade positions and total unrealized profit/loss."""
    user_id = callback.from_user.id
    user = await session.get(User, user_id)
    
    if not user or not user.is_authorized or not user.client_id:
        await callback.answer("Ошибка авторизации. Войдите в систему повторно.", show_alert=True)
        return
        
    try:
        positions = await broker_api.get_open_positions(user.client_id)
        if not positions:
            text = "💼 **Открытые позиции**\n\nВ данный момент у вас нет открытых позиций."
        else:
            pos_text = ""
            total_pnl = 0.0
            for pos in positions:
                direction_emoji = "🟢" if pos["type"] == "BUY" else "🔴"
                pos_text += (
                    f"{direction_emoji} **{pos['symbol']} {pos['type']} {pos['volume']} Lots**\n"
                    f"  • Цена открытия: `{pos['open_price']}` → Текущая: `{pos['current_price']}`\n"
                    f"  • P&L: `{'+' if pos['pnl'] >= 0 else ''}{pos['pnl']:,.2f} USD`\n\n"
                )
                total_pnl += pos["pnl"]
                
            pnl_sign = "+" if total_pnl >= 0 else ""
            pos_text += f"**Общий P&L по открытым позициям:** `{pnl_sign}{total_pnl:,.2f} USD`"
            text = f"💼 **АКТИВНЫЕ СДЕЛКИ**\n\n{pos_text}"
            
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="⬅️ Назад в ЛК", callback_data="cabinet_back"))
        
        await callback.message.edit_text(text=text, reply_markup=builder.as_markup(), parse_mode="Markdown")
        await callback.answer()
        
    except BrokerAPIError:
        await callback.answer(
            text="⚠️ В данный момент сервис обновления данных временно недоступен. Пожалуйста, попробуйте позже или обратитесь в поддержку.",
            show_alert=True
        )

@router.callback_query(F.data == "cabinet_history")
async def show_cabinet_history(callback: types.CallbackQuery, session: AsyncSession) -> None:
    """Displays last closed transactions and net realized returns."""
    user_id = callback.from_user.id
    user = await session.get(User, user_id)
    
    if not user or not user.is_authorized or not user.client_id:
        await callback.answer("Ошибка авторизации.", show_alert=True)
        return
        
    try:
        history = await broker_api.get_transaction_history(user.client_id)
        if not history:
            text = "📜 **История сделок**\n\nИстория закрытых сделок пуста."
        else:
            hist_text = ""
            for item in history:
                direction_emoji = "🟢" if item["type"] == "BUY" else "🔴"
                hist_text += (
                    f"🎫 Ticket #{item['ticket']}\n"
                    f"{direction_emoji} **{item['symbol']} {item['type']} {item['volume']} Lots**\n"
                    f"  • P&L: `{'+' if item['pnl'] >= 0 else ''}{item['pnl']:,.2f} USD`\n"
                    f"  • Закрыто: `{item['close_time']}`\n\n"
                )
            text = f"📜 **ИСТОРИЯ СДЕЛКИ (Последние 5)**\n\n{hist_text}"
            
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="⬅️ Назад в ЛК", callback_data="cabinet_back"))
        
        await callback.message.edit_text(text=text, reply_markup=builder.as_markup(), parse_mode="Markdown")
        await callback.answer()
        
    except BrokerAPIError:
        await callback.answer(
            text="⚠️ В данный момент сервис обновления данных временно недоступен. Пожалуйста, попробуйте позже или обратитесь в поддержку.",
            show_alert=True
        )

@router.callback_query(F.data == "cabinet_back")
async def cabinet_back_to_summary(callback: types.CallbackQuery, session: AsyncSession) -> None:
    """Back button callback routing back to cabinet summary."""
    user_id = callback.from_user.id
    user = await session.get(User, user_id)
    if user and user.is_authorized:
        await show_personal_cabinet(callback, user, session)
    else:
        await callback.message.edit_text("Сессия истекла. Пожалуйста, войдите снова.")
        await callback.answer()

@router.callback_query(F.data == "cabinet_logout")
async def cabinet_logout(callback: types.CallbackQuery, session: AsyncSession) -> None:
    """Logs out user, clearing current Telegram connection authorization flag."""
    user_id = callback.from_user.id
    user = await session.get(User, user_id)
    if user:
        user.is_authorized = False
        
    await callback.message.edit_text("🔓 Вы успешно вышли из личного кабинета.")
    await callback.answer("Вы вышли из системы")
