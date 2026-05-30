from aiogram import Router, types
from aiogram.filters import CommandStart
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import User
from keyboards.reply import get_main_menu

router = Router()

@router.message(CommandStart())
async def command_start_handler(message: types.Message, session: AsyncSession) -> None:
    """
    Handles /start command.
    Checks if the user exists in DB, creates one if not, and displays the main menu.
    """
    user_id = message.from_user.id
    
    # Check if user exists in database
    user = await session.get(User, user_id)
    if not user:
        # Create a new user with empty details (will register later)
        user = User(
            telegram_id=user_id,
            full_name=message.from_user.full_name,
            kyc_status="Not Started",
            is_authorized=False
        )
        session.add(user)
        # Session commit is handled by DbSessionMiddleware
        
    welcome_text = (
        f"Здравствуйте, {message.from_user.first_name}!\n\n"
        f"Добро пожаловать в Telegram-ассистент лицензированной брокерской компании.\n\n"
        f"Я помогу вам:\n"
        f"📈 Отслеживать рыночные котировки и получать аналитику;\n"
        f"💼 Управлять вашим личным кабинетом (баланс, сделки, PnL);\n"
        f"🚀 Открыть торговый счет за несколько минут;\n"
        f"❓ Быстро решать вопросы с поддержкой и FAQ.\n\n"
        f"Пожалуйста, выберите необходимый раздел в меню ниже:"
    )
    
    await message.answer(
        text=welcome_text,
        reply_markup=get_main_menu()
    )
