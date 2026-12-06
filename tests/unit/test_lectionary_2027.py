from __future__ import annotations

import csv
import importlib.util
from pathlib import Path

_DIR = Path(__file__).resolve().parents[2] / "src" / "daily_texts" / "inputs" / "dataset"


def _rows(name: str) -> dict[str, dict[str, str]]:
    with (_DIR / name).open(encoding="utf-8", newline="") as handle:
        return {row["date"]: row for row in csv.DictReader(handle)}


def _december_official() -> dict[str, dict[str, str]]:
    path = _DIR / "build_lectionary_2027.py"
    spec = importlib.util.spec_from_file_location("build_lectionary_2027", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.december_2026()


def test_december_2026_matches_official_sources() -> None:
    rows = _rows("lectionary_2026_q4.csv")
    official = _december_official()
    assert len(official) == 31
    for day, expected in official.items():
        row = rows[day]
        for field in ("psalm", "ot_reading", "nt_reading", "epistle", "plan_id"):
            assert row[field] == expected[field], (day, field)
        assert row["source"]
    # Published on moravian.org, not the old chapter-a-day cursor.
    dec2 = rows["2026-12-02"]
    assert dec2["psalm"] == "Psalm 138:6-8"
    assert dec2["ot_reading"] == "1 Kings 22:29-53"
    assert dec2["nt_reading"] == "John 20:10-23"
    assert dec2["epistle"] == ""
    assert "wednesday-december-2-2026" in dec2["source"]
    assert rows["2026-12-03"]["psalm"] == "Psalm 139:1-6"
    assert rows["2026-12-03"]["ot_reading"] == "2 Kings 1:1-2:18"
    assert rows["2026-12-04"]["psalm"] == "Psalm 139:7-12"
    assert rows["2026-12-04"]["ot_reading"] == "2 Kings 2:19-3:27"
    assert rows["2026-12-20"]["psalm"] == "Luke 1:47-55"
    assert rows["2026-12-20"]["plan_id"] == "rcl"
    # October and November were not regenerated. These rows still disagree
    # with moravian.org; they are listed in the pull request and left as-is.
    assert rows["2026-10-16"]["nt_reading"] == "John 7:25–44"
    assert rows["2026-10-18"]["plan_id"] == "rcl"
    assert rows["2026-10-18"]["epistle"] == "1 Thessalonians 1:1-10"
    assert rows["2026-10-31"]["psalm"] == "Psalm 46"
    assert rows["2026-11-18"]["ot_reading"] != "1 Kings 11:1-25"
    assert "source" not in rows["2026-10-16"] or rows["2026-10-16"]["source"] == ""


def test_psalter_restarts_at_the_new_year() -> None:
    late = _rows("lectionary_2026_q4.csv")
    q1 = _rows("lectionary_2027_q1.csv")
    assert late["2026-12-30"]["psalm"] == "Psalm 149"
    assert late["2026-12-31"]["psalm"] == "Psalm 150"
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
