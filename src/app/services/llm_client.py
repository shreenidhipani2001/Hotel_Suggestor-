"""LLM provider abstraction with retry support."""

import logging
import time
from typing import Protocol

import httpx

from app.config import settings
from app.models.domain import LLMMessage

logger = logging.getLogger(__name__)


class LLMClient(Protocol):
    def complete(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float | None = None,
    ) -> str:
        """Return raw text completion from the model."""
        ...


class LLMError(Exception):
    """Base error for LLM provider failures."""


class LLMRateLimitError(LLMError):
    """HTTP 429 from provider."""


class LLMServerError(LLMError):
    """HTTP 5xx from provider."""


class _OpenAICompatibleClient:
    """Shared client for OpenAI and Groq (OpenAI-compatible API)."""

    def __init__(
        self,
        *,
        api_key: str | None,
        model: str | None,
        base_url: str | None,
        timeout: float | None,
        provider_name: str,
    ) -> None:
        self.api_key = api_key if api_key is not None else settings.llm_api_key
        self.model = model or settings.llm_model
        self.base_url = base_url
        self.timeout = timeout or settings.llm_timeout_seconds
        self.provider_name = provider_name
        if not self.api_key:
            raise LLMError(f"LLM_API_KEY is required for {provider_name} provider")

    def complete(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float | None = None,
    ) -> str:
        from openai import APIConnectionError, APIStatusError, OpenAI

        kwargs: dict = {"api_key": self.api_key, "timeout": self.timeout}
        if self.base_url:
            kwargs["base_url"] = self.base_url
        client = OpenAI(**kwargs)
        temp = temperature if temperature is not None else settings.llm_temperature

        try:
            response = client.chat.completions.create(
                model=self.model,
                messages=[{"role": m.role, "content": m.content} for m in messages],
                temperature=temp,
                response_format={"type": "json_object"},
            )
        except APIStatusError as exc:
            status = exc.status_code
            if status == 429:
                raise LLMRateLimitError(str(exc)) from exc
            if status >= 500:
                raise LLMServerError(str(exc)) from exc
            raise LLMError(str(exc)) from exc
        except APIConnectionError as exc:
            raise LLMError(str(exc)) from exc

        content = response.choices[0].message.content
        if not content:
            raise LLMError(f"Empty response from {self.provider_name}")
        return content


class GroqClient(_OpenAICompatibleClient):
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
        timeout: float | None = None,
    ) -> None:
        super().__init__(
            api_key=api_key,
            model=model,
            base_url=(base_url or settings.llm_base_url).rstrip("/"),
            timeout=timeout,
            provider_name="Groq",
        )


class OpenAIClient(_OpenAICompatibleClient):
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout: float | None = None,
    ) -> None:
        super().__init__(
            api_key=api_key,
            model=model,
            base_url=None,
            timeout=timeout,
            provider_name="OpenAI",
        )


class OllamaClient:
    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float | None = None,
    ) -> None:
        self.base_url = (base_url or settings.llm_base_url).rstrip("/")
        self.model = model or settings.llm_model
        self.timeout = timeout or settings.llm_timeout_seconds

    def complete(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float | None = None,
    ) -> str:
        temp = temperature if temperature is not None else settings.llm_temperature
        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "stream": False,
            "format": "json",
            "options": {"temperature": temp},
        }
        url = f"{self.base_url}/api/chat"

        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(url, json=payload)
        except httpx.RequestError as exc:
            raise LLMError(f"Ollama request failed: {exc}") from exc

        if response.status_code == 429:
            raise LLMRateLimitError(response.text)
        if response.status_code >= 500:
            raise LLMServerError(response.text)
        if response.status_code >= 400:
            raise LLMError(f"Ollama error {response.status_code}: {response.text}")

        data = response.json()
        content = data.get("message", {}).get("content", "")
        if not content:
            raise LLMError("Empty response from Ollama")
        return content


def create_llm_client(provider: str | None = None) -> LLMClient:
    provider = (provider or settings.llm_provider).lower().strip()
    if provider == "groq":
        return GroqClient()
    if provider == "openai":
        return OpenAIClient()
    if provider == "ollama":
        return OllamaClient()
    raise LLMError(f"Unsupported LLM_PROVIDER: {provider}")


def complete_with_retry(
    client: LLMClient,
    messages: list[LLMMessage],
    *,
    temperature: float | None = None,
    max_retries: int | None = None,
) -> str:
    """Call LLM with one retry on rate limit / server errors."""
    retries = max_retries if max_retries is not None else settings.llm_max_retries
    last_error: Exception | None = None

    for attempt in range(retries + 1):
        try:
            return client.complete(messages, temperature=temperature)
        except (LLMRateLimitError, LLMServerError) as exc:
            last_error = exc
            if attempt < retries:
                delay = 2**attempt
                logger.warning("LLM retry %s/%s after %ss: %s", attempt + 1, retries, delay, exc)
                time.sleep(delay)
            else:
                raise
        except LLMError:
            raise

    if last_error:
        raise last_error
    raise LLMError("LLM call failed")
