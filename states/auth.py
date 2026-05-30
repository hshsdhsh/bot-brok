from aiogram.fsm.state import StatesGroup, State

class AuthStates(StatesGroup):
    waiting_for_phone = State()      # Waiting for phone sharing/input
    waiting_for_auth_code = State()  # Waiting for the 4/6-digit verification code
