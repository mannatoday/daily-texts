from __future__ import annotations

import calendar
import hashlib
import html
import json
import logging
import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from html import escape
from pathlib import Path

from daily_texts.application.dto import FormattedOutput, PublishResult
from daily_texts.domain.bible_versions import VERSION_NOTICES
from daily_texts.domain.models import LocalizedDailyText
from daily_texts.infrastructure.formatters._common import format_date_en, format_date_zh
from daily_texts.infrastructure.formatters.html import (
    GOOGLE_TAG,
    ICON_VERSION,
    LANG_BOOT_SCRIPT,
    PWA_NAME_EN,
    PWA_NAME_ZH,
    HtmlFormatter,
    day_meta_description,
    deferred_script,
    html_root_tag,
    lang_toggle_html,
    load_devotional_css,
    local_date_script,
    losungen_attribution_html,
    pick,
    pwa_head_tags,
    seo_links,
    site_document_title,
    social_meta,
    tabbar_html,
    ui,
)
from daily_texts.infrastructure.images.paths import og_image_url

logger = logging.getLogger(__name__)

_DAY_PAGE = re.compile(r"^(\d{4}-\d{2}-\d{2})\.html$")
# Days of home-page text kept before the build day (recent list plus time-zone slack).
_HOME_BACK_DAYS = 5
_SITE_TZ = ZoneInfo("Asia/Taipei")


def featured_day(days: list[date], *, today: date | None = None) -> date | None:
    """Newest published day that is not after today in Taipei.

    Pages past today stay on the site. The home page and today.html stay on
    the current day so a later December page does not become "today".
    """
    if not days:
        return None
    if today is None:
        today = datetime.now(_SITE_TZ).date()
    eligible = [day for day in days if day <= today]
    return max(eligible) if eligible else max(days)


_FRONT_PAGES = (
    "index.html",
    "today.html",
    "en/index.html",
    "en/today.html",
)


def front_pages_current(site_dir: Path, day: date) -> bool:
    """True when the Chinese and English home and today pages feature ``day``."""
    token = f"{day.isoformat()}.html"
    root = Path(site_dir)
    for name in _FRONT_PAGES:
        path = root / name
        if not path.is_file():
            return False
        if token not in path.read_text(encoding="utf-8"):
            return False
    return True


def daily_publish_action(
    *,
    page_exists: bool,
    niv_present: bool,
    fronts_current: bool,
    force: bool = False,
) -> str:
    """What Daily Publish should do: ``fetch``, ``roll``, or ``skip``.

    A prebuilt day page is not enough. The front pages must already name
    that Taipei date, or the homepage stays on yesterday.
    """
    if force or not page_exists or not niv_present:
        return "fetch"
    if fronts_current:
        return "skip"
    return "roll"
# Public GitHub Pages base (project site). Used for sitemap.xml and robots.txt.
_SITE_BASE_URL = "https://mannatoday.github.io/daily-texts"
# Sized icons and the share card, copied from inputs/brand.
_BRAND_DIR = Path(__file__).resolve().parents[2] / "inputs" / "brand"
_BRAND_FILES = (
    "favicon.svg",
    "favicon.ico",
    "icon-32.png",
    "icon-48.png",
    "icon-96.png",
    "icon-192.png",
    "icon-512.png",
    "apple-touch-icon.png",
    "og.png",
)
# Phone screenshots for the add-to-home guide (repo install/*.jpg).
_INSTALL_SHOTS = Path(__file__).resolve().parents[4] / "install"
_INSTALL_SHOT_NAMES = (
    "step2.jpg",
    "step3.jpg",
    "almostdone.jpg",
    "installed.jpg",
)
# Serif is self-hosted from styles.css. Sans falls through to the system stack.
_FONT_LINKS = ""
_FONT_DIR = Path(__file__).resolve().parents[1] / "fonts"
_FONT_FILES = (
    "noto-serif-tc-400.woff2",
    "noto-serif-tc-500.woff2",
)
# Pages and assets installed with the app. The next week of dated pages is
# added when the worker is written, from whatever is already on disk.
_SHELL_PAGES = [
    "index.html",
    "today.html",
    "about.html",
    "advent-star.html",
    "more.html",
    "sources.html",
    "archive.html",
    "notes.html",
    "install.html",
    "styles.css",
    "version.js",
    "local-date.js",
    "install.js",
    "practice.js",
    "share.js",
    "share-card.js",
    "site.webmanifest",
    "icon-32.png",
    "icon-192.png",
    "icon-512.png",
    "apple-touch-icon.png",
    "fonts/noto-serif-tc-400.woff2",
    "fonts/noto-serif-tc-500.woff2",
    "dates.json",
    "en/index.html",
    "en/today.html",
    "en/about.html",
    "en/advent-star.html",
    "en/more.html",
    "en/sources.html",
    "en/archive.html",
    "en/notes.html",
    "en/install.html",
]


def _precached_days(site_dir: Path, today: date) -> list[str]:
    """Dated pages for today and the six days after it, when those files exist."""
    urls: list[str] = []
    for offset in range(7):
        name = f"{(today + timedelta(days=offset)).isoformat()}.html"
        if (site_dir / name).is_file():
            urls.append(name)
        if (site_dir / "en" / name).is_file():
            urls.append(f"en/{name}")
    return urls


def _cache_token(site_dir: Path, urls: list[str]) -> str:
    """Hash of the precached files, so a changed page gets a new cache name."""
    digest = hashlib.sha256()
    for url in urls:
        digest.update(url.encode())
        path = site_dir / url
        digest.update(path.read_bytes() if path.is_file() else b"-")
    return digest.hexdigest()[:12]


def _public_urls(filename: str) -> tuple[str, str]:
    """Absolute canonical URLs ``(zh, en)`` for one site page.

    Home is the directory URL (``/`` and ``/en/``). Other pages keep their
    filenames. Chinese stays at the historical path; English lives under ``/en/``.
    """
    if filename in ("index.html", ""):
        return f"{_SITE_BASE_URL}/", f"{_SITE_BASE_URL}/en/"
    return f"{_SITE_BASE_URL}/{filename}", f"{_SITE_BASE_URL}/en/{filename}"


def _relative_lang_hrefs(filename: str, lang: str) -> tuple[str, str]:
    """Toggle targets ``(zh_href, en_href)`` relative to a page in ``lang``."""
    if filename == "index.html":
        if lang == "en":
            return "../index.html", "index.html"
        return "index.html", "en/index.html"
    if lang == "en":
        return f"../{filename}", filename
    return filename, f"en/{filename}"


def _lang_targets(
    filename: str,
    lang: str,
    *,
    canonical_filename: str | None = None,
) -> dict[str, str]:
    """Formatter kwargs for one language of ``filename``.

    ``canonical_filename`` overrides the canonical/hreflang target. today.html
    passes the dated page so the stable URL is not a second indexable copy.
    Language-toggle hrefs still point at today.html so the stable URL is kept.
    """
    zh_url, en_url = _public_urls(canonical_filename or filename)
    href_zh, href_en = _relative_lang_hrefs(filename, lang)
    return {
        "lang": lang,
        "asset_prefix": "../" if lang == "en" else "",
        "href_zh": href_zh,
        "href_en": href_en,
        "canonical_href": en_url if lang == "en" else zh_url,
        "alternate_zh": zh_url,
        "alternate_en": en_url,
    }


class StaticSitePublisher:
    """Write dated HTML pages under SITE_DIR for GitHub Pages deploy."""

    channel = "static_site"

    def __init__(
        self,
        site_dir: Path | None = None,
        *,
        include_source_link: bool = False,
        earliest_date: date | None = None,
    ) -> None:
        self._site_dir = Path(site_dir) if site_dir is not None else Path("./site")
        self._html = HtmlFormatter()
        self._include_source_link = include_source_link
        # Days before this stay off the site (English-translated prayers).
        self._earliest_date = earliest_date

    def _write_static_assets(self) -> None:
        """Copy the shared scripts, stylesheet, icons and fonts into the site."""
        self._write_stylesheet()
        self._write_version_js()
        self._write_icons()
        self._write_manifest()
        self._write_install_js()
        self._write_practice_js()
        self._write_share_js()
        self._write_share_card_js()
        self._write_fonts()

    async def publish(
        self,
        outputs: list[FormattedOutput],
        content: LocalizedDailyText,
    ) -> PublishResult:
        self._site_dir.mkdir(parents=True, exist_ok=True)
        self._write_static_assets()
        self._write_about_page()
        self._write_advent_star_page()
        self._write_more_page()
        self._write_sources_page()
        self._write_notes_page()
        self._write_install_page()

        if self._earliest_date is not None and content.date < self._earliest_date:
            self._remove_day_page(content.date)
            days = self._list_day_pages()
            self._write_today_page(featured_day(days))
            self._write_index_and_archive(days)
            self._write_sitemap(days)
            self._write_robots_txt()
            index_path = self._site_dir / "index.html"
            message = (
                f"Skipped {content.date.isoformat()} (before "
                f"{self._earliest_date.isoformat()}); updated {index_path}"
            )
            self._write_service_worker()
            logger.info(message)
            return PublishResult(channel=self.channel, success=True, message=message)

        days_before = self._list_day_pages()
        days = sorted(set(days_before) | {content.date}, reverse=True)

        prev_href, next_href = _neighbors(content.date, days)
        filename = f"{content.date.isoformat()}.html"
        zh_html, en_html = self._render_day(
            content,
            filename=filename,
            prev_href=prev_href,
            next_href=next_href,
        )
        self._write_pair(filename, zh_html, en_html)
        day_path = self._site_dir / filename

        self._refresh_neighbor_nav(content.date, days)
        shown = featured_day(days)
        self._write_today_page(shown)
        index_path = self._site_dir / "index.html"
        self._write_index_and_archive(days)
        self._write_sitemap(days)
        self._write_robots_txt()

        message = (
            f"Wrote {day_path}, en/{filename}, about.html, install.html, today.html, "
            f"archive.html, sitemap.xml, and updated {index_path}"
        )
        self._write_service_worker(shown)
        logger.info(message)
        return PublishResult(channel=self.channel, success=True, message=message)

    def roll_front(self, today: date | None = None) -> date | None:
        """Point index and today at the Taipei date. Do not refetch verses.

        Prebuilt pages after today stay on disk. They are not linked from
        the home page or from today.html.
        """
        days = self._list_day_pages()
        shown = featured_day(days, today=today)
        if shown is None:
            return None
        # Days through the end of the year are prebuilt, so most daily runs only
        # roll the front pages. Refresh the shared assets here too, or a change
        # to practice.js or the stylesheet never reaches site/.
        self._write_static_assets()
        self._write_today_page(shown)
        self._write_index_and_archive(days)
        self._write_sitemap(days)
        self._write_robots_txt()
        self._write_service_worker(shown)
        return shown

    def _write_stylesheet(self) -> None:
        css_path = self._site_dir / "styles.css"
        css_path.write_text(load_devotional_css() + "\n", encoding="utf-8")

    def _write_version_js(self) -> None:
        (self._site_dir / "version.js").write_text(_VERSION_JS, encoding="utf-8")

    def _write_icons(self) -> None:
        """Copy the small icons and the share image. The source master stays out of site/."""
        if not _BRAND_DIR.is_dir():
            logger.warning("Brand assets not found at %s; skipping.", _BRAND_DIR)
            return
        for name in _BRAND_FILES:
            source = _BRAND_DIR / name
            if not source.is_file():
                logger.warning("Brand asset missing: %s", source)
                continue
            (self._site_dir / name).write_bytes(source.read_bytes())

    def _write_manifest(self) -> None:
        (self._site_dir / "site.webmanifest").write_text(_MANIFEST_JSON, encoding="utf-8")

    def _write_install_js(self) -> None:
        (self._site_dir / "install.js").write_text(_INSTALL_JS, encoding="utf-8")

    def _write_practice_js(self) -> None:
        source = Path(__file__).with_name("practice.js")
        (self._site_dir / "practice.js").write_text(
            source.read_text(encoding="utf-8"),
            encoding="utf-8",
        )

    def _write_share_js(self) -> None:
        (self._site_dir / "share.js").write_text(_SHARE_JS, encoding="utf-8")

    def _write_share_card_js(self) -> None:
        source = Path(__file__).with_name("share_card.js")
        (self._site_dir / "share-card.js").write_text(
            source.read_text(encoding="utf-8"),
            encoding="utf-8",
        )

    def _write_fonts(self) -> None:
        dest = self._site_dir / "fonts"
        dest.mkdir(parents=True, exist_ok=True)
        for name in _FONT_FILES:
            source = _FONT_DIR / name
            if not source.is_file():
                logger.warning("Self-hosted font missing: %s", source)
                continue
            (dest / name).write_bytes(source.read_bytes())

    def _write_dates(self, today: date | None = None) -> None:
        """Published days for the date popup. Unpublished days are the gaps."""
        days = sorted(day.isoformat() for day in self._list_day_pages())
        (self._site_dir / "dates.json").write_text(
            json.dumps({"dates": days}, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        script = _LOCAL_DATE_JS.replace("__PUBLISHED_DATES_JSON__", json.dumps(days), 1)
        script = script.replace(
            "__HOME_DAYS_JSON__",
            json.dumps(self._home_days(today), ensure_ascii=False).replace("</", "<\\/"),
            1,
        )
        (self._site_dir / "local-date.js").write_text(script, encoding="utf-8")

    def _home_days(self, today: date | None = None) -> dict[str, dict[str, dict[str, object]]]:
        """Home-page text for the days a home page can show: a few days back
        (the "recent three" list, plus slack for time zones and late publishes)
        through the last built day. The table stays small as the site grows,
        because local-date.js loads on every page."""
        today = date.today() if today is None else today
        first = today - timedelta(days=_HOME_BACK_DAYS)
        out: dict[str, dict[str, dict[str, object]]] = {"zh": {}, "en": {}}
        for day in sorted(self._list_day_pages()):
            if day < first:
                continue
            for lang in ("zh", "en"):
                verses = self._baked_watchwords(day, lang)
                if len(verses) != 2:
                    continue
                out[lang][day.isoformat()] = {
                    "label": format_date_zh(day) if lang == "zh" else format_date_en(day),
                    "verses": [
                        [html.unescape(text), html.unescape(ref)] for text, ref in verses
                    ],
                }
        return out

    def _write_service_worker(self, today: date | None = None) -> None:
        today = date.today() if today is None else today
        self._write_dates(today)
        shell = list(_SHELL_PAGES) + _precached_days(self._site_dir, today)
        token = _cache_token(self._site_dir, shell)
        script = _SW_JS.replace("__CACHE__", f"daily-texts-{token}", 1).replace(
            "__SHELL__",
            json.dumps(shell, indent=2),
            1,
        )
        (self._site_dir / "sw.js").write_text(script, encoding="utf-8")

    def _write_about_page(self) -> None:
        self._write_pair("about.html", _about_html("zh"), _about_html("en"))

    def _write_advent_star_page(self) -> None:
        self._write_pair("advent-star.html", _advent_star_html("zh"), _advent_star_html("en"))

    def _write_more_page(self) -> None:
        self._write_pair("more.html", _more_html("zh"), _more_html("en"))

    def _write_sources_page(self) -> None:
        self._write_pair("sources.html", _sources_html("zh"), _sources_html("en"))

    def _write_notes_page(self) -> None:
        self._write_pair("notes.html", _notes_html("zh"), _notes_html("en"))

    def _write_install_page(self) -> None:
        self._write_install_shots()
        self._write_pair("install.html", _install_html("zh"), _install_html("en"))

    def _write_pair(self, filename: str, zh_html: str, en_html: str) -> None:
        (self._site_dir / filename).write_text(zh_html, encoding="utf-8")
        en_dir = self._site_dir / "en"
        en_dir.mkdir(parents=True, exist_ok=True)
        (en_dir / filename).write_text(en_html, encoding="utf-8")

    def _remove_day_page(self, day: date) -> None:
        filename = f"{day.isoformat()}.html"
        for path in (self._site_dir / filename, self._site_dir / "en" / filename):
            if path.is_file():
                path.unlink()

    def _render_day(
        self,
        content: LocalizedDailyText,
        *,
        filename: str,
        prev_href: str | None,
        next_href: str | None,
    ) -> tuple[str, str]:
        pages: list[str] = []
        for lang in ("zh", "en"):
            page = self._html.format(
                content,
                include_source_link=self._include_source_link,
                stylesheet_href="styles.css",
                prev_href=prev_href,
                next_href=next_href,
                og_image=og_image_url(content.date, lang),
                og_image_alt=day_meta_description(content, lang=lang),
                **_lang_targets(filename, lang),
            )
            pages.append(page.content)
        return pages[0], pages[1]

    def _write_index_and_archive(self, days: list[date]) -> None:
        shown = featured_day(days)
        home_days = [day for day in days if shown is None or day <= shown]
        self._write_pair(
            "index.html",
            self._build_index(home_days, lang="zh"),
            self._build_index(home_days, lang="en"),
        )
        self._write_pair(
            "archive.html",
            self._build_archive(days, lang="zh"),
            self._build_archive(days, lang="en"),
        )

    def _write_sitemap(self, days: list[date] | None = None) -> None:
        """Write sitemap.xml for Search Console (home, about, archive, dated days)."""
        days = days if days is not None else self._list_day_pages()
        (self._site_dir / "sitemap.xml").write_text(
            _build_sitemap(days, featured=featured_day(days)),
            encoding="utf-8",
        )

    def _write_robots_txt(self) -> None:
        (self._site_dir / "robots.txt").write_text(
            "User-agent: *\n"
            "Allow: /\n"
            f"\nSitemap: {_SITE_BASE_URL}/sitemap.xml\n",
            encoding="utf-8",
        )

    def _write_install_shots(self) -> None:
        """Copy the illustrated install steps into the site so Pages can serve them."""
        dest = self._site_dir / "install"
        dest.mkdir(parents=True, exist_ok=True)
        if not _INSTALL_SHOTS.is_dir():
            logger.warning("Install screenshots not found at %s", _INSTALL_SHOTS)
            return
        for name in _INSTALL_SHOT_NAMES:
            src = _INSTALL_SHOTS / name
            if not src.is_file():
                logger.warning("Install screenshot missing: %s", src)
                continue
            (dest / name).write_bytes(src.read_bytes())

    def _write_today_page(self, latest: date | None = None) -> None:
        """Copy each language's newest day page to today.html.

        The copy keeps that day's canonical, so today.html is not a second URL
        for the same text. The language toggle still points at today.html.
        """
        days = self._list_day_pages()
        if latest is None:
            latest = featured_day(days)
        if latest is None:
            self._write_pair("today.html", _empty_today("zh"), _empty_today("en"))
            return
        # today.html is the Taiwan date. A prebuilt later page is not "next".
        prev_href, _next_href = _neighbors(latest, days)
        filename = f"{latest.isoformat()}.html"
        zh_src = self._site_dir / filename
        en_src = self._site_dir / "en" / filename
        zh_html = _replace_day_nav(
            _as_today_page(zh_src.read_text(encoding="utf-8"), lang="zh"),
            prev_href,
            None,
            lang="zh",
        )
        if not en_src.is_file():
            # An older day can be republished before its newer neighbor has an
            # English page. Keep the Chinese today URL working either way.
            (self._site_dir / "today.html").write_text(zh_html, encoding="utf-8")
            return
        en_html = _replace_day_nav(
            _as_today_page(en_src.read_text(encoding="utf-8"), lang="en"),
            prev_href,
            None,
            lang="en",
        )
        self._write_pair("today.html", zh_html, en_html)

    def _list_day_pages(self) -> list[date]:
        days: list[date] = []
        if not self._site_dir.is_dir():
            return days
        for path in self._site_dir.iterdir():
            match = _DAY_PAGE.match(path.name)
            if match and path.is_file():
                day = date.fromisoformat(match.group(1))
                if self._earliest_date is not None and day < self._earliest_date:
                    continue
                days.append(day)
        days.sort(reverse=True)
        return days

    def _refresh_neighbor_nav(self, current: date, days: list[date]) -> None:
        chronological = sorted(days)
        if current not in chronological:
            return
        idx = chronological.index(current)
        for neighbor_idx in (idx - 1, idx + 1):
            if neighbor_idx < 0 or neighbor_idx >= len(chronological):
                continue
            neighbor = chronological[neighbor_idx]
            prev_href, next_href = _neighbors(neighbor, days)
            filename = f"{neighbor.isoformat()}.html"
            for lang, path in (
                ("zh", self._site_dir / filename),
                ("en", self._site_dir / "en" / filename),
            ):
                if not path.is_file():
                    continue
                html = path.read_text(encoding="utf-8")
                updated = _replace_day_nav(html, prev_href, next_href, lang=lang)
                if updated != html:
                    path.write_text(updated, encoding="utf-8")

    def _baked_watchwords(self, day: date, lang: str) -> list[tuple[str, str]]:
        """Verse text already written into that day's page, in page order."""
        filename = f"{day.isoformat()}.html"
        path = self._site_dir / "en" / filename if lang == "en" else self._site_dir / filename
        if not path.is_file():
            return []
        html = path.read_text(encoding="utf-8")
        return [(text.strip(), ref.strip()) for text, ref in _BAKED_WATCHWORD.findall(html)]

    def _build_index(self, days: list[date] | None = None, *, lang: str = "zh") -> str:
        days = days if days is not None else self._list_day_pages()
        if not days:
            body = f'    <p class="empty">{ui(lang, "尚無每日經文。", "No readings yet.")}</p>\n'
        else:
            latest = days[0]
            latest_label = ui(lang, format_date_zh(latest), format_date_en(latest))
            recent = days[:3]
            items = "\n".join(_day_list_item(d, lang) for d in recent)
            verses = self._baked_watchwords(latest, lang)
            verse_html = ""
            if verses:
                names = (
                    ("舊約", "新約") if lang != "en" else ("Old Testament", "New Testament")
                )
                verse_html = "\n".join(
                    '    <div class="verse-block">\n'
                    f'      <p class="verse-kicker">{names[index]}</p>\n'
                    f'      <p class="verse">{text}</p>\n'
                    f'      <p class="ref">— {ref}</p>\n'
                    "    </div>"
                    for index, (text, ref) in enumerate(verses)
                )
                verse_html = f"\n{verse_html}\n"
            more = ui(lang, "開始今日靈修", "Begin today's devotion")
            body = (
                f'    <section class="today-open" data-date="{latest.isoformat()}">\n'
                f'    <p class="today-open__date">{latest_label}</p>'
                f"{verse_html}"
                f'    <p class="today-open__more"><a class="today-open__go" href="today.html">{more}</a></p>\n'
                f"    </section>\n"
                f'    <h2 class="archive-title">{ui(lang, "最近三天", "Recent days")}</h2>\n'
                f'    <ul class="archive-list">\n{items}\n    </ul>\n'
                f'    <p class="archive-more"><a href="archive.html">'
                f'{ui(lang, "日曆", "Calendar")}</a></p>\n'
            )

        return _shell_page(
            lang=lang,
            filename="index.html",
            title=pick(lang, _HOME_TITLE_ZH, _HOME_TITLE_EN),
            description=pick(lang, _HOME_DESCRIPTION, _HOME_DESCRIPTION_EN),
            body=body,
            extra_class="site-index",
        )

    def _build_archive(self, days: list[date] | None = None, *, lang: str = "zh") -> str:
        days = days if days is not None else self._list_day_pages()
        if not days:
            body = f'    <p class="empty">{ui(lang, "尚無每日經文。", "No readings yet.")}</p>\n'
        else:
            body = _archive_markup(days, lang=lang)

        return _shell_page(
            lang=lang,
            filename="archive.html",
            title=pick(lang, "日曆 · 摩拉維亞每日箴言", "Calendar · Moravian Daily Texts"),
            description=pick(lang, _ARCHIVE_DESCRIPTION, _ARCHIVE_DESCRIPTION_EN),
            body=body,
            extra_class="site-index archive-page",
            top_nav=True,
        )


_BAKED_WATCHWORD = re.compile(
    r'<p class="verse" data-verse="(?:ot|nt)">(.*?)</p>\s*<p class="ref">— (.*?)</p>',
    re.DOTALL,
)


def _day_list_item(day: date, lang: str) -> str:
    label = ui(lang, format_date_zh(day), format_date_en(day))
    iso = day.isoformat()
    return (
        "      <li>"
        f'<a href="{iso}.html" data-date="{iso}">'
        f"<span>{label}</span>"
        f'<span class="iso">{iso}</span>'
        "</a></li>"
    )


def _sitemap_url(
    loc: str,
    lastmod: date | None,
    alternates: list[tuple[str, str]],
) -> str:
    lines = ["  <url>", f"    <loc>{escape(loc)}</loc>"]
    if lastmod is not None:
        lines.append(f"    <lastmod>{lastmod.isoformat()}</lastmod>")
    for hreflang, href in alternates:
        lines.append(
            "    <xhtml:link rel=\"alternate\" "
            f'hreflang="{hreflang}" href="{escape(href, quote=True)}"/>'
        )
    lines.append("  </url>")
    return "\n".join(lines)


def _sitemap_pair(filename: str, lastmod: date | None) -> list[str]:
    zh, en = _public_urls(filename)
    alternates = [("zh-Hant", zh), ("en", en), ("x-default", zh)]
    return [
        _sitemap_url(zh, lastmod, alternates),
        _sitemap_url(en, lastmod, alternates),
    ]


def _build_sitemap(days: list[date], *, featured: date | None = None) -> str:
    """Sitemap for both languages: home, about, archive, and each dated page.

    Omits today.html (canonical points at the dated page), install.html, and
    the Search Console verification file. Shell pages are dated with the
    Taipei day on the home page, not a prebuilt later page.
    """
    newest = featured if featured is not None else (days[0] if days else None)
    entries: list[str] = []
    entries.extend(_sitemap_pair("index.html", newest))
    entries.extend(_sitemap_pair("about.html", newest))
    entries.extend(_sitemap_pair("advent-star.html", newest))
    entries.extend(_sitemap_pair("more.html", newest))
    entries.extend(_sitemap_pair("sources.html", newest))
    entries.extend(_sitemap_pair("archive.html", newest))
    for day in days:
        entries.extend(_sitemap_pair(f"{day.isoformat()}.html", day))
    body = "\n".join(entries)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        f"{body}\n"
        "</urlset>\n"
    )


def _archive_markup(days: list[date], *, lang: str = "zh", today: date | None = None) -> str:
    """Month calendar plus a collapsed list, newest month first in the list."""
    published = set(days)
    today = date.today() if today is None else today
    months = _months_between(min(published), max(published))
    focus = (today.year, today.month)
    if focus not in months:
        focus = months[-1]

    panels = "\n".join(
        _calendar_month(
            year,
            month,
            published,
            today=today,
            lang=lang,
            checked=(year, month) == focus,
            prev_month=months[i - 1] if i > 0 else None,
            next_month=months[i + 1] if i + 1 < len(months) else None,
        )
        for i, (year, month) in enumerate(months)
    )
    lists = "\n".join(
        _month_list(year, month, days, lang=lang, open_month=(year, month) == focus)
        for year, month in reversed(months)
    )
    return (
        f'    <h1 class="archive-page-title">{ui(lang, "日曆", "Calendar")}</h1>\n'
        '    <p class="cal-hint">'
        + ui(
            lang,
            "按過「阿們」的日子會亮起來。點任何一天，回到那天的經文。",
            "Days you finished with Amen are marked. Tap any day to return to it.",
        )
        + "</p>\n"
        f'    <div class="cal">\n{panels}\n    </div>\n'
        f'    <h2 class="archive-months-title">{ui(lang, "依月份", "By month")}</h2>\n'
        f'    <div class="archive-months">\n{lists}\n    </div>\n'
    )


def _months_between(start: date, end: date) -> list[tuple[int, int]]:
    months: list[tuple[int, int]] = []
    year, month = start.year, start.month
    while (year, month) <= (end.year, end.month):
        months.append((year, month))
        month += 1
        if month == 13:
            month = 1
            year += 1
    return months


def _month_id(year: int, month: int) -> str:
    return f"cal-{year}-{month:02d}"


def _month_names() -> tuple[str, ...]:
    return (
        "January",
        "February",
        "March",
        "April",
        "May",
        "June",
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
    )


def _month_label(year: int, month: int, *, lang: str, with_year: bool) -> str:
    zh = f"{year} 年 {month} 月" if with_year else f"{month} 月"
    en_month = _month_names()[month - 1]
    en = f"{en_month} {year}" if with_year else en_month
    return ui(lang, zh, en)


def _calendar_month(
    year: int,
    month: int,
    published: set[date],
    *,
    today: date,
    lang: str,
    checked: bool,
    prev_month: tuple[int, int] | None,
    next_month: tuple[int, int] | None,
) -> str:
    checked_attr = " checked" if checked else ""
    prev = _month_edge(prev_month, year, side="prev", lang=lang)
    nxt = _month_edge(next_month, year, side="next", lang=lang)
    title_zh = f"{year} 年 {month} 月"
    title_en = f"{_month_names()[month - 1]} {year}"
    title = ui(lang, title_zh, title_en)
    heads = "".join(
        f'<span class="cal-dow">{ui(lang, zh, en)}</span>'
        for zh, en in zip(
            ("日", "一", "二", "三", "四", "五", "六"),
            ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"),
            strict=True,
        )
    )
    cells = _calendar_cells(year, month, published, today, lang=lang)
    return (
        '      <div class="cal-month">\n'
        f'        <input class="cal-pick" type="radio" name="cal-month" id="{_month_id(year, month)}"{checked_attr}>\n'
        '        <div class="cal-sheet">\n'
        '          <div class="cal-nav">\n'
        f"            {prev}\n"
        f'            <h2 class="cal-nav__title">{title}</h2>\n'
        f"            {nxt}\n"
        "          </div>\n"
        f'          <div class="cal-grid" aria-label="{escape(pick(lang, title_zh, title_en))}">\n'
        f"            {heads}\n"
        f"{cells}\n"
        "          </div>\n"
        "        </div>\n"
        "      </div>"
    )


def _month_edge(
    target: tuple[int, int] | None,
    current_year: int,
    *,
    side: str,
    lang: str,
) -> str:
    css = "cal-nav__prev" if side == "prev" else "cal-nav__next"
    if target is None:
        return f'<span class="{css}"></span>'
    year, month = target
    mark = "‹ " if side == "prev" else " ›"
    text = _month_label(year, month, lang=lang, with_year=year != current_year)
    if side == "next":
        text = f"{text}{mark}"
    else:
        text = f"{mark}{text}"
    return f'<label class="{css}" for="{_month_id(year, month)}">{text}</label>'


def _calendar_cells(
    year: int, month: int, published: set[date], today: date, *, lang: str
) -> str:
    weeks = calendar.Calendar(firstweekday=calendar.SUNDAY).monthdayscalendar(year, month)
    lines: list[str] = []
    for week in weeks:
        for day_num in week:
            if day_num == 0:
                lines.append('            <span class="cal-day cal-day--pad"></span>')
                continue
            day = date(year, month, day_num)
            label = escape(pick(lang, format_date_zh(day), format_date_en(day)))
            if day not in published:
                lines.append(f'            <span class="cal-day cal-day--empty">{day_num}</span>')
                continue
            classes = "cal-day"
            current = ""
            if day == today:
                classes += " cal-day--today"
                current = ' aria-current="date"'
            lines.append(
                f'            <a class="{classes}" id="{day.isoformat()}" '
                f'href="{day.isoformat()}.html"'
                f' data-date="{day.isoformat()}"'
                f'{current} aria-label="{label}">{day_num}</a>'
            )
    return "\n".join(lines)


def _month_list(
    year: int, month: int, days: list[date], *, lang: str, open_month: bool
) -> str:
    in_month = [day for day in days if day.year == year and day.month == month]
    items = "\n".join(_day_list_item(day, lang) for day in in_month)
    opened = " open" if open_month else ""
    title = pick(lang, f"{year} 年 {month} 月", f"{_month_names()[month - 1]} {year}")
    return (
        f'      <details class="archive-month"{opened}>\n'
        f"        <summary>{title}</summary>\n"
        f'        <ul class="archive-list">\n{items}\n        </ul>\n'
        "      </details>"
    )


_HOME_TITLE_ZH = "摩拉維亞每日箴言｜今日經文・每日靈修"
_HOME_TITLE_EN = "Moravian Daily Texts for Today"
_HOME_DESCRIPTION = (
    "每天一段舊約、一段新約經文和禱告，中英對照，可選和合本等多種譯本，適合個人讀經與家庭靈修。"
)
_HOME_DESCRIPTION_EN = (
    "Moravian Daily Texts: an Old Testament watchword and a New Testament text "
    "each day, for personal and family devotion."
)
_ABOUT_DESCRIPTION = (
    "摩拉維亞每日箴言（Die Losungen）是自 1731 年印行的每日靈修讀本，每天一節舊約守望經文、一節新約教訓經文。"
    "本站的由來、讀經進度，如何用於家庭靈修。"
)
_ABOUT_DESCRIPTION_EN = (
    "The Moravian Daily Texts (Die Losungen) has been printed since 1731: an Old Testament watchword "
    "and a New Testament text each day. Its history, and how this site is used for devotion."
)
_ADVENT_STAR_DESCRIPTION = (
    "降臨節星星是什麼？赫恩胡特星（摩拉維亞之星）的由來，以及本站 12 月 1 日到 25 日、"
    "每讀一天點亮一道光芒的降臨節星星怎麼玩。"
)
_ADVENT_STAR_DESCRIPTION_EN = (
    "What is an Advent star? The story of the Moravian (Herrnhut) star, and how this site’s "
    "Advent star lights one ray for each day you read, from 1 to 25 December."
)
_ARCHIVE_DESCRIPTION = "摩拉維亞每日箴言歷日檔案，按日期回看每日靈修經文。"
_ARCHIVE_DESCRIPTION_EN = "Archive of the Moravian Daily Texts, by date."
_INSTALL_DESCRIPTION = "把摩拉維亞每日箴言加到手機主頁"
_INSTALL_DESCRIPTION_EN = "Add Moravian Daily Texts to your phone’s home screen."


def _empty_today(lang: str) -> str:
    body = (
        f'    <p class="empty">{ui(lang, "尚無每日經文。", "No readings yet.")}</p>\n'
        f'    <p class="archive-more"><a href="index.html">{ui(lang, "回首頁", "Home")}</a></p>\n'
    )
    return _shell_page(
        lang=lang,
        filename="today.html",
        title=pick(lang, "今日經文｜摩拉維亞每日箴言", "Moravian Daily Text"),
        description=pick(
            lang,
            "今天的摩拉維亞每日箴言：舊約與新約每日靈修經文。",
            "Today’s Moravian Daily Texts: the Old Testament watchword and New Testament text.",
        ),
        body=body,
        extra_class="site-index",
    )


def _shell_page(
    *,
    lang: str,
    filename: str,
    title: str,
    description: str,
    body: str,
    extra_class: str,
    top_nav: bool = False,
    footer_blurb: bool = True,
    nav_html: str = "",
    canonical_filename: str | None = None,
) -> str:
    targets = _lang_targets(filename, lang, canonical_filename=canonical_filename)
    prefix = targets["asset_prefix"]
    nav = ""
    if top_nav:
        label = ui(lang, "網站導覽", "Site")
        nav = f"""    <nav class="day-nav" aria-label="{label}">
      <a class="day-nav__prev" href="index.html">← {ui(lang, "首頁", "Home")}</a>
      <span class="day-nav__home" aria-current="page">{ui(lang, "日曆", "Calendar")}</span>
      <span class="day-nav__next" aria-disabled="true">{ui(lang, "後一日", "Next")} →</span>
    </nav>
"""
    elif nav_html:
        nav = nav_html
    brand = ""
    if not top_nav and filename == "index.html":
        brand = f"""    <h1 class="brand">{ui(lang, "摩拉維亞每日箴言", "Moravian Daily Texts")}</h1>
    <p class="subtitle">{ui(lang, "Moravian Daily Texts · 中文整理", "Unofficial English edition")}</p>
    <p class="lede">{ui(lang, "以神的話開始每一天", "Begin each day with the Word of God")}</p>
"""
    blurb = ""
    if footer_blurb:
        blurb_zh = (
            "Moravian Daily Texts 自 1731 年開始出版，是歷史最悠久、持續出版的每日靈修讀本之一。"
            "每天包含一段舊約經文、一段新約經文、禱告及讀經進度，陪伴全球信徒以神的話開始每一天。"
        )
        blurb_en = (
            "Moravian Daily Texts has been published since 1731. Each day offers an Old Testament "
            "watchword, a New Testament text, and a plan for reading Scripture."
        )
        blurb = f"""      <section class="about-blurb" aria-labelledby="about-blurb-title">
        <h2 id="about-blurb-title">{ui(lang, "關於 Moravian Daily Texts", "About Moravian Daily Texts")}</h2>
        <p>{escape(pick(lang, blurb_zh, blurb_en))}</p>
      </section>
"""
    seo = seo_links(
        canonical=targets["canonical_href"],
        alternate_zh=targets["alternate_zh"],
        alternate_en=targets["alternate_en"],
    )
    social = social_meta(
        title=title,
        description=description,
        url=targets["canonical_href"],
        lang=lang,
    )
    toggle = lang_toggle_html(lang, targets["href_zh"], targets["href_en"])
    return f"""<!DOCTYPE html>
{html_root_tag(lang, targets["href_zh"], targets["href_en"])}
<head>
{GOOGLE_TAG}  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="color-scheme" content="light dark" />
  <meta name="description" content="{escape(description, quote=True)}" />
  <title>{escape(title)}</title>
{social}{LANG_BOOT_SCRIPT}{seo}{local_date_script(prefix)}{pwa_head_tags(prefix, lang=lang)}{_FONT_LINKS}  <link rel="stylesheet" href="{prefix}styles.css" />
{deferred_script(prefix, "version.js")}{deferred_script(prefix, "practice.js")}{deferred_script(prefix, "install.js")}</head>
<body>
  <a class="skip-link" href="#main">{ui(lang, "跳至內容", "Skip to content")}</a>
  <div class="site-shell {extra_class}">
  <div class="version-picker">
{toggle}  </div>
{nav}    <main id="main">
{brand}{body}    </main>
    <footer class="site-foot">
{blurb}      <p class="foot-credit">{ui(lang, "摩拉維亞每日箴言 · 中文整理", "Moravian Daily Texts")}</p>
      {losungen_attribution_html(lang)}
    </footer>
{tabbar_html(lang)}  </div>
</body>
</html>
"""


def _as_today_page(day_html: str, *, lang: str) -> str:
    """Stable today.html: retitle, and point the language toggle at today.html.

    Canonical and hreflang stay on the dated page copied from the day file.
    The document title keeps that day's date, same format as the dated page.
    """
    match = _CANONICAL_DATE.search(day_html)
    if lang == "en":
        href_zh, href_en = "../today.html", "today.html"
        fallback = "Moravian Daily Text"
    else:
        href_zh, href_en = "today.html", "en/today.html"
        fallback = "今日經文｜摩拉維亞每日箴言"
    if match:
        title = site_document_title(date.fromisoformat(match.group(1)), lang)
    else:
        title = fallback
    html = _set_document_title(day_html, title)
    html = _HTML_TAG.sub(html_root_tag(lang, href_zh, href_en), html, count=1)
    html = _retarget_lang_toggle(html, href_zh, href_en)
    return _ABOUT_BLURB_SECTION.sub("", html, count=1)


def _set_document_title(html: str, title: str) -> str:
    """Keep `<title>`, og:title, and twitter:title on the same dated string."""
    safe_text = escape(title)
    safe_attr = escape(title, quote=True)
    html = _TITLE_TAG.sub(f"<title>{safe_text}</title>", html, count=1)

    def attr(pattern: re.Pattern[str], source: str) -> str:
        return pattern.sub(lambda m: f"{m.group(1)}{safe_attr}{m.group(2)}", source, count=1)

    html = attr(_OG_TITLE, html)
    return attr(_TWITTER_TITLE, html)


def _retarget_lang_toggle(html: str, href_zh: str, href_en: str) -> str:
    def repl(match: re.Match[str]) -> str:
        href = href_zh if match.group(3) == "zh-Hant" else href_en
        return f"{match.group(1)}{href}{match.group(2)}"

    return _TOGGLE_HREF.sub(repl, html)


_ABOUT_BLURB_SECTION = re.compile(
    r'[ \t]*<section class="about-blurb"[^>]*>.*?</section>\n',
    re.DOTALL,
)


_TITLE_TAG = re.compile(r"<title\b[^>]*>.*?</title>", re.DOTALL)
_OG_TITLE = re.compile(r'(<meta property="og:title" content=")[^"]*(")')
_TWITTER_TITLE = re.compile(r'(<meta name="twitter:title" content=")[^"]*(")')
_CANONICAL_DATE = re.compile(r'rel="canonical" href="[^"]*?(\d{4}-\d{2}-\d{2})\.html"')
_HTML_TAG = re.compile(r"<html\b[^>]*>")
_TOGGLE_HREF = re.compile(
    r'(<a class="lang-toggle__btn" href=")[^"]*(" hreflang="(zh-Hant|en)")'
)


def _neighbors(day: date, days_newest_first: list[date]) -> tuple[str | None, str | None]:
    chronological = sorted(days_newest_first)
    if day not in chronological:
        return None, None
    idx = chronological.index(day)
    prev_day = chronological[idx - 1] if idx > 0 else None
    next_day = chronological[idx + 1] if idx + 1 < len(chronological) else None
    prev_href = f"{prev_day.isoformat()}.html" if prev_day else None
    next_href = f"{next_day.isoformat()}.html" if next_day else None
    return prev_href, next_href


_DAY_EDGE = {
    "prev": re.compile(
        r'(?:<a|<span) class="day-nav__btn day-nav__prev".*?(?:</a>|</span>)',
        re.DOTALL,
    ),
    "next": re.compile(
        r'(?:<a|<span) class="day-nav__btn day-nav__next".*?(?:</a>|</span>)',
        re.DOTALL,
    ),
}


def _replace_day_nav(
    html: str,
    prev_href: str | None,
    next_href: str | None,
    *,
    lang: str,
) -> str:
    from daily_texts.infrastructure.formatters.html import _day_edge

    prev = _day_edge(prev_href, "prev", lang).strip()
    nxt = _day_edge(next_href, "next", lang).strip()
    html = _DAY_EDGE["prev"].sub(prev, html)
    return _DAY_EDGE["next"].sub(nxt, html)


# Dates are filled in when the file is written. The script never calls analytics
# and never requests a day that is missing from this list or later than its last entry.
_LOCAL_DATE_JS = r"""// The reader's own calendar day, in any time zone. Dated pages are built days
// ahead, so the home page and today.html can follow the device clock instead
// of waiting for Daily Publish to roll the static front pages. The static
// copies stay on the Taiwan publish day for readers without JavaScript and
// for crawlers. A day that is not built yet is never requested: the newest
// built day on or before the device date is shown.
(function () {
  "use strict";

  var DATES = __PUBLISHED_DATES_JSON__;
  var HOME = __HOME_DAYS_JSON__;

  function pad(n) {
    return (n < 10 ? "0" : "") + n;
  }

  function deviceISO() {
    try {
      var now = new Date();
      if (isNaN(now.getTime())) return "";
      var y = now.getFullYear();
      var m = now.getMonth() + 1;
      var d = now.getDate();
      if (y < 1000 || m < 1 || m > 12 || d < 1 || d > 31) return "";
      return y + "-" + pad(m) + "-" + pad(d);
    } catch (err) {
      return "";
    }
  }

  // The device's own day. Kept under this name for the code below.
  function siteISO() {
    return deviceISO();
  }

  function published() {
    var copy = [];
    if (!DATES || !DATES.length) return copy;
    for (var i = 0; i < DATES.length; i++) {
      if (/^\d{4}-\d{2}-\d{2}$/.test(DATES[i])) copy.push(DATES[i]);
    }
    copy.sort();
    return copy;
  }

  function choiceQuery() {
    try {
      var params = new URLSearchParams(window.location.search);
      var next = new URLSearchParams();
      var lang = params.get("lang");
      var version = params.get("version");
      if (lang === "zh" || lang === "en") next.set("lang", lang);
      if (version) next.set("version", version);
      var query = next.toString();
      return query ? "?" + query : "";
    } catch (err) {
      return "";
    }
  }

  function isTodayPage() {
    try {
      return /(?:^|\/)today\.html$/.test(window.location.pathname || "");
    } catch (err) {
      return false;
    }
  }

  function pageDate() {
    var link = document.querySelector('link[rel="canonical"]');
    if (!link) return "";
    var match = (link.getAttribute("href") || "").match(/(\d{4}-\d{2}-\d{2})\.html/);
    return match ? match[1] : "";
  }

  // The newest built day on or before the device day. "" when every built day
  // is later (or none is built).
  function siteTarget(dates) {
    var today = siteISO();
    if (!today || !dates.length) return "";
    var pick = "";
    for (var i = 0; i < dates.length; i++) {
      if (dates[i] <= today) pick = dates[i];
    }
    return pick;
  }

  if (window.__dailyTextsRedirect) return;

  var dates = published();
  var target = siteTarget(dates);
  var latest = dates.length ? dates[dates.length - 1] : "";

  if (isTodayPage() && target) {
    var shown = pageDate();
    if (shown && target !== shown) {
      try {
        window.location.replace(target + ".html" + choiceQuery());
      } catch (err) {}
      return;
    }
  }

  function pageLang() {
    var lang = document.documentElement.getAttribute("data-page-lang");
    return lang === "en" ? "en" : "zh";
  }

  // Show the device day's verses and date on the home page, and list that day
  // and the two before it. The static markup stays as the no-script fallback.
  function showHomeDay() {
    var open = document.querySelector(".today-open[data-date]");
    if (!open || !target) return;
    var shownDay = open.getAttribute("data-date") || "";
    if (!shownDay || shownDay === target) return;
    var lang = pageLang();
    var table = HOME && HOME[lang] ? HOME[lang] : {};
    var entry = table[target];
    if (!entry || !entry.verses || entry.verses.length !== 2) return;
    var verses = open.querySelectorAll(".verse-block");
    if (verses.length !== 2) return;
    for (var i = 0; i < 2; i++) {
      var text = verses[i].querySelector(".verse");
      var ref = verses[i].querySelector(".ref");
      if (!text || !ref) return;
    }
    for (var j = 0; j < 2; j++) {
      verses[j].querySelector(".verse").textContent = entry.verses[j][0];
      verses[j].querySelector(".ref").textContent = "— " + entry.verses[j][1];
    }
    var label = open.querySelector(".today-open__date");
    if (label && entry.label) label.textContent = entry.label;
    open.setAttribute("data-date", target);
    var go = open.querySelector(".today-open__go");
    if (go) go.setAttribute("href", target + ".html" + choiceQuery());

    var list = document.querySelector("ul.archive-list");
    if (!list) return;
    var recent = [];
    for (var k = dates.length - 1; k >= 0 && recent.length < 3; k--) {
      if (dates[k] <= target && table[dates[k]]) recent.push(dates[k]);
    }
    if (recent.length < 3 || recent[0] !== target) return;
    while (list.firstChild) list.removeChild(list.firstChild);
    for (var n = 0; n < recent.length; n++) {
      var day = recent[n];
      var li = document.createElement("li");
      var a = document.createElement("a");
      a.setAttribute("href", day + ".html");
      a.setAttribute("data-date", day);
      var name = document.createElement("span");
      name.textContent = table[day].label || day;
      var iso = document.createElement("span");
      iso.className = "iso";
      iso.textContent = day;
      a.appendChild(name);
      a.appendChild(iso);
      li.appendChild(a);
      list.appendChild(li);
    }
  }

  // Days after the reader's own day stay hidden in the calendar.
  function archiveLimit() {
    return deviceISO();
  }

  function hideArchive(local) {
    var root = document.querySelector(".archive-page");
    if (!root || !local) return;
    var nodes = root.querySelectorAll("[data-date]");
    Array.prototype.forEach.call(nodes, function (node) {
      var day = node.getAttribute("data-date") || "";
      if (!day || day <= local) return;
      var item = node.closest("li");
      if (item) item.classList.add("is-after-local");
      if (node.classList.contains("cal-day")) {
        node.classList.add("is-after-local");
        node.removeAttribute("href");
        node.removeAttribute("aria-current");
        node.setAttribute("aria-disabled", "true");
        node.setAttribute("tabindex", "-1");
      }
    });
    var months = root.querySelectorAll(".archive-month");
    Array.prototype.forEach.call(months, function (month) {
      var items = month.querySelectorAll(".archive-list li");
      if (!items.length) return;
      var hidden = month.querySelectorAll(".archive-list li.is-after-local");
      if (hidden.length === items.length) month.classList.add("is-after-local");
    });
    var opened = root.querySelector(".archive-month[open].is-after-local");
    if (opened) {
      opened.removeAttribute("open");
      var visibleMonth = root.querySelector(".archive-month:not(.is-after-local)");
      if (visibleMonth) visibleMonth.setAttribute("open", "");
    }
    var checked = root.querySelector(".cal-pick:checked");
    if (!checked) return;
    var sheet = checked.closest(".cal-month");
    if (!sheet) return;
    var links = sheet.querySelectorAll("a.cal-day[data-date]");
    if (!links.length) return;
    var blocked = sheet.querySelectorAll("a.cal-day.is-after-local");
    if (blocked.length !== links.length) return;
    var picks = root.querySelectorAll(".cal-month .cal-pick");
    for (var i = picks.length - 1; i >= 0; i--) {
      var month = picks[i].closest(".cal-month");
      if (month && month.querySelector("a.cal-day[data-date]:not(.is-after-local)")) {
        picks[i].checked = true;
        return;
      }
    }
  }

  function applyDom() {
    showHomeDay();
    if (target && latest && target !== latest) {
      var query = choiceQuery();
      var links = document.querySelectorAll('a[href="today.html"]');
      Array.prototype.forEach.call(links, function (link) {
        link.setAttribute("href", target + ".html" + query);
      });
    }
    hideArchive(archiveLimit());
    if (isTodayPage() || document.querySelector(".today-open[data-date]")) startMidnightWatch();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", applyDom);
  } else {
    applyDom();
  }

  // An installed app or a tab left open past the reader's own midnight shows the
  // new day when it comes back to the screen (or within a minute while open).
  // Only the home page and today.html do this, and never while a field is focused.
  function startMidnightWatch() {
    var openedOn = siteISO();
    function typing() {
      var el = document.activeElement;
      return !!el && /^(TEXTAREA|INPUT|SELECT)$/.test(el.tagName || "");
    }
    function refreshIfDayChanged() {
      try {
        if (document.visibilityState && document.visibilityState !== "visible") return;
        if (typing()) return;
        if (siteISO() && siteISO() !== openedOn) window.location.reload();
      } catch (err) {}
    }
    document.addEventListener("visibilitychange", refreshIfDayChanged);
    window.addEventListener("pageshow", function (event) {
      if (event && event.persisted) refreshIfDayChanged();
    });
    window.setInterval(refreshIfDayChanged, 60000);
  }

})();
"""

_VERSION_JS = """\
// Bible-version picker. The page language is the URL (data-page-lang);
// the head script sends ?lang= / the other language's ?version= to that URL.
// Version: ?version= when it belongs to this page → per-language localStorage → default.
// The browser language list is not read here. Default Chinese version is RCUV.
(function () {
  "use strict";

  function track(name, params) {
    try {
      if (typeof gtag === "function") gtag("event", name, params || {});
    } catch (err) {}
  }

  var LANG_KEY = "dailyTexts.lang";
  var VERSION_KEY = "dailyTexts.bibleVersion";
  var ENGLISH = [
    { code: "NIV", label: "NIV" },
    { code: "KJV", label: "KJV" }
  ];
  var CHINESE = ["CUV", "RCUV", "CNVT", "CSBT", "WCB", "OCCBT"];
  var DEFAULTS = { zh: "RCUV", en: "NIV" };

  var select = document.getElementById("bible-version");
  var dataEl = document.getElementById("day-data");
  var day = null;
  if (dataEl) {
    try {
      day = JSON.parse(dataEl.textContent || "{}");
    } catch (err) {
      day = null;
    }
  }

  function queryParam(name) {
    try {
      return new URLSearchParams(window.location.search).get(name);
    } catch (err) {
      return null;
    }
  }

  function stored(key) {
    try {
      return window.localStorage.getItem(key);
    } catch (err) {
      return null;
    }
  }

  function remember(key, value) {
    try {
      window.localStorage.setItem(key, value);
    } catch (err) {
      /* ignore */
    }
  }

  function listFor(lang) {
    var fallback = lang === "en"
      ? ENGLISH
      : CHINESE.map(function (code) { return { code: code, label: code }; });
    var fromDay = day && (lang === "en" ? day.english_versions : day.versions);
    if (!fromDay || !fromDay.length) return fallback;
    if (lang !== "en") return fromDay;
    var allowed = {};
    ENGLISH.forEach(function (item) { allowed[item.code] = true; });
    var merged = fromDay.filter(function (item) { return allowed[item.code]; });
    var seen = {};
    merged.forEach(function (item) { seen[item.code] = true; });
    fallback.forEach(function (item) {
      if (!seen[item.code]) merged.push(item);
    });
    return merged;
  }

  function codesFor(lang) {
    return listFor(lang).map(function (item) {
      return item.code;
    });
  }

  function resolveLang() {
    return document.documentElement.getAttribute("data-page-lang") === "en" ? "en" : "zh";
  }

  function storedVersion(lang, codes) {
    var saved = stored(VERSION_KEY + "." + lang);
    if (saved && codes.indexOf(saved) >= 0) return saved;
    if (lang === "zh") {
      var legacy = stored(VERSION_KEY);
      if (legacy && codes.indexOf(legacy) >= 0) return legacy;
    }
    var fallback = (day && (lang === "en" ? day.default_english_version : day.default_version)) || DEFAULTS[lang];
    if (codes.indexOf(fallback) >= 0) return fallback;
    return codes[0];
  }

  function resolveVersion(lang, codes) {
    var q = queryParam("version");
    if (q && codes.indexOf(q) >= 0) return q;
    return storedVersion(lang, codes);
  }

  function gatewayMap() {
    var map = {
      CUV: "CUV",
      RCUV: "RCU17TS",
      CNVT: "CNVT",
      CSBT: "CSBT",
      KJV: "KJV",
      NIV: "NIV"
    };
    var extra = (day && day.gateway) || {};
    Object.keys(extra).forEach(function (key) { map[key] = extra[key]; });
    return map;
  }

  function gatewayCode(siteCode) {
    var map = gatewayMap();
    return Object.prototype.hasOwnProperty.call(map, siteCode) ? map[siteCode] : null;
  }

  function gatewayUrl(ref, siteCode) {
    var code = gatewayCode(siteCode);
    if (!code || !ref) return "";
    return (
      "https://www.biblegateway.com/passage/?search=" +
      encodeURIComponent(ref) +
      "&version=" +
      encodeURIComponent(code)
    );
  }

  function fillSelect(lang, version) {
    if (!select) return;
    var list = listFor(lang);
    select.innerHTML = "";
    list.forEach(function (item) {
      var opt = document.createElement("option");
      opt.value = item.code;
      opt.textContent = item.label;
      if (item.code === version) opt.selected = true;
      select.appendChild(opt);
    });
    select.value = version;
  }

  function textFor(block, siteCode) {
    if (!block || !block.translations) return "";
    var direct = block.translations[siteCode];
    if (direct && String(direct).trim()) return direct;
    // No silent cross-version substitution: showing another version's wording
    // under the selected version's label and copyright would be wrong. Return
    // empty so the caller renders the Bible Gateway link instead.
    return "";
  }

  function applyVerses(siteCode, lang) {
    if (!day) return;
    var map = { week: day.week_watchword, ot: day.ot, nt: day.nt };
    Object.keys(map).forEach(function (role) {
      var el = document.querySelector('[data-verse="' + role + '"]');
      var block = map[role];
      if (!el || !block) return;
      var text = textFor(block, siteCode);
      el.textContent = "";
      if (text) {
        el.textContent = text;
        reportFums(block, siteCode);
        return;
      }
      var href = gatewayUrl(block.reference, siteCode);
      if (!href) return;
      var link = document.createElement("a");
      link.className = "verse__fallback";
      link.href = href;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.textContent = lang === "en" ? "Read on Bible Gateway" : "在 Bible Gateway 閱讀";
      el.appendChild(link);
    });
  }

  function applyReadingLinks(siteCode, lang) {
    var links = document.querySelectorAll("a.reading__open");
    Array.prototype.forEach.call(links, function (link) {
      var ref = link.getAttribute("data-ref");
      if (!ref) return;
      var href = gatewayUrl(ref, siteCode);
      if (!href) {
        link.hidden = true;
        return;
      }
      link.hidden = false;
      link.href = href;
      var zh = link.getAttribute("data-label-zh") || ref;
      if (lang === "en") {
        link.title = "Read on Bible Gateway";
        link.setAttribute("aria-label", "Read " + ref);
      } else {
        link.title = "在 Bible Gateway 閱讀";
        link.setAttribute("aria-label", "閱讀 " + zh);
      }
    });
  }

  var EXTRA_NOTICES = {
    NIV: "Scripture quotations taken from The Holy Bible, New International Version®, NIV®. Copyright © 1973, 1978, 1984, 2011 by Biblica, Inc.™ Used by permission. All rights reserved worldwide."
  };

  function reportFums(block, siteCode) {
    var raw = block && block.fums && block.fums[siteCode];
    if (!raw) return;
    raw.split(/\\s+/).forEach(function (token) {
      if (!token || reportFums.seen[token]) return;
      reportFums.seen[token] = true;
      var ping = new Image();
      ping.referrerPolicy = "no-referrer";
      ping.src = "https://fums.api.bible/fums/?t=" + encodeURIComponent(token);
    });
  }
  reportFums.seen = {};

  function applyNotice(siteCode) {
    var note = document.getElementById("version-notice");
    if (!note) return;
    var notices = (day && day.notices) || {};
    var text = notices[siteCode] || EXTRA_NOTICES[siteCode] || "";
    note.hidden = !text;
    if (text) note.textContent = text;
  }

  function syncUrl(version) {
    try {
      var url = new URL(window.location.href);
      url.searchParams.delete("lang");
      if (select) url.searchParams.set("version", version);
      window.history.replaceState({}, "", url.toString());
    } catch (err) {
      /* file:// or unsupported */
    }
  }

  function apply(lang, version) {
    fillSelect(lang, version);
    applyVerses(version, lang);
    applyReadingLinks(version, lang);
    applyNotice(version);
    remember(VERSION_KEY + "." + lang, version);
    syncUrl(version);
    keepVersion(version);
  }

  function linkWithVersion(href, version) {
    if (!href || href.charAt(0) === "#" || !version) return href;
    try {
      var url = new URL(href, window.location.href);
      if (url.origin !== window.location.origin) return href;
      url.searchParams.set("version", version);
      var file = url.pathname.split("/").pop() || href;
      return file + url.search + url.hash;
    } catch (err) {
      return href;
    }
  }

  function keepVersion(version) {
    if (!version) return;
    window.__dailyTextsVersion = version;
    var links = document.querySelectorAll(
      ".day-nav--date a[href], a.day-today, .cal-pop a[href]"
    );
    Array.prototype.forEach.call(links, function (link) {
      var href = link.getAttribute("href") || "";
      var next = linkWithVersion(href, version);
      if (next && next !== href) link.setAttribute("href", next);
    });
  }

  window.dailyTextsLink = function (href) {
    return linkWithVersion(href, window.__dailyTextsVersion || "");
  };

  if (window.__dailyTextsRedirect) {
    /* Head script is leaving this URL for the other language. */
  } else {
    var lang = resolveLang();
    var version = resolveVersion(lang, codesFor(lang));
    apply(lang, version);

    if (select) {
      select.addEventListener("change", function () {
        version = select.value;
        apply(lang, version);
        track("bible_version", { version: version, language: lang });
      });
    }
  }

  var buttons = document.querySelectorAll("[data-set-lang]");
  Array.prototype.forEach.call(buttons, function (btn) {
    btn.addEventListener("click", function () {
      var next = btn.getAttribute("data-set-lang");
      if (next !== "en" && next !== "zh") return;
      if (next !== resolveLang()) {
        track("language_switch", { language: next, transport_type: "beacon" });
      }
      remember(LANG_KEY, next);
    });
  });
})();
"""
# Web app manifest. Relative URLs resolve against the manifest's own location,
# so start_url/scope stay correct under the GitHub Pages subpath (…/daily-texts/).
# start_url points at today.html so the installed shortcut always opens the latest day.
_MANIFEST_JSON = f"""\
{{
  "name": "{PWA_NAME_ZH}",
  "short_name": "{PWA_NAME_ZH}",
  "lang": "zh-Hant",
  "description": "摩拉維亞每日箴言 · Moravian Daily Texts 中文版",
  "start_url": "today.html",
  "scope": "./",
  "id": "./",
  "display": "standalone",
  "orientation": "portrait",
  "background_color": "#f7f6f2",
  "theme_color": "#f7f6f2",
  "icons": [
    {{ "src": "icon-48.png?v={ICON_VERSION}", "sizes": "48x48", "type": "image/png", "purpose": "any" }},
    {{ "src": "icon-96.png?v={ICON_VERSION}", "sizes": "96x96", "type": "image/png", "purpose": "any" }},
    {{ "src": "icon-192.png?v={ICON_VERSION}", "sizes": "192x192", "type": "image/png", "purpose": "any" }},
    {{ "src": "icon-512.png?v={ICON_VERSION}", "sizes": "512x512", "type": "image/png", "purpose": "any" }},
    {{ "src": "icon-512.png?v={ICON_VERSION}", "sizes": "512x512", "type": "image/png", "purpose": "maskable" }},
    {{ "src": "favicon.svg?v={ICON_VERSION}", "sizes": "any", "type": "image/svg+xml", "purpose": "any" }}
  ]
}}
"""

# Registers the service worker so the site can be installed from the browser
# menu. On the guide page, a direct Install button appears only when the
# browser offers one. The about-page note is hidden once the site is already
# open from the home-screen icon.
# A fetch handler is what lets Android Chrome install a real app (WebAPK).
# The same handler stores pages the reader has opened, plus the shell
# (today, styles, scripts), so the installed app still opens offline.
_SW_JS = """\
var CACHE = "__CACHE__";
var SHELL = __SHELL__;

function cacheKey(request) {
  var url = new URL(request.url);
  url.search = "";
  url.hash = "";
  return url.toString();
}

function isPage(request, url) {
  if (request.mode === "navigate") return true;
  return url.pathname.endsWith(".html") || url.pathname.endsWith("/");
}

function isAsset(url) {
  return /\\.(?:css|js|png|webmanifest|svg|ico|jpg|jpeg|webp|woff2)$/.test(url.pathname);
}

function isFreshAsset(url) {
  return /\\.(?:css|js)$/.test(url.pathname);
}

function offlinePage() {
  var html = [
    "<!DOCTYPE html>",
    '<html lang="zh-Hant"><meta charset="utf-8">',
    '<meta name="viewport" content="width=device-width, initial-scale=1">',
    "<title>離線 · 每日箴言</title>",
    '<body style="margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#f7f6f2;color:#2a2a27;font-family:Georgia,serif">',
    '<main style="max-width:28rem;padding:2rem;line-height:1.7">',
    '<h1 style="font-weight:500;font-size:1.35rem">這一天還沒有下載</h1>',
    "<p>連線時開過的日子會留在這台裝置上，之後可以離線閱讀。</p>",
    '<p><a href="today.html">打開今日經文</a></p>',
    "</main></body></html>"
  ].join("");
  return new Response(html, {
    headers: { "Content-Type": "text/html; charset=utf-8" }
  });
}

self.addEventListener("install", function (event) {
  event.waitUntil(
    caches.open(CACHE).then(function (cache) {
      return Promise.all(SHELL.map(function (url) {
        return cache.add(new Request(url, { cache: "reload" })).catch(function () {});
      }));
    }).then(function () {
      return self.skipWaiting();
    })
  );
});

self.addEventListener("activate", function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.filter(function (key) {
        return key !== CACHE;
      }).map(function (key) {
        return caches.delete(key);
      }));
    }).then(function () {
      return self.clients.claim();
    })
  );
});

self.addEventListener("fetch", function (event) {
  var request = event.request;
  if (request.method !== "GET") return;
  var url;
  try {
    url = new URL(request.url);
  } catch (err) {
    return;
  }
  if (url.origin !== self.location.origin) return;
  var page = isPage(request, url);
  if (!page && !isAsset(url)) return;

  event.respondWith(
    caches.open(CACHE).then(function (cache) {
      var key = cacheKey(request);
      if (!page && !isFreshAsset(url)) {
        return cache.match(key).then(function (cached) {
          var refreshed = fetch(request).then(function (response) {
            if (response && response.ok) cache.put(key, response.clone());
            return response;
          }).catch(function () {
            return cached;
          });
          return cached || refreshed;
        });
      }
      return fetch(request).then(function (response) {
        if (response && response.ok) cache.put(key, response.clone());
        return response;
      }).catch(function () {
        return cache.match(key).then(function (cached) {
          if (cached) return cached;
          if (url.pathname.endsWith("/")) {
            return cache.match(new URL("index.html", url).toString()).then(function (index) {
              return index || offlinePage();
            });
          }
          return offlinePage();
        });
      });
    })
  );
});
"""

# Opens the system share sheet (LINE, Messages, WhatsApp, Mail, …) with the
# day's two watchwords, the prayer for the page language, and a dated URL.
# Desktop browsers without Web Share copy the same text instead.
_SHARE_JS = """\
(function () {
  "use strict";

  var SHARE_SRC = document.currentScript && document.currentScript.src;

  function track(name, params) {
    try {
      if (typeof gtag === "function") gtag("event", name, params || {});
    } catch (err) {}
  }

  function dayData() {
    var el = document.getElementById("day-data");
    if (!el) return null;
    try {
      return JSON.parse(el.textContent || "{}");
    } catch (err) {
      return null;
    }
  }

  function isEnglish() {
    return document.documentElement.getAttribute("data-page-lang") === "en";
  }

  function verseText(role) {
    var el = document.querySelector('[data-verse="' + role + '"]');
    if (!el) return "";
    return (el.textContent || "").replace(/\\s+/g, " ").trim();
  }

  function refFor(block, english) {
    if (!block) return "";
    if (english) return block.reference || block.reference_zh || "";
    return block.reference_zh || block.reference || "";
  }

  function pageUrl(day) {
    try {
      var path = window.location.pathname || "";
      var base = path.replace(/[^/]+$/, "");
      var file = (day && day.date ? day.date : "today") + ".html";
      var url = window.location.origin + base + file;
      var params = new URLSearchParams(window.location.search);
      params.delete("lang");
      var query = params.toString();
      return query ? url + "?" + query : url;
    } catch (err) {
      return window.location.href;
    }
  }

  function shareTitle(day, english) {
    if (!day) return english ? "Moravian Daily Texts" : "摩拉維亞每日箴言";
    if (english) {
      return (day.date_title_en || day.date || "") + " · Moravian Daily Texts";
    }
    return (day.date_title_zh || day.date || "") + " · 摩拉維亞每日箴言";
  }

  function shareText(day, english) {
    var lines = [];
    var ot = day && day.ot;
    var nt = day && day.nt;
    var otRef = refFor(ot, english);
    var ntRef = refFor(nt, english);
    var otText = verseText("ot");
    var ntText = verseText("nt");

    if (english) {
      if (otText) {
        lines.push("Old Testament" + (otRef ? " (" + otRef + ")" : ""));
        lines.push(otText);
      }
      if (ntText) {
        if (lines.length) lines.push("");
        lines.push("New Testament" + (ntRef ? " (" + ntRef + ")" : ""));
        lines.push(ntText);
      }
      var prayerEn = ((day && day.prayer_en) || "").trim();
      if (prayerEn) {
        if (lines.length) lines.push("");
        lines.push("Prayer");
        lines.push(prayerEn);
        var sourceEn = document.querySelector(".prayer-source");
        var citeEn = sourceEn && (sourceEn.textContent || "").trim();
        if (citeEn) lines.push(citeEn);
      }
    } else {
      if (otText) {
        lines.push("舊約" + (otRef ? "（" + otRef + "）" : ""));
        lines.push(otText);
      }
      if (ntText) {
        if (lines.length) lines.push("");
        lines.push("新約" + (ntRef ? "（" + ntRef + "）" : ""));
        lines.push(ntText);
      }
      var prayer = ((day && day.prayer) || "").trim();
      if (prayer) {
        if (lines.length) lines.push("");
        lines.push("今日禱文");
        lines.push(prayer);
        var source = document.querySelector(".prayer-source");
        var cite = source && (source.textContent || "").trim();
        if (cite) lines.push(cite);
      }
    }
    return lines.join("\\n");
  }

  function shareCredit(english) {
    return english
      ? "— Moravian Daily Texts · mannatoday.github.io/daily-texts"
      : "— 摩拉維亞每日箴言 · mannatoday.github.io/daily-texts";
  }

  function showStatus(message) {
    var status = document.getElementById("share-status");
    if (!status) return;
    status.textContent = message;
    window.setTimeout(function () {
      status.textContent = "";
    }, 2200);
  }

  function trackShare(method, english, extra) {
    var params = {
      method: method,
      content_type: "daily_text",
      language: english ? "en" : "zh"
    };
    if (extra) {
      Object.keys(extra).forEach(function (key) {
        params[key] = extra[key];
      });
    }
    track("share", params);
  }

  function copyFallback(text, english) {
    var done = english ? "Copied" : "已複製";
    var fail = english ? "Could not copy" : "無法複製";
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(
        function () {
          showStatus(done);
          trackShare("copy", english);
        },
        function () { showStatus(fail); }
      );
      return;
    }
    try {
      var area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.left = "-9999px";
      document.body.appendChild(area);
      area.select();
      document.execCommand("copy");
      document.body.removeChild(area);
      showStatus(done);
      trackShare("copy", english);
    } catch (err) {
      showStatus(fail);
    }
  }

  function sharePayload() {
    var day = dayData();
    var english = isEnglish();
    var url = pageUrl(day);
    var title = shareTitle(day, english);
    var body = shareText(day, english);
    var credit = shareCredit(english);
    var shared = body ? body + "\\n\\n" + credit : credit;
    var text = (body ? body + "\\n\\n" : "") + url + "\\n" + credit;
    return { day: day, english: english, url: url, title: title, shared: shared, text: text };
  }

  function shareLink() {
    var item = sharePayload();
    var payload = { title: item.title, text: item.shared, url: item.url };
    if (typeof navigator.share === "function") {
      navigator.share(payload).then(function () {
        trackShare("link", item.english);
      }).catch(function (err) {
        if (err && err.name === "AbortError") return;
        copyFallback(item.text, item.english);
      });
      return;
    }
    copyFallback(item.text, item.english);
  }

  var cardLoading = null;

  function cardScriptUrl() {
    var src = SHARE_SRC || "";
    if (!src) {
      var scripts = document.getElementsByTagName("script");
      for (var i = 0; i < scripts.length; i++) {
        var href = scripts[i].src || "";
        if (/share\\.js(?:\\?|$)/.test(href)) {
          src = href;
          break;
        }
      }
    }
    try {
      if (src) return new URL("share-card.js", src).href;
    } catch (err) {}
    return "share-card.js";
  }

  function loadCard() {
    if (window.dailyTextsShareCard) return Promise.resolve(window.dailyTextsShareCard);
    if (cardLoading) return cardLoading;
    cardLoading = new Promise(function (resolve, reject) {
      var script = document.createElement("script");
      script.src = cardScriptUrl();
      script.onload = function () { resolve(window.dailyTextsShareCard); };
      script.onerror = function () {
        cardLoading = null;
        reject(new Error("share-card"));
      };
      document.head.appendChild(script);
    });
    return cardLoading;
  }

  function start() {
    var btn = document.getElementById("share-day");
    var panel = document.getElementById("share-panel");
    if (!btn) return;
    if (!panel || typeof panel.showModal !== "function") {
      btn.addEventListener("click", shareLink);
      return;
    }

    btn.addEventListener("click", function () {
      panel.showModal();
      btn.setAttribute("aria-expanded", "true");
      var first = panel.querySelector("[data-share='link']");
      if (first) first.focus();
    });
    panel.addEventListener("close", function () {
      btn.setAttribute("aria-expanded", "false");
      var card = document.getElementById("share-card");
      var actions = document.getElementById("share-actions");
      if (card) card.hidden = true;
      if (actions) actions.hidden = false;
    });
    panel.addEventListener("click", function (event) {
      if (event.target === panel) {
        panel.close();
        return;
      }
      var node = event.target && event.target.closest
        ? event.target.closest("[data-share]")
        : null;
      if (!node || node.id === "share-card-go") return;
      var kind = node.getAttribute("data-share");
      var item = sharePayload();
      if (kind === "link") {
        shareLink();
        return;
      }
      if (kind === "copy") {
        copyFallback(item.text, item.english);
        return;
      }
      if (kind === "image") {
        loadCard().then(function (card) {
          if (card && card.open) card.open();
        }).catch(function () {
          showStatus(item.english ? "Could not prepare the image" : "圖卡沒有準備好");
        });
      }
    });
    var closeBtn = document.getElementById("share-panel-close");
    if (closeBtn) {
      closeBtn.addEventListener("click", function () { panel.close(); });
    }
  }

  window.dailyTextsShare = {
    track: trackShare,
    status: showStatus,
    payload: sharePayload
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
"""

_INSTALL_JS = """\
(function () {
  "use strict";

  function track(name, params) {
    try {
      if (typeof gtag === "function") gtag("event", name, params || {});
    } catch (err) {}
  }

  if ("serviceWorker" in navigator) {
    var swUrl = "sw.js";
    var manifest = document.querySelector('link[rel="manifest"]');
    if (manifest && manifest.href) {
      try {
        swUrl = new URL("sw.js", manifest.href).href;
      } catch (err) {}
    }
    navigator.serviceWorker.register(swUrl).catch(function () {});
  }

  var THEME_KEY = "dailyTexts.theme";
  var SIZE_KEY = "dailyTexts.textSize";
  var SIZES = ["sm", "md", "lg", "xl"];
  var THEME_LIGHT = "#f7f6f2";
  var THEME_DARK = "#121211";

  function readPref(key) {
    try {
      return window.localStorage.getItem(key);
    } catch (err) {
      return null;
    }
  }

  function writePref(key, value) {
    try {
      if (value == null) window.localStorage.removeItem(key);
      else window.localStorage.setItem(key, value);
    } catch (err) {}
  }

  function systemDark() {
    try {
      return window.matchMedia("(prefers-color-scheme: dark)").matches;
    } catch (err) {
      return false;
    }
  }

  function savedTheme() {
    var theme = readPref(THEME_KEY);
    return theme === "light" || theme === "dark" ? theme : "system";
  }

  function savedSize() {
    var size = readPref(SIZE_KEY);
    return SIZES.indexOf(size) >= 0 ? size : "md";
  }

  function appearanceIsDark(theme) {
    if (theme === "dark") return true;
    if (theme === "light") return false;
    return systemDark();
  }

  function applyReadingPrefs() {
    var root = document.documentElement;
    var theme = savedTheme();
    var size = savedSize();
    if (theme === "system") root.removeAttribute("data-theme");
    else root.setAttribute("data-theme", theme);
    if (size === "md") root.removeAttribute("data-text-size");
    else root.setAttribute("data-text-size", size);
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", appearanceIsDark(theme) ? THEME_DARK : THEME_LIGHT);
    var apple = document.querySelector('meta[name="apple-mobile-web-app-status-bar-style"]');
    if (apple) apple.setAttribute("content", appearanceIsDark(theme) ? "black" : "default");
    return { theme: theme, size: size };
  }

  applyReadingPrefs();

  function englishPage() {
    return document.documentElement.getAttribute("data-page-lang") === "en";
  }

  function themeLabel(theme, english) {
    if (theme === "dark") return english ? "Dark" : "深色";
    if (theme === "light") return english ? "Light" : "淺色";
    return english ? "Auto" : "自動";
  }

  function mountReadingControls() {
    var picker = document.querySelector(".version-picker");
    if (!picker || picker.querySelector(".reading-controls")) return;
    var english = englishPage();
    var panel = picker.querySelector(".reading-settings");
    if (!panel) {
      panel = document.createElement("div");
      panel.id = "reading-settings";
      panel.className = "reading-settings";
      panel.hidden = true;
      picker.appendChild(panel);
    }
    var opener = picker.querySelector(".aa-btn");
    if (!opener) {
      opener = document.createElement("button");
      opener.type = "button";
      opener.className = "aa-btn";
      opener.textContent = "Aa";
      opener.setAttribute("aria-controls", "reading-settings");
      opener.setAttribute("aria-expanded", "false");
      opener.setAttribute("aria-label", english ? "Reading settings" : "閱讀設定");
      picker.insertBefore(opener, panel);
    }
    opener.addEventListener("click", function () {
      var open = panel.hidden;
      panel.hidden = !open;
      opener.setAttribute("aria-expanded", open ? "true" : "false");
    });
    document.addEventListener("click", function (event) {
      if (!picker.contains(event.target)) {
        panel.hidden = true;
        opener.setAttribute("aria-expanded", "false");
      }
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") {
        panel.hidden = true;
        opener.setAttribute("aria-expanded", "false");
      }
    });
    var group = document.createElement("div");
    group.className = "reading-controls";
    group.setAttribute("role", "group");
    group.setAttribute("aria-label", english ? "Reading settings" : "閱讀設定");

    function makeBtn(label, aria) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "reading-controls__btn";
      btn.textContent = label;
      btn.setAttribute("aria-label", aria);
      return btn;
    }

    var smaller = makeBtn("A−", english ? "Smaller text" : "縮小文字");
    var larger = makeBtn("A+", english ? "Larger text" : "放大文字");

    // Appearance: three choices side by side, so one tap picks 自動, 淺色 or 深色.
    var themes = document.createElement("div");
    themes.className = "reading-controls reading-controls--theme";
    themes.setAttribute("role", "group");
    themes.setAttribute("aria-label", english ? "Appearance" : "外觀");
    var themeBtns = ["system", "light", "dark"].map(function (value) {
      var btn = makeBtn(themeLabel(value, english), themeLabel(value, english));
      btn.classList.add("reading-controls__theme");
      btn.setAttribute("data-theme-choice", value);
      btn.addEventListener("click", function () {
        writePref(THEME_KEY, value === "system" ? null : value);
        paint();
      });
      themes.appendChild(btn);
      return btn;
    });

    function paint() {
      var current = applyReadingPrefs();
      var index = SIZES.indexOf(current.size);
      smaller.disabled = index <= 0;
      larger.disabled = index >= SIZES.length - 1;
      themeBtns.forEach(function (btn) {
        var on = btn.getAttribute("data-theme-choice") === current.theme;
        btn.setAttribute("aria-pressed", on ? "true" : "false");
      });
    }

    smaller.addEventListener("click", function () {
      var index = SIZES.indexOf(savedSize());
      if (index <= 0) return;
      writePref(SIZE_KEY, SIZES[index - 1]);
      paint();
    });
    larger.addEventListener("click", function () {
      var index = SIZES.indexOf(savedSize());
      if (index >= SIZES.length - 1) return;
      writePref(SIZE_KEY, SIZES[index + 1]);
      paint();
    });
    group.appendChild(smaller);
    group.appendChild(larger);
    panel.appendChild(group);
    panel.appendChild(themes);
    paint();

    try {
      window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function () {
        if (savedTheme() === "system") paint();
      });
    } catch (err) {}
  }

  function isStandalone() {
    try {
      return (
        window.matchMedia("(display-mode: standalone)").matches ||
        window.navigator.standalone === true
      );
    } catch (err) {
      return false;
    }
  }

  function loadPractice() {
    if (window.__dailyTextsPractice) return;
    window.__dailyTextsPractice = true;
    var src = "practice.js";
    var manifest = document.querySelector('link[rel="manifest"]');
    if (manifest && manifest.href) {
      try { src = new URL("practice.js", manifest.href).href; } catch (err) {}
    }
    var script = document.createElement("script");
    script.src = src;
    script.defer = true;
    document.head.appendChild(script);
  }

  function start() {
    loadPractice();
    mountReadingControls();
    var done = document.getElementById("install-done");
    var note = document.querySelector(".home-screen-note");
    if (isStandalone()) {
      if (done) done.hidden = false;
      if (note) note.hidden = true;
      return;
    }

    var deferredPrompt = null;
    var installReported = false;
    var nowWrap = document.getElementById("install-now-wrap");
    var now = document.getElementById("install-now");

    window.addEventListener("beforeinstallprompt", function (e) {
      e.preventDefault();
      deferredPrompt = e;
      if (nowWrap) nowWrap.hidden = false;
      track("install_prompt", { method: "browser" });
    });

    if (now) {
      now.addEventListener("click", function () {
        if (!deferredPrompt) return;
        var prompt = deferredPrompt;
        deferredPrompt = null;
        prompt.prompt();
        prompt.userChoice.then(function (choice) {
          if (nowWrap) nowWrap.hidden = true;
          installReported = true;
          track("install", {
            method: "prompt",
            outcome: choice && choice.outcome ? choice.outcome : "dismissed"
          });
        });
      });
    }

    window.addEventListener("appinstalled", function () {
      deferredPrompt = null;
      if (nowWrap) nowWrap.hidden = true;
      if (done) done.hidden = false;
      if (note) note.hidden = true;
      if (installReported) return;
      installReported = true;
      track("install", { method: "home_screen", outcome: "accepted" });
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
"""

_ABOUT_BODY_ZH = """\
      <h1>關於 Moravian Daily Texts</h1>

      <p class="about-lead">摩拉維亞每日箴言（Die Losungen，英文 Moravian Daily Texts）是自 1731 年印行的每日靈修讀本，每天包含一節舊約守望經文與一節新約教訓經文。本站是它的中文整理：按台灣日期每天更新，附一段簡短的每日禱文，也可以切換成英文。</p>

      <h2>起源</h2>
      <p>《Die Losungen》（摩拉維亞每日箴言，英文 Moravian Daily Texts）自 1731 年印行以來每年出版，是持續最久的每日靈修讀本之一。</p>
      <p>1722 年，波希米亞與摩拉維亞的信仰難民來到親岑多夫伯爵（Nikolaus Ludwig von Zinzendorf，1700–1760）的領地，建立赫恩胡特（Herrnhut，「主的守望」）。1727 年 8 月 13 日，弟兄合一會在那裡經歷屬靈更新。1728 年 5 月 3 日晚間聚會，親岑多夫給會眾一句短短的話，作為第二天整天的口令。這第一句 Losung 是一節聖詩的詩節：「Liebe hat ihn hergetrieben, Liebe riss ihn von dem Thron, und wir sollten ihn nicht lieben?」（愛將他催逼而來，愛使他離開寶座，我們豈不該愛他嗎？）。Losung 的意思是守望的口令。此後每天有人把當天的口令送到村裡三十二戶，並一起談論；內容幾經演變，才成為現在每天一節舊約、一節新約經文的樣子。</p>
      <p>親岑多夫為一整年編了 365 則守望經文，1731 年在赫恩胡特印出第一本。這一版的書名頁引用耶利米哀歌 3:22–23：主的慈愛每早晨都是新的，並承諾每天有新的話語。早期版本就把經文和一節聖詩放在一起：經文是神對人說的話，詩節是會眾的回應。1732 年弟兄會開始海外宣教，箴言也跟著傳到各地。今天以五十多種語言出版。每年的每日經文仍在德國赫恩胡特預先選定，再分送到各地的語言版本。</p>

      <h2>Losung 與 Lehrtext</h2>
      <p>現在每一天有兩節，選法不同。</p>
      <p>舊約的 Losung（守望經文，Watchword）是抽籤得出的。自 1788 年起，從一批適合日常的舊約經文（今天有一千八百多節）中抽籤；到 1812 年確定，守望經文一律出自舊約。抽籤是提前數年進行的：例如 2026 年 4 月在赫恩胡特抽出的，是 2029 年每一天的守望經文。它多半是應許、鼓勵、勸勉或安慰，陪伴人過這一天。親岑多夫說，這些箴言是救主與教會持續的對話。</p>
      <p>新約的 Lehrtext（教訓經文）不是抽籤，而是在守望經文抽出之後，由編輯按當天的守望經文挑選，另外再配上一段禱文或聖詩。這個做法從親岑多夫為小組編的經文匯編長出來。1760 年他過世後，同工把守望經文和教訓經文分開保存，1762 年在巴爾比印成四卷。1801 年的說明是：守望經文是應許、鼓勵、勸戒或安慰；教訓經文則點出一項已經啟示的道理。十九世紀末起，兩節在主題上彼此呼應。</p>

      <h2>每日內容</h2>
      <p>每一天通常包含：</p>
      <ul>
        <li>一段舊約守望經文（Watchword）</li>
        <li>一段新約經文</li>
        <li>一段簡短禱告</li>
        <li>讀經進度（詩篇、舊約、新約）</li>
      </ul>
      <p>舊約與新約並陳，提醒我們整本聖經彼此呼應：神的應許與成全、律法與福音，都在每日閱讀中相遇。</p>

      <h2>今日禱文</h2>
      <p>頁面上的「今日禱文」就是這一段簡短禱告。它回應當天的舊約與新約，把人帶到向神說話。篇幅只取一節聖詩，或一小段禱文，句末署名作者與作品。</p>
      <p>這段禱文按當天兩節挑選，並加入華人文化裡的聖詩、禮文與靈修文字，以及歷代中文聖詩與公禱文。</p>

      <h2>讀經進度</h2>
      <p>頁面上稱為「經文選讀」。詩篇、舊約、新約各自按順序往下讀。</p>
      <p>照這進度，詩篇大約一年讀完一遍；詩篇以外的舊約與新約大約兩年讀完。一年大約讀完整本聖經的一半。跟著每天的選讀走，大約兩年可以讀完聖經一遍。</p>

      <h2>降臨節星星</h2>
      <p>每年 12 月 1 日到 25 日，日曆、首頁、默想本和每日頁會出現一顆降臨節星星：每讀一天，就點亮一道光芒。它的由來，以及和赫恩胡特星（摩拉維亞之星）的關係，見<a href="advent-star.html">降臨節星星：赫恩胡特星的由來與玩法</a>。</p>

      <p class="meta">筆記只存在你的裝置上，經文的授權與出處見<a href="sources.html">隱私與版權來源</a>。</p>
"""

_ABOUT_BODY_EN = """\
      <h1>About Moravian Daily Texts</h1>

      <p class="about-lead">The Moravian Daily Texts (<em>Die Losungen</em>) is a daily devotional that has been printed since 1731. Each day has an Old Testament watchword and a New Testament teaching text. This site is an unofficial Chinese edition of it, updated each day by the Taiwan date, with a short daily prayer, and it can be switched to English.</p>

      <h2>Beginnings</h2>
      <p><em>Die Losungen</em> (Moravian Daily Texts) has been published every year since 1731. It is one of the longest-running daily devotionals.</p>
      <p>In 1722, refugees from Bohemia and Moravia settled on the estate of Count Nikolaus Ludwig von Zinzendorf (1700–1760) and founded Herrnhut, “the Lord’s watch.” On 13 August 1727 the Moravian Church experienced a spiritual renewal there. On the evening of 3 May 1728, Zinzendorf gave the congregation a short word to carry through the next day. That first <em>Losung</em> was a hymn stanza: “Liebe hat ihn hergetrieben, Liebe riss ihn von dem Thron, und wir sollten ihn nicht lieben?” (“Love drove him here, love tore him from the throne, and should we not love him?”). <em>Losung</em> means a watchword. The word for the day was then carried to the village’s thirty-two households, and they talked about it together. The content changed over the years before it became today’s Old Testament verse and New Testament text.</p>
      <p>Zinzendorf prepared 365 watchwords for a full year, and the first book was printed at Herrnhut in 1731. The title page of that edition quoted Lamentations 3:22–23, that the steadfast love of the Lord is new every morning, and promised a new word each day. Early editions already set a Bible text beside a hymn verse. The text is God speaking; the verse is the congregation’s reply. In 1732 the Moravians began mission overseas, and the texts traveled with them. They are now published in more than fifty languages. Each year’s daily verses are still chosen ahead of time in Herrnhut, Germany, and then sent to the different language editions.</p>

      <h2>Watchword and doctrinal text</h2>
      <p>Each day now has two texts, chosen in different ways.</p>
      <p>The Old Testament <em>Losung</em> (Watchword) is drawn by lot. From 1788 it was drawn from Old Testament verses suited to daily life (today more than 1,800 verses); by 1812 the watchword was always from the Old Testament. The drawing is done years ahead: in April 2026, for example, the watchwords for every day of 2029 were drawn in Herrnhut. It is usually a promise, an encouragement, an admonition, or a comfort for the day. Zinzendorf said these texts were an ongoing conversation between the Savior and the church.</p>
      <p>The New Testament <em>Lehrtext</em> (Doctrinal Text) is not drawn by lot. Once the watchword has been drawn, an editor chooses the text to go with that day’s watchword, and adds a prayer or a hymn verse. The practice grew out of the collections Zinzendorf prepared for small groups. After his death in 1760, his colleagues kept the two texts separately, and in 1762 they were printed in four volumes at Barby. An explanation from 1801 said that the watchword is a promise, encouragement, warning, or comfort, and the doctrinal text names a truth already revealed. Since the late nineteenth century the two texts have answered each other.</p>

      <h2>What each day contains</h2>
      <p>A day usually includes:</p>
      <ul>
        <li>an Old Testament watchword</li>
        <li>a New Testament text</li>
        <li>a short prayer</li>
        <li>a reading plan: Psalms, Old Testament, and New Testament</li>
      </ul>
      <p>The Old and New Testaments are set side by side, so promise and fulfillment, law and gospel, meet in the day’s reading.</p>

      <h2>The prayer</h2>
      <p>In Chinese, “今日禱文” is that short prayer. It answers the day’s two texts and turns the reader toward speaking to God. It is one hymn stanza or a short prayer, with the author and the work named at the end.</p>
      <p>The prayer is chosen for those two texts and draws on Chinese hymns, liturgy, and devotional writing, together with historic Chinese hymnals and books of common prayer.</p>
      <p>On the English page the prayer appears once it has been approved. A public-domain text is named with its author. A prayer written for the day is labeled “Adapted prayer,” and no person is named.</p>

      <h2>Readings</h2>
      <p>On the page these are the Readings. The Psalms, the Old Testament, and the New Testament each continue in their own order.</p>
      <p>At this pace the Psalms are read through about once a year, and the rest of the Bible about once in two years. One year covers about half of the Bible. Following the daily readings, the Bible is read through in about two years.</p>

      <h2>The Advent star</h2>
      <p>From 1 to 25 December each year, an Advent star appears on the calendar, home page, notes, and daily pages: each day you read lights one ray. Its story, and how it relates to the Moravian (Herrnhut) star, is on <a href="advent-star.html">Advent star: the Herrnhut star and how it works here</a>.</p>

      <p class="meta">Notes stay on your device. Where the texts come from is on <a href="sources.html">Privacy and sources</a>.</p>
"""


_ADVENT_STAR_BODY_ZH = """\
      <h1>降臨節星星：赫恩胡特星（摩拉維亞之星）</h1>

      <p class="about-lead">降臨節星星，指的是在降臨節期間點亮的赫恩胡特星（Herrnhuter Stern，英文 Moravian star，也稱摩拉維亞之星），源自摩拉維亞弟兄會。本站的「降臨節星星」借用這個意象：12 月 1 日到 24 日，每讀一天就點亮一道光芒，12 月 25 日點亮中心。</p>

      <h2>星星的由來</h2>
      <p>赫恩胡特星出自赫恩胡特的弟兄會（摩拉維亞弟兄會）。弟兄會的資料說，它誕生在十九世紀弟兄會的寄宿學校裡：老師把星星當作幾何教具，讓住校的孩子動手做。這些孩子很多是宣教士的子女，離家在外，降臨節特別想家；星星也成了伯利恆之星的記號。</p>
      <p>最早的這類星星，可以確定是在尼斯基（Niesky）弟兄會的寄宿學校做出來的。口耳相傳的說法是，有一位數學很好的老師，想讓學生的幾何課輕鬆一點，就帶他們動手做星星。確切的年代和經過並沒有完全釐清，各處的說法不一，大致落在十九世紀。</p>
      <p>十九世紀末開始有人販售星星。1897 年起，量產的星星採用同一種幾何形體；1925 年，Pieter Hendrik Verbeek 為自撐式的星星結構申請專利，並成立了星星公司。今天 Herrnhuter Sterne GmbH 的歷史，最晚就是從這時開始。</p>
      <p>傳統上，星星從降臨節第一個主日開始掛，經過聖誕節，一直掛到顯現節（1 月 6 日）前後。弟兄會的家庭也習慣在降臨節第一個主日，全家一起把星星組裝起來。</p>
      <p>星星提醒人想起伯利恆的那顆星，也指向基督：聖經說祂像明亮的晨星。對基督徒來說，星星是個記號，神在最黑暗的日子裡來到我們中間。</p>

      <h2>本站的降臨節星星怎麼玩</h2>
      <ul>
        <li>星星有 24 道光芒，對應 12 月 1 日到 24 日。中心一點，在 12 月 25 日讀完當天經文後亮起。</li>
        <li>在每日頁讀完當天的經文，按「阿們」，那一天的光芒就會亮起。漏掉的日子，補讀後按阿們，那一道光芒也會亮。</li>
        <li>星星出現在<a href="archive.html">日曆頁</a>、首頁、默想本和每日頁，只在 12 月 1 日到 25 日顯示。</li>
        <li>讀經記錄只存在這台裝置的瀏覽器裡，不會上傳。換手機或清除資料後星星會重新開始，可以在<a href="more.html#backup">更多</a>裡備份。</li>
      </ul>
      <p>星星的日期固定在 12 月 1 日到 25 日（用西曆日期），沒有跟著教會曆的降臨節走。教會曆的降臨節從聖誕節前的第四個主日開始，每年的日期不同；固定日期，24 道光芒才能剛好對應 24 天。</p>
      <p><a href="archive.html">前往日曆頁看看這顆星星 →</a></p>

      <h2>為什麼是示意設計</h2>
      <p>本站的星星是一張平面的示意圖：24 道光芒向外放射，中間加一個點。它不是真正的立體赫恩胡特星，也沒有照著實物的比例畫。</p>
      <p>真正的赫恩胡特星是立體的。量產的標準款以「菱形立方八面體」為基底，這個形體有 26 個面：18 個正方形和 8 個三角形，每個面向外長出一根尖角。實際的星星有 25 個尖角（17 個四角、8 個三角），因為有一個面留作懸掛的開口。</p>
      <p>本站選擇平面的光芒，是為了讓一道光芒剛好對應一天，也讓它在手機的小螢幕上一眼就能看清楚。標準款的尖角是 25 個，不會剛好等於 24 天，立體的形狀也很難在小小的平面上畫清楚。</p>
      <p>想看真正的星星，可以到 <a href="https://www.herrnhuter-sterne.de/" rel="noopener noreferrer">Herrnhuter Sterne</a> 的官方網站。</p>

      <h2>資料來源</h2>
      <ul>
        <li><a href="https://www.ebu.de/2025/sternepatent" rel="noopener noreferrer">Evangelische Brüder-Unität：Der Herrnhuter Stern – ein Unikat mit 100-jährigem Patent</a>（2025）</li>
        <li><a href="https://www.herrnhuter-sterne.de/de/Entstehungsgeschichte.html" rel="noopener noreferrer">Herrnhuter Sterne：Entstehungsgeschichte</a></li>
        <li><a href="https://niesky.ebu.de/aktuelles/stern" rel="noopener noreferrer">Evangelische Brüdergemeine Niesky：Der Herrnhuter Stern</a></li>
        <li><a href="https://en.wikipedia.org/wiki/Moravian_star" rel="noopener noreferrer">Wikipedia：Moravian star</a>（形體說明）</li>
      </ul>
      <p class="meta">每日經文的出處與授權見<a href="sources.html">隱私與版權來源</a>，本站的由來見<a href="about.html">關於</a>。</p>
"""

_ADVENT_STAR_BODY_EN = """\
      <h1>Advent star: the Herrnhut (Moravian) star</h1>

      <p class="about-lead">An Advent star is the Moravian star (<em>Herrnhuter Stern</em>, also called the Herrnhut star), an illuminated star lit during Advent that comes from the Moravian Church. This site’s Advent star borrows the idea: from 1 to 24 December each day you read lights one ray, and on 25 December the centre lights.</p>

      <h2>Where the star comes from</h2>
      <p>The Herrnhut star comes from the Moravian Church. According to the church’s own material, it began in the Moravian boarding schools of the nineteenth century: a teacher used the star as a geometry lesson, and the boarders built stars themselves. Many of those children were missionaries’ children, far from home, and Advent made them homesick; the star also became a sign of the Star of Bethlehem.</p>
      <p>It is certain that the first stars of this kind were made at the Moravian boarding school in Niesky. Oral tradition says a teacher gifted in mathematics wanted to make geometry more enjoyable and had his pupils build stars. The exact date and course of events are not fully settled; accounts differ, but they fall roughly in the nineteenth century.</p>
      <p>Stars began to be sold at the end of the nineteenth century. From 1897 the stars made in quantity used one geometric form. In 1925 Pieter Hendrik Verbeek applied for a patent on a self-supporting star and a star company was founded; the history of today’s Herrnhuter Sterne GmbH goes back to this point at the latest.</p>
      <p>By tradition the star is hung from the first Sunday of Advent, through Christmas, until around Epiphany (6 January). Moravian families also like to assemble their star together on the first Sunday of Advent.</p>
      <p>The star reminds us of the star of Bethlehem and points to Christ, whom Scripture calls the bright morning star. For Christians it is a sign that God comes to us in the darkest time of the year.</p>

      <h2>How the Advent star works on this site</h2>
      <ul>
        <li>The star has 24 rays, one for each day from 1 to 24 December. The centre point lights on 25 December, once you have read that day.</li>
        <li>Read the day’s texts on its daily page and tap “Amen,” and that day’s ray lights. If you missed a day, read it later and tap Amen, and its ray lights too.</li>
        <li>The star appears on the <a href="archive.html">calendar page</a>, the home page, the notes page, and the daily pages, and only from 1 to 25 December.</li>
        <li>Your reading record stays in this device’s browser and is never uploaded. A new phone or cleared data starts the star over; you can back it up under <a href="more.html#backup">More</a>.</li>
      </ul>
      <p>The dates are fixed at 1 to 25 December (calendar dates) and do not follow the liturgical Advent. The church’s Advent begins on the fourth Sunday before Christmas, which changes every year; fixed dates let 24 rays match 24 days exactly.</p>
      <p><a href="archive.html">Go to the calendar to see the star →</a></p>

      <h2>Why it is an illustration</h2>
      <p>The star on this site is a flat illustration: 24 rays spreading outward with a point in the middle. It is not the real three-dimensional Herrnhut star and is not drawn to its proportions.</p>
      <p>The real Herrnhut star is three-dimensional. The standard star made in quantity is based on a rhombicuboctahedron, a solid with 26 faces: 18 squares and 8 triangles, and each face grows a point. The finished star has 25 points (17 square-based, 8 triangular), because one face is left open for hanging.</p>
      <p>This site uses flat rays so that one ray matches one day and so that it reads clearly at a glance on a phone. The standard star has 25 points, which does not equal 24 days, and a three-dimensional shape is hard to draw clearly at a small size.</p>
      <p>To see a real star, visit the official <a href="https://www.herrnhuter-sterne.de/" rel="noopener noreferrer">Herrnhuter Sterne</a> website.</p>

      <h2>Sources</h2>
      <ul>
        <li><a href="https://www.ebu.de/2025/sternepatent" rel="noopener noreferrer">Evangelische Brüder-Unität: Der Herrnhuter Stern – ein Unikat mit 100-jährigem Patent</a> (2025)</li>
        <li><a href="https://www.herrnhuter-sterne.de/de/Entstehungsgeschichte.html" rel="noopener noreferrer">Herrnhuter Sterne: Entstehungsgeschichte</a></li>
        <li><a href="https://niesky.ebu.de/aktuelles/stern" rel="noopener noreferrer">Evangelische Brüdergemeine Niesky: Der Herrnhuter Stern</a></li>
        <li><a href="https://en.wikipedia.org/wiki/Moravian_star" rel="noopener noreferrer">Wikipedia: Moravian star</a> (for the shape)</li>
      </ul>
      <p class="meta">Where the daily texts come from is on <a href="sources.html">Privacy and sources</a>, and the story of this site is on <a href="about.html">About</a>.</p>
"""


def _page_nav(
    lang: str,
    current_zh: str,
    current_en: str,
    *,
    back: str = "more",
) -> str:
    """Back link for a static page. More's children return to 更多; the notebook returns home."""
    label = ui(lang, "網站導覽", "Site")
    if back == "home":
        href, back_zh, back_en = "index.html", "首頁", "Home"
    else:
        href, back_zh, back_en = "more.html", "更多", "More"
    return f"""    <nav class="day-nav" aria-label="{label}">
      <a class="day-nav__prev" href="{href}">← {ui(lang, back_zh, back_en)}</a>
      <span class="day-nav__home" aria-current="page">{ui(lang, current_zh, current_en)}</span>
      <span class="day-nav__next" aria-disabled="true">{ui(lang, "後一日", "Next")} →</span>
    </nav>
"""


# A blank URL omits the row. The form opens in a new tab.
_FEEDBACK_URL = "https://forms.gle/nUYaKNCqsRAW6Da27"
_FACEBOOK_PAGE_URL = "https://www.facebook.com/profile.php?id=61597144709713"

_MORE_ICON_HOME = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M4 11.2 12 4.5l8 6.7"/><path d="M7 10.2V19.5h10V10.2"/></svg>'
)
_MORE_ICON_INSTALL = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<rect x="7" y="2.5" width="10" height="19" rx="2"/>'
    '<path d="M11 18.5h2"/></svg>'
)
_MORE_ICON_BACKUP = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M12 4v10"/><path d="m8.5 11 3.5 3.5L15.5 11"/>'
    '<path d="M5 19.5h14"/></svg>'
)
_MORE_ICON_ABOUT = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
    'stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/>'
    '<path d="M12 11v5"/><circle cx="12" cy="7.6" r="1" fill="currentColor" stroke="none"/></svg>'
)
_MORE_ICON_SOURCES = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M7 4.5h8.5L19 8v11.5H7z"/><path d="M15 4.5V8h4"/></svg>'
)
_MORE_ICON_FEEDBACK = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M5 6.5h14v9H8l-3 3z"/></svg>'
)

_MORE_ICON_FACEBOOK = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M15.5 3.5h-2a3.5 3.5 0 0 0-3.5 3.5v13"/>'
    '<path d="M7.5 10.5h6.5"/></svg>'
)


def _more_row(href: str, icon: str, title: str, desc: str, extra: str = "") -> str:
    if href.startswith(("http://", "https://")):
        extra += ' target="_blank" rel="noopener noreferrer"'
    return (
        "      <li>\n"
        f'        <a class="more-row" href="{href}"{extra}>\n'
        f'          <span class="more-row__icon" aria-hidden="true">{icon}</span>\n'
        '          <span class="more-row__text">\n'
        f'            <span class="more-row__title">{title}</span>\n'
        f'            <span class="more-row__desc">{desc}</span>\n'
        "          </span>\n"
        "        </a>\n"
        "      </li>\n"
    )


def _more_html(lang: str) -> str:
    rows = [
        _more_row(
            "index.html",
            _MORE_ICON_HOME,
            ui(lang, "首頁", "Home"),
            ui(lang, "介紹和最近三天", "Introduction and the last three days"),
        ),
        _more_row(
            "install.html",
            _MORE_ICON_INSTALL,
            ui(lang, "加到主畫面", "Add to Home Screen"),
            ui(lang, "從手機主畫面打開", "Open it from the phone’s home screen"),
            extra=" data-more-install",
        ),
        _more_row(
            "#backup",
            _MORE_ICON_BACKUP,
            ui(lang, "備份與還原筆記", "Back up notes"),
            ui(lang, "匯出、匯入。同一天留較新的", "Export and import. A newer note is kept"),
        ),
        _more_row(
            "about.html",
            _MORE_ICON_ABOUT,
            ui(lang, "關於", "About"),
            ui(lang, "起源、守望經文與每日內容", "Beginnings, the watchword, and each day"),
        ),
        _more_row(
            "sources.html",
            _MORE_ICON_SOURCES,
            ui(lang, "隱私與版權來源", "Privacy and sources"),
            ui(lang, "筆記只在這台裝置，以及經文從哪來", "Notes stay on this device, and where the texts come from"),
        ),
    ]
    rows.append(
        _more_row(
            _FACEBOOK_PAGE_URL,
            _MORE_ICON_FACEBOOK,
            ui(lang, "追蹤 Facebook 粉絲專頁", "Follow us on Facebook"),
            ui(
                lang,
                "每天早上 6 點（台灣時間）分享當日經文",
                "Today’s texts shared every morning at 6:00 Taiwan time",
            ),
        )
    )
    if _FEEDBACK_URL:
        rows.append(
            _more_row(
                _FEEDBACK_URL,
                _MORE_ICON_FEEDBACK,
                ui(lang, "回饋或聯絡", "Feedback"),
                ui(lang, "告訴我們一聲", "Send a note"),
            )
        )
    reminder = ui(
        lang,
        "匯出成一個檔案，換手機後可以匯回來。匯入時，同一天留較新的筆記；"
        "空白不會清掉已寫的內容。寫入前會先告訴你新增幾則、更新幾則。",
        "Export a file, then import it on another phone. "
        "For the same day the newer note is kept, and an empty note does not clear one you have written. "
        "You are told how many would be added or updated before anything is saved.",
    )
    body = (
        f'    <h1 class="archive-page-title">{ui(lang, "更多", "More")}</h1>\n'
        f'    <ul class="more-list">\n{"".join(rows)}    </ul>\n'
        '    <section id="backup" class="more-backup">\n'
        f'      <h2>{ui(lang, "備份與還原", "Backup")}</h2>\n'
        f'      <p>{reminder}</p>\n'
        '      <div class="notebook-tools">\n'
        '        <button type="button" class="day-flow-btn notebook-export">'
        f'{ui(lang, "匯出備份", "Export backup")}</button>\n'
        '        <label class="day-flow-btn notebook-import">'
        f'{ui(lang, "匯入備份", "Import backup")}'
        '<input class="notebook-file" type="file" accept="application/json,.json"></label>\n'
        '        <span class="notebook-status" role="status"></span>\n'
        "      </div>\n"
        "    </section>\n"
    )
    return _shell_page(
        lang=lang,
        filename="more.html",
        title=pick(lang, "更多 · 摩拉維亞每日箴言", "More · Moravian Daily Texts"),
        description=pick(
            lang,
            "首頁、加到主畫面、備份筆記、關於，以及隱私與版權來源。",
            "Home, install, note backup, about, and privacy and sources.",
        ),
        body=body,
        extra_class="site-index more-page",
        footer_blurb=False,
    )


_SOURCES_BODY_ZH = """\
      <h1>隱私與版權來源</h1>

      <h2>你的筆記</h2>
      <p>默想和讀經紀錄只存在這台裝置的瀏覽器裡，不會上傳，只有你看得到。換手機或清除資料後就沒了。可以在<a href="more.html#backup">更多</a>裡匯出備份，再匯入到另一台裝置。</p>
      <p>匯入時，同一天留較新的筆記。空白不會清掉已寫的內容。寫入前會先告訴你新增幾則、更新幾則。</p>

      <h2>這個網站</h2>
      <p>本站是個人整理，供個人與家庭靈修，不是官方出版物。中文的「中文整理」和英文的 “Unofficial English edition” 都是這個意思。經文正文引自已獲全世界使用授權的中文譯本，可在頁首切換。今日禱文依當天兩節挑選，並加入華人文化中的聖詩與禱文。部分聖詩附 YouTube 聆聽連結，錄音版權屬各上傳者。</p>

      <h2>經文章節</h2>
      <p>每日舊約守望經文與新約經文的章節，出自官方德文《Die Losungen》，由 <a href="https://www.herrnhuter.de/" rel="noopener noreferrer">Evangelische Brüder-Unität – Herrnhuter Brüdergemeine</a> 出版。更多資訊見 <a href="https://www.losungen.de/" rel="noopener noreferrer">www.losungen.de</a>。</p>
      <p>英文版每日內容見 <a href="https://www.moravian.org/the-daily-texts/" rel="noopener noreferrer">Moravian Church in America — The Daily Texts</a>。讀經進度依北美摩拉維亞教會的讀經安排，說明見 <a href="https://www.moravian.org/2018/07/using-the-moravian-daily-texts/" rel="noopener noreferrer">Using the Moravian Daily Texts</a>。</p>

      <h2>經文譯本</h2>
      <p>中文經文正文引自已獲全世界使用授權的譯本：和合本、和合本修訂版、新譯本、中文標準譯本、環球聖經譯本、當代譯本。英文可在頁首切換 NIV 與 KJV。NIV 版權屬於 Biblica；KJV 為公有領域。各譯本版權仍屬原出版機構。選用《環球聖經譯本》、《當代譯本》或 NIV 時，頁腳另標版權。</p>

      <h2>今日禱文</h2>
      <p>出處是當天頁面句末的署名（作者與作品）。聖詩與禱文的版權依各作品而定。若需正式出版、轉載或商業用途，請另洽各原文出版單位，並遵守各譯本與作品的版權規定。</p>
"""

_SOURCES_BODY_EN = """\
      <h1>Privacy and sources</h1>

      <h2>Your notes</h2>
      <p>Notes and the days you have read stay in this browser. They are not uploaded, and only you can read them. They are gone after a new phone or a cleared browser. Export a backup from <a href="more.html#backup">More</a>, then import it on the other device.</p>
      <p>For the same day, import keeps the newer note. An empty note does not clear one you have written. You are told how many would be added or updated before anything is saved.</p>

      <h2>This site</h2>
      <p>This is a personal arrangement for private and family devotion, not an official publication. “中文整理” and “Unofficial English edition” both say that. Chinese scripture is quoted from versions licensed for worldwide use, and the version can be changed at the top of the page. The prayer is chosen for the day’s two texts and draws on Chinese hymns and prayers. Some hymns include a YouTube link; the recordings belong to their uploaders.</p>

      <h2>The daily verses</h2>
      <p>The Old Testament watchword and the New Testament text are taken from the official German <em>Die Losungen</em>, published by the <a href="https://www.herrnhuter.de/" rel="noopener noreferrer">Evangelische Brüder-Unität – Herrnhuter Brüdergemeine</a>. More information is at <a href="https://www.losungen.de/" rel="noopener noreferrer">www.losungen.de</a>.</p>
      <p>The English Daily Texts are published by the <a href="https://www.moravian.org/the-daily-texts/" rel="noopener noreferrer">Moravian Church in America</a>. The reading plan follows the North American Moravian arrangement, described in <a href="https://www.moravian.org/2018/07/using-the-moravian-daily-texts/" rel="noopener noreferrer">Using the Moravian Daily Texts</a>.</p>

      <h2>Bible versions</h2>
      <p>Chinese scripture is quoted from the Chinese Union Version, its revised edition, the New Chinese Version, the Chinese Standard Bible, the Worldwide Chinese Bible, and the Biblica Open Chinese Contemporary Bible (Traditional). English scripture can be switched between the NIV and the KJV. The NIV is copyright Biblica; the KJV is in the public domain. Copyright for each version remains with its publisher. When the Worldwide Chinese Bible, the Open Chinese Contemporary Bible, or the NIV is selected, a copyright line appears in the footer.</p>

      <h2>The prayer</h2>
      <p>The source is the name printed at the end of that day’s prayer. Copyright in the hymns and prayers depends on each work. For formal publication, reprinting, or commercial use, contact each original publisher and follow the terms of each Bible version and each quoted work.</p>
"""


def _advent_star_html(lang: str) -> str:
    body = _ADVENT_STAR_BODY_EN if lang == "en" else _ADVENT_STAR_BODY_ZH
    return _shell_page(
        lang=lang,
        filename="advent-star.html",
        title=pick(
            lang,
            "降臨節星星與赫恩胡特星（摩拉維亞之星）· 摩拉維亞每日箴言",
            "Advent star: the Moravian (Herrnhut) star · Moravian Daily Texts",
        ),
        description=pick(lang, _ADVENT_STAR_DESCRIPTION, _ADVENT_STAR_DESCRIPTION_EN),
        body=body,
        extra_class="about-page",
        footer_blurb=False,
        nav_html=_page_nav(lang, "降臨節星星", "Advent star"),
    )


def _sources_html(lang: str) -> str:
    body = _SOURCES_BODY_EN if lang == "en" else _SOURCES_BODY_ZH
    notice = escape(VERSION_NOTICES["OCCBT"])
    license_link = (
        '<a href="https://creativecommons.org/licenses/by-sa/4.0/" '
        'rel="noopener noreferrer">CC BY-SA 4.0</a>'
    )
    if lang == "en":
        paragraph = (
            f"      <p>{notice} Source: the Traditional USFM published by "
            f"eBible.org from Biblica's open text. License: {license_link}.</p>\n"
        )
        marker = "      <h2>The prayer</h2>"
    else:
        paragraph = (
            f"      <p>{notice} 來源是 eBible.org 公開的繁體 USFM（Biblica 開放文本）。"
            f"授權：{license_link}。</p>\n"
        )
        marker = "      <h2>今日禱文</h2>"
    body = body.replace(marker, paragraph + marker, 1)
    return _shell_page(
        lang=lang,
        filename="sources.html",
        title=pick(lang, "隱私與版權來源 · 摩拉維亞每日箴言", "Privacy and sources · Moravian Daily Texts"),
        description=pick(
            lang,
            "筆記只存在這台裝置。經文章節出自赫恩胡特的《Die Losungen》。",
            "Notes stay on this device. The daily verses come from the Herrnhut Losungen.",
        ),
        body=body,
        extra_class="about-page",
        footer_blurb=False,
        nav_html=_page_nav(lang, "隱私與版權來源", "Privacy and sources"),
    )


def _about_html(lang: str) -> str:
    body = _ABOUT_BODY_EN if lang == "en" else _ABOUT_BODY_ZH
    return _shell_page(
        lang=lang,
        filename="about.html",
        title=pick(lang, "關於 · 摩拉維亞每日箴言", "About · Moravian Daily Texts"),
        description=pick(lang, _ABOUT_DESCRIPTION, _ABOUT_DESCRIPTION_EN),
        body=body,
        extra_class="about-page",
        footer_blurb=False,
        nav_html=_page_nav(lang, "關於", "About"),
    )


def _notes_html(lang: str) -> str:
    """Notebook shell. practice.js fills the list from this device's localStorage."""
    body = (
        f'    <h1 class="archive-page-title">{ui(lang, "默想本", "Notes")}</h1>\n'
        '    <p class="notebook-privacy">'
        + ui(
            lang,
            "這些默想和讀經紀錄只存在這台裝置的瀏覽器裡，只有你看得到。"
            "換手機或清除資料後就沒了，按「匯出備份」存成檔案，以後可以匯入。",
            "These notes and the days you have read live only in this browser. "
            "Export a backup file so you can bring them back after a new phone or a cleared browser.",
        )
        + "</p>\n"
        '    <section class="notebook" aria-live="polite">\n'
        '      <p class="notebook-empty">'
        + ui(
            lang,
            "還沒有寫下的默想。在每日頁的「默想」寫一句，就會收在這裡。",
            "No notes yet. Write a line under “Reflect” on any day, and it is kept here.",
        )
        + "</p>\n"
        "    </section>\n"
        '    <p class="notebook-keep" hidden>'
        + pick(
            lang,
            '<a href="install.html">如何把這個網站變成手機 App</a>',
            '<a href="install.html">How to turn this site into a phone app</a>',
        )
        + "</p>\n"
        '    <div class="notebook-tools">\n'
        '      <button type="button" class="day-flow-btn notebook-copy" hidden>'
        f'{ui(lang, "複製全部默想", "Copy all notes")}</button>\n'
        '      <button type="button" class="day-flow-btn notebook-export">'
        f'{ui(lang, "匯出備份", "Export backup")}</button>\n'
        '      <label class="day-flow-btn notebook-import">'
        f'{ui(lang, "匯入備份", "Import backup")}'
        '<input class="notebook-file" type="file" accept="application/json,.json"></label>\n'
        '      <span class="notebook-status" role="status"></span>\n'
        "    </div>\n"
    )
    return _shell_page(
        lang=lang,
        filename="notes.html",
        title=pick(lang, "默想本 · 摩拉維亞每日箴言", "Notes · Moravian Daily Texts"),
        description=pick(
            lang,
            "你在摩拉維亞每日箴言寫下的默想，只存在這台裝置。",
            "Your notes on the Moravian Daily Texts, kept on this device.",
        ),
        body=body,
        extra_class="site-index notebook-page",
        footer_blurb=False,
        nav_html=_page_nav(lang, "默想本", "Notes", back="home"),
    )


def _install_html(lang: str) -> str:
    prefix = "../" if lang == "en" else ""
    if lang == "en":
        alts = (
            "Chrome menu at the top right, with Install or Create shortcut marked",
            "Install dialog, with the install button marked",
            "A notice that Daily Texts has been installed",
            "The Daily Texts icon on the phone home screen",
        )
    else:
        alts = (
            "Chrome 右上角選單，安裝或建立捷徑被標出",
            "安裝視窗，安裝按鈕被標出",
            f"通知寫著{PWA_NAME_ZH}已安裝",
            f"手機桌面上的{PWA_NAME_ZH}圖示",
        )
    name_step = ui(
        lang,
        f"命名為「{PWA_NAME_ZH}」，點擊右上角「新增」即可。",
        f"Name it {PWA_NAME_EN}, then tap Add at the top right.",
    )
    body = f"""\
      <h1>{ui(lang, "如何把這個網站變成手機 App？", "How do I turn this website into a phone app?")}</h1>
      <p class="lede">{ui(lang, "為了方便每天家庭靈修時快速打開，建議你將它設定到手機桌面上。", "Add it to the home screen so the family devotion is quick to open each day.")}</p>
      <p id="install-done" class="install-done" hidden>{ui(lang, "你已經從主頁的圖示打開。", "You already opened this from the home-screen icon.")}</p>
      <p id="install-now-wrap" class="install-now-wrap" hidden>{ui(lang, "這個瀏覽器可以直接安裝，按下面的按鈕即可。", "This browser can install it directly.")}<br /><button type="button" class="install-now" id="install-now">{ui(lang, "安裝", "Install")}</button></p>

      <section class="install-aside" aria-labelledby="install-iphone">
        <h2 id="install-iphone">{ui(lang, "蘋果手機（iPhone / Safari）", "iPhone (Safari)")}</h2>
        <ol class="install-steps">
          <li class="install-step"><p>{ui(lang, "用 Safari 瀏覽器打開這個網址。", "Open this site in Safari.")}</p></li>
          <li class="install-step"><p>{ui(lang, "點擊畫面下方的「分享」圖示（一個正方形帶有向上箭頭）。", "Tap the Share icon at the bottom of the screen (a square with an arrow pointing up).")}</p></li>
          <li class="install-step"><p>{ui(lang, "往下滑動，選擇「加入主畫面」（Add to Home Screen）。", "Scroll down and choose “Add to Home Screen”.")}</p></li>
          <li class="install-step"><p>{name_step}</p></li>
        </ol>
      </section>

      <section class="install-aside" aria-labelledby="install-android">
        <h2 id="install-android">{ui(lang, "安卓手機（Android / Chrome）", "Android (Chrome)")}</h2>
        <ol class="install-steps">
          <li class="install-step">
            <p>{ui(lang, "用 Chrome 瀏覽器打開這個網址。", "Open this site in Chrome.")}</p>
          </li>
          <li class="install-step">
            <p>{ui(lang, "點擊右上角的「三個點」功能選單。", "Tap the three-dot menu at the top right.")}</p>
            <figure>
              <img src="{prefix}install/step2.jpg" width="1080" height="2085" alt="{escape(alts[0], quote=True)}" />
            </figure>
          </li>
          <li class="install-step">
            <p>{ui(lang, "選擇「安裝應用程式」或「加入主畫面」。", "Choose “Install app” or “Add to Home screen”.")}</p>
            <figure>
              <img src="{prefix}install/step3.jpg" width="1075" height="2108" alt="{escape(alts[1], quote=True)}" />
            </figure>
            <figure>
              <img class="install-shot--banner" src="{prefix}install/almostdone.jpg" width="1077" height="281" alt="{escape(alts[2], quote=True)}" />
            </figure>
          </li>
          <li class="install-step">
            <p>{ui(lang, "確認後，手機桌面就會出現一個像 App 一樣的快捷圖示。", "After you confirm, a shortcut that looks like an app appears on the home screen.")}</p>
            <figure>
              <img src="{prefix}install/installed.jpg" width="1079" height="1539" alt="{escape(alts[3], quote=True)}" />
            </figure>
          </li>
        </ol>
        <p class="install-note">{ui(lang, "如果是從 Facebook 或 Instagram 裡點開這個網站，請先點右上角的選單，選擇「在 Chrome 中開啟」（或「在外部瀏覽器開啟」），再用上面的步驟加入主畫面。", "If you opened this site inside Facebook or Instagram, first tap the menu and choose “Open in Chrome” (or “Open in external browser”), then follow the steps above.")}</p>
      </section>
"""
    return _shell_page(
        lang=lang,
        filename="install.html",
        title=pick(lang, "加到手機主頁 · 摩拉維亞每日箴言", "Add to Phone · Moravian Daily Texts"),
        description=pick(lang, _INSTALL_DESCRIPTION, _INSTALL_DESCRIPTION_EN),
        body=body,
        extra_class="install-page",
        footer_blurb=False,
        nav_html=_page_nav(lang, "加到手機主頁", "Add to Phone"),
    )
