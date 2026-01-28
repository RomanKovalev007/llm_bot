"""Main entry point for the bot."""

import asyncio
import logging
import sys
import os

# Add project root to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties

from config import settings
from storage import MemoryStorage, RedisStorage
from llm import LLMClient, ContextManager
from bot.handlers import router, setup_dependencies
from bot.middlewares import LoggingMiddleware, ThrottlingMiddleware

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


async def main() -> None:
    """Initialize and start the bot."""
    logger.info("Starting ContextAI Bot...")

    # Initialize storage
    use_redis = settings.REDIS_URL and not settings.REDIS_URL.startswith("redis://localhost")

    if use_redis:
        try:
            storage = RedisStorage(settings.REDIS_URL)
            await storage.connect()
            logger.info("Connected to Redis")
        except Exception as e:
            logger.warning(f"Failed to connect to Redis: {e}, falling back to memory storage")
            storage = MemoryStorage()
            await storage.start()
    else:
        logger.info("Using in-memory storage")
        storage = MemoryStorage()
        await storage.start()

    # Initialize YandexGPT client
    llm_client = LLMClient(
        api_key=settings.YANDEX_API_KEY,
        folder_id=settings.YANDEX_FOLDER_ID,
        model=settings.LLM_MODEL
    )
    logger.info(f"YandexGPT client initialized with model: {settings.LLM_MODEL}")

    # Initialize context manager
    context_manager = ContextManager(
        storage=storage,
        max_tokens=settings.MAX_CONTEXT_TOKENS,
        ttl=settings.CONTEXT_TTL
    )

    # Setup handler dependencies
    setup_dependencies(llm_client, context_manager)

    # Initialize bot and dispatcher
    bot = Bot(token=settings.BOT_TOKEN)
    dp = Dispatcher()

    # Register middlewares
    dp.message.middleware(LoggingMiddleware())
    dp.message.middleware(ThrottlingMiddleware(rate_limit=0.5))

    # Register routers
    dp.include_router(router)

    # Start polling
    logger.info("Bot is running...")
    try:
        await dp.start_polling(bot)
    finally:
        logger.info("Shutting down...")
        await llm_client.close()
        await storage.close()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
