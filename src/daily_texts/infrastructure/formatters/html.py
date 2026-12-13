from __future__ import annotations

import json
import re
from datetime import date
from functools import lru_cache
from html import escape
from pathlib import Path

from daily_texts.application.dto import FormattedOutput
from daily_texts.domain.bible_versions import (
    DEFAULT_ENGLISH_VERSION,
    DEFAULT_VERSION,
    ENGLISH_VERSIONS,
    SITE_VERSIONS,
    VERSION_NOTICES,
    gateway_version,
)
from daily_texts.domain.models import LocalizedDailyText, LocalizedWatchword
from daily_texts.infrastructure.formatters._common import (
    _MONTHS_EN,
    biblegateway_url,
    date_title_en,
    date_title_zh,
    format_date_en,
    format_date_zh,
    lectionary_entries,
    short_date,
    prayer_citation,
    prayer_media_url,
)
from daily_texts.infrastructure.formatters.day_payload import day_payload

# Serif is self-hosted from styles.css. Sans falls through to the system stack.
_FONT_LINKS = ""

# Bump when the favicon or app icon changes so browsers refetch them.
ICON_VERSION = "6"

_SITE_ORIGIN = "https://mannatoday.github.io/daily-texts"
_OG_IMAGE = f"{_SITE_ORIGIN}/og.png"
_OG_IMAGE_WIDTH = "1200"
_OG_IMAGE_HEIGHT = "630"


def icon_link_tags(prefix: str = "") -> str:
    """Tab, search and home-screen icons. Sized files live at the site root.

    Google reads the favicon from the site, and prefers sizes that are a
    multiple of 48px, so 48, 96 and 192 are declared next to the SVG and ICO.
    """
    v = ICON_VERSION
    return (
        f'  <link rel="icon" href="{prefix}favicon.svg?v={v}" type="image/svg+xml" />\n'
        f'  <link rel="icon" href="{prefix}favicon.ico?v={v}" sizes="16x16 32x32 48x48" />\n'
        f'  <link rel="icon" href="{prefix}icon-48.png?v={v}" type="image/png" sizes="48x48" />\n'
        f'  <link rel="icon" href="{prefix}icon-96.png?v={v}" type="image/png" sizes="96x96" />\n'
        f'  <link rel="icon" href="{prefix}icon-192.png?v={v}" type="image/png" sizes="192x192" />\n'
        f'  <link rel="apple-touch-icon" href="{prefix}apple-touch-icon.png?v={v}" />\n'
    )


def social_meta(
    *,
    title: str,
    description: str,
    url: str,
    lang: str,
    image: str | None = None,
    image_alt: str | None = None,
) -> str:
    """Open Graph and Twitter card so a pasted link shows a title, line, and image.

    LINE and Facebook fetch these tags. Dated pages pass that day's image.
    Other pages keep the site-wide card.
    """
    locale = "en_US" if lang == "en" else "zh_TW"
    site_name = "Moravian Daily Texts" if lang == "en" else "摩拉維亞每日箴言"
    alt = image_alt or ("Moravian Daily Texts" if lang == "en" else "摩拉維亞每日箴言")
    picture = image or _OG_IMAGE

    def q(value: str) -> str:
        return escape(value, quote=True)

    return (
        f'  <meta property="og:type" content="website" />\n'
        f'  <meta property="og:site_name" content="{q(site_name)}" />\n'
        f'  <meta property="og:locale" content="{locale}" />\n'
        f'  <meta property="og:title" content="{q(title)}" />\n'
        f'  <meta property="og:description" content="{q(description)}" />\n'
        f'  <meta property="og:url" content="{q(url)}" />\n'
        f'  <meta property="og:image" content="{q(picture)}" />\n'
        f'  <meta property="og:image:width" content="{_OG_IMAGE_WIDTH}" />\n'
        f'  <meta property="og:image:height" content="{_OG_IMAGE_HEIGHT}" />\n'
        f'  <meta property="og:image:alt" content="{q(alt)}" />\n'
        f'  <meta name="twitter:card" content="summary_large_image" />\n'
        f'  <meta name="twitter:title" content="{q(title)}" />\n'
        f'  <meta name="twitter:description" content="{q(description)}" />\n'
        f'  <meta name="twitter:image" content="{q(picture)}" />\n'
    )


# Runs before first paint. install.js draws the buttons; this only applies the
# saved choice so the page does not flash the wrong size or color.
READING_BOOT_SCRIPT = """\
  <script>
  (function () {
    try {
      var root = document.documentElement;
      var theme = localStorage.getItem("dailyTexts.theme");
      var size = localStorage.getItem("dailyTexts.textSize");
      if (theme === "light" || theme === "dark") root.setAttribute("data-theme", theme);
      if (size === "sm" || size === "lg" || size === "xl") {
        root.setAttribute("data-text-size", size);
      }
      var dark = theme === "dark" || (
        theme !== "light" && window.matchMedia("(prefers-color-scheme: dark)").matches
      );
      var meta = document.querySelector('meta[name="theme-color"]');
      if (meta) meta.setAttribute("content", dark ? "#121211" : "#f7f6f2");
    } catch (err) {}
  })();
  </script>
"""


# Home-screen / PWA label. Chinese uses the full site name. English keeps its own.
PWA_NAME_ZH = "摩拉維亞每日箴言"
PWA_NAME_EN = "Daily Texts"


# "Add to Home Screen" (PWA) support. Paths are relative so they work under the
# GitHub Pages subpath (…/daily-texts/). English pages live in /en/ and pass
# prefix="../". The manifest stays at the site root, so start_url remains today.html.
# iOS reads apple-mobile-web-app-title. application-name is the same label on
# zh-Hant pages. English pages keep Daily Texts and do not gain application-name.
def pwa_head_tags(prefix: str = "", *, lang: str = "zh") -> str:
    if lang == "en":
        title = PWA_NAME_EN
        application_name = ""
    else:
        title = PWA_NAME_ZH
        application_name = f'  <meta name="application-name" content="{title}" />\n'
    return f"""\
  <link rel="manifest" href="{prefix}site.webmanifest" />
{icon_link_tags(prefix)}  <meta name="theme-color" content="#f7f6f2" />
  <meta name="mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-status-bar-style" content="default" />
{application_name}  <meta name="apple-mobile-web-app-title" content="{title}" />
{READING_BOOT_SCRIPT}"""


def deferred_script(prefix: str, name: str) -> str:
    return f'  <script src="{prefix}{name}" defer></script>\n'


# GA4. One tag per page, immediately after <head>.
# ?notrack=1 stores dailyTexts.notrack and does not load gtag on this browser.
# ?notrack=0 clears it. ?internal=1 still marks traffic_type=internal when the tag loads.
GOOGLE_TAG = """\
<!-- Google tag (gtag.js). Skipped when this browser has dailyTexts.notrack. -->
<script>
(function () {
  var notrackKey = "dailyTexts.notrack";
  var internalKey = "dailyTexts.internal";
  var optedOut = false;
  var toggled = null;
  var notrack = null;
  var config = {};
  try {
    var params = new URLSearchParams(window.location.search);
    notrack = params.get("notrack");
    if (notrack === "1" || notrack === "0") toggled = notrack;
    if (notrack === "1") window.localStorage.setItem(notrackKey, "1");
    else if (notrack === "0") window.localStorage.removeItem(notrackKey);
    if (notrack === "1" || notrack === "0") {
      params.delete("notrack");
      var query = params.toString();
      var next = window.location.pathname + (query ? "?" + query : "") + window.location.hash;
      window.history.replaceState(null, "", next);
    }
    if (window.localStorage.getItem(notrackKey) === "1") optedOut = true;
    var internal = params.get("internal");
    if (internal === "1") window.localStorage.setItem(internalKey, "1");
    if (internal === "0") window.localStorage.removeItem(internalKey);
    if (window.localStorage.getItem(internalKey) === "1") config.traffic_type = "internal";
  } catch (err) {}
  if (notrack === "1") optedOut = true;
  if (toggled) {
    var on = toggled === "1";
    var show = function () {
      var en = document.documentElement.getAttribute("data-page-lang") === "en";
      var dark = document.documentElement.getAttribute("data-theme") === "dark";
      var note = document.createElement("p");
      note.setAttribute("role", "status");
      note.textContent = on
        ? (en ? "Usage counts are off on this device." : "這台裝置已停止使用次數統計。")
        : (en ? "Usage counts are on again." : "已恢復使用次數統計。");
      note.style.cssText = "position:fixed;left:50%;bottom:5.25rem;transform:translateX(-50%);z-index:30;margin:0;max-width:calc(100% - 2rem);padding:0.4rem 0.8rem;border-radius:999px;font:500 0.8rem/1.35 ui-sans-serif,system-ui,sans-serif;text-align:center;box-shadow:0 8px 24px rgba(0,0,0,.16);background:" + (dark ? "#f3f1ea" : "#1c1c1a") + ";color:" + (dark ? "#1c1c1a" : "#f7f6f2");
      document.body.appendChild(note);
      window.setTimeout(function () {
        if (note.parentNode) note.parentNode.removeChild(note);
      }, 2800);
    };
    if (document.body) show();
    else document.addEventListener("DOMContentLoaded", show);
  }
  if (optedOut) return;
  window.dataLayer = window.dataLayer || [];
  window.gtag = function () { window.dataLayer.push(arguments); };
  window.gtag("js", new Date());
  window.gtag("config", "G-KK8K4PQW21", config);
  var script = document.createElement("script");
  script.async = true;
  script.src = "https://www.googletagmanager.com/gtag/js?id=G-KK8K4PQW21";
  document.head.appendChild(script);
})();
</script>
"""

# Old bookmarks use ?lang= and ?version= on the Chinese URL. GitHub Pages cannot
# redirect on a query string, so this runs before paint and sends the browser
# to the other language's static page (data-href-zh / data-href-en).
# Language is an explicit choice only: ?lang=, a ?version= that belongs to one
# language, or the last toggle stored in dailyTexts.lang. The browser language
# list is not consulted and never causes a redirect.
LANG_BOOT_SCRIPT = """\
  <script>
  (function () {
    try {
      var root = document.documentElement;
      var page = root.getAttribute("data-page-lang") === "en" ? "en" : "zh";
      var params = new URLSearchParams(window.location.search);
      var qLang = params.get("lang");
      var version = params.get("version");
      var english = { NIV: 1, KJV: 1 };
      var chinese = { CUV: 1, RCUV: 1, CNVT: 1, CSBT: 1, WCB: 1, OCCBT: 1 };
      var target = null;
      if (qLang === "en" || qLang === "zh") target = qLang;
      else if (version && english[version]) target = "en";
      else if (version && chinese[version]) target = "zh";
      else {
        try {
          var saved = window.localStorage.getItem("dailyTexts.lang");
          if (saved === "en" || saved === "zh") target = saved;
        } catch (err) {}
      }
      var explicit = qLang === "en" || qLang === "zh" ||
        !!(version && (english[version] || chinese[version]));
      if (explicit && target) {
        try { window.localStorage.setItem("dailyTexts.lang", target); } catch (err) {}
      }
      if (!target || target === page) return;
      var href = root.getAttribute(target === "en" ? "data-href-en" : "data-href-zh");
      if (!href) return;
      var url = new URL(href, window.location.href);
      if (version && ((target === "en" && english[version]) || (target === "zh" && chinese[version]))) {
        url.searchParams.set("version", version);
      }
      window.__dailyTextsRedirect = true;
      window.location.replace(url.toString());
    } catch (err) {}
  })();
  </script>
"""


def pick(lang: str, zh: str, en: str) -> str:
    """UI copy for one language. Pages are static; nothing is swapped later."""
    return en if lang == "en" else zh


def site_document_title(day: date, lang: str) -> str:
    """`<title>` for a dated page and for today.html of that same day.

    Chinese: 今日經文｜2026年12月5日｜摩拉維亞每日箴言
    English: Moravian Daily Text – December 5, 2026
    """
    if lang == "en":
        month = _MONTHS_EN[day.month - 1]
        return f"Moravian Daily Text – {month} {day.day}, {day.year}"
    return f"今日經文｜{day.year}年{day.month}月{day.day}日｜摩拉維亞每日箴言"


def local_date_script(prefix: str = "") -> str:
    """Blocking head script so today.html can leave the Taiwan day before paint."""
    return f'  <script src="{prefix}local-date.js"></script>\n'


def ui(lang: str, zh: str, en: str) -> str:
    return escape(pick(lang, zh, en))


def html_root_tag(lang: str, href_zh: str, href_en: str) -> str:
    if lang == "en":
        return (
            '<html lang="en" data-page-lang="en" '
            f'data-href-zh="{escape(href_zh, quote=True)}" '
            f'data-href-en="{escape(href_en, quote=True)}">'
        )
    return (
        '<html lang="zh-Hant" data-page-lang="zh" '
        f'data-href-zh="{escape(href_zh, quote=True)}" '
        f'data-href-en="{escape(href_en, quote=True)}">'
    )


def seo_links(*, canonical: str, alternate_zh: str, alternate_en: str) -> str:
    """Self-referencing canonical plus hreflang. x-default follows Chinese."""
    zh = escape(alternate_zh, quote=True)
    en = escape(alternate_en, quote=True)
    canon = escape(canonical, quote=True)
    return (
        f'  <link rel="canonical" href="{canon}" />\n'
        f'  <link rel="alternate" hreflang="zh-Hant" href="{zh}" />\n'
        f'  <link rel="alternate" hreflang="en" href="{en}" />\n'
        f'  <link rel="alternate" hreflang="x-default" href="{zh}" />\n'
    )


def lang_toggle_html(lang: str, href_zh: str, href_en: str) -> str:
    zh_current = ' aria-current="page"' if lang != "en" else ""
    en_current = ' aria-current="page"' if lang == "en" else ""
    return (
        '    <div class="lang-toggle" role="group" aria-label="Language">\n'
        f'      <a class="lang-toggle__btn" href="{escape(href_zh, quote=True)}" '
        f'hreflang="zh-Hant" lang="zh-Hant" data-set-lang="zh"{zh_current}>中文</a>\n'
        f'      <a class="lang-toggle__btn" href="{escape(href_en, quote=True)}" '
        f'hreflang="en" lang="en" data-set-lang="en"{en_current}>EN</a>\n'
        "    </div>\n"
    )


# Forward/share: a stroke arrow that curves out to the right (轉寄), not the
# iOS tray-upload glyph. Stroke matches the tab bar.
_SHARE_ICON = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M4 19c0-7 5-11 11-11h5"/>'
    '<polyline points="16 4 21 8 16 12"/>'
    "</svg>"
)

def _share_pick(name: str, value: str, label: str, *, checked: bool = False) -> str:
    mark = " checked" if checked else ""
    return (
        f'<label><input type="radio" name="{name}" value="{value}"{mark}> '
        f"{label}</label>"
    )


def share_bar_html(lang: str) -> str:
    """Day-level share control under the reading, not part of the prayer.

    The button opens a panel: share the link, share an image card, or copy
    the text. The image options stay hidden until the reader asks for one.
    """
    label = ui(lang, "分享", "Share")
    named = ui(lang, "分享今日經文", "Share today’s reading")
    title = ui(lang, "分享", "Share")
    close = ui(lang, "關閉", "Close")
    link = ui(lang, "分享連結", "Share link")
    image = ui(lang, "分享圖片", "Share image")
    copy = ui(lang, "複製文字", "Copy text")
    back = ui(lang, "返回", "Back")
    content = ui(lang, "內容", "Content")
    ot_only = ui(lang, "舊約", "Old Testament")
    both = ui(lang, "舊約＋新約", "Old and New")
    prayer = ui(lang, "＋短禱文", "With prayer")
    theme = ui(lang, "配色", "Theme")
    light = ui(lang, "淺色", "Light")
    dark = ui(lang, "深色", "Dark")
    size = ui(lang, "尺寸", "Size")
    story = ui(lang, "限動", "Story")
    version = ui(lang, "用我正在讀的譯本", "Use the version I'm reading")
    go = ui(lang, "下載圖卡", "Download card")
    picks = "share-card-content"
    return (
        '    <div class="share-bar">\n'
        f'      <button type="button" class="share-btn" id="share-day" aria-haspopup="dialog"'
        f' aria-controls="share-panel" aria-expanded="false" aria-label="{named}">\n'
        f'        <span class="share-btn__icon">{_SHARE_ICON}</span>\n'
        f'        <span class="share-btn__label">{label}</span>\n'
        "      </button>\n"
        '      <span id="share-status" class="share-status" role="status" aria-live="polite"></span>\n'
        "    </div>\n"
        '    <dialog class="share-panel" id="share-panel" aria-labelledby="share-panel-title">\n'
        '      <div class="share-panel__sheet">\n'
        '        <span class="share-panel__grab" aria-hidden="true"></span>\n'
        '        <div class="share-panel__head">\n'
        f'          <h2 class="share-panel__title" id="share-panel-title">{title}</h2>\n'
        f'          <button type="button" class="share-panel__close" id="share-panel-close"'
        f' aria-label="{close}">×</button>\n'
        "        </div>\n"
        '        <div class="share-panel__actions" id="share-actions">\n'
        f'          <button type="button" class="share-panel__action" data-share="link">{link}</button>\n'
        f'          <button type="button" class="share-panel__action" data-share="image">{image}</button>\n'
        f'          <button type="button" class="share-panel__action" data-share="copy">{copy}</button>\n'
        "        </div>\n"
        '        <div class="share-card" id="share-card" hidden>\n'
        f'          <button type="button" class="share-card__back" id="share-card-back">{back}</button>\n'
        '          <canvas id="share-card-canvas" class="share-card__canvas" role="img" aria-label=""></canvas>\n'
        '          <p class="share-card__note" id="share-card-note"></p>\n'
        '          <fieldset class="share-card__set">\n'
        f"            <legend>{content}</legend>\n"
        '            <div class="share-card__picks">\n'
        f"              {_share_pick(picks, 'ot', ot_only)}\n"
        f"              {_share_pick(picks, 'both', both, checked=True)}\n"
        f"              {_share_pick(picks, 'prayer', prayer)}\n"
        "            </div>\n"
        "          </fieldset>\n"
        '          <fieldset class="share-card__set">\n'
        f"            <legend>{theme}</legend>\n"
        '            <div class="share-card__picks">\n'
        f"              {_share_pick('share-card-theme', 'light', light, checked=True)}\n"
        f"              {_share_pick('share-card-theme', 'dark', dark)}\n"
        "            </div>\n"
        "          </fieldset>\n"
        '          <fieldset class="share-card__set">\n'
        f"            <legend>{size}</legend>\n"
        '            <div class="share-card__picks">\n'
        f"              {_share_pick('share-card-size', 'card', '4:5', checked=True)}\n"
        f"              {_share_pick('share-card-size', 'story', story)}\n"
        "            </div>\n"
        "          </fieldset>\n"
        '          <label class="share-card__check" id="share-card-current-wrap" hidden>\n'
        '            <input type="checkbox" id="share-card-current">\n'
        f'            <span id="share-card-current-label">{version}</span>\n'
        "          </label>\n"
        f'          <button type="button" class="share-panel__action share-panel__action--primary"'
        f' id="share-card-go">{go}</button>\n'
        "        </div>\n"
        "      </div>\n"
        "    </dialog>\n"
    )

# Bottom tab bar shared by every site page. Fixed on phones (icon over label),
# a plain centered row on desktop.
_ICON_TODAY = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
    'stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3.6"/>'
    '<path d="M12 2.5v2.2M12 19.3v2.2M4.4 4.4l1.6 1.6M18 18l1.6 1.6M2.5 12h2.2'
    'M19.3 12h2.2M4.4 19.6l1.6-1.6M18 6l1.6-1.6"/></svg>'
)
_ICON_CALENDAR = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<rect x="4" y="5.5" width="16" height="14.5" rx="2"/>'
    '<path d="M4 10h16M8.5 3.5v4M15.5 3.5v4"/></svg>'
)
_ICON_NOTEBOOK = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M6 3.5h11a1.5 1.5 0 0 1 1.5 1.5v14a1.5 1.5 0 0 1-1.5 1.5H6z"/>'
    '<path d="M6 3.5v17M9.5 8.5h5.5M9.5 12h5.5"/></svg>'
)
_ICON_MORE = (
    '<svg viewBox="0 0 24 24" fill="currentColor" stroke="none">'
    '<circle cx="5.5" cy="12" r="1.6"/><circle cx="12" cy="12" r="1.6"/>'
    '<circle cx="18.5" cy="12" r="1.6"/></svg>'
)
def _tab(href: str, lang: str, zh: str, en: str, icon: str) -> str:
    return (
        f'    <a class="tab" href="{href}">'
        f'<span class="tab__icon" aria-hidden="true">{icon}</span>'
        f'<span class="tab__label">{ui(lang, zh, en)}</span></a>\n'
    )


def tabbar_html(lang: str) -> str:
    """Bottom tab bar. Relative hrefs stay inside the current language directory."""
    label = ui(lang, "主要導覽", "Main")
    return (
        f'  <nav class="tabbar" aria-label="{label}">\n'
        + _tab("today.html", lang, "今日", "Today", _ICON_TODAY)
        + _tab("archive.html", lang, "日曆", "Calendar", _ICON_CALENDAR)
        + _tab("notes.html", lang, "默想本", "Notes", _ICON_NOTEBOOK)
        + _tab("more.html", lang, "更多", "More", _ICON_MORE)
        + "  </nav>\n"
    )

# Required by Losungen Nutzungsbedingungen (Herrnhuter Brüdergemeine, Nov 2023).
LOSUNGEN_ATTRIBUTION_HTML = (
    '<p class="foot-attribution" lang="de">'
    "© "
    '<a href="https://www.herrnhuter.de/" rel="noopener noreferrer">'
    "Evangelische Brüder-Unität – Herrnhuter Brüdergemeine"
    "</a>"
    " · "
    '<a href="https://www.losungen.de/" rel="noopener noreferrer">'
    "Weitere Informationen finden Sie hier."
    "</a>"
    "</p>"
)

LOSUNGEN_ATTRIBUTION_EN_HTML = (
    '<p class="foot-attribution">'
    "© "
    '<a href="https://www.herrnhuter.de/" rel="noopener noreferrer" lang="de">'
    "Evangelische Brüder-Unität – Herrnhuter Brüdergemeine"
    "</a>"
    " · "
    '<a href="https://www.losungen.de/" rel="noopener noreferrer" lang="de">'
    "Weitere Informationen finden Sie hier."
    "</a>"
    "</p>"
)


def losungen_attribution_html(lang: str) -> str:
    return LOSUNGEN_ATTRIBUTION_EN_HTML if lang == "en" else LOSUNGEN_ATTRIBUTION_HTML


@lru_cache(maxsize=1)
def load_devotional_css() -> str:
    path = Path(__file__).with_name("devotional.css")
    return path.read_text(encoding="utf-8")


def day_meta_description(content: LocalizedDailyText, *, lang: str = "zh") -> str:
    """Search snippet for one day: the date plus that day's two references."""
    day = content.date
    if lang == "en":
        ot = content.ot.reference.strip() or content.ot.reference_zh.strip()
        nt = content.nt.reference.strip() or content.nt.reference_zh.strip()
        month = _MONTHS_EN[day.month - 1]
        return f"{month} {day.day} daily reading. Old Testament {ot}, New Testament {nt}."
    ot = content.ot.reference_zh.strip() or content.ot.reference.strip()
    nt = content.nt.reference_zh.strip() or content.nt.reference.strip()
    return f"{day.month} 月 {day.day} 日每日靈修經文。舊約{ot}，新約{nt}。"


class HtmlFormatter:
    format_name = "html"

    def format(
        self,
        content: LocalizedDailyText,
        *,
        include_source_link: bool = True,
        stylesheet_href: str | None = None,
        prev_href: str | None = None,
        next_href: str | None = None,
        lang: str = "zh",
        asset_prefix: str = "",
        href_zh: str | None = None,
        href_en: str | None = None,
        canonical_href: str | None = None,
        alternate_zh: str | None = None,
        alternate_en: str | None = None,
        og_image: str | None = None,
        og_image_alt: str | None = None,
    ) -> FormattedOutput:
        if lang not in ("zh", "en"):
            lang = "zh"
        title_zh = date_title_zh(content)
        title_en = date_title_en(content)
        raw_description = day_meta_description(content, lang=lang)
        description = escape(raw_description, quote=True)
        entries = lectionary_entries(content)
        site_mode = stylesheet_href is not None
        page_lang = lang if site_mode else "zh"
        if href_zh is None:
            href_zh = "../index.html" if page_lang == "en" else "index.html"
        if href_en is None:
            href_en = "index.html" if page_lang == "en" else "en/index.html"

        lectionary_block = ""
        if entries:
            refs = "\n".join(
                _reading_row(zh, en, with_link=site_mode, lang=page_lang) for zh, en in entries
            )
            heading = _heading("經文選讀", "Readings", lang=page_lang, site_mode=site_mode)
            lectionary_block = f"{heading}{refs}\n"

        source_block = ""
        if include_source_link:
            source_heading = _heading("原文連結", "Source", lang=page_lang, site_mode=site_mode)
            source_block = (
                f"{source_heading}"
                f'    <p class="source"><a href="{escape(content.source_url, quote=True)}" '
                'rel="noopener noreferrer">'
                "Moravian Daily Texts</a></p>\n"
            )

        if stylesheet_href:
            style_href = f"{asset_prefix}{stylesheet_href}"
            style_block = (
                f'  <link rel="stylesheet" href="{escape(style_href, quote=True)}" />\n'
                f"{deferred_script(asset_prefix, 'version.js')}"
            )
            boot = LANG_BOOT_SCRIPT
            page_title = site_document_title(content.date, page_lang)
            if page_lang == "en":
                heading_html = escape(title_en)
            else:
                heading_html = escape(title_zh)
            title_tag = f"<title>{escape(page_title)}</title>"
            skip = ui(page_lang, "跳至內容", "Skip to content")
            root = html_root_tag(page_lang, href_zh, href_en)
            seo = ""
            social = ""
            if canonical_href and alternate_zh and alternate_en:
                seo = seo_links(
                    canonical=canonical_href,
                    alternate_zh=alternate_zh,
                    alternate_en=alternate_en,
                )
                social = social_meta(
                    title=page_title,
                    description=raw_description,
                    url=canonical_href,
                    lang=page_lang,
                    image=og_image,
                    image_alt=og_image_alt or raw_description,
                )
        else:
            css = load_devotional_css()
            style_block = f"  <style>\n{css}\n  </style>\n"
            boot = ""
            seo = ""
            social = ""
            title_tag = f"<title>{escape(title_zh)} · 摩拉維亞每日箴言</title>"
            heading_html = escape(title_zh)
            skip = "跳至內容"
            root = '<html lang="zh-Hant">'

        version_picker = (
            _version_picker(page_lang, href_zh, href_en) if site_mode else ""
        )
        bottom_nav = ""
        nav_lang = page_lang if site_mode else "zh"
        full_label = title_en if stylesheet_href and page_lang == "en" else title_zh
        if site_mode or prev_href or next_href:
            heading_block = _date_nav(
                full_label,
                day=content.date,
                prev_href=prev_href,
                next_href=next_href,
                lang=nav_lang,
            )
            if site_mode:
                bottom_nav = _date_nav(
                    full_label,
                    day=content.date,
                    prev_href=prev_href,
                    next_href=next_href,
                    lang=nav_lang,
                    at_end=True,
                )
        else:
            heading_block = f"    <h1>{heading_html}</h1>\n"
        footer = _site_footer(site_mode=site_mode, lang=page_lang if site_mode else "zh")
        data_block = _day_data_script(content) if site_mode else ""
        pwa_head = pwa_head_tags(asset_prefix, lang=page_lang) if site_mode else ""
        google_tag = GOOGLE_TAG if site_mode else ""
        local_date = local_date_script(asset_prefix) if site_mode else ""
        practice_script = deferred_script(asset_prefix, "practice.js") if site_mode else ""
        install_script = deferred_script(asset_prefix, "install.js") if site_mode else ""
        share_script = deferred_script(asset_prefix, "share.js") if site_mode else ""
        share_bar = share_bar_html(page_lang) if site_mode else ""

        week_block = ""
        if content.week_watchword is not None:
            week_block = (
                f"{_heading('本週守望經文', 'Watchword for the Week', lang=page_lang, site_mode=site_mode)}"
                f"    {_verse_line(content.week_watchword, 'week', lang=page_lang)}\n"
                f"    {_ref_line(content.week_watchword, lang=page_lang, site_mode=site_mode)}\n"
            )

        # Chinese always shows its prayer. English shows one only after approval.
        if page_lang == "en":
            prayer_body = str(content.metadata.get("prayer_en_text") or "").strip()
            show_prayer = bool(prayer_body)
            citation = str(content.metadata.get("prayer_en_citation") or "").strip()
            # The listen link is for a primary hymn, not an adapted prayer.
            kind = str(content.metadata.get("prayer_en_kind") or "").strip()
            media_url = (
                str(content.metadata.get("prayer_en_media_url") or "").strip()
                if kind == "primary"
                else ""
            )
        else:
            prayer_body = content.prayer_zh
            show_prayer = True
            citation = prayer_citation(content)
            media_url = prayer_media_url(content)
        prayer_block = ""
        if show_prayer:
            listen_link = ""
            if media_url:
                if page_lang == "en":
                    listen_link = (
                        f' <a class="prayer-listen" href="{escape(media_url, quote=True)}"'
                        ' target="_blank" rel="noopener noreferrer"'
                        ' aria-label="Listen to this hymn on YouTube">&#9834; Listen</a>'
                    )
                else:
                    listen_link = (
                        f' <a class="prayer-listen" href="{escape(media_url, quote=True)}"'
                        ' target="_blank" rel="noopener noreferrer"'
                        ' aria-label="在 YouTube 聆聽這首詩歌">&#9834; 聆聽詩歌</a>'
                    )
            citation_block = (
                f'    <p class="prayer-source">— {escape(citation)}{listen_link}</p>\n'
                if citation
                else ""
            )
            prayer_inner = (
                f"{_heading('今日禱文', 'Prayer', lang=page_lang, site_mode=site_mode)}"
                f'    <p class="prayer">{escape(prayer_body)}</p>\n'
                f"{citation_block}"
            )
            if site_mode:
                prayer_block = f'    <div class="prayer-block">\n{prayer_inner}    </div>\n'
            else:
                prayer_block = prayer_inner

        if site_mode:
            labels = (
                _heading("每日經文", "Verses of the Day", lang=page_lang, site_mode=site_mode),
                "",
            )
        else:
            labels = (
                _heading("舊約", "Old Testament", lang=page_lang, site_mode=site_mode),
                _heading("新約", "New Testament", lang=page_lang, site_mode=site_mode),
            )
        texts = (
            f"{labels[0]}"
            f"{_testament_block(content.ot, 'ot', lang=page_lang, site_mode=site_mode)}"
            f"{labels[1]}"
            f"{_testament_block(content.nt, 'nt', lang=page_lang, site_mode=site_mode)}"
            f"{prayer_block}"
        )
        if site_mode:
            texts = f'    <div class="day-share">\n{texts}{share_bar}    </div>\n'
        else:
            texts = f"{texts}{share_bar}"

        body = f"""<!DOCTYPE html>
{root}
<head>
{google_tag}  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="color-scheme" content="light dark" />
  <meta name="description" content="{description}" />
  {title_tag}
{social}{boot}{seo}{local_date}{pwa_head}{_FONT_LINKS}{style_block}{practice_script}{install_script}{share_script}</head>
<body>
  <a class="skip-link" href="#main">{skip}</a>
  <div class="site-shell">
{(_site_bar(page_lang, version_picker) if site_mode else "")}  <main id="main">
    <article>
{heading_block}{week_block}{texts}{lectionary_block}{bottom_nav}{source_block}    </article>
  </main>
{footer}  </div>
{data_block}</body>
</html>
"""
        return FormattedOutput(
            format="html",
            content=body,
            filename="daily-text.html",
        )


def _day_data_script(content: LocalizedDailyText) -> str:
    payload = day_payload(content)
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    # Prevent </script> breakouts in rare edge cases.
    encoded = encoded.replace("<", "\\u003c")
    return f'  <script type="application/json" id="day-data">{encoded}</script>\n'


def baked_verse(watchword: LocalizedWatchword, lang: str) -> str:
    """Verse text written into the HTML so crawlers do not depend on JavaScript."""
    translations = watchword.translations or {}
    if lang == "en":
        text = (translations.get(DEFAULT_ENGLISH_VERSION) or "").strip()
        return text or watchword.text_en
    text = (translations.get(DEFAULT_VERSION) or "").strip()
    return text or watchword.text_zh


def _verse_line(watchword: LocalizedWatchword, role: str, *, lang: str = "zh") -> str:
    return (
        f'<p class="verse" data-verse="{escape(role, quote=True)}">'
        f"{escape(baked_verse(watchword, lang))}</p>"
    )


def _testament_block(
    watchword: LocalizedWatchword,
    role: str,
    *,
    lang: str,
    site_mode: bool,
) -> str:
    """One watchword. Site pages name Old and New Testament above the verse."""
    verse = _verse_line(watchword, role, lang=lang)
    ref = _ref_line(watchword, lang=lang, site_mode=site_mode)
    if not site_mode:
        return f"    {verse}\n    {ref}\n"
    label = ui(
        lang,
        "舊約" if role == "ot" else "新約",
        "Old Testament" if role == "ot" else "New Testament",
    )
    return (
        '    <div class="verse-block">\n'
        f'      <p class="verse-kicker">{label}</p>\n'
        f"      {verse}\n"
        f"      {ref}\n"
        "    </div>\n"
    )


def _heading(zh: str, en: str, *, site_mode: bool, lang: str = "zh") -> str:
    inner = ui(lang, zh, en) if site_mode else escape(zh)
    return f"    <h2>{inner}</h2>\n"


def _site_bar(lang: str, picker: str) -> str:
    """Small brand beside the language and reading controls. The date stays the h1."""
    if lang == "en":
        name, sub = "Moravian Daily Texts", "Unofficial English edition"
    else:
        name, sub = "摩拉維亞每日箴言", "Moravian Daily Texts · 中文整理"
    return (
        '  <header class="site-bar">\n'
        '    <a class="site-brand" href="index.html">\n'
        f'      <span class="site-brand__name">{escape(name)}</span>\n'
        f'      <span class="site-brand__sub">{escape(sub)}</span>\n'
        "    </a>\n"
        f"{picker}"
        "  </header>\n"
    )


def _version_picker(lang: str, href_zh: str, href_en: str) -> str:
    if lang == "en":
        versions = ENGLISH_VERSIONS
        default = DEFAULT_ENGLISH_VERSION
        label = "Version"
    else:
        versions = SITE_VERSIONS
        default = DEFAULT_VERSION
        label = "閱讀譯本"
    options = "\n".join(
        f'      <option value="{code}"'
        f'{" selected" if code == default else ""}>{option_label}</option>'
        for code, option_label in versions
    )
    toggle = lang_toggle_html(lang, href_zh, href_en)
    settings = ui(lang, "閱讀設定", "Reading settings")
    return f"""  <div class="version-picker">
{toggle}    <button type="button" class="aa-btn" aria-expanded="false" aria-controls="reading-settings" aria-label="{settings}">Aa</button>
    <div id="reading-settings" class="reading-settings" hidden>
      <label class="version-picker__label" for="bible-version">{escape(label)}</label>
      <select id="bible-version" class="version-picker__select" autocomplete="off">
{options}
      </select>
    </div>
  </div>
"""


def _ref_line(watchword: LocalizedWatchword, *, lang: str = "zh", site_mode: bool = False) -> str:
    if site_mode and lang == "en":
        ref = watchword.reference.strip() or watchword.reference_zh
    else:
        ref = watchword.reference_zh
    return f'<p class="ref">— {escape(ref)}</p>'


def _reading_row(zh_label: str, english_ref: str, *, with_link: bool, lang: str = "zh") -> str:
    if not with_link:
        return f'    <p class="reading"><span class="reading__ref">{escape(zh_label)}</span></p>'

    cleaned = english_ref.strip().replace("–", "-").replace("—", "-")
    version_code = DEFAULT_ENGLISH_VERSION if lang == "en" else DEFAULT_VERSION
    gw = gateway_version(version_code)
    url = biblegateway_url(cleaned, version=gw)
    ref = escape(cleaned if lang == "en" else zh_label)
    if lang == "en":
        title = "Read on Bible Gateway"
        aria = f"Read {cleaned}"
    else:
        title = "在 Bible Gateway 閱讀"
        aria = f"閱讀 {zh_label}"
    icon = (
        '<svg class="reading__icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<path d="M14 5h5v5"/><path d="M19 5 10 14"/>'
        '<path d="M17 13.5V18a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V8a1 1 0 0 1 1-1h4.5"/>'
        "</svg>"
    )
    return (
        f'    <p class="reading">'
        f'<a class="reading__open" href="{escape(url, quote=True)}" '
        f'data-ref="{escape(cleaned, quote=True)}" '
        f'data-label-zh="{escape(zh_label, quote=True)}" '
        f'target="_blank" rel="noopener noreferrer" '
        f'title="{escape(title, quote=True)}" '
        f'aria-label="{escape(aria, quote=True)}">'
        f'<span class="reading__ref">{ref}</span>{icon}</a></p>'
    )


_DAY_HREF = re.compile(r"(\d{4}-\d{2}-\d{2})\.html")
_CAL_ICON = (
    '<svg class="day-nav__cal" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<rect x="4" y="5.5" width="16" height="14.5" rx="2"/>'
    '<path d="M4 10h16M8.5 3.5v4M15.5 3.5v4"/></svg>'
)


def _href_day(href: str | None) -> date | None:
    if not href:
        return None
    match = _DAY_HREF.search(href)
    if match is None:
        return None
    return date.fromisoformat(match.group(1))


def _day_edge(href: str | None, side: str, lang: str) -> str:
    """A round previous/next target. The arrow is the visible label; the day is announced."""
    arrow = "‹" if side == "prev" else "›"
    css = f"day-nav__btn day-nav__{side}"
    neighbor = _href_day(href)
    if href and neighbor:
        full = format_date_en(neighbor) if lang == "en" else format_date_zh(neighbor)
        aria = (
            f"Previous day: {full}"
            if lang == "en" and side == "prev"
            else f"Next day: {full}"
            if lang == "en"
            else f"前一日：{full}"
            if side == "prev"
            else f"後一日：{full}"
        )
        return (
            f'    <a class="{css}" href="{escape(href, quote=True)}" '
            f'aria-label="{escape(aria, quote=True)}">{arrow}</a>\n'
        )
    pending = "Not published yet" if lang == "en" else "尚未出版"
    which = (
        "Previous day" if lang == "en" and side == "prev"
        else "Next day" if lang == "en"
        else "前一日" if side == "prev"
        else "後一日"
    )
    return (
        f'    <span class="{css}" aria-disabled="true" title="{escape(pending, quote=True)}" '
        f'aria-label="{escape(which + (", " if lang == "en" else "，") + pending, quote=True)}">'
        f"{arrow}</span>\n"
    )


def _date_nav(
    full_label: str,
    *,
    day: date,
    prev_href: str | None,
    next_href: str | None,
    lang: str,
    at_end: bool = False,
) -> str:
    """Three equal targets. The center opens that day on the calendar."""
    prev = _day_edge(prev_href, "prev", lang)
    nxt = _day_edge(next_href, "next", lang)
    label = ui(lang, "日期導覽", "Date")
    classes = "day-nav day-nav--date day-nav--end" if at_end else "day-nav day-nav--date"
    tag = "p" if at_end else "h1"
    open_cal = (
        f"{full_label}. Open calendar" if lang == "en" else f"{full_label}。打開日曆"
    )
    center = (
        f'    <{tag} class="day-nav__title">\n'
        f'      <a href="archive.html#{day.isoformat()}" '
        f'aria-haspopup="dialog" aria-expanded="false" '
        f'aria-label="{escape(open_cal, quote=True)}">\n'
        f"        {_CAL_ICON}\n"
        f"        <span>{escape(short_date(day, lang))}</span>\n"
        f"      </a>\n"
        f"    </{tag}>\n"
    )
    return (
        f'    <nav class="{classes}" data-date="{day.isoformat()}" aria-label="{label}">\n'
        f"{prev}"
        f"{center}"
        f"{nxt}"
        "    </nav>\n"
    )


def _site_footer(*, site_mode: bool, lang: str = "zh") -> str:
    if not site_mode:
        return (
            '  <footer class="site-foot">\n'
            '    <p class="foot-credit">摩拉維亞每日箴言 · Daily Texts</p>\n'
            f"    {LOSUNGEN_ATTRIBUTION_HTML}\n"
            "  </footer>\n"
        )
    notice = escape(VERSION_NOTICES["NIV"] if lang == "en" else VERSION_NOTICES["WCB"])
    credit = ui(lang, "摩拉維亞每日箴言 · 中文整理", "Moravian Daily Texts")
    return f"""  <footer class="site-foot">
    <p class="foot-credit">{credit}</p>
    {losungen_attribution_html(lang)}
    <p id="version-notice" class="version-notice" hidden>{notice}</p>
  </footer>
{tabbar_html(lang)}"""
