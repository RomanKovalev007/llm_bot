"""Middleware for logging and other cross-cutting concerns."""

import logging
import time
from typing import Any, Awaitable, Callable, Dict

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseMiddleware):
    """Middleware for logging all incoming messages."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        if isinstance(event, Message):
            user = event.from_user
            user_info = f"{user.id} (@{user.username})" if user else "Unknown"
            text = event.text[:50] + "..." if event.text and len(event.text) > 50 else event.text
            logger.info(f"Message from {user_info}: {text}")

        start_time = time.time()
        result = await handler(event, data)
        duration = time.time() - start_time

        if duration > 1.0:
            logger.warning(f"Slow handler execution: {duration:.2f}s")

        return result


class ThrottlingMiddleware(BaseMiddleware):
    """Simple throttling middleware to prevent spam."""

    def __init__(self, rate_limit: float = 0.5):
        self.rate_limit = rate_limit
        self.user_last_message: Dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        if not isinstance(event, Message) or not event.from_user:
            return await handler(event, data)

        user_id = event.from_user.id
        current_time = time.time()

        if user_id in self.user_last_message:
            time_passed = current_time - self.user_last_message[user_id]
            if time_passed < self.rate_limit:
                logger.debug(f"Throttled user {user_id}")
                return None

        self.user_last_message[user_id] = current_time
        return await handler(event, data)
