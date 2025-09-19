from aiogram import Router, F
from aiogram.types import Message
from aiogram.utils.markdown import hbold
from ..texts import T
from ..db import list_user_orders, get_user_lang
router = Router()
@router.message(F.text.func(lambda x: x in {T["my_orders"]["uz"], T["my_orders"]["ru"]}))
async def show_orders(message: Message):
    lang = await get_user_lang(message.from_user.id)
    orders = await list_user_orders(message.from_user.id)
    if not orders:
        await message.answer("Sizda buyurtmalar yo'q." if lang == "uz" else "У вас пока нет заказов."); return
    lines = [hbold("🧾 " + (T["my_orders"][lang]))]
    for o in orders:
        key = f"status_{o['status']}"; label = T[key][lang] if key in T else o['status']
        lines.append(f"#{o['id']} — {label}")
        if o["tracking"]: lines.append(f"🔗 {o['tracking']}")
        lines.append("")
    await message.answer("\n".join(lines).strip())
