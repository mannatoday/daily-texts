from __future__ import annotations

"""Re-export the prayer fallback used when a day has no Chinese text."""

from daily_texts.infrastructure.translators.fallback_translator import (
    FallbackTranslator,
    NoopTranslator,
)

__all__ = [
    "FallbackTranslator",
    "NoopTranslator",
]
