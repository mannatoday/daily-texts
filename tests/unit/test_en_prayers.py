from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

import pytest

from daily_texts.application.use_cases.draft_en_prayers import draft_en_prayers
from daily_texts.domain.models import LocalizedDailyText, LocalizedWatchword
from daily_texts.infrastructure.formatters.html import HtmlFormatter
from daily_texts.infrastructure.prayers.citation import english_citation
from daily_texts.infrastructure.prayers.model import PrayerModel
from daily_texts.infrastructure.providers.dataset import DatasetProvider


def test_english_citation_with_and_without_a_translator() -> None:
    assert (
        english_citation(
            author="Martin Rinkart (1586–1649)",
            work="Now Thank We All Our God",
            translator="Catherine Winkworth",
        )
        == 'Martin Rinkart, "Now Thank We All Our God," tr. Catherine Winkworth'
    )
    assert (
        english_citation(author="Fanny J. Crosby", work="Blessed Assurance", translator="—")
        == 'Fanny J. Crosby, "Blessed Assurance"'
    )
    assert english_citation(author="—", work="The Lord's Prayer") == '"The Lord\'s Prayer"'


def _watchword(reference: str) -> LocalizedWatchword:
    return LocalizedWatchword(
        reference=reference,
        reference_zh=reference,
        text_en="Verse.",
        text_zh="經文。",
        translations={"NIV": "Verse."},
    )


def _content(**metadata: str) -> LocalizedDailyText:
    return LocalizedDailyText(
        date=date(2026, 12, 2),
        date_display="Wednesday, December 2, 2026",
        ot=_watchword("Isaiah 55:3"),
        nt=_watchword("Hebrews 2:1"),
        prayer_en="中文禱文。",
        prayer_zh="中文禱文。",
        source_url="dataset://test",
        metadata=dict(metadata),
    )


def test_english_page_shows_a_prayer_only_when_one_is_approved() -> None:
    hidden = HtmlFormatter().format(
        _content(),
        include_source_link=False,
        stylesheet_href="styles.css",
        lang="en",
    )
    assert 'class="prayer"' not in hidden.content

    shown = HtmlFormatter().format(
        _content(
            prayer_en_text="Keep us in your grace.",
            prayer_en_citation="Adapted prayer",
            prayer_en_kind="adapted",
            prayer_en_media_url="https://example.com/hymn",
        ),
        include_source_link=False,
        stylesheet_href="styles.css",
        lang="en",
    )
    assert "<h2>Prayer</h2>" in shown.content
    assert "Keep us in your grace." in shown.content
    assert "Adapted prayer" in shown.content
    # An adapted prayer does not grow a hymn listen link.
    assert "prayer-listen" not in shown.content
    assert '"prayer_en":"Keep us in your grace."' in shown.content

    primary = HtmlFormatter().format(
        _content(
            prayer_en_text="All shall be well.",
            prayer_en_citation='Julian, "Revelations"',
            prayer_en_kind="primary",
            prayer_en_media_url="https://example.com/hymn",
        ),
        include_source_link=False,
        stylesheet_href="styles.css",
        lang="en",
    )
    assert 'aria-label="Listen to this hymn on YouTube"' in primary.content

    chinese = HtmlFormatter().format(
        _content(prayer_en_text="Keep us in your grace."),
        include_source_link=False,
        stylesheet_href="styles.css",
        lang="zh",
    )
    assert '<p class="prayer">中文禱文。</p>' in chinese.content
    assert '<p class="prayer">Keep us in your grace.</p>' not in chinese.content


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _provider_files(tmp_path: Path, *, review_rows: list[dict[str, str]]) -> DatasetProvider:
    tmp_path.mkdir(parents=True, exist_ok=True)
    days = tmp_path / "days.csv"
    sources = tmp_path / "sources.csv"
    lectionary = tmp_path / "lectionary.csv"
    review = tmp_path / "review_en.csv"
    _write_csv(
        days,
        [
            {
                "date": "2026-12-04",
                "weekday": "Friday",
                "track": "weekday",
                "church_day": "",
                "ot_ref": "Psalm 107:10",
                "nt_ref": "Luke 1:79",
                "third_text_id": "tx-light",
                "plan_year": "2026",
            }
        ],
    )
    _write_csv(
        sources,
        [
            {
                "id": "tx-light",
                "genre": "hymn_historic",
                "work": "坐在黑暗中的百姓",
                "author": "John Morison",
                "text_zh_excerpt": "那坐在黑暗中的百姓。",
                "text_en_excerpt": "The people that in darkness sat a glorious light have seen.",
                "en_work": "The People That in Darkness Sat",
                "en_author": "John Morison",
                "en_translator": "",
                "media_url": "https://example.com/listen",
            }
        ],
    )
    _write_csv(lectionary, [{"date": "2026-12-04", "psalm": "", "ot_reading": "", "epistle": "", "nt_reading": ""}])
    _write_csv(review, review_rows)
    return DatasetProvider(days, sources, lectionary, review)


@pytest.mark.asyncio
async def test_provider_publishes_only_approved_english(tmp_path: Path) -> None:
    base = {
        "date": "2026-12-04",
        "ot_ref": "Psalm 107:10",
        "nt_ref": "Luke 1:79",
        "third_text_id": "tx-light",
        "prayer_zh": "那坐在黑暗中的百姓。",
        "prayer_en": "stale review copy",
        "status": "draft",
        "kind": "primary",
        "citation_en": "should not be used",
    }
    draft = await _provider_files(tmp_path / "draft", review_rows=[base]).fetch(date(2026, 12, 4))
    assert "prayer_en_text" not in draft.metadata

    rejected = dict(base, status="rejected")
    hidden = await _provider_files(tmp_path / "rejected", review_rows=[rejected]).fetch(date(2026, 12, 4))
    assert "prayer_en_text" not in hidden.metadata

    approved = dict(base, status="approved")
    shown = await _provider_files(tmp_path / "approved", review_rows=[approved]).fetch(date(2026, 12, 4))
    assert shown.metadata["prayer_en_text"] == "The people that in darkness sat a glorious light have seen."
    assert shown.metadata["prayer_en_citation"] == 'John Morison, "The People That in Darkness Sat"'
    assert shown.metadata["prayer_en_kind"] == "primary"
    assert shown.metadata["prayer_en_media_url"] == "https://example.com/listen"
    assert shown.prayer_en.startswith("那坐在黑暗中")

    adapted = dict(
        base,
        status="approved",
        kind="adapted",
        prayer_en="Lord, give us your light.",
        citation_en="John Morison",
    )
    adapted_day = await _provider_files(tmp_path / "adapted", review_rows=[adapted]).fetch(date(2026, 12, 4))
    assert adapted_day.metadata["prayer_en_text"] == "Lord, give us your light."
    # A reviewed credit is shown; the bare label stays only when none is given.
    assert adapted_day.metadata["prayer_en_citation"] == "John Morison"
    assert "prayer_en_media_url" not in adapted_day.metadata

    labelled = dict(adapted, citation_en="Adapted prayer")
    labelled_day = await _provider_files(
        tmp_path / "labelled", review_rows=[labelled]
    ).fetch(date(2026, 12, 4))
    assert labelled_day.metadata["prayer_en_citation"] == "Adapted prayer"


@pytest.mark.asyncio
async def test_drafter_keeps_approved_rows_and_flags_a_name(tmp_path: Path) -> None:
    days = tmp_path / "days.csv"
    sources = tmp_path / "sources.csv"
    review = tmp_path / "review.csv"
    pairings = tmp_path / "pairings.csv"
    cache = tmp_path / "cache.json"
    _write_csv(
        days,
        [
            {
                "date": "2026-12-02",
                "ot_ref": "Isaiah 55:3",
                "nt_ref": "Hebrews 2:1",
                "third_text_id": "wc-wang",
            },
            {
                "date": "2026-12-04",
                "ot_ref": "Psalm 107:10",
                "nt_ref": "Luke 1:79",
                "third_text_id": "tx-light",
            },
        ],
    )
    _write_csv(
        sources,
        [
            {
                "id": "wc-wang",
                "text_zh_excerpt": "你們應當急速悔改。",
                "text_en_excerpt": "",
            },
            {
                "id": "tx-light",
                "text_zh_excerpt": "那坐在黑暗中的百姓。",
                "text_en_excerpt": "The people that in darkness sat.",
                "en_work": "The People That in Darkness Sat",
                "en_author": "John Morison",
                "en_translator": "",
            },
        ],
    )
    _write_csv(
        pairings,
        [{"date": "2026-12-02", "match_keyword": "側耳而聽｜鄭重所聽"}],
    )
    cache.write_text(
        '{"kjv": {"Isaiah 55:3": {"text": "Hear, and your soul shall live."}, "Hebrews 2:1": {"text": "We ought to give the more earnest heed."}}}',
        encoding="utf-8",
    )
    _write_csv(
        review,
        [
            {
                "date": "2026-12-04",
                "ot_ref": "Psalm 107:10",
                "nt_ref": "Luke 1:79",
                "third_text_id": "tx-light",
                "prayer_zh": "已核准。",
                "kind": "primary",
                "prayer_en": "Already approved.",
                "citation_en": "Kept",
                "status": "approved",
                "reviewer_note": "keep me",
                "drafted_at": "2026-11-01T00:00:00+00:00",
            }
        ],
    )

    def complete(system: str, user: str) -> str:
        assert "NIV" not in user
        assert "Hear, and your soul shall live." in user
        return "Lord, help us listen, after Francis of Assisi."

    report = await draft_en_prayers(
        start=date(2026, 12, 2),
        end=date(2026, 12, 4),
        days_path=days,
        sources_path=sources,
        pairings_path=pairings,
        review_path=review,
        cache_path=cache,
        model=PrayerModel(complete=complete),
    )
    assert report.written == ["2026-12-02"]
    assert report.skipped == ["2026-12-04"]

    rows = {row["date"]: row for row in csv.DictReader(review.open(encoding="utf-8"))}
    assert rows["2026-12-04"]["prayer_en"] == "Already approved."
    assert rows["2026-12-04"]["status"] == "approved"
    assert rows["2026-12-04"]["reviewer_note"] == "keep me"
    assert rows["2026-12-02"]["kind"] == "adapted"
    assert rows["2026-12-02"]["citation_en"] == "Adapted prayer"
    assert rows["2026-12-02"]["status"] == "draft"
    assert "Francis" in rows["2026-12-02"]["reviewer_note"]
    assert "attribution phrase" in rows["2026-12-02"]["reviewer_note"]

    again = await draft_en_prayers(
        start=date(2026, 12, 2),
        end=date(2026, 12, 4),
        days_path=days,
        sources_path=sources,
        pairings_path=pairings,
        review_path=review,
        cache_path=cache,
        model=PrayerModel(complete=lambda _system, _user: "should not be called"),
    )
    assert again.written == []
    assert set(again.skipped) == {"2026-12-02", "2026-12-04"}


def test_publish_workflow_does_not_draft_prayers() -> None:
    import daily_texts.presentation.cli as cli_module

    workflow = Path(".github/workflows/daily-publish.yml").read_text(encoding="utf-8")
    assert "draft-en-prayers" not in workflow
    fetch_source = Path(cli_module.__file__).read_text(encoding="utf-8")
    fetch_body = fetch_source.split("async def _cmd_fetch")[1].split("async def _cmd_backfill")[0]
    assert "draft_en_prayers" not in fetch_body
    assert "draft-en-prayers" not in fetch_body
