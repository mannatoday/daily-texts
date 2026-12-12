"""Tests for the year heatmap logic in practice.js.

The pure logic sits between ``heatmap:begin`` and ``heatmap:end`` markers and
needs no DOM, so these tests run that block in node.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

PRACTICE = (
    Path(__file__).resolve().parents[2]
    / "src/daily_texts/infrastructure/publishers/practice.js"
)

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")


def _core() -> str:
    text = PRACTICE.read_text(encoding="utf-8")
    start = text.index("/* heatmap:begin")
    end = text.index("/* heatmap:end */")
    return text[start:end]


def _build(tz: str | None = None, **opts: object) -> dict | None:
    script = (
        "(function () {\n"
        + _core()
        + "\nprocess.stdout.write(JSON.stringify(buildHeatmap("
        + json.dumps(opts)
        + ")));\n})();"
    )
    env = {**os.environ, "TZ": tz} if tz else None
    done = subprocess.run(
        ["node", "-e", script], capture_output=True, text=True, check=True, timeout=30, env=env
    )
    return json.loads(done.stdout)


def _cells(model: dict) -> list[dict]:
    return [cell for week in model["weeks"] for cell in week if cell]


def test_window_starts_at_first_page_and_aligns_to_sunday() -> None:
    # 2026-09-29 is a Tuesday; 2026-12-11 is a Friday.
    model = _build(today="2026-12-11", first="2026-09-29")
    assert model["start"] == "2026-09-29"
    assert model["end"] == "2026-12-11"
    assert len(model["weeks"]) == 11
    first_week = model["weeks"][0]
    assert first_week[0] is None and first_week[1] is None
    assert first_week[2]["date"] == "2026-09-29"
    last_week = model["weeks"][-1]
    assert last_week[5]["date"] == "2026-12-11" and last_week[5]["today"] is True
    assert last_week[6] is None
    assert sum(1 for cell in _cells(model) if cell["today"]) == 1


def test_window_is_capped_at_a_year_when_pages_are_older() -> None:
    model = _build(today="2027-01-02", first="2020-01-01")
    assert model["start"] == "2026-01-03"
    assert len(_cells(model)) == 365


def test_leap_day_is_a_cell() -> None:
    model = _build(today="2028-03-01", first="2027-01-01")
    dates = [cell["date"] for cell in _cells(model)]
    assert "2028-02-29" in dates
    assert dates == sorted(dates) and len(dates) == len(set(dates))


def test_state_prefers_a_note_over_a_read_mark() -> None:
    model = _build(
        today="2026-12-11",
        first="2026-12-01",
        read={"2026-12-02": True, "2026-12-03": True},
        notes={"2026-12-03": "  grace  ", "2026-12-04": "   ", "2026-12-05": "alone"},
    )
    state = {cell["date"]: cell["state"] for cell in _cells(model)}
    assert state["2026-12-01"] == "none"
    assert state["2026-12-02"] == "read"
    assert state["2026-12-03"] == "noted"
    assert state["2026-12-04"] == "none"  # a blank note does not count
    assert state["2026-12-05"] == "noted"


def test_summary_counts_this_month_and_year_and_ignores_bad_keys() -> None:
    model = _build(
        today="2027-01-10",
        first="2026-09-29",
        read={
            "2026-12-31": True,
            "2027-01-01": True,
            "2027-01-09": True,
            "2027-01-10": True,
            "2027-01-11": True,  # in the future
            "2027-02-30": True,  # not a real date
            "garbage": True,
            "2027-01-05": False,
        },
        notes={"2027-01-01": "a", "2027-01-12": "future", "2026-12-31": "last year"},
    )
    assert model["summary"] == {"year": 3, "month": 3, "notes": 1}


def test_month_labels_follow_the_first_of_each_month() -> None:
    # The first week already holds October 1st, so September (two days) gets no label.
    model = _build(today="2026-12-11", first="2026-09-29")
    assert [label["month"] for label in model["labels"]] == [10, 11, 12]
    for label in model["labels"]:
        assert any(
            cell and cell["date"].endswith("-01") for cell in model["weeks"][label["col"]]
        )
    columns = [label["col"] for label in model["labels"]]
    assert all(b - a >= 3 for a, b in zip(columns, columns[1:]))


def test_opening_label_is_dropped_when_it_would_collide() -> None:
    # Window starts on Sunday 9/20, so October 1st lands in the second column,
    # one column after the opening "September" label.
    model = _build(today="2026-10-20", first="2026-09-20")
    assert [label["month"] for label in model["labels"]] == [10]
    # With enough room the opening label stays.
    model = _build(today="2026-11-20", first="2026-09-06")
    assert [label["month"] for label in model["labels"]][:2] == [9, 10]


def test_availability_marks_cells_as_unlinked() -> None:
    model = _build(
        today="2026-12-03", first="2026-12-01", available={"2026-12-01": True, "2026-12-03": True}
    )
    linked = {cell["date"]: cell["linked"] for cell in _cells(model)}
    assert linked == {"2026-12-01": True, "2026-12-02": False, "2026-12-03": True}


def test_first_page_in_the_future_gives_one_day() -> None:
    model = _build(today="2026-12-11", first="2027-01-01")
    assert [cell["date"] for cell in _cells(model)] == ["2026-12-11"]


def test_invalid_today_returns_null() -> None:
    assert _build(today="nope") is None
    assert _build(today="2026-02-30") is None


@pytest.mark.parametrize("tz", ["Pacific/Auckland", "America/Los_Angeles", "Asia/Taipei"])
@pytest.mark.parametrize(
    ("today", "first"),
    [
        ("2026-11-02", "2026-09-29"),  # US daylight saving ends 2026-11-01
        ("2027-03-15", "2026-12-01"),  # US daylight saving starts 2027-03-14
        ("2027-04-05", "2027-01-01"),  # New Zealand daylight saving ends 2027-04-04
    ],
)
def test_dates_do_not_shift_with_the_device_time_zone(tz: str, today: str, first: str) -> None:
    assert _build(tz=tz, today=today, first=first) == _build(tz="UTC", today=today, first=first)
    dates = [cell["date"] for cell in _cells(_build(tz=tz, today=today, first=first))]
    assert dates[0] == first and dates[-1] == today
    assert len(dates) == len(set(dates))


def test_every_column_is_a_sunday_first_week() -> None:
    import datetime

    model = _build(today="2027-03-15", first="2026-09-29")
    for week in model["weeks"]:
        assert len(week) == 7
        for row, cell in enumerate(week):
            assert cell is None or cell["weekday"] == row
            if cell:
                parsed = datetime.date.fromisoformat(cell["date"])
                assert (parsed.weekday() + 1) % 7 == row  # Python: Monday is 0


def test_heatmap_code_stays_local_and_never_uses_innerhtml() -> None:
    text = PRACTICE.read_text(encoding="utf-8")
    block = text[text.index("/* heatmap:begin") : text.index("  function start()")]
    for forbidden in ("innerHTML", "insertAdjacentHTML", "track(", "gtag", "writeMap", "setItem"):
        assert forbidden not in block, forbidden
