from aiogram import Router, F
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from ..config import get_settings
from ..texts import T
from ..db import admin_is_logged, admin_set_logged
router = Router(); SETTINGS = get_settings()
class AdminLogin(StatesGroup): waiting_password = State()
def is_admin(message: Message) -> bool: return message.chat.id == SETTINGS.admin_chat_id
@router.message(F.text == "/admin")
async def admin_entry(message: Message, state: FSMContext):
    if not is_admin(message): await message.answer(T["admin_only"]["ru"]); return
    if await admin_is_logged(message.chat.id):
        await message.answer(f"{T['admin_logged_in']['ru']}\n{SETTINGS.web_url}/admin"); return
    await message.answer(T["admin_login_prompt"]["ru"]); await state.set_state(AdminLogin.waiting_password)
@router.message(AdminLogin.waiting_password)
async def admin_check_password(message: Message, state: FSMContext):
    if not is_admin(message): await message.answer(T["admin_only"]["ru"]); await state.clear(); return
    if message.text.strip() == SETTINGS.admin_password:
        await admin_set_logged(message.chat.id, True)
        await message.answer(f"{T['admin_logged_in']['ru']}\n{SETTINGS.web_url}/admin")
    else:
        await message.answer("Неверный пароль.")
    await state.clear()
