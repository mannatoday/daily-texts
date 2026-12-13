"""Tests for the Advent star logic in practice.js (run in node)."""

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


def _build(tz: str | None = None, **opts: object) -> dict | None:
    text = PRACTICE.read_text(encoding="utf-8")
    core = text[text.index("/* advent:begin"): text.index("/* advent:end */")]
    script = (
        "(function () {\n" + core
        + "\nprocess.stdout.write(JSON.stringify(buildAdvent(" + json.dumps(opts) + ")));\n})();"
    )
    env = {**os.environ, "TZ": tz} if tz else None
    done = subprocess.run(
        ["node", "-e", script], capture_output=True, text=True, check=True, timeout=30, env=env
    )
    return json.loads(done.stdout)


def test_outside_the_season_there_is_no_star() -> None:
    assert _build(today="2026-11-30", read={}) is None
    assert _build(today="2026-12-26", read={}) is None
    assert _build(today="2027-01-02", read={}) is None
    assert _build(today="nope", read={}) is None


def test_star_has_24_rays_and_a_centre() -> None:
    model = _build(today="2026-12-12", read={})
    assert len(model["rays"]) == 24
    assert [ray["day"] for ray in model["rays"]] == list(range(1, 25))
    assert model["rays"][0]["date"] == "2026-12-01"
    assert model["rays"][23]["date"] == "2026-12-24"
    assert model["centre"] == {"date": "2026-12-25", "lit": False}


def test_a_read_day_lights_its_ray() -> None:
    model = _build(today="2026-12-12", read={"2026-12-01": True, "2026-12-05": True, "2026-12-12": True})
    lit = [ray["day"] for ray in model["rays"] if ray["lit"]]
    assert lit == [1, 5, 12]
    assert model["litRays"] == 3


def test_days_after_today_never_light_even_if_marked() -> None:
    model = _build(today="2026-12-12", read={"2026-12-20": True, "2026-12-24": True})
    assert model["litRays"] == 0
    assert not any(ray["lit"] for ray in model["rays"])


def test_back_filling_a_past_day_lights_it() -> None:
    # Users can open past pages and press Amen, so a late read should appear.
    model = _build(today="2026-12-20", read={"2026-12-03": True})
    assert [ray["day"] for ray in model["rays"] if ray["lit"]] == [3]


def test_today_is_marked() -> None:
    model = _build(today="2026-12-12", read={})
    assert [ray["day"] for ray in model["rays"] if ray["today"]] == [12]


def test_centre_lights_only_on_25_december_after_reading() -> None:
    assert _build(today="2026-12-24", read={"2026-12-25": True})["centre"]["lit"] is False
    assert _build(today="2026-12-25", read={})["centre"]["lit"] is False
    assert _build(today="2026-12-25", read={"2026-12-25": True})["centre"]["lit"] is True


def test_year_follows_today() -> None:
    model = _build(today="2031-12-03", read={"2031-12-03": True})
    assert model["year"] == "2031"
    assert model["rays"][2]["date"] == "2031-12-03"
    assert model["litRays"] == 1


def test_season_edges_are_inclusive() -> None:
    assert _build(today="2026-12-01", read={})["litRays"] == 0
    assert _build(today="2026-12-01", read={"2026-12-01": True})["litRays"] == 1
    assert _build(today="2026-12-25", read={}) is not None
    assert _build(today="2026-12-24", read={"2026-12-24": True})["rays"][23]["lit"] is True


def test_only_this_years_december_counts() -> None:
    model = _build(today="2027-12-10", read={"2026-12-03": True, "2027-12-03": True})
    assert [ray["day"] for ray in model["rays"] if ray["lit"]] == [3]
    assert model["rays"][2]["date"] == "2027-12-03"


@pytest.mark.parametrize("tz", ["Pacific/Auckland", "America/Los_Angeles", "Asia/Taipei"])
def test_result_does_not_depend_on_the_device_time_zone(tz: str) -> None:
    opts = {"today": "2026-12-25", "read": {"2026-12-24": True, "2026-12-25": True}}
    assert _build(tz=tz, **opts) == _build(tz="UTC", **opts)


def test_advent_code_stays_local_and_never_uses_innerhtml() -> None:
    text = PRACTICE.read_text(encoding="utf-8")
    block = text[text.index("/* advent:begin") : text.index("  function start()")]
    for forbidden in ("innerHTML", "insertAdjacentHTML", "track(", "gtag", "writeMap", "setItem"):
        assert forbidden not in block, forbidden
