from __future__ import annotations

import logging

import pytest

from daily_texts.composition.container import _build_translator_chain
from daily_texts.infrastructure.config import Settings
from daily_texts.infrastructure.translators.fallback_translator import FallbackTranslator


def test_translators_ignore_removed_google(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        settings = Settings(translators="local,google,fallback")

    assert settings.translators == ["local", "fallback"]
    assert "google" in caplog.text.lower()
    assert "no longer used" in caplog.text


def test_translator_google_falls_back_to_composite(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        settings = Settings(translator="google", translators="fallback")

    assert settings.translator == "composite"
    assert "google" in caplog.text.lower()


def test_chain_skips_google_instead_of_crashing(caplog: pytest.LogCaptureFixture) -> None:
    settings = Settings(translators="fallback")
    settings.translators = ["google", "fallback"]

    with caplog.at_level(logging.WARNING):
        chain = _build_translator_chain(settings)

    assert [type(item) for item in chain] == [FallbackTranslator]
    assert "google" in caplog.text.lower()


def test_unknown_translator_still_errors() -> None:
    settings = Settings(translators="fallback")
    settings.translators = ["not-a-translator"]

    with pytest.raises(ValueError, match="Unknown translator"):
        _build_translator_chain(settings)
