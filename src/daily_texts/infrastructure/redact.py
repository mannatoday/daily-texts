from __future__ import annotations

import re

# Credential-shaped fragments that must never reach a public page or log line.
_URL_RE = re.compile(r"https?://[^\s\"'<>]+", re.IGNORECASE)
_QUERY_RE = re.compile(r"\?[^\s\"'<>]*")
_KEY_ASSIGN_RE = re.compile(r"(?i)\b(?:api[_-]?key|key)\s*=\s*[^\s&\"'<>;,]+")
_API_KEY_WORD_RE = re.compile(r"(?i)\bapi[_-]?key\b")
_BEARER_RE = re.compile(r"(?i)\bBearer\s+\S+")
_SK_RE = re.compile(r"\bsk-[A-Za-z0-9_\-]+")
_AIZA_RE = re.compile(r"\bAIza[0-9A-Za-z_\-]+")
_SHORT_TOKEN_RE = re.compile(r"^[A-Za-z0-9_]{1,40}$")
_SPACE_RE = re.compile(r"[ \t]{2,}")

_PUBLIC_FIELDS = (
    "provider",
    "status",
    "chain",
    "skipped",
    "failed",
    "source_chars",
    "result_chars",
    "kept_english",
)


def redact_secrets(text: str) -> str:
    """Strip URLs and query strings, and redact credential-shaped tokens."""
    if not text:
        return text
    cleaned = _KEY_ASSIGN_RE.sub("[redacted]", text)
    cleaned = _API_KEY_WORD_RE.sub("[redacted]", cleaned)
    cleaned = _BEARER_RE.sub("[redacted]", cleaned)
    cleaned = _SK_RE.sub("[redacted]", cleaned)
    cleaned = _AIZA_RE.sub("[redacted]", cleaned)
    cleaned = _URL_RE.sub("", cleaned)
    cleaned = _QUERY_RE.sub("", cleaned)
    cleaned = _SPACE_RE.sub(" ", cleaned)
    return cleaned.strip()


def public_translation_report(report: dict) -> dict:
    """Translation metadata safe to embed in a public page.

    Failure entries keep the provider name and a short status. Raw exception
    text is omitted, and any leftover string is passed through ``redact_secrets``.
    """
    public: dict = {}
    for key in _PUBLIC_FIELDS:
        if key not in report:
            continue
        value = report[key]
        if key == "failed":
            if isinstance(value, list):
                public["failed"] = [
                    _public_failure(item) for item in value if isinstance(item, dict)
                ]
            continue
        if key == "status":
            public["status"] = _public_status(value)
            continue
        if key == "provider":
            public["provider"] = _public_name(value)
            continue
        if key in {"chain", "skipped"}:
            public[key] = _public_names(value)
            continue
        public[key] = value
    return public


def _public_failure(item: dict) -> dict:
    name = _public_name(item.get("name") or item.get("provider")) or "unknown"
    return {"name": name, "status": _public_status(item.get("status"), default="failed")}


def _public_status(value: object, default: str = "failed") -> str:
    if isinstance(value, str) and _SHORT_TOKEN_RE.fullmatch(value):
        return value
    return default


def _public_name(value: object) -> str | None:
    if value is None:
        return None
    text = redact_secrets(str(value)).strip()
    if _SHORT_TOKEN_RE.fullmatch(text):
        return text
    return "unknown"


def _public_names(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    names: list[str] = []
    for item in value:
        if not isinstance(item, str):
            continue
        text = redact_secrets(item).strip()
        if _SHORT_TOKEN_RE.fullmatch(text):
            names.append(text)
    return names
