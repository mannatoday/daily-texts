"""Public URLs and on-disk paths for per-day images.

Dated pages use a 1200×630 Open Graph image. Facebook link previews and LINE
both ask for that 1.91:1 frame (Facebook's recommended link image, which LINE
also displays as a large preview). The 1080×1350 share card is a separate
photo: cropping it down to 1.91:1 would cut off a verse.
"""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

SITE_ORIGIN = "https://mannatoday.github.io/daily-texts"
OG_WIDTH = 1200
OG_HEIGHT = 630
CARD_WIDTH = 1080
CARD_HEIGHT = 1350

# Same public-domain defaults the share-image panel draws before anyone
# checks「用我正在讀的譯本」. The reading page itself stays on RCUV / NIV.
CARD_VERSION = {"zh": "CUV", "en": "KJV"}

_DAY_PAGE = re.compile(r"^(\d{4}-\d{2}-\d{2})\.html$")
_DAY_DATA = re.compile(
    r'<script type="application/json" id="day-data">(.*?)</script>',
    re.DOTALL,
)
_OG_IMAGE = re.compile(r'(<meta property="og:image" content=")[^"]*(")')
_OG_ALT = re.compile(r'(<meta property="og:image:alt" content=")[^"]*(")')
_TWITTER_IMAGE = re.compile(r'(<meta name="twitter:image" content=")[^"]*(")')
_OG_DESCRIPTION = re.compile(r'<meta property="og:description" content="([^"]*)"')
_CANONICAL_DATE = re.compile(r'rel="canonical" href="[^"]*?(\d{4}-\d{2}-\d{2})\.html"')


# Newly rendered cards and Open Graph images. Pages already pointing at a
# committed .png keep that file; this suffix is only for the next render.
IMAGE_SUFFIX = ".jpg"


def og_image_url(day: date, lang: str) -> str:
    name = f"{day.isoformat()}{IMAGE_SUFFIX}"
    if lang == "en":
        return f"{SITE_ORIGIN}/og/en/{name}"
    return f"{SITE_ORIGIN}/og/{name}"


def og_image_path(site_dir: Path, day: date, lang: str) -> Path:
    name = f"{day.isoformat()}{IMAGE_SUFFIX}"
    if lang == "en":
        return site_dir / "og" / "en" / name
    return site_dir / "og" / name


def card_path(site_dir: Path, day: date) -> Path:
    return site_dir / "cards" / f"{day.isoformat()}{IMAGE_SUFFIX}"


def page_path(site_dir: Path, day: date, lang: str) -> Path:
    name = f"{day.isoformat()}.html"
    if lang == "en":
        return site_dir / "en" / name
    return site_dir / name


def read_day_payload(html: str) -> dict:
    match = _DAY_DATA.search(html)
    if not match:
        raise ValueError("page has no day-data")
    return json.loads(match.group(1))


def read_payload_file(path: Path) -> dict:
    return read_day_payload(path.read_text(encoding="utf-8"))


def listed_days(site_dir: Path) -> list[date]:
    days: list[date] = []
    if not site_dir.is_dir():
        return days
    for path in site_dir.iterdir():
        match = _DAY_PAGE.match(path.name)
        if match and path.is_file():
            days.append(date.fromisoformat(match.group(1)))
    days.sort()
    return days


def rewrite_og_tags(html: str, image_url: str) -> str:
    """Point og:image and twitter:image at one day's picture.

    The alt text stays the page's existing description (date and references),
    which is already escaped for an attribute.
    """
    alt = ""
    found = _OG_DESCRIPTION.search(html)
    if found:
        alt = found.group(1)

    def image(match: re.Match[str]) -> str:
        return f"{match.group(1)}{image_url}{match.group(2)}"

    html = _OG_IMAGE.sub(image, html, count=1)
    html = _TWITTER_IMAGE.sub(image, html, count=1)
    if alt:
        html = _OG_ALT.sub(lambda match: f"{match.group(1)}{alt}{match.group(2)}", html, count=1)
    return html


def apply_og_tags(path: Path, image_url: str) -> bool:
    if not path.is_file():
        return False
    html = path.read_text(encoding="utf-8")
    updated = rewrite_og_tags(html, image_url)
    if updated == html:
        return False
    path.write_text(updated, encoding="utf-8")
    return True


def canonical_day(html: str) -> date | None:
    match = _CANONICAL_DATE.search(html)
    if not match:
        return None
    return date.fromisoformat(match.group(1))
