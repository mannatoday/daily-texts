"""The home page and today.html show the Taiwan day when they are opened.

Daily Publish can run hours late, so the static front pages may still show
yesterday. local-date.js picks the Taiwan day (Asia/Taipei) in the browser,
whatever time zone the reader's device uses.
"""

from __future__ import annotations

import asyncio
import json
import re
import shutil
import socket
import subprocess
import threading
from datetime import date, timedelta
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from daily_texts.infrastructure.publishers.static_site import StaticSitePublisher

from tests.unit.test_static_site_publisher import _sample

ROOT = Path(__file__).resolve().parents[2]
# master on 2026-12-16 (Taiwan), before the 12/17 publish.
STALE_COMMIT = "9f56acb"
CHROME = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")

pytestmark = pytest.mark.skipif(CHROME is None, reason="Chrome is not installed")

# 2026-12-17 00:00 in Taipei is 2026-12-16 16:00 UTC.
BEFORE_MIDNIGHT = "2026-12-16T15:59:00Z"
AT_MIDNIGHT = "2026-12-16T16:00:00Z"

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


@pytest.mark.parametrize("tz", ["America/Los_Angeles", "Asia/Taipei", "Pacific/Kiritimati"])
def test_home_stays_on_the_taiwan_day_until_taipei_midnight(stale: Path, tz: str) -> None:
    assert _home_day(_dump(stale, "index.html", BEFORE_MIDNIGHT, tz)) == "2026-12-16"


@pytest.mark.parametrize("tz", ["America/Los_Angeles", "Asia/Taipei", "Pacific/Kiritimati"])
@pytest.mark.parametrize("page", ["index.html", "en/index.html"])
def test_home_shows_the_new_taiwan_day_at_taipei_midnight(stale: Path, tz: str, page: str) -> None:
    dom = _dump(stale, page, AT_MIDNIGHT, tz)
    assert _home_day(dom) == "2026-12-17"
    day = (stale / ("en/" if page.startswith("en/") else "") / "2026-12-17.html").read_text(
        encoding="utf-8"
    )
    verses = re.findall(r'<p class="verse" data-verse="(?:ot|nt)">(.*?)</p>', day, re.S)
    shown = re.findall(r'<p class="verse">(.*?)</p>', dom, re.S)
    assert [v.strip() for v in shown[:2]] == [v.strip() for v in verses]
    recent = re.findall(r'<li><a href="(\d{4}-\d{2}-\d{2})\.html" data-date', dom)
    assert recent[:3] == ["2026-12-17", "2026-12-16", "2026-12-15"]
    assert 'class="today-open__go" href="2026-12-17.html"' in dom


@pytest.mark.parametrize("tz", ["America/Los_Angeles", "Asia/Taipei"])
@pytest.mark.parametrize("page", ["today.html", "en/today.html"])
def test_today_opens_the_taiwan_day_page(stale: Path, tz: str, page: str) -> None:
    assert _today_day(_dump(stale, page, BEFORE_MIDNIGHT, tz)) == "2026-12-16"
    assert _today_day(_dump(stale, page, AT_MIDNIGHT, tz)) == "2026-12-17"


def test_late_in_the_taiwan_day_still_shows_that_day(stale: Path) -> None:
    # 05:00 Taipei on 12/17, when the 12/17 publish had still not run.
    dom = _dump(stale, "index.html", "2026-12-16T21:00:00Z", "America/Los_Angeles")
    assert _home_day(dom) == "2026-12-17"


def test_a_day_that_is_not_built_falls_back_to_the_newest_built_day(stale: Path) -> None:
    built = sorted(p.stem for p in stale.glob("20??-??-??.html"))
    last = built[-1]
    after = (date.fromisoformat(last) + timedelta(days=3)).isoformat()
    dom = _dump(stale, "today.html", f"{after}T04:00:00Z", "America/Los_Angeles")
    assert _today_day(dom) == last


def test_static_fallback_is_unchanged_without_javascript(stale: Path) -> None:
    html = (stale / "index.html").read_text(encoding="utf-8")
    assert 'class="today-open" data-date="2026-12-16"' in html
    assert 'rel="canonical" href="https://mannatoday.github.io/daily-texts/"' in html


def test_local_date_carries_home_text_for_every_built_day() -> None:
    script = (ROOT / "site" / "local-date.js").read_text(encoding="utf-8")
    match = re.search(r"var HOME = (\{.*?\});\n", script, re.S)
    assert match
    home = json.loads(match.group(1).replace("<\\/", "</"))
    for page in (ROOT / "site").glob("20??-??-??.html"):
        assert page.stem in home["zh"]
        assert page.stem in home["en"]
        assert len(home["zh"][page.stem]["verses"]) == 2
    assert "Asia/Taipei" in script
    assert "fetch(" not in script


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
