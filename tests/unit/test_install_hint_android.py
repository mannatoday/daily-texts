"""The date page's install hint shows on iPhone and Android browsers, not on desktop."""

from __future__ import annotations

import asyncio
import shutil
import subprocess
from datetime import date
from pathlib import Path

import pytest

from daily_texts.infrastructure.publishers.static_site import StaticSitePublisher

from tests.unit.test_static_site_publisher import _sample

CHROME = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")

pytestmark = pytest.mark.skipif(CHROME is None, reason="Chrome is not installed")

IPHONE = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
)
ANDROID = (
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0 Mobile Safari/537.36"
)
ANDROID_FB = ANDROID + " [FB_IAB/FB4A;FBAV/440.0.0.0;]"
ANDROID_IG = ANDROID + " Instagram 300.0.0.0.0 Android"
DESKTOP = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0 Safari/537.36"
)

HINT_ZH = "如何把這個網站變成手機 App"


def _render(page: Path, ua: str) -> str:
    done = subprocess.run(
        [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            f"--user-agent={ua}",
            "--virtual-time-budget=3000",
            "--dump-dom",
            page.resolve().as_uri(),
        ],
        capture_output=True,
        text=True,
        timeout=90,
    )
    return done.stdout


@pytest.fixture(scope="module")
def day_page(tmp_path_factory: pytest.TempPathFactory) -> Path:
    site = tmp_path_factory.mktemp("hint-site")
    asyncio.run(StaticSitePublisher(site).publish([], _sample(date(2026, 8, 1))))
    return site / "2026-08-01.html"


@pytest.mark.parametrize("ua", [IPHONE, ANDROID, ANDROID_FB, ANDROID_IG])
def test_phone_browsers_see_the_install_hint(day_page: Path, ua: str) -> None:
    html = _render(day_page, ua)
    assert 'class="day-note__keep"' in html
    assert HINT_ZH in html
    assert 'href="install.html"' in html


def test_desktop_browser_does_not_see_the_install_hint(day_page: Path) -> None:
    html = _render(day_page, DESKTOP)
    assert 'class="day-note"' in html
    assert 'class="day-note__keep"' not in html


def test_install_guide_tells_android_in_app_visitors_to_open_chrome(tmp_path: Path) -> None:
    asyncio.run(StaticSitePublisher(tmp_path).publish([], _sample(date(2026, 8, 1))))
    zh = (tmp_path / "install.html").read_text(encoding="utf-8")
    en = (tmp_path / "en" / "install.html").read_text(encoding="utf-8")
    assert "在 Chrome 中開啟" in zh
    assert "Facebook 或 Instagram" in zh
    assert "Open in Chrome" in en
    assert "Facebook or Instagram" in en
