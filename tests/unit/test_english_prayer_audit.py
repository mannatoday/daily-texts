"""English prayers from 2026-12-15 follow the Chinese on the same page.

Covers the fixes from the English prayer audit: the former "Adapted prayer"
rows now render the Chinese and name their source, hymn wording matches the
checked sources, 12/17 quotes only the lines the Chinese renders, and the
English hymns keep their verse line breaks.
"""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
THIRD = ROOT / "src/daily_texts/inputs/third_text"
SITE = ROOT / "site"


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


REVIEW = {row["date"]: row for row in _rows(THIRD / "review_en.csv")}
SOURCES = {row["id"]: row for row in _rows(THIRD / "sources.csv")}


def test_former_adapted_rows_name_their_source() -> None:
    expected = {
        "2026-12-15": "Prayer of St. Ephrem the Syrian, translated for this site",
        "2026-12-16": "Ubi caritas, translated for this site",
        "2026-12-21": 'Paul Gerhardt, "O Sacred Head, Now Wounded," tr. James W. Alexander',
        "2026-12-23": "Francis of Assisi, Canticle of the Creatures, translated for this site",
        "2026-12-26": 'Martin Luther, "Vom Himmel hoch," translated for this site',
        "2026-12-28": "Martin Luther, evening prayer (Small Catechism), translated for this site",
        "2026-12-30": 'Yang Shaotang, "The Worker of God," translated for this site',
        "2027-01-07": 'Edward Dering, "Godly Private Prayers for Householders," modernized',
    }
    for day, citation in expected.items():
        assert REVIEW[day]["citation_en"] == citation, day


def test_january_9_uses_faber_instead_of_repeating_december_15() -> None:
    row = REVIEW["2027-01-09"]
    assert row["third_text_id"] == "hh-faber-mercy"
    assert row["kind"] == "primary"
    assert row["prayer_zh"] == "救主歡迎悔罪人們，加倍施恩善義人；救主滿懷慈悲憐憫，寶血含有醫治恩。"
    assert row["prayer_zh"] == SOURCES["hh-faber-mercy"]["text_zh_excerpt"]
    assert "待考" in SOURCES["hh-faber-mercy"]["translator"]
    assert row["prayer_en"] == (
        "There is welcome for the sinner,\n"
        "And more graces for the good;\n"
        "There is mercy with the Saviour;\n"
        "There is healing in His Blood."
    )
    assert row["prayer_en"] == SOURCES["hh-faber-mercy"]["text_en_excerpt"]
    assert row["citation_en"] == 'Frederick W. Faber, "There\'s a Wideness in God\'s Mercy"'
    assert row["prayer_en"] != REVIEW["2026-12-15"]["prayer_en"]


def test_adapted_english_no_longer_adds_sentences_from_the_verses() -> None:
    gone = {
        "2026-12-15": "Wash my heart",
        "2026-12-16": "Take hatred out of our hearts",
        "2026-12-23": "man and woman in your image",
        "2026-12-28": "Let your peace and love rest on us",
        "2026-12-30": "Set my mind on whatever is true",
    }
    for day, phrase in gone.items():
        assert phrase not in REVIEW[day]["prayer_en"], day
    assert "Brother Sun" in REVIEW["2026-12-23"]["prayer_en"]
    assert "holy angel" in REVIEW["2026-12-28"]["prayer_en"]
    assert "learned to die" in REVIEW["2026-12-30"]["prayer_en"]


def test_checked_hymn_wording() -> None:
    checks = {
        "2026-12-20": ("Of peace for evermore;", "forever more"),
        "2027-01-04": ("Doth seek to work us woe;", "does seek"),
        "2027-01-06": ("Evermore be led to thee.", "Ever more"),
        "2027-01-10": ("Come, ye disconsolate, where'er ye languish;", "you disconsolate"),
        "2027-01-11": ("Joy of Heav'n, to Earth come down,", None),
        "2027-01-12": ("Till all this earthly part of me", None),
        "2027-01-15": ("God his own doth tend and nourish;", "does tend"),
        "2027-01-17": ("Full of Pity join'd with Pow'r.", None),
        "2027-01-30": ("But O! how base our passions are!", None),
    }
    for day, (present, absent) in checks.items():
        row = REVIEW[day]
        text = SOURCES[row["third_text_id"]]["text_en_excerpt"]
        assert present in text, day
        assert text == row["prayer_en"], day
        if absent:
            assert absent not in text, day


def test_december_17_quotes_only_the_lines_the_chinese_renders() -> None:
    text = SOURCES["tx-wordofgod-lantern"]["text_en_excerpt"]
    lines = [line for line in text.splitlines() if line.strip()]
    assert len(lines) == 8
    assert lines[0] == "The church from her dear Master"
    assert lines[-1] == "still guides, O Christ, to Thee."
    assert "golden casket" not in text
    assert "floateth" not in text
    # 01/14 is stanza 1 of the same hymn, a different stanza.
    assert SOURCES["hh-how-word-1"]["text_en_excerpt"].startswith("O Word of God incarnate,")


def test_january_hymns_have_verse_line_breaks() -> None:
    for day, row in REVIEW.items():
        if not day.startswith("2027-01") or row["kind"] != "primary":
            continue
        if SOURCES[row["third_text_id"]]["genre"].startswith("hymn"):
            assert "\n" in row["prayer_en"], day
            assert row["prayer_en"] == SOURCES[row["third_text_id"]]["text_en_excerpt"], day
    css = (SITE / "styles.css").read_text(encoding="utf-8")
    # Chinese verse prayers (2026-12-17) keep their line breaks too.
    assert "\np.prayer {\n  white-space: pre-line;\n}" in css
    assert "white-space: pre-line;" in css


def test_built_english_pages_show_the_corrected_prayers() -> None:
    page = (SITE / "en/2026-12-15.html").read_text(encoding="utf-8")
    assert "Give your servant a heart of purity, humility, patience, and love." in page
    assert "Prayer of St. Ephrem the Syrian, translated for this site" in page
    assert "Adapted prayer" not in page
    page = (SITE / "en/2026-12-16.html").read_text(encoding="utf-8")
    assert "Where charity and love are, where love is, God is there." in page
    page = (SITE / "en/2026-12-17.html").read_text(encoding="utf-8")
    assert "golden casket" not in page
