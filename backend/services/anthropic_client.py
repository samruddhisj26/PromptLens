"""Async wrapper around the Anthropic SDK with prompt caching, retries, and rate limiting."""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Protocol

from backend.config import settings


@dataclass
class LLMResponse:
    text: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    cache_read_tokens: int = 0
    cache_creation_tokens: int = 0


class LLMClient(Protocol):
    async def complete(
        self,
        model: str,
        system: str | None,
        user: str,
        max_tokens: int = 1024,
        cache_system: bool = True,
    ) -> LLMResponse: ...


class _TokenBucket:
    """Simple token-bucket rate limiter (requests per minute)."""

    def __init__(self, rpm: int) -> None:
        self._capacity = rpm
        self._tokens = float(rpm)
        self._refill_rate = rpm / 60.0  # tokens per second
        self._last = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        async with self._lock:
            now = time.monotonic()
            elapsed = now - self._last
            self._tokens = min(self._capacity, self._tokens + elapsed * self._refill_rate)
            self._last = now
            if self._tokens >= 1:
                self._tokens -= 1
                return
            wait = (1 - self._tokens) / self._refill_rate
        await asyncio.sleep(wait)
        await self.acquire()


_rate_limiter: _TokenBucket | None = None


def _get_rate_limiter() -> _TokenBucket:
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = _TokenBucket(settings.requests_per_minute)
    return _rate_limiter


class AnthropicClient:
    """Real Anthropic client with exponential-backoff retries and token-bucket rate limiting."""

    def __init__(self, api_key: str | None = None):
        self._api_key = api_key or settings.anthropic_api_key
        self._client = None

    def _get_client(self):
        if self._client is None:
            from anthropic import AsyncAnthropic  # type: ignore
            if not self._api_key:
                raise RuntimeError(
                    "ANTHROPIC_API_KEY is not set. Add it to your .env or environment."
                )
            self._client = AsyncAnthropic(api_key=self._api_key)
        return self._client

    async def complete(
        self,
        model: str,
        system: str | None,
        user: str,
        max_tokens: int = 1024,
        cache_system: bool = True,
    ) -> LLMResponse:
        await _get_rate_limiter().acquire()

        kwargs: dict = {
            "model": model,
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": user}],
        }
        if system:
            if cache_system:
                kwargs["system"] = [
                    {"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}
                ]
            else:
                kwargs["system"] = system

        return await self._complete_with_retry(kwargs)

    async def _complete_with_retry(self, kwargs: dict) -> LLMResponse:
        import anthropic as _anthropic  # type: ignore

        retryable = (
            _anthropic.RateLimitError,
            _anthropic.InternalServerError,
            _anthropic.APIConnectionError,
        )
        delay = settings.retry_base_delay
        client = self._get_client()

        for attempt in range(settings.max_retries + 1):
            try:
                start = time.perf_counter()
                response = await client.messages.create(**kwargs)
                elapsed_ms = int((time.perf_counter() - start) * 1000)
                text = "".join(b.text for b in response.content if hasattr(b, "text"))
                usage = response.usage
                return LLMResponse(
                    text=text,
                    input_tokens=getattr(usage, "input_tokens", 0),
                    output_tokens=getattr(usage, "output_tokens", 0),
                    cache_read_tokens=getattr(usage, "cache_read_input_tokens", 0) or 0,
                    cache_creation_tokens=getattr(usage, "cache_creation_input_tokens", 0) or 0,
                    latency_ms=elapsed_ms,
                )
            except retryable as exc:
                if attempt == settings.max_retries:
                    raise
                # Honour Retry-After header if present (RateLimitError)
                retry_after = getattr(exc, "response", None)
                if retry_after is not None:
                    ra = retry_after.headers.get("retry-after")
                    if ra:
                        delay = max(delay, float(ra))
                await asyncio.sleep(delay)
                delay *= 2


# Singleton accessor with override hook for tests
_client: LLMClient | None = None


def set_client(client: LLMClient | None) -> None:
    global _client
    _client = client


def get_client() -> LLMClient:
    global _client
    if _client is None:
        _client = AnthropicClient()
    return _client
