import logging
from aiogram import Router, F, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from keyboards.inline import get_support_keyboard

router = Router()
logger = logging.getLogger(__name__)

@router.message(F.text == "❓ [Поддержка и FAQ]")
async def start_support_section(message: types.Message) -> None:
    """Triggered by clicking Support reply button."""
    await message.answer(
        text="❓ **Поддержка и FAQ (База знаний)**\n\n"
             "Выберите интересующую вас категорию из базы знаний или обратитесь "
             "напрямую к специалисту поддержки для оперативной помощи.",
        reply_markup=get_support_keyboard()
    )

@router.callback_query(F.data == "faq_open")
async def show_faq_categories(callback: types.CallbackQuery) -> None:
    """Displays main FAQ category selections."""
    text = (
        "📖 **БАЗА ЗНАНИЙ (FAQ)**\n\n"
        "Выберите раздел для просмотра ответов на популярные вопросы:"
    )
    
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="💸 Тарифы и комиссии", callback_data="faq_item:fees"))
    builder.row(InlineKeyboardButton(text="💼 Налоги и декларации", callback_data="faq_item:taxes"))
    builder.row(InlineKeyboardButton(text="💻 Терминалы (MT4/MT5/WebApp)", callback_data="faq_item:terminals"))
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="support_back_to_menu"))
    
    await callback.message.edit_text(text=text, reply_markup=builder.as_markup(), parse_mode="Markdown")
    await callback.answer()

@router.callback_query(F.data.startswith("faq_item:"))
async def show_faq_item(callback: types.CallbackQuery) -> None:
    """Renders details of a selected FAQ category."""
    category = callback.data.split(":")[1]
    
    if category == "fees":
        text = (
            "💸 **ТАРИФЫ И КОМИССИИ**\n\n"
            "• **Открытие и обслуживание счета:** Бесплатно на всех тарифах.\n"
            "• **Комиссия за сделку:** От 0.015% от оборота на профессиональных счетах и от 0.03% на розничных.\n"
            "• **Свопы (перенос позиций):** Начисляются ежедневно в 00:00 по времени торгового сервера (GMT+2).\n"
            "• **Ввод средств:** Без комиссии со стороны брокера. Комиссия вашего банка/платежной системы может составлять от 0% до 2%.\n"
            "• **Вывод средств:** Обрабатывается в течение 1 рабочего дня. Комиссия фиксированная — $15 за банковский перевод."
        )
    elif category == "taxes":
        text = (
            "💼 **НАЛОГИ И ДЕКЛАРАЦИИ**\n\n"
            "• **Является ли брокер налоговым агентом?** Да, брокер автоматически удерживает НДФЛ в размере 13% (или 15% для доходов более 5 млн рублей) по итогам календарного года для налоговых резидентов РФ.\n"
            "• **Где получить отчет по налогам?** В Личном кабинете (в WebApp) перейдите в раздел 'Отчетность' → 'Справка 2-НДФЛ'.\n"
            "• **Налоговый вычет:** Если вы открыли Индивидуальный инвестиционный счет (ИИС), вы имеете право на получение вычета типа А (до 52 000 руб в год) или вычета типа Б (освобождение прибыли от налогообложения)."
        )
    elif category == "terminals":
        text = (
            "💻 **ТОРГОВЫЕ ТЕРМИНАЛЫ**\n\n"
            "Мы поддерживаем следующие торговые платформы:\n\n"
            "1. **MetaTrader 4 (MT4):** Идеально подходит для классического Forex-трейдинга и использования советников (Expert Advisors).\n"
            "2. **MetaTrader 5 (MT5):** Расширенная платформа для торговли акциями, фьючерсами, криптовалютой и валютными парами. Поддерживает стакан цен и неттинг.\n"
            "3. **Собственное WebApp:** Позволяет совершать сделки прямо через Telegram или любой браузер без установки дополнительных программ. Поддерживает графики TradingView."
        )
    else:
        text = "Выбранный раздел отсутствует в базе знаний."
        
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="⬅️ Назад к FAQ", callback_data="faq_open"))
    
    await callback.message.edit_text(text=text, reply_markup=builder.as_markup(), parse_mode="Markdown")
    await callback.answer()

@router.callback_query(F.data == "support_chat_crm")
async def transfer_to_crm_operator(callback: types.CallbackQuery) -> None:
    """Mock callback simulating routing chat support to CRM CRM queue."""
    user_id = callback.from_user.id
    
    # In a real system, you would register a support session request in the CRM database,
    # then redirect incoming messages to a support group / platform until closed by agent.
    logger.info(f"Support chat request from Telegram ID: {user_id} registered in CRM.")
    
    text = (
        "👨‍💼 **СВЯЗЬ С МЕНЕДЖЕРОМ**\n\n"
        "Ваш запрос передан в службу поддержки. Первый освободившийся специалист "
        "свяжется с вами прямо в этом чате в течение 2-3 минут.\n\n"
        "Пожалуйста, опишите ваш вопрос ниже:"
    )
    
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="⬅️ Отменить запрос", callback_data="support_back_to_menu"))
    
    await callback.message.edit_text(text=text, reply_markup=builder.as_markup(), parse_mode="Markdown")
    await callback.answer("Запрос зарегистрирован!", show_alert=True)

@router.callback_query(F.data == "support_back_to_menu")
async def support_back_to_menu(callback: types.CallbackQuery) -> None:
    """Returns to support and FAQ root inline menu."""
    await callback.message.edit_text(
        text="❓ **Поддержка и FAQ (База знаний)**\n\n"
             "Выберите интересующую вас категорию из базы знаний или обратитесь "
             "напрямую к специалисту поддержки для оперативной помощи.",
        reply_markup=get_support_keyboard()
    )
    await callback.answer()
