from aiogram import Router, F
from aiogram.types import Message, ContentType, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext

from ..texts import T
from ..config import get_settings
from ..db import get_user_lang, create_order, save_order_receipt, list_order_items, cart_items
from ..keyboards.common import main_menu

router = Router()
SETTINGS = get_settings()


class Checkout(StatesGroup):
    name = State()
    phone = State()
    address = State()
    wait_receipt = State()


# Старт оформления — СРАЗУ проверяем, что корзина не пуста
@router.message(F.text.func(lambda x: x in {T["btn_checkout"]["uz"], T["btn_checkout"]["ru"]}))
async def start_checkout(message: Message, state: FSMContext):
    lang = await get_user_lang(message.from_user.id)

    items = await cart_items(message.from_user.id)
    if not items:
        await message.answer(
            T["cart_empty"][lang] + ("\n" + T["btn_catalog"][lang]),
            reply_markup=main_menu(lang)
        )
        return

    await message.answer(T["checkout_intro"][lang])
    await state.set_state(Checkout.name)


@router.message(Checkout.name)
async def ask_phone(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    lang = await get_user_lang(message.from_user.id)
    await message.answer(T["ask_phone"][lang])
    await state.set_state(Checkout.phone)


@router.message(Checkout.phone)
async def ask_address(message: Message, state: FSMContext):
    await state.update_data(phone=message.text.strip())
    lang = await get_user_lang(message.from_user.id)

    # Временная клавиатура: запрос геолокации
    kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📍 Location", request_location=True)]],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    await message.answer(T["ask_address"][lang], reply_markup=kb)
    await state.set_state(Checkout.address)


@router.message(Checkout.address, F.content_type == ContentType.LOCATION)
async def got_location(message: Message, state: FSMContext):
    lang = await get_user_lang(message.from_user.id)
    await state.update_data(location=(message.location.latitude, message.location.longitude), address=None)

    # Показываем реквизиты и СРАЗУ возвращаем главное меню в следующем сообщении
    await message.answer(T["show_card"][lang].format(card=SETTINGS.card_text))
    await message.answer(T["wait_check"][lang], reply_markup=main_menu(lang))
    await state.set_state(Checkout.wait_receipt)


@router.message(Checkout.address)
async def got_address_text(message: Message, state: FSMContext):
    lang = await get_user_lang(message.from_user.id)
    await state.update_data(address=message.text.strip(), location=None)

    # Реквизиты + напоминание про чек + вернуть меню
    await message.answer(T["show_card"][lang].format(card=SETTINGS.card_text))
    await message.answer(T["wait_check"][lang], reply_markup=main_menu(lang))
    await state.set_state(Checkout.wait_receipt)


@router.message(Checkout.wait_receipt, F.content_type == ContentType.PHOTO)
async def on_receipt(message: Message, state: FSMContext):
    # язык пользователя
    lang = await get_user_lang(message.from_user.id)

    # ✅ Повторная защита: если корзина пустая — ничего не создаём
    current_items = await cart_items(message.from_user.id)
    if not current_items:
        await message.answer(
            T["cart_empty"][lang] + ("\n" + T["btn_catalog"][lang]),
            reply_markup=main_menu(lang)
        )
        await state.clear()
        return

    # Данные из FSM
    data = await state.get_data()
    name = (data.get("name") or "").strip()
    phone = (data.get("phone") or "").strip()
    addr = (data.get("address") or "") or None
    loc = data.get("location")  # либо (lat, lon), либо None

    # file_id чека (фильтр PHOTO уже стоит, но на всякий случай)
    if not message.photo:
        await message.answer(T["wait_check"][lang], reply_markup=main_menu(lang))
        return
    file_id = message.photo[-1].file_id

    # Создаём заказ
    order_id = await create_order(
        message.from_user.id,
        name,
        phone,
        addr,
        loc[0] if loc else None,
        loc[1] if loc else None,
        receipt_file_id=file_id,
    )
    await save_order_receipt(order_id, file_id)

    # Детали корзины для админа
    items = await list_order_items(order_id)
    lines, total = [], 0
    for it in items:
        name_ru = it["name_ru"]
        qty = it["qty"]
        price = it["price"]
        subtotal = qty * price
        total += subtotal
        lines.append(f"- {name_ru} × {qty} = {subtotal} сум")
    detail = "\n".join(lines) + (f"\nИтого: {total} сум" if lines else "")

    # Сообщение админу
    text = (
        f"Новый заказ #{order_id}\n"
        f"Имя: {name}\n"
        f"Тел: {phone}\n"
        f"Адрес: {addr or ''}\n"
        f"Локация: {loc or ''}\n"
        f"Статус: paid (собираем)"
    )
    if detail:
        text += f"\nТовары:\n{detail}"

    await message.bot.send_message(SETTINGS.admin_chat_id, text)
    await message.bot.send_photo(SETTINGS.admin_chat_id, file_id, caption=f"Чек по заказу #{order_id}")

    # Ответ клиенту + вернуть главное меню
    await message.answer(
        T["order_created"][lang].format(status=T["status_collecting"][lang]),
        reply_markup=main_menu(lang)
    )
    await state.clear()

