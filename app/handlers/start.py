from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart
from ..texts import T
from ..db import get_user_lang, set_user_lang
from ..keyboards.common import main_menu, lang_choice_kb
router = Router()
@router.message(CommandStart())
async def on_start(message: Message):
    current_lang = await get_user_lang(message.from_user.id)
    name = message.from_user.full_name or "Foydalanuvchi"
    await message.answer(T["greet"][current_lang].format(name=name))
    await message.answer(T["choose_lang"][current_lang], reply_markup=lang_choice_kb(current_lang))
@router.callback_query(F.data.startswith("lang:"))
async def on_lang(call: CallbackQuery):
    lang = call.data.split(":")[1]
    await set_user_lang(call.from_user.id, lang)
    await call.message.answer(T["main_menu"][lang], reply_markup=main_menu(lang))
    await call.answer()
