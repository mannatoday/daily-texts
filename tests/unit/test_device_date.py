"""The home page and today.html follow the reader's own calendar day.

Daily Publish can run hours late, and dated pages are built days ahead, so
local-date.js picks the device's day (clamped to the newest built page) in the
browser. The static front pages stay on the Taiwan publish day for readers
without JavaScript and for crawlers.

Tests that need a browser are skipped when Chrome is not installed; the others
(home-table window, build-ahead) always run.
"""

from __future__ import annotations

import asyncio
import json
import re
import shutil
import socket
import subprocess
import threading
from datetime import date, datetime, timedelta
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from daily_texts.infrastructure.publishers.static_site import StaticSitePublisher

from tests.unit.test_static_site_publisher import _sample

ROOT = Path(__file__).resolve().parents[2]
# master on 2026-12-16 (Taiwan), before the 12/17 publish.
STALE_COMMIT = "9f56acb"
CHROME = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")

chrome = pytest.mark.skipif(CHROME is None, reason="Chrome is not installed")

# 2026-12-17 00:00 in Taipei is 2026-12-16 16:00 UTC.
BEFORE_MIDNIGHT = "2026-12-16T15:59:00Z"
AT_MIDNIGHT = "2026-12-16T16:00:00Z"
# 19:00 on 12/16 in Los Angeles, which is already 11:00 on 12/17 in Taipei.
US_EVENING = "2026-12-17T03:00:00Z"
ZONES = ["America/Los_Angeles", "Asia/Taipei", "Pacific/Kiritimati"]

_FAKE_CLOCK = """<script>(function () {
  var Real = Date;
  var offset = new Real(%s).getTime() - Real.now();
  function Fake() {
    if (!(this instanceof Fake)) return new Real(Real.now() + offset).toString();
    return arguments.length ? new Real(...arguments) : new Real(Real.now() + offset);
  }
  Fake.prototype = Real.prototype;
  Fake.now = function () { return Real.now() + offset; };
  Fake.parse = Real.parse;
  Fake.UTC = Real.UTC;
  window.Date = Fake;
})();</script>"""


class _Quiet(SimpleHTTPRequestHandler):
    fake = ""

    def log_message(self, *args: object) -> None:
        pass

    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?")[0]
        if path.endswith("/"):
            path += "index.html"
        target = Path(self.directory) / path.lstrip("/")
        if self.fake and target.suffix == ".html" and target.is_file():
            body = target.read_text(encoding="utf-8").replace(
                "<head>", "<head>" + _FAKE_CLOCK % json.dumps(self.fake), 1
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()


def _serve(directory: Path, fake: str):
    handler = type("H", (_Quiet,), {"fake": fake})
    handler_factory = partial(handler, directory=str(directory))
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    server = ThreadingHTTPServer(("127.0.0.1", port), handler_factory)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, port


def _dump(site: Path, page: str, fake: str, tz: str) -> str:
    server, port = _serve(site, fake)
    try:
        done = subprocess.run(
            [
                CHROME,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--virtual-time-budget=3000",
                "--dump-dom",
                f"http://127.0.0.1:{port}/{page}",
            ],
            capture_output=True,
            text=True,
            timeout=90,
            env={"TZ": tz, "PATH": "/usr/bin:/bin", "HOME": str(site.parent)},
        )
    finally:
        server.shutdown()
        server.server_close()
    return done.stdout


def _home_day(dom: str) -> str:
    match = re.search(r'class="today-open" data-date="(\d{4}-\d{2}-\d{2})"', dom)
    return match.group(1) if match else ""


def _today_day(dom: str) -> str:
    match = re.search(r'class="day-nav day-nav--date" data-date="(\d{4}-\d{2}-\d{2})"', dom)
    return match.group(1) if match else ""


def _stale_site(tmp_path: Path) -> Path:
    """Copy of the published site whose static front pages still show 2026-12-16."""
    site = tmp_path / "site"
    shutil.copytree(ROOT / "site", site)
    # The front pages as committed on 2026-12-16, still showing that day: the
    # state a late Daily Publish leaves behind on the morning of 12/17.
    for name in ("index.html", "today.html", "en/index.html", "en/today.html"):
        shown = subprocess.run(
            ["git", "-C", str(ROOT), "show", f"{STALE_COMMIT}:site/{name}"],
            capture_output=True,
            text=True,
        )
        if shown.returncode != 0:
            pytest.skip("git history for the stale front pages is not available")
        (site / name).write_text(shown.stdout, encoding="utf-8")
    # Use the branch's local-date.js, not whatever the front pages referenced.
    shutil.copy(ROOT / "site" / "local-date.js", site / "local-date.js")
    return site


@pytest.fixture(scope="module")
def stale(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return _stale_site(tmp_path_factory.mktemp("midnight"))


def _device_day(instant: str, tz: str, built: list[str]) -> str:
    """The reader's calendar day, clamped to the newest built page."""
    moment = datetime.fromisoformat(instant.replace("Z", "+00:00")).astimezone(ZoneInfo(tz))
    return min(moment.date().isoformat(), built[-1])


def _built(site: Path) -> list[str]:
    return sorted(p.stem for p in site.glob("20??-??-??.html"))


@chrome
@pytest.mark.parametrize("tz", ZONES)
@pytest.mark.parametrize("instant", [BEFORE_MIDNIGHT, AT_MIDNIGHT, US_EVENING])
@pytest.mark.parametrize("page", ["index.html", "en/index.html"])
def test_home_shows_the_device_day(stale: Path, tz: str, instant: str, page: str) -> None:
    expected = _device_day(instant, tz, _built(stale))
    dom = _dump(stale, page, instant, tz)
    assert _home_day(dom) == expected
    prefix = "en/" if page.startswith("en/") else ""
    day = (stale / f"{prefix}{expected}.html").read_text(encoding="utf-8")
    verses = re.findall(r'<p class="verse" data-verse="(?:ot|nt)">(.*?)</p>', day, re.S)
    shown = re.findall(r'<p class="verse">(.*?)</p>', dom, re.S)
    assert [v.strip() for v in shown[:2]] == [v.strip() for v in verses]
    recent = re.findall(r'<li><a href="(\d{4}-\d{2}-\d{2})\.html" data-date', dom)
    first = date.fromisoformat(expected)
    assert recent[:3] == [(first - timedelta(days=n)).isoformat() for n in range(3)]
    assert f'class="today-open__go" href="{expected}.html"' in dom


@chrome
@pytest.mark.parametrize("page", ["index.html", "en/index.html"])
def test_a_reader_west_of_taiwan_does_not_see_tomorrow(stale: Path, page: str) -> None:
    # Los Angeles at 19:00 on 12/16: the Taiwan day has already moved on to 12/17,
    # but this reader's day is still 12/16.
    assert _home_day(_dump(stale, page, US_EVENING, "America/Los_Angeles")) == "2026-12-16"


@chrome
@pytest.mark.parametrize("tz", ZONES)
@pytest.mark.parametrize("page", ["today.html", "en/today.html"])
def test_today_opens_the_device_day_page(stale: Path, tz: str, page: str) -> None:
    for instant in (BEFORE_MIDNIGHT, AT_MIDNIGHT, US_EVENING):
        assert _today_day(_dump(stale, page, instant, tz)) == _device_day(instant, tz, _built(stale))


@chrome
def test_a_day_that_is_not_built_falls_back_to_the_newest_built_day(stale: Path) -> None:
    last = _built(stale)[-1]
    after = (date.fromisoformat(last) + timedelta(days=3)).isoformat()
    dom = _dump(stale, "today.html", f"{after}T04:00:00Z", "America/Los_Angeles")
    assert _today_day(dom) == last


def test_static_fallback_is_unchanged_without_javascript(stale: Path) -> None:
    html = (stale / "index.html").read_text(encoding="utf-8")
    assert 'class="today-open" data-date="2026-12-16"' in html
    assert 'rel="canonical" href="https://mannatoday.github.io/daily-texts/"' in html


def _home_table(script: str) -> dict:
    match = re.search(r"var HOME = (\{.*?\});\n", script, re.S)
    assert match
    return json.loads(match.group(1).replace("<\\/", "</"))


def test_local_date_follows_the_device_clock_not_taipei() -> None:
    script = (ROOT / "site" / "local-date.js").read_text(encoding="utf-8")
    assert "Asia/Taipei" not in script
    assert "fetch(" not in script
    # The midnight reload is limited to the home page and today.html, and never
    # fires while a field has focus.
    assert "startMidnightWatch" in script
    assert "TEXTAREA|INPUT|SELECT" in script


def test_home_table_is_a_window_that_does_not_grow_with_the_site(tmp_path: Path) -> None:
    site = tmp_path / "site"
    shutil.copytree(ROOT / "site", site)
    built = _built(site)
    publisher = StaticSitePublisher(site)
    publisher._write_dates(date(2026, 12, 17))
    table = _home_table((site / "local-date.js").read_text(encoding="utf-8"))
    for lang in ("zh", "en"):
        days = sorted(table[lang])
        assert days[0] == "2026-12-12"  # five days before the build day
        assert days[-1] == built[-1]  # through the last built day
        assert len(days) < len(built)
        assert all(len(table[lang][d]["verses"]) == 2 for d in days)
    # Building later moves the window; it does not widen it.
    publisher._write_dates(date(2026, 12, 25))
    later = sorted(_home_table((site / "local-date.js").read_text(encoding="utf-8"))["zh"])
    assert later[0] == "2026-12-20"
    assert len(later) < len(built)


def test_build_ahead_lists_missing_days_and_stops_before_unplanned_prayers(tmp_path: Path) -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location("build_ahead", ROOT / "scripts" / "build_ahead.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    site = tmp_path / "site"
    shutil.copytree(ROOT / "site", site)
    todo, stopped = module.days_to_build(site, date(2026, 12, 17), 21)
    assert stopped is None
    assert all(day > date(2026, 12, 31) for day in todo)
    assert date(2027, 1, 1) in todo or (site / "2027-01-01.html").is_file()
    todo, stopped = module.days_to_build(site, date(2027, 3, 20), 21)
    assert stopped == date(2027, 4, 1)
    assert all(day < date(2027, 4, 1) for day in todo)
