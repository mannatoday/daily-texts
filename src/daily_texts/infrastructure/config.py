from __future__ import annotations

import logging
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BeforeValidator, Field
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

logger = logging.getLogger(__name__)

ProviderName = Literal["moravian_html", "email", "dataset"]
TranslatorName = Literal[
    "openai",
    "anthropic",
    "local",
    "fallback",
    "noop",
    "composite",
]
FormatName = Literal["markdown", "html", "text", "json"]


def _split_csv(value: object) -> list[str]:
    if isinstance(value, str):
        return [item.strip() for item in value.split(",") if item.strip()]
    if isinstance(value, list):
        return [str(item).strip() for item in value]
    raise TypeError(f"Expected str or list, got {type(value)!r}")


def _split_csv_ints(value: object) -> list[int]:
    if isinstance(value, str):
        return [int(item.strip()) for item in value.split(",") if item.strip()]
    if isinstance(value, list):
        return [int(item) for item in value]
    raise TypeError(f"Expected str or list, got {type(value)!r}")


def _split_translators(value: object) -> list[str]:
    kept: list[str] = []
    for name in _split_csv(value):
        if name.lower() == "google":
            logger.warning(
                "Ignoring removed translator 'google' in TRANSLATORS; "
                "Google Translate is no longer used"
            )
            continue
        kept.append(name)
    return kept


def _normalize_translator(value: object) -> object:
    if isinstance(value, str) and value.strip().lower() == "google":
        logger.warning(
            "Ignoring removed translator 'google'; using the composite chain instead"
        )
        return "composite"
    return value


CsvFormats = Annotated[list[FormatName], NoDecode, BeforeValidator(_split_csv)]
CsvStrings = Annotated[list[str], NoDecode, BeforeValidator(_split_csv)]
CsvTranslators = Annotated[list[str], NoDecode, BeforeValidator(_split_translators)]
CsvInts = Annotated[list[int], NoDecode, BeforeValidator(_split_csv_ints)]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    provider: ProviderName = "moravian_html"
    moravian_url: str = "https://www.moravian.org/the-daily-texts/"
    moravian_widget_selector: str = "#text-2 .textwidget"

    output_dir: Path = Path("./output")
    formats: CsvFormats = Field(
        default_factory=lambda: ["markdown", "html", "text", "json"]
    )
    include_source_link: bool = True

    site_dir: Path = Path("./site")
    # Prayers before this date were translated from the English edition.
    site_earliest_date: date = date(2026, 9, 29)

    bible_version: str = "rcuv"
    fhl_api_base: str = "https://bible.fhl.net/json"
    esv_api_key: str = ""
    esv_api_base: str = "https://api.esv.org/v3"
    kjv_api_base: str = "https://bible-api.com"
    api_bible_api_key: str = ""
    api_bible_api_base: str = "https://api.scripture.api.bible/v1"

    # Verse text is cached locally so daily publishing can replay offline.
    # Daily Publish sets BIBLE_OFFLINE=true: cache hits only, never the network.
    # The one-time backfill runs with it false to populate the cache.
    bible_offline: bool = False
    verse_cache_path: Path = (
        Path(__file__).resolve().parents[1]
        / "inputs"
        / "dataset"
        / "verse_cache_2026.json"
    )

    # Preferred: ordered chain used by CompositeTranslator.
    # Example: local,openai,anthropic,fallback
    translators: CsvTranslators = Field(
        default_factory=lambda: ["local", "openai", "anthropic", "fallback"]
    )
    # Legacy single-translator override. If set (and not "composite"), uses that only.
    translator: Annotated[TranslatorName, BeforeValidator(_normalize_translator)] = "composite"

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    anthropic_api_key: str = ""
    anthropic_model: str = "claude-haiku-4-5"

    local_translator_base_url: str = ""
    local_translator_model: str = "qwen2.5:7b"
    local_translator_api_key: str = "local"

    schedule_timezone: str = "Asia/Taipei"
    schedule_hour: int = 3
    schedule_retry_hours: CsvInts = Field(default_factory=lambda: [3, 5, 7])

    publishers: CsvStrings = Field(default_factory=lambda: ["null"])
    http_user_agent: str = "daily-texts-bot/1.0"
    http_timeout: float = 30.0
    http_max_retries: int = 3
    http_retry_backoff_seconds: float = 1.0
