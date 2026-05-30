import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.storage.redis import RedisStorage, Redis
from config import settings
from database.connection import init_db
from middlewares.db import DbSessionMiddleware

# Import routers from handlers package
from handlers import start, registration, auth, cabinet, markets, support, settings as notify_settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

async def main() -> None:
    # 1. Database table initialization
    logger.info("Initializing database...")
    try:
        await init_db()
        logger.info("Database initialized successfully.")
    except Exception as e:
        logger.error(f"Critical error during database initialization: {e}")
        # We don't exit in mock setups to allow testing bot commands, but in production this is fatal.

    # 2. Setup FSM Storage (Redis with Memory fallback)
    logger.info("Setting up FSM storage...")
    try:
        redis_connection = Redis.from_url(settings.REDIS_URL)
        # Ping to check if Redis is online
        await redis_connection.ping()
        storage = RedisStorage(redis=redis_connection)
        logger.info("Redis FSM storage configured successfully.")
    except Exception as e:
        logger.warning(
            f"Failed to connect to Redis ({e}). "
            "Falling back to local in-memory storage (MemoryStorage) for FSM."
        )
        storage = MemoryStorage()

    # 3. Initialize Bot and Dispatcher
    bot = Bot(token=settings.BOT_TOKEN)
    dp = Dispatcher(storage=storage)

    # 4. Bind Middlewares
    dp.update.outer_middleware(DbSessionMiddleware())

    # 5. Register Routers (order matters for FSM state evaluation and command priorities)
    dp.include_router(start.router)
    dp.include_router(registration.router)
    dp.include_router(auth.router)
    dp.include_router(cabinet.router)
    dp.include_router(markets.router)
    dp.include_router(support.router)
    dp.include_router(notify_settings.router)

    # 6. Run Long Polling
    logger.info("Starting Telegram Bot long polling...")
    try:
        # Delete webhook before start to clear accumulated updates
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        logger.info("Telegram Bot session closed.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped.")
