import re
import random
from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import User, Account
from states.registration import RegistrationStates
from keyboards.reply import get_main_menu, get_contact_keyboard
from keyboards.inline import get_account_type_keyboard, get_kyc_keyboard
from services.crm import crm_service
from config import settings

router = Router()

# Regex for basic email validation
EMAIL_REGEX = re.compile(r"^[\w\.-]+@[\w\.-]+\.\w+$")

@router.message(F.text == "🚀 [Открыть счет / Онбординг]")
async def start_registration(message: types.Message, session: AsyncSession, state: FSMContext) -> None:
    """Triggered by clicking the registration button."""
    user_id = message.from_user.id
    user = await session.get(User, user_id)
    
    if user and user.client_id:
        await message.answer(
            text=f"Вы уже зарегистрированы в нашей системе. Ваш ID клиента: {user.client_id}.\n"
                 f"Для работы со счетом используйте раздел 💼 [Личный кабинет]."
        )
        return

    await state.set_state(RegistrationStates.waiting_for_full_name)
    await message.answer(
        text="Начинаем регистрацию вашего торгового счета.\n\n"
             "Пожалуйста, введите ваше полное имя (ФИО):",
        reply_markup=types.ReplyKeyboardRemove()  # Clear menu keyboard for questionnaire
    )

@router.message(RegistrationStates.waiting_for_full_name)
async def process_full_name(message: types.Message, state: FSMContext) -> None:
    """Processes full name and prompts for phone number."""
    full_name = message.text.strip()
    if len(full_name) < 3:
        await message.answer("ФИО слишком короткое. Пожалуйста, введите имя полностью:")
        return

    await state.update_data(full_name=full_name)
    await state.set_state(RegistrationStates.waiting_for_phone)
    await message.answer(
        text="Укажите ваш номер телефона. Нажмите на кнопку ниже, чтобы отправить текущий контакт, "
             "или введите его вручную в международном формате (например, +79991234567):",
        reply_markup=get_contact_keyboard()
    )

@router.message(RegistrationStates.waiting_for_phone)
async def process_phone(message: types.Message, state: FSMContext) -> None:
    """Processes phone input (via button share or text message)."""
    phone = None
    if message.contact:
        phone = message.contact.phone_number
    elif message.text:
        # Check Cancel action
        if message.text == "❌ Отмена":
            await state.clear()
            await message.answer("Регистрация отменена.", reply_markup=get_main_menu())
            return
        phone = message.text.strip()
        # Clean phone formats, checking basic validity
        clean_phone = "".join(filter(str.isdigit, phone))
        if len(clean_phone) < 10:
            await message.answer("Неверный формат номера. Пожалуйста, попробуйте еще раз:")
            return
            
    if not phone:
        await message.answer("Пожалуйста, отправьте контакт с помощью кнопки или напишите номер текстом:")
        return

    await state.update_data(phone=phone)
    await state.set_state(RegistrationStates.waiting_for_email)
    await message.answer(
        text="Спасибо. Теперь укажите ваш адрес электронной почты (Email):",
        reply_markup=types.ReplyKeyboardRemove()
    )

@router.message(RegistrationStates.waiting_for_email)
async def process_email(message: types.Message, state: FSMContext) -> None:
    """Processes email and prompts for country of residence."""
    email = message.text.strip()
    if not EMAIL_REGEX.match(email):
        await message.answer("Неверный формат E-mail. Убедитесь в правильности ввода (например, user@example.com):")
        return

    await state.update_data(email=email)
    await state.set_state(RegistrationStates.waiting_for_country)
    await message.answer("Укажите вашу страну резидентства (например, Россия, Казахстан и др.):")

@router.message(RegistrationStates.waiting_for_country)
async def process_country(message: types.Message, state: FSMContext) -> None:
    """Processes country and prompts for account type."""
    country = message.text.strip()
    if len(country) < 2:
        await message.answer("Пожалуйста, введите корректное название страны:")
        return

    await state.update_data(residence_country=country)
    await state.set_state(RegistrationStates.waiting_for_account_type)
    await message.answer(
        text="Какой тип счета вы хотите открыть?\n\n"
             "🎮 Демо-счет — виртуальный баланс для тренировки.\n"
             "💵 Реальный розничный — для торговли на реальные средства.\n"
             "📊 Реальный проф. — для опытных инвесторов с повышенным плечом.",
        reply_markup=get_account_type_keyboard()
    )

@router.callback_query(RegistrationStates.waiting_for_account_type, F.data.startswith("acc_type:"))
async def process_account_type(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    """Processes selected account type, commits user to database, and triggers CRM/KYC workflows."""
    account_type = callback.data.split(":")[1]
    user_id = callback.from_user.id
    
    # Retrieve all collected data from FSM context
    data = await state.get_data()
    full_name = data.get("full_name")
    phone = data.get("phone")
    email = data.get("email")
    country = data.get("residence_country")
    
    await state.clear()
    
    # 1. Update User info in DB
    user = await session.get(User, user_id)
    if not user:
        user = User(telegram_id=user_id)
        session.add(user)
        
    user.full_name = full_name
    user.phone = phone
    user.email = email
    user.residence_country = country
    
    # 2. Integrate with CRM
    await crm_service.create_onboarding_lead(
        telegram_id=user_id,
        full_name=full_name,
        phone=phone,
        email=email,
        residence_country=country,
        account_type=account_type
    )

    if account_type == "Demo":
        # Demo account creation (No KYC required)
        demo_number = f"DEMO-{random.randint(100000, 999999)}"
        client_id = f"cl_{random.randint(100000, 999999)}"
        
        user.client_id = client_id
        user.kyc_status = "Approved"  # Demo account doesn't need KYC verification
        user.is_authorized = True     # Auto-authorize demo user
        
        new_account = Account(
            user_id=user_id,
            account_number=demo_number,
            account_type="Demo",
            balance=50000.0,
            equity=50000.0,
            free_margin=50000.0
        )
        session.add(new_account)
        
        await callback.message.edit_text(
            text=f"🎉 Регистрация завершена!\n\n"
                 f"Для вас открыт Демо-счет.\n"
                 f"🆔 ID Клиента: `{client_id}`\n"
                 f"🔢 Номер счета: `{demo_number}`\n"
                 f"💰 Виртуальный баланс: `50 000 USD`\n\n"
                 f"Вы можете управлять счетом через раздел 💼 [Личный кабинет]!"
        )
        # Restore reply keyboard
        await callback.message.answer(
            text="Используйте главное меню для дальнейшей навигации.",
            reply_markup=get_main_menu()
        )
    else:
        # Real account setup (requires KYC verification)
        kyc_session_id = f"kyc_usr_{user_id}_{random.randint(1000, 9999)}"
        kyc_url = f"{settings.KYC_VERIFICATION_URL}?session={kyc_session_id}"
        
        user.kyc_status = "Pending"
        user.kyc_link = kyc_url
        
        await callback.message.edit_text(
            text=f"📝 Заявка на открытие реального счета ({account_type}) принята!\n\n"
                 f"В соответствии с требованиями лицензии, для открытия реального счета "
                 f"вам необходимо пройти процедуру KYC (проверку личности).\n\n"
                 f"Пожалуйста, нажмите на кнопку ниже, чтобы загрузить документы в защищенную систему верификации:",
            reply_markup=get_kyc_keyboard(kyc_url)
        )

@router.callback_query(F.data == "kyc_check")
async def check_kyc_status(callback: types.CallbackQuery, session: AsyncSession) -> None:
    """Mock callback verifying verification state after user clicks verification completion."""
    user_id = callback.from_user.id
    user = await session.get(User, user_id)
    
    if user and user.kyc_status == "Approved":
        await callback.answer("Верификация пройдена успешно!", show_alert=True)
        await callback.message.edit_text(
            text=f"✅ Поздравляем, верификация подтверждена!\n\n"
                 f"Ваш реальный счет активирован. Вы можете войти в него через 💼 [Личный кабинет].",
            reply_markup=get_main_menu()
        )
    else:
        # For mock demo purposes, let's approve it upon second check
        if user:
            user.kyc_status = "Approved"
            user.client_id = f"client_{random.randint(100000, 999999)}"
            # Generate a mock real trading account as well
            real_acc_number = f"REAL-{random.randint(100000, 999999)}"
            new_account = Account(
                user_id=user_id,
                account_number=real_acc_number,
                account_type="Real Retail",
                balance=0.0,
                equity=0.0,
                free_margin=0.0
            )
            session.add(new_account)
            
            await callback.answer("Личность подтверждена!", show_alert=True)
            await callback.message.edit_text(
                text=f"✅ Ваша личность успешно верифицирована!\n\n"
                     f"Для вас создан реальный счет.\n"
                     f"🆔 ID Клиента: `{user.client_id}`\n"
                     f"🔢 Номер счета: `{real_acc_number}`\n\n"
                     f"Теперь вы можете пополнить счет и авторизоваться в 💼 [Личный кабинет].",
                reply_markup=get_main_menu()
            )
        else:
            await callback.answer("Сессия верификации не найдена. Попробуйте еще раз.", show_alert=True)
