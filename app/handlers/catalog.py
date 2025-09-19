from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.utils.markdown import hbold
import os

from ..texts import T
from ..db import (
    list_categories, list_products_by_category, get_product,
    cart_add, get_user_lang, update_product_file_id
)
from ..keyboards.common import categories_kb, products_kb, product_qty_kb

router = Router()

# Память количества: (user_id, product_id) -> qty
_qty_state: dict[tuple[int, int], int] = {}


def _get_qty(user_id: int, prod_id: int) -> int:
    return max(1, _qty_state.get((user_id, prod_id), 1))


def _set_qty(user_id: int, prod_id: int, qty: int) -> int:
    qty = 1 if qty < 1 else qty
    _qty_state[(user_id, prod_id)] = qty
    return qty


@router.message(F.text.func(lambda x: x in {T["btn_catalog"]["uz"], T["btn_catalog"]["ru"]}))
async def show_categories(message: Message):
    lang = await get_user_lang(message.from_user.id)
    cats = await list_categories()
    if not cats:
        await message.answer(T["empty_catalog"][lang])
        return
    await message.answer(T["choose_category"][lang], reply_markup=categories_kb(cats, lang))


@router.callback_query(F.data.startswith("cat:"))
async def on_category(call: CallbackQuery):
    """
    Открыть список товаров выбранной категории.
    Сначала пытаемся редактировать текущее сообщение; если не выходит — шлём новое.
    """
    lang = await get_user_lang(call.from_user.id)
    cat_id = int(call.data.split(":")[1])
    prods = await list_products_by_category(cat_id)
    if not prods:
        await call.message.answer(T["empty_catalog"][lang])
        await call.answer()
        return

    heading = "📦 Товары" if lang == "ru" else "📦 Mahsulotlar"

    # Пытаемся заменить текст и клавиатуру "на месте"
    try:
        if call.message.photo:
            # На случай, если предыдущим сообщением была карточка с фото
            await call.message.edit_caption(caption=heading, reply_markup=products_kb(prods, lang, add_back=True))
        else:
            await call.message.edit_text(text=heading, reply_markup=products_kb(prods, lang, add_back=True))
    except Exception:
        # Фоллбек: новое сообщение (НО НЕ пустой эмодзи)
        await call.message.answer(heading, reply_markup=products_kb(prods, lang, add_back=True))

    await call.answer()


@router.callback_query(F.data.startswith("prod:"))
async def on_product(call: CallbackQuery):
    """
    Показ карточки продукта (фото/описание) + клавиатура количества/в корзину.
    """
    user_id = call.from_user.id
    lang = await get_user_lang(user_id)
    prod_id = int(call.data.split(":")[1])

    p = await get_product(prod_id)
    if not p:
        await call.answer("Topilmadi / Не найдено", show_alert=True)
        return

    name = (p["name_uz"] if lang == "uz" else p["name_ru"]).strip()
    desc = (p["desc_uz"] if lang == "uz" else p["desc_ru"]).strip()
    caption = f"{hbold(name)}\n" + T["product_card"][lang].format(price=p["price"], desc=desc)

    _set_qty(user_id, prod_id, 1)

    base_dir = os.path.dirname(os.path.dirname(__file__))

    # Здесь оставляем delete -> покажем полноценную карточку (часто с фото), это нормальный UX
    try:
        await call.message.delete()
    except Exception:
        pass

    sent = False
    if p["photo_file_id"]:
        await call.message.answer_photo(
            p["photo_file_id"],
            caption=caption,
            reply_markup=product_qty_kb(prod_id, _get_qty(user_id, prod_id), lang, p["category_id"])
        )
        sent = True
    elif p["photo_path"]:
        abs_path = os.path.normpath(os.path.join(base_dir, "..", p["photo_path"]))
        if os.path.isfile(abs_path):
            msg = await call.message.answer_photo(
                FSInputFile(abs_path),
                caption=caption,
                reply_markup=product_qty_kb(prod_id, _get_qty(user_id, prod_id), lang, p["category_id"])
            )
            if msg.photo:
                await update_product_file_id(p["id"], msg.photo[-1].file_id)
            sent = True

    if not sent:
        await call.message.answer(
            caption,
            reply_markup=product_qty_kb(prod_id, _get_qty(user_id, prod_id), lang, p["category_id"])
        )

    await call.answer()


@router.callback_query(F.data.startswith("qty:"))
async def qty_actions(call: CallbackQuery):
    """
    Инк/дек/добавить в корзину. Главное — сохранить правильный cat_id
    для кнопки «Назад» в карточке товара (берём из get_product).
    """
    user_id = call.from_user.id
    lang = await get_user_lang(user_id)
    _, pid, action = call.data.split(":")
    prod_id = int(pid)

    qty = _get_qty(user_id, prod_id)

    if action == "inc":
        qty = _set_qty(user_id, prod_id, qty + 1)
    elif action == "dec":
        qty = _set_qty(user_id, prod_id, qty - 1)
    elif action == "add":
        await cart_add(user_id, prod_id, qty)
        await call.answer(("Savatga qo'shildi" if lang == "uz" else "Добавлено в корзину"), show_alert=False)
        return

    # ВАЖНО: корректный cat_id для «Назад к списку товаров»
    try:
        p = await get_product(prod_id)
        cat_id = p["category_id"] if p else 0
    except Exception:
        cat_id = 0

    # Обновляем только разметку (быстро, без мигания сообщения)
    try:
        await call.message.edit_reply_markup(
            reply_markup=product_qty_kb(prod_id, qty, lang, cat_id=cat_id)
        )
    except Exception:
        pass

    await call.answer()


@router.callback_query(F.data == "back:cats")
async def back_to_categories(call: CallbackQuery):
    """
    Возврат к списку категорий.
    Сначала редактируем, при неудаче — отправляем новое.
    """
    lang = await get_user_lang(call.from_user.id)
    cats = await list_categories()
    try:
        if call.message.photo:
            await call.message.edit_caption(caption=T["choose_category"][lang], reply_markup=categories_kb(cats, lang))
        else:
            await call.message.edit_text(text=T["choose_category"][lang], reply_markup=categories_kb(cats, lang))
    except Exception:
        await call.message.answer(T["choose_category"][lang], reply_markup=categories_kb(cats, lang))
    await call.answer()


@router.callback_query(F.data.startswith("back:cat:"))
async def back_to_products(call: CallbackQuery):
    """
    Возврат из карточки товара к списку товаров той же категории.
    Не отправляем «пустой 📦», не заставляем пользователя «жать Назад ещё раз».
    """
    lang = await get_user_lang(call.from_user.id)
    cat_id = int(call.data.split(":")[2])
    prods = await list_products_by_category(cat_id)

    heading = "📦 Товары" if lang == "ru" else "📦 Mahsulotlar"

    try:
        if call.message.photo:
            await call.message.edit_caption(caption=heading, reply_markup=products_kb(prods, lang, add_back=True))
        else:
            await call.message.edit_text(text=heading, reply_markup=products_kb(prods, lang, add_back=True))
    except Exception:
        await call.message.answer(heading, reply_markup=products_kb(prods, lang, add_back=True))

    await call.answer()
