from __future__ import annotations

import csv
from pathlib import Path

_DIR = Path(__file__).resolve().parents[2] / "src" / "daily_texts" / "inputs" / "dataset"


def _rows(name: str) -> dict[str, dict[str, str]]:
    with (_DIR / name).open(encoding="utf-8", newline="") as handle:
        return {row["date"]: row for row in csv.DictReader(handle)}


def test_official_weekday_matches_moravian_site() -> None:
    rows = _rows("lectionary_2026_q4.csv")
    # Still aligned on the last day copied from the published site.
    assert rows["2026-10-16"]["nt_reading"] == "John 7:25–44"
    # Official page for Dec 2, not the old chapter-a-day cursor.
    dec2 = rows["2026-12-02"]
    assert dec2["psalm"] == "Psalm 138:6-8"
    assert dec2["ot_reading"] == "1 Kings 22:29-53"
    assert dec2["nt_reading"] == "John 20:10-23"
    assert dec2["epistle"] == ""
    # Reformation Day and the Day of Repentance stayed on the continuous reading.
    assert rows["2026-10-31"]["psalm"] == "Psalm 119:121-128"
    assert rows["2026-11-18"]["ot_reading"] == "1 Kings 11:1-25"
    # Sundays were already the lectionary, and stay there.
    assert rows["2026-10-18"]["plan_id"] == "rcl"
    assert rows["2026-10-18"]["epistle"] == "1 Thessalonians 1:1-10"


def test_psalter_restarts_at_the_new_year() -> None:
    late = _rows("lectionary_2026_q4.csv")
    q1 = _rows("lectionary_2027_q1.csv")
    assert late["2026-12-30"]["psalm"] == "Psalm 150"
    assert q1["2027-01-02"]["psalm"] == "Psalm 1"
    assert q1["2027-01-02"]["epistle"] == ""
    assert len(q1) == 90


def test_q1_sundays_and_festivals_have_four_readings() -> None:
    q1 = _rows("lectionary_2027_q1.csv")
    new_year = q1["2027-01-01"]
    assert new_year["plan_id"] == "rcl"
    assert new_year["ot_reading"] == "Numbers 6:22-27"
    epiphany = q1["2027-01-06"]
    assert epiphany["nt_reading"] == "Matthew 2:1-12"
    assert epiphany["epistle"]
    easter = q1["2027-03-28"]
    assert easter["nt_reading"] == "John 20:1-18"
    for row in q1.values():
        if row["track"] == "sunday":
            assert row["epistle"]
            assert row["plan_id"] == "rcl"
        else:
            assert row["epistle"] == ""
            assert row["plan_id"] == "moravian-projected"
