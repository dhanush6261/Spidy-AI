"""
Spidy AI — AI Service Layer
Routes chat completions to the configured AI provider (OpenAI or Ollama).
Supports streaming and non-streaming responses, injects memory context,
and handles language-aware system prompts.
"""
from __future__ import annotations

import json
import logging
from typing import AsyncIterator

import httpx
from openai import AsyncOpenAI

from app.core.config import settings
from app.core.security import decrypt_secret
from app.utils.language import (
    Intent,
    LanguageResult,
    FAREWELL_RESPONSES,
    GREETING_RESPONSES,
    THANKS_RESPONSES,
    detect_language,
    get_system_language_note,
)

logger = logging.getLogger(__name__)


class AIServiceError(Exception):
    """Raised when an AI provider request fails."""


class AIService:
    """
    Unified AI service that wraps OpenAI-compatible and Ollama providers.

    Usage:
        service = AIService(api_key="...", provider="openai", model="gpt-4o")
        async for chunk in service.stream_chat(messages):
            yield chunk
    """

    def __init__(
        self,
        *,
        provider: str | None = None,
        model: str | None = None,
        api_key: str | None = None,
        api_base: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> None:
        self.provider = provider or settings.AI_PROVIDER
        self.model = model or (
            settings.DEFAULT_OLLAMA_MODEL
            if self.provider == "ollama"
            else settings.DEFAULT_AI_MODEL
        )
        self.api_key = api_key or settings.OPENAI_API_KEY or "ollama"
        self.api_base = api_base or (
            f"{settings.OLLAMA_BASE_URL}/v1"
            if self.provider == "ollama"
            else settings.OPENAI_API_BASE
        )
        self.temperature = temperature if temperature is not None else settings.TEMPERATURE
        self.max_tokens = max_tokens or settings.MAX_TOKENS

        self._client = AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.api_base,
        )

    @classmethod
    def from_user_context(cls, profile=None, setting=None) -> "AIService":
        """Build an AIService honoring profile overrides and per-user Setting."""
        provider = (
            getattr(profile, "ai_provider", None)
            or getattr(setting, "ai_provider", None)
            or settings.AI_PROVIDER
        )
        model = (
            getattr(profile, "model", None)
            or getattr(setting, "default_model", None)
        )
        api_key = decrypt_secret(getattr(setting, "openai_api_key", None)) or None
        ollama_url = (getattr(setting, "ollama_url", None) or settings.OLLAMA_BASE_URL).rstrip("/")
        api_base = f"{ollama_url}/v1" if provider == "ollama" else settings.OPENAI_API_BASE
        return cls(
            provider=provider,
            model=model,
            api_key=api_key,
            api_base=api_base,
            temperature=getattr(profile, "temperature", None),
            max_tokens=getattr(profile, "max_tokens", None),
        )

    # ── Public Interface ─────────────────────────────────────────────────────

    async def chat(
        self,
        messages: list[dict[str, str]],
        *,
        system_prompt: str | None = None,
        memory_context: str | None = None,
        user_message: str | None = None,
    ) -> str:
        """
        Non-streaming chat completion.

        Returns:
            The assistant's response as a plain string.
        """
        # Fast-path for lightweight intents (greetings, thanks, farewells)
        if user_message:
            canned = self._try_canned_response(user_message)
            if canned:
                return canned

        built_messages = self._build_messages(
            messages, system_prompt=system_prompt, memory_context=memory_context
        )

        try:
            response = await self._client.chat.completions.create(
                model=self.model,
                messages=built_messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )
            return response.choices[0].message.content or ""
        except Exception as exc:
            raise AIServiceError(await self._format_exception(exc)) from exc

    async def stream_chat(
        self,
        messages: list[dict[str, str]],
        *,
        system_prompt: str | None = None,
        memory_context: str | None = None,
        user_message: str | None = None,
    ) -> AsyncIterator[str]:
        """
        Streaming chat completion — yields text chunks as they arrive.

        Usage:
            async for chunk in service.stream_chat(messages):
                yield chunk
        """
        # Fast-path canned responses (yield all at once as a single chunk)
        if user_message:
            canned = self._try_canned_response(user_message)
            if canned:
                yield canned
                return

        built_messages = self._build_messages(
            messages, system_prompt=system_prompt, memory_context=memory_context
        )

        try:
            stream = await self._client.chat.completions.create(
                model=self.model,
                messages=built_messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
                stream=True,
            )
            async for chunk in stream:
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta
        except Exception as exc:
            raise AIServiceError(await self._format_exception(exc)) from exc

    async def _format_exception(self, exc: Exception) -> str:
        """Log the exception and format a provider-accurate user-facing error message."""
        logger.exception("AI Error encountered (%s/%s): %s", self.provider, self.model, exc)
        exc_str = str(exc)

        is_conn_err = any(
            err in exc_str or err in repr(exc)
            for err in ("ConnectionRefused", "ConnectError", "connection error", "ConnectTimeout")
        )

        if self.provider == "ollama":
            ollama_root = self.api_base.removesuffix("/v1").rstrip("/")
            if is_conn_err:
                return (
                    f"⚠️ Local Ollama server is offline or unreachable at {ollama_root}.\n\n"
                    "Please make sure your local Ollama server is running by opening a terminal and running:\n"
                    "  `ollama serve`"
                )
            if "404" in exc_str or "not found" in exc_str.lower() or "not pulled" in exc_str.lower():
                available_models = []
                try:
                    async with httpx.AsyncClient(timeout=3.0) as client:
                        res = await client.get(f"{ollama_root}/api/tags")
                        if res.status_code == 200:
                            available_models = [m["name"] for m in res.json().get("models", [])]
                except Exception:
                    pass
                models_str = f" Available models: {', '.join(available_models)}." if available_models else ""
                return (
                    f"⚠️ Model '{self.model}' is not pulled/available in your local Ollama instance.{models_str}\n\n"
                    f"Please open a terminal and run:\n"
                    f"  `ollama pull {self.model}`"
                )
        elif is_conn_err:
            return f"⚠️ AI provider ({self.provider}) is currently unreachable. Please check your network or API base URL."

        return f"⚠️ AI service error ({self.provider}/{self.model}): {exc}"

    # ── Internal Helpers ──────────────────────────────────────────────────────

    def _build_messages(
        self,
        messages: list[dict[str, str]],
        *,
        system_prompt: str | None,
        memory_context: str | None,
    ) -> list[dict[str, str]]:
        """
        Prepend the system message (profile prompt + memory context + lang note)
        ahead of the conversation history.
        """
        parts: list[str] = []

        if system_prompt:
            parts.append(system_prompt)

        if memory_context:
            parts.append(
                f"\n\n## Relevant Memory Context\n{memory_context}\n"
                "Use the above context to personalise your response where relevant."
            )

        # Language note injected dynamically per last user message
        if messages:
            last_user = next(
                (m["content"] for m in reversed(messages) if m["role"] == "user"),
                None,
            )
            if last_user:
                lang_result = detect_language(last_user)
                lang_note = get_system_language_note(lang_result)
                if lang_note:
                    parts.append(lang_note)

        if not parts:
            parts.append(
                "You are Spidy, a helpful, professional AI personal assistant. "
                "Be concise, accurate, and friendly."
            )

        system_content = "\n".join(parts)
        return [{"role": "system", "content": system_content}, *messages]

    @staticmethod
    def _try_canned_response(user_message: str) -> str | None:
        """Return a pre-built response for greetings/farewells/thanks or None."""
        result: LanguageResult = detect_language(user_message)
        lang = result.language

        if result.intent == Intent.GREETING:
            return GREETING_RESPONSES.get(lang, GREETING_RESPONSES["en"])
        if result.intent == Intent.FAREWELL:
            return FAREWELL_RESPONSES.get(lang, FAREWELL_RESPONSES["en"])
        if result.intent == Intent.THANKS:
            return THANKS_RESPONSES.get(lang, THANKS_RESPONSES["en"])
        return None

    # ── Title Generator ───────────────────────────────────────────────────────
    async def generate_title(self, user_message: str) -> str:
        """
        Generate a short chat title from the first user message.
        Returns a plain string with no quotes or punctuation.
        """
        try:
            prompt = [
                {
                    "role": "user",
                    "content": (
                        f"Generate a concise chat title (max 6 words, no quotes) "
                        f"for this message: {user_message[:200]}"
                    ),
                }
            ]
            response = await self._client.chat.completions.create(
                model=self.model,
                messages=[{"role": "system", "content": "You are a title generator. Return only the title text."}, *prompt],
                temperature=0.3,
                max_tokens=60,
            )
            title = (response.choices[0].message.content or "").strip().strip('"').strip("'")
            if title:
                return title[:100]
        except Exception:
            pass
        words = user_message.strip().split()[:6]
        fallback = " ".join(words).rstrip("?.!,:")
        return (fallback[:60] if fallback else "New Conversation")
