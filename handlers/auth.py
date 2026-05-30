import time
from datetime import datetime, timedelta
from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import User
from states.auth import AuthStates
from keyboards.reply import get_main_menu, get_contact_keyboard
from keyboards.inline import get_auth_start_keyboard, get_resend_code_keyboard
from services.broker_api import broker_api, BrokerAPIError

router = Router()

# Maximum attempts to enter the 2FA code
MAX_AUTH_ATTEMPTS = 3

@router.message(F.text == "💼 [Личный кабинет]")
async def start_cabinet_flow(message: types.Message, session: AsyncSession, state: FSMContext) -> None:
    """Triggered by clicking the Personal Cabinet reply button."""
    user_id = message.from_user.id
    user = await session.get(User, user_id)
    
    # 1. Check authorization
    if user and user.is_authorized and user.client_id:
        # User is already authorized, redirect directly to cabinet layout
        from handlers.cabinet import show_personal_cabinet
        await show_personal_cabinet(message, user, session)
        return

    # 2. Step 1: Prompt authorization if not authorized
    await message.answer(
        text="💼 **Доступ к Личному кабинету**\n\n"
             "Для доступа к балансу, открытым позициям и торговой истории необходимо подтвердить вашу личность.",
        reply_markup=get_auth_start_keyboard()
    )

@router.callback_query(F.data == "auth_start")
async def process_auth_start(callback: types.CallbackQuery, state: FSMContext) -> None:
    """Prompt contact sharing button."""
    await state.set_state(AuthStates.waiting_for_phone)
    await callback.message.answer(
        text="Пожалуйста, нажмите на кнопку ниже, чтобы поделиться номером телефона, "
             "привязанным к вашему брокерскому счету.",
        reply_markup=get_contact_keyboard()
    )
    await callback.answer()

@router.message(AuthStates.waiting_for_phone)
async def process_auth_phone(message: types.Message, state: FSMContext, session: AsyncSession) -> None:
    """Processes shared phone contact and generates 2FA code."""
    phone = None
    if message.contact:
        phone = message.contact.phone_number
    elif message.text:
        # Check Cancel action
        if message.text == "❌ Отмена":
            await state.clear()
            await message.answer("Вход отменен.", reply_markup=get_main_menu())
            return
        phone = message.text.strip()

    if not phone:
        await message.answer("Пожалуйста, отправьте ваш номер телефона с помощью кнопки ниже:")
        return

    # Normalize phone format
    phone_clean = "+" + "".join(filter(str.isdigit, phone))
    
    try:
        # Verify phone exists in broker CRM
        exists = await broker_api.verify_phone_exists(phone_clean)
        if not exists:
            await message.answer(
                text="❌ Данный номер телефона не зарегистрирован в нашей системе.\n\n"
                     "Пожалуйста, убедитесь, что вы поделились верным контактом, или откройте счет с помощью кнопки:\n"
                     "🚀 [Открыть счет / Онбординг]",
                reply_markup=get_main_menu()
            )
            await state.clear()
            return
        
        # Send 2FA code
        code = await broker_api.generate_and_send_2fa(phone_clean)
        
        # Save context data for verification
        await state.update_data(
            phone=phone_clean,
            code=code,
            attempts=MAX_AUTH_ATTEMPTS,
            last_sent_time=time.time()
        )
        
        await state.set_state(AuthStates.waiting_for_auth_code)
        
        # In a real-world scenario, code would be sent via SMS/Email.
        # For demonstration purposes, we print the code in message context.
        await message.answer(
            text=f"✉️ На ваш Telegram отправлен одноразовый код подтверждения: `{code}`\n\n"
                 f"Пожалуйста, введите его ниже для входа:",
            reply_markup=get_resend_code_keyboard()
        )
        
    except BrokerAPIError:
        await message.answer(
            text="⚠️ В данный момент сервис обновления данных временно недоступен. "
                 "Пожалуйста, попробуйте позже или обратитесь в поддержку.",
            reply_markup=get_main_menu()
        )
        await state.clear()

@router.message(AuthStates.waiting_for_auth_code)
async def process_auth_code(message: types.Message, state: FSMContext, session: AsyncSession) -> None:
    """Verifies entered 2FA code."""
    code_entered = message.text.strip()
    data = await state.get_data()
    
    phone = data.get("phone")
    attempts = data.get("attempts", MAX_AUTH_ATTEMPTS)
    
    # Verify code using Broker service
    is_valid = await broker_api.verify_code(phone, code_entered)
    
    if is_valid:
        # Successful auth
        client_id = await broker_api.get_client_id_by_phone(phone)
        
        user_id = message.from_user.id
        user = await session.get(User, user_id)
        if not user:
            user = User(telegram_id=user_id)
            session.add(user)
            
        user.is_authorized = True
        user.client_id = client_id
        user.phone = phone
        
        # Also clean state
        await state.clear()
        
        await message.answer(
            text="✅ Авторизация успешна! Добро пожаловать в Личный кабинет.",
            reply_markup=get_main_menu()
        )
        
        # Redirect to personal cabinet summary
        from handlers.cabinet import show_personal_cabinet
        await show_personal_cabinet(message, user, session)
        
    else:
        attempts -= 1
        if attempts <= 0:
            await message.answer(
                text="❌ Вы превысили количество попыток ввода кода.\n"
                     "Пожалуйста, запросите код повторно.",
                reply_markup=get_resend_code_keyboard()
            )
            await state.update_data(attempts=MAX_AUTH_ATTEMPTS)
        else:
            await state.update_data(attempts=attempts)
            await message.answer(
                text=f"❌ Неверный код. Пожалуйста, проверьте цифры и попробуйте еще раз.\n"
                     f"Осталось попыток: {attempts}",
                reply_markup=get_resend_code_keyboard()
            )

@router.callback_query(F.data == "auth_resend_code")
async def process_resend_code(callback: types.CallbackQuery, state: FSMContext) -> None:
    """Handles the resending of the verification code with 60-second cooldown."""
    data = await state.get_data()
    phone = data.get("phone")
    last_sent = data.get("last_sent_time", 0)
    
    if not phone:
        await callback.answer("Срок действия сессии истек. Начните авторизацию заново.", show_alert=True)
        await state.clear()
        return

    current_time = time.time()
    time_passed = current_time - last_sent
    
    if time_passed < 60:
        seconds_left = int(60 - time_passed)
        await callback.answer(
            text=f"⏳ Повторная отправка будет доступна через {seconds_left} сек.",
            show_alert=True
        )
        return

    try:
        new_code = await broker_api.generate_and_send_2fa(phone)
        await state.update_data(
            code=new_code,
            attempts=MAX_AUTH_ATTEMPTS,
            last_sent_time=current_time
        )
        
        await callback.message.answer(
            text=f"✉️ Новый одноразовый код подтверждения отправлен: `{new_code}`\n\n"
                 f"Пожалуйста, введите его ниже:",
            reply_markup=get_resend_code_keyboard()
        )
        await callback.answer("Код отправлен!")
    except BrokerAPIError:
        await callback.answer("Не удалось отправить код. Попробуйте позже.", show_alert=True)
