"""Batch-draft English prayers. Never called from the daily publish path."""
from __future__ import annotations

import csv
import json
import logging
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from daily_texts.domain.exceptions import TranslationError
from daily_texts.infrastructure.prayers.citation import ADAPTED_CITATION, english_citation
from daily_texts.infrastructure.prayers.model import PrayerModel
from daily_texts.infrastructure.prayers.prompt import user_prompt
from daily_texts.infrastructure.prayers.review import (
    LOCKED_STATUSES,
    REVIEW_FIELDS,
    load_rows,
    review_flags,
    save_rows,
)

logger = logging.getLogger(__name__)

_PACKAGE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DAYS = _PACKAGE_ROOT / "inputs" / "dataset" / "days_2026_q4.csv"
DEFAULT_SOURCES = _PACKAGE_ROOT / "inputs" / "third_text" / "sources.csv"
DEFAULT_PAIRINGS = _PACKAGE_ROOT / "inputs" / "third_text" / "pairings_2026.csv"
DEFAULT_REVIEW = _PACKAGE_ROOT / "inputs" / "third_text" / "review_en.csv"
DEFAULT_CACHE = _PACKAGE_ROOT / "inputs" / "dataset" / "verse_cache_2026.json"

# Notes the reviewer should see before approving a primary text.
_PRIMARY_NOTES = {
    "tx-wordofgod-lantern": (
        "The Chinese joins the opening of stanza 2 to the close of stanza 3. "
        "The English quotes both stanzas in full."
    ),
    "tx-crown": (
        "This stanza is Godfrey Thring's. The Chinese page names Matthew Bridges for the hymn."
    ),
    "tx-fathersworld": "The Chinese second half renders this same stanza more freely.",
    "tx-foundation-rest": "Hymnals number this stanza differently. The text is Stone's.",
    "tx-silentnight": "Young's English is this same stanza. It does not keep the German 'curly hair,' which the Chinese does.",
    "tx-ocome-faithful": "Oakeley's English of the same Latin stanza.",
    "hh-zinzendorf": "John Wesley's second stanza of the hymn.",
    "dc-teresa-patience": "Longfellow's closing lines, the same portion as the Chinese.",
    "dc-julian": "Warrack's sentence from chapter 27.",
}

_FENCE = re.compile(r"^```[a-z]*\n?|\n?```$", re.IGNORECASE)
_LABEL = re.compile(r"^(adapted prayer|prayer)\s*[:.\-—]\s*", re.IGNORECASE)


class DraftReport:
    def __init__(self) -> None:
        self.written: list[str] = []
        self.skipped: list[str] = []
        self.failed: list[tuple[str, str]] = []


async def draft_en_prayers(
    *,
    start: date,
    end: date,
    days_path: Path = DEFAULT_DAYS,
    sources_path: Path = DEFAULT_SOURCES,
    pairings_path: Path = DEFAULT_PAIRINGS,
    review_path: Path = DEFAULT_REVIEW,
    cache_path: Path = DEFAULT_CACHE,
    model: PrayerModel | None = None,
    redraft: bool = False,
) -> DraftReport:
    """Fill ``review_en.csv`` for each dataset day in the range.

    A source with ``text_en_excerpt`` becomes a primary row. Any other day is
    drafted by the model and marked adapted. Rows already ``approved`` or
    ``rejected`` are left as they are. ``redraft`` rewrites ``draft`` rows only.
    """
    days = _read_indexed(days_path, "date")
    sources = _read_indexed(sources_path, "id")
    pairings = _read_indexed(pairings_path, "date") if pairings_path.is_file() else {}
    kjv = _kjv_texts(cache_path)
    review = load_rows(review_path)
    drafter = model or PrayerModel()
    report = DraftReport()
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")

    for day in _dates(start, end):
        key = day.isoformat()
        day_row = days.get(key)
        if day_row is None:
            continue
        existing = review.get(key)
        status = (existing or {}).get("status", "").strip()
        if status in LOCKED_STATUSES:
            report.skipped.append(key)
            continue
        if status == "draft" and not redraft and (existing or {}).get("prayer_en", "").strip():
            report.skipped.append(key)
            continue

        source_id = (day_row.get("third_text_id") or "").strip()
        source = sources.get(source_id, {})
        excerpt = (source.get("text_en_excerpt") or "").strip()
        prayer_zh = (source.get("text_zh_excerpt") or "").strip()
        if excerpt:
            row = _primary_row(key, day_row, source_id, source, prayer_zh, now)
        else:
            try:
                drafted = await _draft_one(
                    drafter,
                    day_row=day_row,
                    prayer_zh=prayer_zh,
                    match_keyword=(pairings.get(key) or {}).get("match_keyword", ""),
                    kjv=kjv,
                )
            except TranslationError as exc:
                logger.warning("Draft failed for %s: %s", key, exc)
                report.failed.append((key, str(exc)))
                continue
            others = [
                item.get("prayer_en", "")
                for item_key, item in review.items()
                if item_key != key and item.get("prayer_en", "").strip()
            ]
            row = {field: "" for field in REVIEW_FIELDS}
            row.update(
                {
                    "date": key,
                    "ot_ref": day_row.get("ot_ref", ""),
                    "nt_ref": day_row.get("nt_ref", ""),
                    "third_text_id": source_id,
                    "prayer_zh": prayer_zh,
                    "kind": "adapted",
                    "prayer_en": drafted,
                    "citation_en": ADAPTED_CITATION,
                    "status": "draft",
                    "reviewer_note": review_flags(drafted, others),
                    "drafted_at": now,
                }
            )
        review[key] = row
        report.written.append(key)

    save_rows(review_path, review)
    return report


def _primary_row(
    key: str,
    day_row: dict[str, str],
    source_id: str,
    source: dict[str, str],
    prayer_zh: str,
    now: str,
) -> dict[str, str]:
    note = "Primary public-domain text from sources.csv. Check the wording and the credit, then set status to approved."
    extra = _PRIMARY_NOTES.get(source_id, "")
    if extra:
        note = f"{note} {extra}"
    row = {field: "" for field in REVIEW_FIELDS}
    row.update(
        {
            "date": key,
            "ot_ref": day_row.get("ot_ref", ""),
            "nt_ref": day_row.get("nt_ref", ""),
            "third_text_id": source_id,
            "prayer_zh": prayer_zh,
            "kind": "primary",
            "prayer_en": (source.get("text_en_excerpt") or "").strip(),
            "citation_en": english_citation(
                author=source.get("en_author", ""),
                work=source.get("en_work", ""),
                translator=source.get("en_translator", ""),
            ),
            "status": "draft",
            "reviewer_note": note,
            "drafted_at": now,
        }
    )
    return row


async def _draft_one(
    model: PrayerModel,
    *,
    day_row: dict[str, str],
    prayer_zh: str,
    match_keyword: str,
    kjv: dict[str, str],
) -> str:
    ot_ref = (day_row.get("ot_ref") or "").strip()
    nt_ref = (day_row.get("nt_ref") or "").strip()
    raw = await model.complete(
        user_prompt(
            ot_ref=ot_ref,
            ot_kjv=kjv.get(ot_ref, ""),
            nt_ref=nt_ref,
            nt_kjv=kjv.get(nt_ref, ""),
            match_keyword=match_keyword,
            prayer_zh=prayer_zh,
        )
    )
    return _clean_draft(raw)


def _clean_draft(text: str) -> str:
    cleaned = text.strip()
    cleaned = _FENCE.sub("", cleaned).strip()
    if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in {'"', "“", "”"}:
        cleaned = cleaned[1:-1].strip()
    cleaned = _LABEL.sub("", cleaned).strip()
    return cleaned


def _dates(start: date, end: date):
    day = start
    while day <= end:
        yield day
        day += timedelta(days=1)


def _read_indexed(path: Path, key: str) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    indexed: dict[str, dict[str, str]] = {}
    for row in rows:
        row_key = (row.get(key) or "").strip()
        if row_key:
            indexed[row_key] = row
    return indexed


def _kjv_texts(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    block = payload.get("kjv") if isinstance(payload, dict) else None
    if not isinstance(block, dict):
        return {}
    texts: dict[str, str] = {}
    for reference, entry in block.items():
        if isinstance(entry, dict):
            texts[reference] = str(entry.get("text") or "")
        elif isinstance(entry, str):
            texts[reference] = entry
    return texts
