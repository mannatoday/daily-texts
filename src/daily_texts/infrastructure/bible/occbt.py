"""Traditional Biblica Open Chinese Contemporary Bible (OCCBT, 2023).

The text is Biblica® Open Chinese Contemporary Bible™ (Traditional Script),
copyright © 1979, 2005, 2007, 2012, 2023 Biblica, Inc., licensed under
CC BY-SA 4.0. This module reads the unmodified Traditional USFM zip that
eBible.org publishes (cmncbt), which includes Biblica's copyright page.
No API key is required. Publish stays offline and uses the verse cache.
"""

from __future__ import annotations

import asyncio
import io
import logging
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

import httpx

from daily_texts.domain.exceptions import BibleLookupError
from daily_texts.infrastructure.bible.english import passage_ids, split_comma_references
from daily_texts.infrastructure.config import Settings
from daily_texts.infrastructure.http import request_with_retries

logger = logging.getLogger(__name__)

# eBible redistributes the Traditional edition. open.bible lists the same work
# (script Hant, CC-BY-SA) but blocks keyless downloads from this environment.
DEFAULT_USFM_URL = "https://ebible.org/Scriptures/cmncbt_usfm.zip"

_BOOK_ID = re.compile(r"\\id\s+([A-Z0-9]+)")
_CHAPTER = re.compile(r"\\c\s+(\d+)\b")
_VERSE = re.compile(r"\\v\s+(\d+)(?:-(\d+))?\s*")
# `\f` opens a footnote; `\fr` / `\ft` / `\fq` must not.
_FOOTNOTE = re.compile(r"\\f(?![A-Za-z])\s*.*?\\f\*", re.DOTALL)
_HEADING_LINE = re.compile(r"\\(?:s\d+|ms\d+|r|d|cl|mr|sr|qa)\b[^\n]*")
_CHAR_OPEN = re.compile(r"\\(?:\+)?(?:pn|qs|add|nd|wj|bk|tl|it|bd|em|sc|w)\s+")
_CHAR_CLOSE = re.compile(r"\\(?:\+)?(?:pn|qs|add|nd|wj|bk|tl|it|bd|em|sc|w)\*")
_SPEAKER = re.compile(r"\\sp\s+")
# Longer markers first so `\pr` is not consumed as `\p` plus a leftover "r".
_STRUCTURAL = re.compile(
    r"\\(?:pr|pm|po|pc|pi\d*|qr|qc|q\d+|li\d+|nb|mi|m|b|p)\s*"
)
_LEFTOVER = re.compile(r"\\[A-Za-z0-9]+\*?")
# A speaker label with only paragraph markers after it introduces the next verse.
_TRAILING_SPEAKER = re.compile(
    r"\\sp\s+([^\n]+?)\s*(?:\\(?:q\d+|b|p|m|li\d+)\s*)*\Z"
)


@dataclass(frozen=True)
class _Span:
    start: int
    end: int
    text: str


class OccbtIndex:
    """Verse index keyed by USFM book id, chapter, and verse."""

    def __init__(self) -> None:
        self._verses: dict[str, dict[int, dict[int, _Span]]] = {}
        self.books: set[str] = set()

    def add(self, book: str, chapter: int, start: int, end: int, text: str) -> None:
        span = _Span(start, end, text)
        chapter_map = self._verses.setdefault(book, {}).setdefault(chapter, {})
        for number in range(start, end + 1):
            chapter_map[number] = span
        self.books.add(book)

    def lookup(self, reference: str) -> str:
        texts, _notes = self._collect(reference)
        joined = " ".join(part for part in texts if part)
        if not joined:
            raise BibleLookupError(f"OCCBT has no text for {reference}")
        return joined

    def merged_notes(self, reference: str) -> list[str]:
        """References whose OCCBT verse is published as a wider combined span."""
        _texts, notes = self._collect(reference)
        return notes

    def _collect(self, reference: str) -> tuple[list[str], list[str]]:
        texts: list[str] = []
        notes: list[str] = []
        for part in split_comma_references(reference):
            for passage_id in passage_ids(part):
                text, note = self._one_id(passage_id)
                texts.append(text)
                if note:
                    notes.append(f"{reference} uses combined {note}")
        return texts, notes

    def _one_id(self, passage_id: str) -> tuple[str, str]:
        if "-" in passage_id:
            left, right = passage_id.split("-", 1)
            book, start_chapter, start_verse = _parse_vid(left)
            book2, end_chapter, end_verse = _parse_vid(right)
            if book != book2:
                raise BibleLookupError(f"OCCBT cannot span books: {passage_id}")
            if start_chapter == end_chapter:
                return self._range_text(book, start_chapter, start_verse, end_verse)
            parts: list[str] = []
            notes: list[str] = []
            ranges = [(start_chapter, start_verse, self._max_verse(book, start_chapter))]
            ranges.extend(
                (chapter, 1, self._max_verse(book, chapter))
                for chapter in range(start_chapter + 1, end_chapter)
            )
            ranges.append((end_chapter, 1, end_verse))
            for chapter, first, last in ranges:
                text, note = self._range_text(book, chapter, first, last)
                parts.append(text)
                if note:
                    notes.append(note)
            return " ".join(parts), "; ".join(notes)
        book, chapter, verse = _parse_vid(passage_id)
        return self._range_text(book, chapter, verse, verse)

    def _max_verse(self, book: str, chapter: int) -> int:
        chapter_map = self._verses.get(book, {}).get(chapter)
        if not chapter_map:
            raise BibleLookupError(f"OCCBT has no {book} {chapter}")
        return max(chapter_map)

    def _range_text(
        self, book: str, chapter: int, start: int, end: int
    ) -> tuple[str, str]:
        chapter_map = self._verses.get(book, {}).get(chapter)
        if not chapter_map:
            raise BibleLookupError(f"OCCBT has no {book} {chapter}")
        parts: list[str] = []
        seen: set[tuple[int, int]] = set()
        missing: list[int] = []
        wider: list[str] = []
        for number in range(start, end + 1):
            span = chapter_map.get(number)
            if span is None:
                missing.append(number)
                continue
            key = (span.start, span.end)
            if key in seen:
                continue
            seen.add(key)
            parts.append(span.text)
            if span.start < start or span.end > end:
                wider.append(f"{book} {chapter}:{span.start}-{span.end}")
        if missing or not parts:
            gap = ",".join(str(number) for number in missing) or f"{start}-{end}"
            raise BibleLookupError(f"OCCBT missing {book} {chapter}:{gap}")
        return " ".join(parts), ", ".join(wider)


def index_from_usfm(text: str, into: OccbtIndex | None = None) -> OccbtIndex:
    """Parse one USFM book into an index."""
    index = into if into is not None else OccbtIndex()
    cleaned = _FOOTNOTE.sub("", text)
    id_match = _BOOK_ID.search(cleaned)
    if id_match is None:
        raise BibleLookupError("USFM file has no \\id")
    book = id_match.group(1)
    pieces = _CHAPTER.split(cleaned)
    iterator = iter(pieces[1:])
    for chapter_s, body in zip(iterator, iterator, strict=False):
        chapter = int(chapter_s)
        pending_speaker = ""
        verses = list(_VERSE.finditer(body))
        parsed: list[tuple[int, int, str]] = []
        for index_in_chapter, match in enumerate(verses):
            start = int(match.group(1))
            end = int(match.group(2) or start)
            if end < start:
                end = start
            if index_in_chapter + 1 < len(verses):
                nxt = verses[index_in_chapter + 1].start()
            else:
                nxt = len(body)
            chunk = body[match.end() : nxt]
            trailing, chunk = _peel_trailing_speaker(chunk)
            verse_text = _plain(chunk)
            if pending_speaker:
                verse_text = f"{pending_speaker}{verse_text}".strip()
            pending_speaker = trailing
            if verse_text:
                parsed.append((start, end, verse_text))
        if pending_speaker and parsed:
            start, end, verse_text = parsed[-1]
            parsed[-1] = (start, end, f"{verse_text}{pending_speaker}")
        for start, end, verse_text in parsed:
            index.add(book, chapter, start, end, verse_text)
    return index


def index_from_zip(data: bytes) -> OccbtIndex:
    """Parse every USFM book in an eBible cmncbt zip."""
    index = OccbtIndex()
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise BibleLookupError(f"OCCBT USFM zip is not a zip file: {exc}") from exc
    with archive:
        all_names = archive.namelist()
        names = [name for name in all_names if name.lower().endswith(".usfm")]
        if not names:
            raise BibleLookupError("OCCBT USFM zip contains no USFM books")
        for name in names:
            text = archive.read(name).decode("utf-8-sig")
            index_from_usfm(text, index)
    # The eBible edition zip includes copr.htm and all 66 books. A smaller
    # fixture zip used in tests does not, so the check stays on that package.
    if any(name.endswith("copr.htm") for name in all_names) and len(index.books) < 66:
        raise BibleLookupError(
            f"OCCBT USFM zip has {len(index.books)} books; expected 66"
        )
    return index


def _peel_trailing_speaker(chunk: str) -> tuple[str, str]:
    match = _TRAILING_SPEAKER.search(chunk)
    if match is None:
        return "", chunk
    return match.group(1).strip(), chunk[: match.start()]


def _plain(chunk: str) -> str:
    chunk = _HEADING_LINE.sub("", chunk)
    chunk = _CHAR_OPEN.sub("", chunk)
    chunk = _CHAR_CLOSE.sub("", chunk)
    chunk = _SPEAKER.sub("", chunk)
    chunk = _STRUCTURAL.sub("", chunk)
    chunk = _LEFTOVER.sub("", chunk)
    chunk = chunk.replace("\u00a0", " ")
    return re.sub(r"\s+", " ", chunk).strip()


def _parse_vid(passage_id: str) -> tuple[str, int, int]:
    book, chapter, verse = passage_id.split(".")
    return book, int(chapter), int(verse)


class OccbtBibleService:
    """Lookup OCCBT from the Traditional USFM zip. No API key."""

    def __init__(self, client: httpx.AsyncClient, settings: Settings) -> None:
        self._client = client
        self._settings = settings
        self._index: OccbtIndex | None = None
        self._lock = asyncio.Lock()

    async def lookup(self, reference: str, *, version: str = "occbt") -> str:
        if version.lower() != "occbt":
            raise BibleLookupError(f"OCCBT service does not serve {version}")
        index = await self._ensure_index()
        return index.lookup(reference)

    async def _ensure_index(self) -> OccbtIndex:
        if self._index is not None:
            return self._index
        async with self._lock:
            if self._index is None:
                path = (self._settings.occbt_usfm_path or "").strip()
                data = Path(path).read_bytes() if path else await self._download()
                self._index = index_from_zip(data)
                logger.info("Loaded OCCBT USFM (%d books)", len(self._index.books))
            return self._index

    async def _download(self) -> bytes:
        url = (self._settings.occbt_usfm_url or DEFAULT_USFM_URL).strip()
        try:
            response = await request_with_retries(
                self._client,
                "GET",
                url,
                max_retries=self._settings.http_max_retries,
                backoff_seconds=self._settings.http_retry_backoff_seconds,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise BibleLookupError(f"OCCBT USFM download failed: {exc}") from exc
        if not response.content:
            raise BibleLookupError("OCCBT USFM download was empty")
        return response.content
