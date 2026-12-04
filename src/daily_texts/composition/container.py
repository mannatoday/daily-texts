from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx

from daily_texts.application.dto import FormatName
from daily_texts.application.ports.bible import BibleService
from daily_texts.application.ports.formatter import ContentFormatter
from daily_texts.application.ports.provider import DailyTextProvider
from daily_texts.application.ports.publisher import Publisher
from daily_texts.application.ports.translator import TextTranslator
from daily_texts.application.use_cases.fetch_and_localize import FetchAndLocalizeDailyText
from daily_texts.infrastructure.bible.cache import CachingBibleService
from daily_texts.infrastructure.bible.english import (
    ApiBibleService,
    EsvBibleService,
    KjvBibleService,
    RoutingBibleService,
)
from daily_texts.infrastructure.bible.fhl_rcuv import FhlRcuvBibleService
from daily_texts.infrastructure.bible.occbt import OccbtBibleService
from daily_texts.infrastructure.config import Settings
from daily_texts.infrastructure.formatters.html import HtmlFormatter
from daily_texts.infrastructure.formatters.json_formatter import JsonFormatter
from daily_texts.infrastructure.formatters.markdown import MarkdownFormatter
from daily_texts.infrastructure.formatters.plain_text import PlainTextFormatter
from daily_texts.infrastructure.http import create_http_client
from daily_texts.infrastructure.providers.dataset import DatasetProvider
from daily_texts.infrastructure.providers.moravian_html_sidebar import (
    MoravianHtmlSidebarProvider,
)
from daily_texts.infrastructure.publishers.null_publisher import NullPublisher
from daily_texts.infrastructure.publishers.static_site import StaticSitePublisher
from daily_texts.infrastructure.translators.fallback_translator import FallbackTranslator

_FORMATTERS: dict[FormatName, type] = {
    "markdown": MarkdownFormatter,
    "html": HtmlFormatter,
    "text": PlainTextFormatter,
    "json": JsonFormatter,
}

_PUBLISHERS: dict[str, type[Publisher]] = {
    "null": NullPublisher,
    "static_site": StaticSitePublisher,
}


@dataclass
class Container:
    settings: Settings
    http_client: httpx.AsyncClient
    provider: DailyTextProvider
    bible: BibleService
    translator: TextTranslator
    formatters: list[ContentFormatter]
    publishers: list[Publisher]
    use_case: FetchAndLocalizeDailyText

    async def aclose(self) -> None:
        await self.http_client.aclose()


def build_container(settings: Settings | None = None) -> Container:
    settings = settings or Settings()
    http_client = create_http_client(settings)
    provider = _build_provider(settings, http_client)
    bible = CachingBibleService(
        RoutingBibleService(
            FhlRcuvBibleService(http_client, settings),
            EsvBibleService(http_client, settings),
            KjvBibleService(http_client, settings),
            ApiBibleService(http_client, settings),
            OccbtBibleService(http_client, settings),
        ),
        settings.verse_cache_path,
        offline=settings.bible_offline,
        fallback_paths=tuple(settings.verse_cache_fallback_paths),
    )
    translator = _build_translator(settings)
    formatters = _build_formatters(settings)
    publishers = _build_publishers(settings)
    use_case = FetchAndLocalizeDailyText(
        provider=provider,
        bible=bible,
        translator=translator,
        formatters=formatters,
        publishers=publishers,
        output_dir=settings.output_dir,
        include_source_link=settings.include_source_link,
    )
    return Container(
        settings=settings,
        http_client=http_client,
        provider=provider,
        bible=bible,
        translator=translator,
        formatters=formatters,
        publishers=publishers,
        use_case=use_case,
    )


def _build_provider(settings: Settings, client: httpx.AsyncClient) -> DailyTextProvider:
    if settings.provider == "moravian_html":
        return MoravianHtmlSidebarProvider(client, settings)
    if settings.provider == "dataset":
        return DatasetProvider()
    raise ValueError(f"Unknown provider: {settings.provider}")


def _build_translator(_settings: Settings) -> TextTranslator:
    """Keep the original prayer text. Chinese already lives in the dataset."""
    return FallbackTranslator()


def _build_formatters(settings: Settings) -> list[ContentFormatter]:
    result: list[ContentFormatter] = []
    for name in settings.formats:
        cls: Any = _FORMATTERS.get(name)
        if cls is None:
            raise ValueError(f"Unknown format: {name}")
        result.append(cls())
    return result


def _build_publishers(settings: Settings) -> list[Publisher]:
    result: list[Publisher] = []
    for name in settings.publishers:
        cls = _PUBLISHERS.get(name)
        if cls is None:
            raise ValueError(f"Unknown publisher: {name}")
        if name == "static_site":
            result.append(
                StaticSitePublisher(
                    settings.site_dir,
                    include_source_link=settings.include_source_link,
                    earliest_date=settings.site_earliest_date,
                )
            )
        else:
            result.append(cls())
    if not result:
        result.append(NullPublisher())
    return result
