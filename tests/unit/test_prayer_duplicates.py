"""Duplicate prayers and source texts across assigned dates.

The site publishes one third text per day. The same source id, or the same
Chinese or English excerpt, may be used on only one date. Older years already
contain repeats; this check keeps them visible and refuses any new repeat on
2027-01-16 through 2027-01-31.
"""
from __future__ import annotations

import csv
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
THIRD = ROOT / "src" / "daily_texts" / "inputs" / "third_text"
DATASET = ROOT / "src" / "daily_texts" / "inputs" / "dataset"
WINDOW_START = date(2027, 1, 16)
WINDOW_END = date(2027, 1, 31)


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _norm(text: str) -> str:
    return " ".join((text or "").split())


def _dates(start: date, end: date) -> list[str]:
    days: list[str] = []
    cursor = start
    while cursor <= end:
        days.append(cursor.isoformat())
        cursor += timedelta(days=1)
    return days


def assigned_prayers() -> list[dict[str, str]]:
    """One record per paired date, with the source text that date publishes."""
    sources = {row["id"]: row for row in _rows(THIRD / "sources.csv")}
    assigned: list[dict[str, str]] = []
    for name in ("pairings_2026.csv", "pairings_2027_q1.csv"):
        for row in _rows(THIRD / name):
            source_id = (row.get("third_text_id") or "").strip()
            if not source_id:
                continue
            source = sources.get(source_id, {})
            assigned.append(
                {
                    "date": row["date"],
                    "third_text_id": source_id,
                    "text_zh": _norm(source.get("text_zh_excerpt", "")),
                    "text_en": _norm(source.get("text_en_excerpt", "")),
                }
            )
    return assigned


def duplicate_groups(rows: list[dict[str, str]] | None = None) -> dict[str, list[list[str]]]:
    """Dates that publish the same source id or the same prayer text.

    Empty English is ignored, because a missing excerpt is not a prayer.
    Each group is the sorted list of dates that share that text or id.
    """
    rows = assigned_prayers() if rows is None else rows
    buckets = {
        "id": defaultdict(list),
        "zh": defaultdict(list),
        "en": defaultdict(list),
    }
    for row in rows:
        buckets["id"][row["third_text_id"]].append(row["date"])
        if row["text_zh"]:
            buckets["zh"][row["text_zh"]].append(row["date"])
        if row["text_en"]:
            buckets["en"][row["text_en"]].append(row["date"])
    found: dict[str, list[list[str]]] = {}
    for kind, groups in buckets.items():
        found[kind] = [sorted(dates) for dates in groups.values() if len(set(dates)) > 1]
    return found


def _window() -> set[str]:
    return set(_dates(WINDOW_START, WINDOW_END))


def test_duplicate_check_finds_known_repeats_and_clears_the_new_window() -> None:
    groups = duplicate_groups()
    # 2027-01-09 used to repeat the 12/15 Ephrem prayer; it now has its own hymn.
    assert ["2026-12-15", "2027-01-09"] not in groups["id"]
    assert ["2026-12-15", "2027-01-09"] not in groups["zh"]
    window = _window()
    for kind, grouped in groups.items():
        for dates in grouped:
            overlap = window.intersection(dates)
            assert not overlap, (kind, dates)


def test_january_16_through_31_use_distinct_public_domain_sources() -> None:
    sources = {row["id"]: row for row in _rows(THIRD / "sources.csv")}
    pairings = {row["date"]: row for row in _rows(THIRD / "pairings_2027_q1.csv")}
    days = {row["date"]: row for row in _rows(DATASET / "days_2027.csv")}
    review = {row["date"]: row for row in _rows(THIRD / "review_en.csv")}
    seen_ids: set[str] = set()
    seen_zh: set[str] = set()
    seen_en: set[str] = set()
    for day in _dates(WINDOW_START, WINDOW_END):
        pairing = pairings[day]
        source_id = pairing["third_text_id"]
        assert source_id not in seen_ids
        seen_ids.add(source_id)
        assert not source_id.startswith("q1-")
        assert days[day]["third_text_id"] == source_id
        assert days[day]["ot_ref"] == pairing["ot_ref"]
        assert days[day]["nt_ref"] == pairing["nt_ref"]
        source = sources[source_id]
        assert source["author"].strip() not in {"", "—", "-"}
        assert "自編" not in source["license"]
        assert "公有領域" in source["en_license"]
        zh = _norm(source["text_zh_excerpt"])
        en = _norm(source["text_en_excerpt"])
        assert zh and en
        assert zh not in seen_zh
        assert en not in seen_en
        seen_zh.add(zh)
        seen_en.add(en)
        approved = review[day]
        assert approved["status"] == "approved"
        assert approved["kind"] == "primary"
        assert approved["third_text_id"] == source_id
        assert _norm(approved["prayer_en"]) == en
        assert _norm(approved["prayer_zh"]) == zh
        assert approved["citation_en"] != "Adapted prayer"
