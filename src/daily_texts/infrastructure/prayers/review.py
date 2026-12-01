"""The English-prayer review table.

The site reads this file. A row is published only when ``status`` is
``approved``. ``approved`` and ``rejected`` are never rewritten by the drafter.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

EN_SOURCE_FIELDS = (
    "text_en_excerpt",
    "en_work",
    "en_author",
    "en_translator",
    "en_source_ref",
    "en_license",
)

REVIEW_FIELDS = (
    "date",
    "ot_ref",
    "nt_ref",
    "third_text_id",
    "prayer_zh",
    "kind",
    "prayer_en",
    "citation_en",
    "status",
    "reviewer_note",
    "drafted_at",
)

HYMN_GENRES = frozenset({"hymn_current", "hymn_historic"})
LOCKED_STATUSES = frozenset({"approved", "rejected"})

_NAME = re.compile(r"\b[A-Z][a-z]{2,}\b")
_WORDS = re.compile(r"[A-Za-z']+")
# Words a prayer may capitalize without naming a human author.
_ALLOWED_CAPS = frozenset(
    {
        "God",
        "Lord",
        "Jesus",
        "Christ",
        "Father",
        "Spirit",
        "Holy",
        "Ghost",
        "Amen",
        "Thee",
        "Thou",
        "Thy",
        "Thine",
        "Savior",
        "Saviour",
        "King",
        "Master",
        "Word",
        "Son",
        "Lamb",
        "Shepherd",
        "Creator",
        "Almighty",
        "Heavenly",
        "Blessed",
        "O",
    }
)
_ATTRIBUTION = re.compile(
    r"\b(after|adapted from|in the style of)\b",
    re.IGNORECASE,
)


def load_rows(path: Path) -> dict[str, dict[str, str]]:
    if not path.is_file():
        return {}
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    indexed: dict[str, dict[str, str]] = {}
    for row in rows:
        key = (row.get("date") or "").strip()
        if key:
            indexed[key] = {field: row.get(field, "") or "" for field in REVIEW_FIELDS}
    return indexed


def save_rows(path: Path, rows: dict[str, dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(REVIEW_FIELDS), lineterminator="\n")
        writer.writeheader()
        for key in sorted(rows):
            row = {field: rows[key].get(field, "") or "" for field in REVIEW_FIELDS}
            row["date"] = key
            writer.writerow(row)


def review_flags(text: str, others: list[str]) -> str:
    """Notes for the reviewer. They do not block saving a draft."""
    notes: list[str] = []
    lines = [line for line in text.splitlines() if line.strip()]
    # A one-line prayer is fine. More than four lines is over the limit.
    if len(lines) > 4:
        notes.append(f"length: {len(lines)} lines")
    words = text.split()
    if len(words) > 80:
        notes.append(f"length: {len(words)} words")
    names = _interior_names(text)
    if names:
        notes.append("name: " + ", ".join(names))
    if _ATTRIBUTION.search(text):
        notes.append("attribution phrase")
    window = _word_window(text)
    if window:
        for other in others:
            if window & _word_window(other):
                notes.append("repeats another English prayer")
                break
    return "; ".join(notes)


def _interior_names(text: str) -> list[str]:
    """Capitalized words that are not starting a sentence.

    A prayer may open a line with “Keep” or “Wash”. A name in the middle,
    such as “after Francis”, is what the reviewer needs to see.
    """
    found: set[str] = set()
    for match in _NAME.finditer(text):
        word = match.group(0)
        if word in _ALLOWED_CAPS:
            continue
        before = text[: match.start()].rstrip()
        if not before or before[-1] in ".!?\n":
            continue
        found.add(word)
    return sorted(found)


def _word_window(text: str, size: int = 8) -> set[str]:
    words = [word.lower() for word in _WORDS.findall(text)]
    if len(words) < size:
        return set()
    return {" ".join(words[index : index + size]) for index in range(len(words) - size + 1)}
