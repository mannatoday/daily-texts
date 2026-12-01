"""Model client for batch-drafted prayers.

This module is imported only by the draft command. Daily publishing does not
load it.
"""
from __future__ import annotations

from collections.abc import Awaitable, Callable

from daily_texts.domain.exceptions import TranslationError
from daily_texts.infrastructure.config import Settings
from daily_texts.infrastructure.prayers.prompt import SYSTEM_PROMPT

Complete = Callable[[str, str], str | Awaitable[str]]


class PrayerModel:
    def __init__(self, settings: Settings | None = None, complete: Complete | None = None) -> None:
        self._settings = settings
        self._complete = complete

    async def complete(self, user: str, *, system: str = SYSTEM_PROMPT) -> str:
        if self._complete is not None:
            result = self._complete(system, user)
            if isinstance(result, str):
                return result.strip()
            return (await result).strip()
        settings = self._settings or Settings()
        errors: list[str] = []
        # Try each configured model. A spent quota should not block the other.
        if settings.openai_api_key.strip():
            try:
                return await self._openai(settings, system, user)
            except TranslationError as exc:
                errors.append(str(exc))
        if settings.anthropic_api_key.strip():
            try:
                return await self._anthropic(settings, system, user)
            except TranslationError as exc:
                errors.append(str(exc))
        if errors:
            raise TranslationError("; ".join(errors))
        raise TranslationError("No OpenAI or Anthropic API key is configured for prayer drafts")

    async def _openai(self, settings: Settings, system: str, user: str) -> str:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=settings.openai_api_key, max_retries=0)
        try:
            response = await client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=0.3,
            )
        except Exception as exc:  # noqa: BLE001
            raise TranslationError(f"OpenAI prayer draft failed: {exc}") from exc
        content = response.choices[0].message.content
        if not content or not content.strip():
            raise TranslationError("OpenAI returned an empty prayer")
        return content.strip()

    async def _anthropic(self, settings: Settings, system: str, user: str) -> str:
        from anthropic import AsyncAnthropic

        client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        try:
            response = await client.messages.create(
                model=settings.anthropic_model,
                max_tokens=400,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
        except Exception as exc:  # noqa: BLE001
            raise TranslationError(f"Anthropic prayer draft failed: {exc}") from exc
        parts = [block.text for block in response.content if getattr(block, "type", None) == "text"]
        content = "".join(parts).strip()
        if not content:
            raise TranslationError("Anthropic returned an empty prayer")
        return content
