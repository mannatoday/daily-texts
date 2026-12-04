from __future__ import annotations

import json
from datetime import date

from daily_texts.domain.models import LocalizedDailyText, LocalizedWatchword
from daily_texts.infrastructure.formatters.day_payload import day_payload
from daily_texts.infrastructure.redact import public_translation_report, redact_secrets

_LEAKED = (
    "Client error '403 Forbidden' for url "
    "'https://translation.googleapis.com/language/translate/v2?key=AIzaSySECRETKEY123456789' "
    "api_key=sk-proj-abcDEF123456 Bearer super-secret-token"
)


def test_redact_secrets_strips_urls_query_strings_and_credentials() -> None:
    cleaned = redact_secrets(_LEAKED)

    assert "403 Forbidden" in cleaned
    assert "https://" not in cleaned
    assert "translation.googleapis.com" not in cleaned
    assert "key=" not in cleaned
    assert "AIza" not in cleaned
    assert "sk-" not in cleaned
    assert "api_key" not in cleaned
    assert "abcDEF123456" not in cleaned
    assert "super-secret-token" not in cleaned
    assert "?" not in cleaned


def test_redact_secrets_leaves_ordinary_text() -> None:
    assert redact_secrets("quota exceeded") == "quota exceeded"
    assert redact_secrets("") == ""


def test_public_report_keeps_name_and_status_only() -> None:
    public = public_translation_report(
        {
            "provider": "fallback",
            "status": "fallback_english",
            "failed": [{"name": "openai", "error": _LEAKED}],
            "error": _LEAKED,
            "kept_english": True,
            "source_chars": 12,
            "result_chars": 12,
        }
    )

    assert public["failed"] == [{"name": "openai", "status": "failed"}]
    assert "error" not in public
    blob = json.dumps(public)
    assert "AIza" not in blob
    assert "sk-" not in blob
    assert "https://" not in blob
    assert "key=" not in blob


def test_day_payload_does_not_embed_translator_secrets() -> None:
    content = LocalizedDailyText(
        date=date(2026, 11, 15),
        date_display="Sunday, November 15, 2026",
        ot=LocalizedWatchword(
            reference="Psalm 23:1",
            reference_zh="詩篇 23:1",
            text_en="The Lord is my shepherd.",
            text_zh="耶和華是我的牧者。",
        ),
        nt=LocalizedWatchword(
            reference="John 10:11",
            reference_zh="約翰福音 10:11",
            text_en="I am the good shepherd.",
            text_zh="我是好牧人。",
        ),
        prayer_en="Amen.",
        prayer_zh="阿們。",
        source_url="https://example.com",
        metadata={
            "translation": {
                "provider": "fallback",
                "status": "fallback_english",
                "failed": [{"name": "openai", "error": _LEAKED, "status": _LEAKED}],
                "error": _LEAKED,
                "kept_english": True,
            }
        },
    )

    payload = day_payload(content)
    blob = json.dumps(payload)
    assert payload["translation"]["failed"] == [{"name": "openai", "status": "failed"}]
    assert "error" not in payload["translation"]
    assert "AIza" not in blob
    assert "sk-" not in blob
    assert "googleapis" not in blob
    assert "key=" not in blob
    assert "super-secret-token" not in blob
    assert "Bearer" not in blob
