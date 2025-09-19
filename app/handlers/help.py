from aiogram import Router, F
from aiogram.types import Message
from ..texts import T
from ..db import get_user_lang
router = Router()
@router.message(F.text.func(lambda x: x in {T["btn_help"]["uz"], T["btn_help"]["ru"]}))
async def show_help(message: Message):
    lang = await get_user_lang(message.from_user.id)
    await message.answer(T["help_text"][lang])
