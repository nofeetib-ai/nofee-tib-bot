from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from ..texts import T


def lang_choice_kb(lang: str) -> InlineKeyboardMarkup:
    ib = InlineKeyboardBuilder()
    ib.button(text=T["btn_lang_uz"][lang], callback_data="lang:uz")
    ib.button(text=T["btn_lang_ru"][lang], callback_data="lang:ru")
    ib.adjust(2)
    return ib.as_markup()


def main_menu(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=T["btn_catalog"][lang]), KeyboardButton(text=T["btn_cart"][lang])],
            [KeyboardButton(text=T["btn_checkout"][lang]), KeyboardButton(text=T["btn_help"][lang])],
            [KeyboardButton(text=T["my_orders"][lang])]
        ],
        resize_keyboard=True
    )


def categories_kb(cats, lang: str) -> InlineKeyboardMarkup:
    ib = InlineKeyboardBuilder()
    for c in cats:
        name = c["name_uz"] if lang == "uz" else c["name_ru"]
        ib.button(text=name, callback_data=f"cat:{c['id']}")
    ib.adjust(1)
    return ib.as_markup()


def products_kb(products, lang: str, add_back: bool = True) -> InlineKeyboardMarkup:
    """
    Список товаров категории:
    - каждая кнопка = товар
    - если add_back=True, добавляем кнопку «⬅️ Назад» (возврат к списку категорий)
    """
    ib = InlineKeyboardBuilder()
    for p in products:
        name = p["name_uz"] if lang == "uz" else p["name_ru"]
        price = p["price"] if "price" in p.keys() else 0
        ib.button(text=f"{name} — {price} сум", callback_data=f"prod:{p['id']}")
    if products:
        ib.adjust(1)
    if add_back:
        ib.button(text=T["back"][lang], callback_data="back:cats")
        ib.adjust(1)
    return ib.as_markup()


def product_qty_kb(prod_id: int, qty: int, lang: str, cat_id: int) -> InlineKeyboardMarkup:
    """
    Клавиатура карточки товара:
    [−1] [ qty ] [+1]
    [➕ В корзину]
    [⬅️ Назад к списку товаров этой категории]
    """
    ib = InlineKeyboardBuilder()
    # Кол-во
    ib.button(text=T["dec"][lang], callback_data=f"qty:{prod_id}:dec")
    ib.button(text=f"📦 {qty}", callback_data=f"qty:{prod_id}:noop")
    ib.button(text=T["inc"][lang], callback_data=f"qty:{prod_id}:inc")
    ib.adjust(3)
    # Добавить в корзину
    ib.button(text=T["add_to_cart"][lang], callback_data=f"qty:{prod_id}:add")
    ib.adjust(1)
    # Назад к списку товаров этой категории
    ib.button(text=T["back"][lang], callback_data=f"back:cat:{cat_id}")
    ib.adjust(1)
    return ib.as_markup()
