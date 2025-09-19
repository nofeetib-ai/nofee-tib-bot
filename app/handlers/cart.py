# app/handlers/cart.py
# Корзина: показ содержимого и инлайн-кнопка "Очистить"

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.utils.markdown import hbold
from aiogram.utils.keyboard import InlineKeyboardBuilder

from ..texts import T
from ..db import cart_items, cart_clear, get_user_lang
from ..keyboards.common import main_menu

router = Router()


def _clear_kb(lang: str):
    """Инлайн-кнопка очистки корзины."""
    ib = InlineKeyboardBuilder()
    ib.button(text=T["cart_clear"][lang], callback_data="cart:clear")
    ib.adjust(1)
    return ib.as_markup()


@router.message(F.text.func(lambda x: x in {T["btn_cart"]["uz"], T["btn_cart"]["ru"]}))
async def show_cart(message: Message):
    lang = await get_user_lang(message.from_user.id)
    items = await cart_items(message.from_user.id)

    # Пусто — сразу показываем главное меню, чтобы не терялась клавиатура
    if not items:
        await message.answer(T["cart_empty"][lang], reply_markup=main_menu(lang))
        return

    # Собираем текст корзины
    lines = [T["cart_title"][lang]]
    total = 0
    for it in items:
        name = it["name_uz"] if lang == "uz" else it["name_ru"]
        subtotal = it["price"] * it["qty"]
        total += subtotal
        lines.append(f"- {name} × {it['qty']} = {subtotal} сум")
    lines.append(hbold(f"Jami / Итого: {total} сум"))

    await message.answer("\n".join(lines), reply_markup=_clear_kb(lang))


@router.callback_query(F.data == "cart:clear")
async def on_cart_clear(call: CallbackQuery):
    lang = await get_user_lang(call.from_user.id)
    await cart_clear(call.from_user.id)

    # Обновляем сообщение и возвращаем главное меню
    try:
        await call.message.edit_text(T["cart_empty"][lang])
    except Exception:
        await call.message.answer(T["cart_empty"][lang])

    await call.message.answer(T["main_menu"][lang], reply_markup=main_menu(lang))
    await call.answer()


# (Опционально) Старую команду /clear оставим, но теперь она просто вызывает ту же логику
@router.message(F.text == "/clear")
async def clear_cart_cmd(message: Message):
    lang = await get_user_lang(message.from_user.id)
    await cart_clear(message.from_user.id)
    await message.answer(T["cart_empty"][lang], reply_markup=main_menu(lang))

