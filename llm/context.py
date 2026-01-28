"""Context management for conversations."""

import logging
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional

import tiktoken

from storage.base import BaseStorage
from .prompts import get_system_prompt

logger = logging.getLogger(__name__)


@dataclass
class ConversationContext:
    """Represents a user's conversation context."""

    user_id: int
    messages: List[Dict[str, str]] = field(default_factory=list)
    role: str = "assistant"
    temperature: float = 0.7
    total_tokens_used: int = 0
    message_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ConversationContext":
        """Create from dictionary."""
        return cls(**data)


class ContextManager:
    """Manages conversation contexts with automatic trimming."""

    def __init__(self, storage: BaseStorage, max_tokens: int = 4000, ttl: int = 3600):
        self.storage = storage
        self.max_tokens = max_tokens
        self.ttl = ttl
        try:
            self.encoder = tiktoken.encoding_for_model("gpt-4")
        except KeyError:
            self.encoder = tiktoken.get_encoding("cl100k_base")

    def _make_key(self, user_id: int) -> str:
        """Generate storage key for user."""
        return f"context:{user_id}"

    async def get_context(self, user_id: int) -> ConversationContext:
        """Get or create conversation context for user."""
        key = self._make_key(user_id)
        data = await self.storage.get(key)

        if data is None:
            context = ConversationContext(user_id=user_id)
            # Initialize with system message
            context.messages = [
                {"role": "system", "content": get_system_prompt(context.role)}
            ]
            await self._save_context(context)
            return context

        return ConversationContext.from_dict(data)

    async def _save_context(self, context: ConversationContext) -> None:
        """Save context to storage."""
        key = self._make_key(context.user_id)
        await self.storage.set(key, context.to_dict(), ttl=self.ttl)

    async def add_message(
        self, user_id: int, role: str, content: str
    ) -> ConversationContext:
        """Add a message to the context with automatic trimming."""
        context = await self.get_context(user_id)

        # Add new message
        context.messages.append({"role": role, "content": content})
        context.message_count += 1

        # Count tokens and trim if necessary
        tokens = self._count_tokens(context.messages)
        context.total_tokens_used += self._count_tokens([{"role": role, "content": content}])

        if tokens > self.max_tokens:
            context.messages = self._trim_context(context.messages)
            logger.info(f"Trimmed context for user {user_id}, new token count: {self._count_tokens(context.messages)}")

        await self._save_context(context)
        return context

    async def clear_context(self, user_id: int) -> ConversationContext:
        """Clear conversation history, keeping current role."""
        context = await self.get_context(user_id)
        context.messages = [
            {"role": "system", "content": get_system_prompt(context.role)}
        ]
        context.message_count = 0
        await self._save_context(context)
        return context

    async def set_role(self, user_id: int, role: str) -> ConversationContext:
        """Set a new role (system prompt) for the user."""
        context = await self.get_context(user_id)
        context.role = role

        # Update or add system message
        system_prompt = get_system_prompt(role)
        if context.messages and context.messages[0]["role"] == "system":
            context.messages[0]["content"] = system_prompt
        else:
            context.messages.insert(0, {"role": "system", "content": system_prompt})

        await self._save_context(context)
        return context

    async def set_temperature(self, user_id: int, temperature: float) -> ConversationContext:
        """Set temperature for the user's context."""
        context = await self.get_context(user_id)
        context.temperature = max(0.0, min(2.0, temperature))
        await self._save_context(context)
        return context

    async def get_messages_for_llm(self, user_id: int) -> List[Dict[str, str]]:
        """Get messages formatted for LLM API call."""
        context = await self.get_context(user_id)
        return context.messages.copy()

    def _count_tokens(self, messages: List[Dict[str, str]]) -> int:
        """Count tokens in messages using tiktoken."""
        total = 0
        for message in messages:
            # Add tokens for message structure
            total += 4  # role, content delimiters
            total += len(self.encoder.encode(message.get("content", "")))
            total += len(self.encoder.encode(message.get("role", "")))
        total += 2  # priming tokens
        return total

    def _trim_context(self, messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """Trim context while keeping system message and recent messages."""
        if not messages:
            return messages

        # Always keep system message
        system_message = None
        other_messages = []

        for msg in messages:
            if msg["role"] == "system":
                system_message = msg
            else:
                other_messages.append(msg)

        # Remove oldest messages (except system) until under limit
        while other_messages and self._count_tokens(
            ([system_message] if system_message else []) + other_messages
        ) > self.max_tokens:
            other_messages.pop(0)

        result = []
        if system_message:
            result.append(system_message)
        result.extend(other_messages)

        return result

    async def export_conversation(self, user_id: int) -> str:
        """Export conversation history as formatted text."""
        context = await self.get_context(user_id)
        lines = [f"=== Диалог (роль: {context.role}) ===\n"]

        for msg in context.messages:
            role = msg["role"]
            content = msg["content"]

            if role == "system":
                lines.append(f"[Системный промпт]\n{content}\n")
            elif role == "user":
                lines.append(f"Пользователь:\n{content}\n")
            elif role == "assistant":
                lines.append(f"Бот:\n{content}\n")

            lines.append("-" * 40 + "\n")

        lines.append(f"\nСтатистика:")
        lines.append(f"Сообщений: {context.message_count}")
        lines.append(f"Токенов использовано: {context.total_tokens_used}")

        return "\n".join(lines)
