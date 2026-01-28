"""LLM client for YandexGPT API."""

import logging
from typing import Dict, List, Optional

import aiohttp

logger = logging.getLogger(__name__)

YANDEX_GPT_URL = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"


class LLMClient:
    """Async client for YandexGPT API."""

    def __init__(self, api_key: str, folder_id: str, model: str = "yandexgpt-lite"):
        self.api_key = api_key
        self.folder_id = folder_id
        self.model = model
        self._session: Optional[aiohttp.ClientSession] = None
        # Detect if it's IAM token (starts with 't1.') or API key
        self._is_iam_token = api_key.startswith("t1.")

    def _get_model_uri(self) -> str:
        """Get full model URI for YandexGPT."""
        return f"gpt://{self.folder_id}/{self.model}/latest"

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session."""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=30, connect=10)
            self._session = aiohttp.ClientSession(timeout=timeout)
        return self._session

    async def close(self) -> None:
        """Close the session."""
        if self._session and not self._session.closed:
            await self._session.close()

    def _convert_messages(self, messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """Convert OpenAI-style messages to YandexGPT format."""
        yandex_messages = []
        for msg in messages:
            role = msg["role"]
            # YandexGPT uses "system", "user", "assistant" - same as OpenAI
            yandex_messages.append({
                "role": role,
                "text": msg["content"]
            })
        return yandex_messages

    async def generate_response(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.6,
        max_tokens: int = 1000
    ) -> str:
        """Generate a response based on conversation context.

        Args:
            messages: List of message dicts with 'role' and 'content' keys.
            temperature: Sampling temperature (0.0-1.0 for YandexGPT).
            max_tokens: Maximum tokens in response.

        Returns:
            Generated response text.

        Raises:
            Exception: If API call fails.
        """
        session = await self._get_session()

        # YandexGPT temperature is 0-1, clamp if needed
        temperature = max(0.0, min(1.0, temperature))

        # Use different auth header for IAM token vs API key
        if self._is_iam_token:
            auth_header = f"Bearer {self.api_key}"
        else:
            auth_header = f"Api-Key {self.api_key}"

        headers = {
            "Content-Type": "application/json",
            "Authorization": auth_header,
            "x-folder-id": self.folder_id
        }

        payload = {
            "modelUri": self._get_model_uri(),
            "completionOptions": {
                "stream": False,
                "temperature": temperature,
                "maxTokens": str(max_tokens)
            },
            "messages": self._convert_messages(messages)
        }

        try:
            async with session.post(YANDEX_GPT_URL, headers=headers, json=payload) as response:
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"YandexGPT API error: {response.status} - {error_text}")
                    raise Exception(f"YandexGPT API error: {response.status}")

                data = await response.json()

                # Extract response text from YandexGPT response
                result = data.get("result", {})
                alternatives = result.get("alternatives", [])

                if not alternatives:
                    raise Exception("No response from YandexGPT")

                message = alternatives[0].get("message", {})
                return message.get("text", "")

        except aiohttp.ClientError as e:
            logger.error(f"Network error: {e}")
            raise Exception(f"Network error: {e}")

    async def count_tokens_estimate(self, text: str) -> int:
        """Rough token count estimate (4 chars per token on average)."""
        return len(text) // 4
