import logging
from aiogram import Router, F, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from services.broker_api import broker_api, BrokerAPIError

router = Router()
logger = logging.getLogger(__name__)

# Mandatory disclaimer to satisfy guardrails
RISK_DISCLAIMER = (
    "\n\n⚠️ **Дисклеймер**: Предоставленная информация не является персональной "
    "инвестиционной рекомендацией. Торговля на финансовых рынках сопряжена с "
    "риском потери капитала."
)

def get_markets_menu() -> InlineKeyboardMarkup:
    """Returns the inline keyboard for markets & analytics section."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📊 Актуальные котировки", callback_data="market_quotes")
    )
    builder.row(
        InlineKeyboardButton(text="📰 Ежедневный обзор рынка", callback_data="market_daily_review")
    )
    builder.row(
        InlineKeyboardButton(text="💡 Инвестиционные идеи", callback_data="market_ideas")
    )
    return builder.as_markup()

@router.message(F.text == "📈 [Рынки и Аналитика]")
async def start_markets_section(message: types.Message) -> None:
    """Triggered by clicking Markets reply button."""
    await message.answer(
        text="📈 **Рынки и Аналитика**\n\n"
             "Добро пожаловать в аналитический центр. Здесь вы найдете оперативную информацию "
             "о котировках ключевых активов, утренние обзоры и инвестиционные идеи от наших аналитиков.",
        reply_markup=get_markets_menu()
    )

@router.callback_query(F.data == "market_quotes")
async def show_market_quotes(callback: types.CallbackQuery) -> None:
    """Fetches and displays live instrument quotes."""
    try:
        quotes = await broker_api.get_quotes()
        
        quotes_text = "📊 **АКТУАЛЬНЫЕ КОТИРОВКИ**\n\n"
        for quote in quotes:
            quotes_text += (
                f"▪️ **{quote['symbol']}**\n"
                f"  Bid: `{quote['bid']}` | Ask: `{quote['ask']}` ({quote['change']})\n"
            )
            
        builder = InlineKeyboardBuilder()
        builder.row(InlineKeyboardButton(text="🔄 Обновить котировки", callback_data="market_quotes"))
        builder.row(InlineKeyboardButton(text="⬅️ Назад в меню", callback_data="market_back_to_menu"))
        
        await callback.message.edit_text(text=quotes_text, reply_markup=builder.as_markup(), parse_mode="Markdown")
        await callback.answer()
        
    except BrokerAPIError:
        await callback.answer(
            text="⚠️ В данный момент сервис обновления данных временно недоступен. Пожалуйста, попробуйте позже или обратитесь в поддержку.",
            show_alert=True
        )

@router.callback_query(F.data == "market_daily_review")
async def show_daily_review(callback: types.CallbackQuery) -> None:
    """Displays today's daily morning market brief."""
    review_text = (
        "📰 **ЕЖЕДНЕВНЫЙ ОБЗОР РЫНКА**\n"
        f"📅 _Дата: {callback.message.date.strftime('%d.%m.%Y')}_\n\n"
        "🟢 **Азиатско-Тихоокеанский регион (АТР):**\n"
        "Индексы региона демонстрируют умеренный рост на фоне позитивных новостей об экспортной "
        "активности. Nikkei 225 вырос на 0.45%, Shanghai Composite прибавил 0.2%.\n\n"
        "🔵 **Европейский рынок:**\n"
        "Ожидается нейтральное открытие европейских индексов. В фокусе инвесторов — публикация "
        "данных по инфляции в Германии и индекс делового доверия Ifo.\n\n"
        "🟡 **Сырьевой сектор (Нефть/Золото):**\n"
        "Золото консолидируется на уровне $2,345/унция перед публикацией протоколов ФРС США. "
        "Нефть марки Brent торгуется около отметки $82.10 за баррель."
    )
    
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="⬅️ Назад в меню", callback_data="market_back_to_menu"))
    
    await callback.message.edit_text(text=review_text, reply_markup=builder.as_markup(), parse_mode="Markdown")
    await callback.answer()

@router.callback_query(F.data == "market_ideas")
async def show_investment_ideas(callback: types.CallbackQuery) -> None:
    """Displays active trade setups and investment ideas from analysts."""
    ideas_text = (
        "💡 **ИНВЕСТИЦИОННЫЕ ИДЕИ И СИГНАЛЫ**\n\n"
        "🔹 **Идея #1: Покупка Золота (XAUUSD) при пробое сопротивления**\n"
        "• Направление: **BUY**\n"
        "• Вход: по рыночной цене ($2345.50)\n"
        "• Цель (Take Profit): `$2380.00`\n"
        "• Риск-параметры (Stop Loss): `$2320.00`\n"
        "• Комментарий: Технический паттерн 'флаг' указывает на высокую вероятность продолжения восходящего импульса.\n\n"
        "🔹 **Идея #2: Продажа EURUSD от зоны перекупленности**\n"
        "• Направление: **SELL**\n"
        "• Вход: при достижении уровня 1.0910\n"
        "• Цель (Take Profit): `1.0820`\n"
        "• Риск-параметры (Stop Loss): `1.0950`\n"
        "• Комментарий: Тестирование верхней границы нисходящего канала совпадает с дивергенцией по RSI."
    )
    
    # Appending mandatory risk disclaimer
    full_text = ideas_text + RISK_DISCLAIMER
    
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="⬅️ Назад в меню", callback_data="market_back_to_menu"))
    
    await callback.message.edit_text(text=full_text, reply_markup=builder.as_markup(), parse_mode="Markdown")
    await callback.answer()

@router.callback_query(F.data == "market_back_to_menu")
async def market_back_to_menu(callback: types.CallbackQuery) -> None:
    """Returns to market and analytics root inline menu."""
    await callback.message.edit_text(
        text="📈 **Рынки и Аналитика**\n\n"
             "Добро пожаловать в аналитический центр. Здесь вы найдете оперативную информацию "
             "о котировках ключевых активов, утренние обзоры и инвестиционные идеи от наших аналитиков.",
        reply_markup=get_markets_menu()
    )
    await callback.answer()
