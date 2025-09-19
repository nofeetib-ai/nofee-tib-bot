import asyncio, logging, os
from logging.handlers import RotatingFileHandler
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from .config import get_settings
from .db import create_schema
from .handlers import start, catalog, cart, checkout, admin, orders, help as help_handlers
def setup_logging(log_path:str):
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    fh = RotatingFileHandler(log_path, maxBytes=2_000_000, backupCount=3)
    fh.setFormatter(fmt); logger.addHandler(fh)
    ch = logging.StreamHandler()
    ch.setFormatter(fmt); logger.addHandler(ch)
async def main():
    settings = get_settings()
    if not settings.bot_token:
        raise RuntimeError("BOT_TOKEN пуст. Заполни .env (см. .env.example).")
    setup_logging(settings.log_path)
    await create_schema()
    bot = Bot(token=settings.bot_token, default=DefaultBotProperties(parse_mode="HTML"))
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(start.router)
    dp.include_router(help_handlers.router)
    dp.include_router(catalog.router)
    dp.include_router(cart.router)
    dp.include_router(checkout.router)
    dp.include_router(admin.router)
    dp.include_router(orders.router)
    logging.info("✅ Бот запущен. Нажми Ctrl+C для остановки.")
    await dp.start_polling(bot)
if __name__ == "__main__":
    asyncio.run(main())
