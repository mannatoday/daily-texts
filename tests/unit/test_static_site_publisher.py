from __future__ import annotations

import asyncio
from datetime import date, timedelta
from pathlib import Path

from daily_texts.domain.models import LocalizedDailyText, LocalizedWatchword
from daily_texts.infrastructure.publishers.static_site import (
    StaticSitePublisher,
    daily_publish_action,
    featured_day,
    front_pages_current,
)


def _sample(day: date) -> LocalizedDailyText:
    return LocalizedDailyText(
        date=day,
        date_display=day.isoformat(),
        psalm="Psalm 90",
        readings=["Joshua 8:1–29"],
        ot=LocalizedWatchword(
            reference="Jeremiah 9:7",
            reference_zh="耶利米書 9:7",
            text_en="I will refine them.",
            text_zh="我要熬煉他們。",
        ),
        nt=LocalizedWatchword(
            reference="Luke 22:40",
            reference_zh="路加福音 22:40",
            text_en="Pray.",
            text_zh="你們要禱告。",
        ),
        prayer_en="Amen.",
        prayer_zh="阿們。",
        source_url="https://www.moravian.org/the-daily-texts/",
    )


def test_prebuilt_future_pages_still_roll_index_and_today_forward(tmp_path: Path) -> None:
    """A day file that already exists must not freeze the homepage on yesterday."""
    publisher = StaticSitePublisher(tmp_path)
    yesterday = date(2026, 12, 7)
    today = date(2026, 12, 8)
    future = date(2026, 12, 31)
    for day in (yesterday, today, future):
        asyncio.run(publisher.publish([], _sample(day)))

    # The skipped cron left the front pages on yesterday even though today's
    # file, and later December files, were already on disk.
    for name in ("index.html", "today.html", "en/index.html", "en/today.html"):
        path = tmp_path / name
        path.write_text(path.read_text(encoding="utf-8").replace("2026-12-08.html", "2026-12-07.html"), encoding="utf-8")
    assert front_pages_current(tmp_path, yesterday)
    assert not front_pages_current(tmp_path, today)
    assert daily_publish_action(page_exists=True, niv_present=True, fronts_current=False) == "roll"

    day_before = (tmp_path / "2026-12-08.html").read_text(encoding="utf-8")
    shown = publisher.roll_front(today=today)
    assert shown == today
    assert (tmp_path / "2026-12-08.html").read_text(encoding="utf-8") == day_before
    assert (tmp_path / "2026-12-31.html").is_file()

    for name in ("index.html", "today.html", "en/index.html", "en/today.html"):
        text = (tmp_path / name).read_text(encoding="utf-8")
        assert "2026-12-08.html" in text
        assert "2026-12-31.html" not in text
    assert front_pages_current(tmp_path, today)
    assert daily_publish_action(page_exists=True, niv_present=True, fronts_current=True) == "skip"
    assert daily_publish_action(page_exists=False, niv_present=True, fronts_current=False) == "fetch"
    assert daily_publish_action(page_exists=True, niv_present=True, fronts_current=True, force=True) == "fetch"


def test_roll_front_refreshes_shared_assets(tmp_path: Path) -> None:
    """Prebuilt days only roll the front pages, so the roll must also update assets."""
    publisher = StaticSitePublisher(tmp_path)
    today = date(2026, 12, 8)
    asyncio.run(publisher.publish([], _sample(today)))
    source = Path(__file__).resolve().parents[2] / "src/daily_texts/infrastructure/publishers"
    expected_js = (source / "practice.js").read_text(encoding="utf-8")

    # An older deploy left stale copies of the shared scripts and stylesheet.
    (tmp_path / "practice.js").write_text("// stale\n", encoding="utf-8")
    (tmp_path / "styles.css").write_text("/* stale */\n", encoding="utf-8")
    sw = tmp_path / "sw.js"
    sw.write_text(sw.read_text(encoding="utf-8").replace("daily-texts-", "daily-texts-stale", 1), encoding="utf-8")

    assert publisher.roll_front(today=today) == today
    assert (tmp_path / "practice.js").read_text(encoding="utf-8") == expected_js
    assert "stale" not in (tmp_path / "styles.css").read_text(encoding="utf-8")
    # The service worker cache name follows the assets, so installed apps drop the old copies.
    assert (tmp_path / "sw.js").read_text(encoding="utf-8").splitlines()[0].startswith('var CACHE = "daily-texts-stale"') is False


def test_published_site_assets_match_their_sources() -> None:
    """site/ is what GitHub Pages serves; it must carry the current practice.js and stylesheet."""
    root = Path(__file__).resolve().parents[2]
    publishers = root / "src/daily_texts/infrastructure/publishers"
    css = root / "src/daily_texts/infrastructure/formatters/devotional.css"
    site = root / "site"
    assert (site / "practice.js").read_text(encoding="utf-8") == (
        publishers / "practice.js"
    ).read_text(encoding="utf-8")
    assert (site / "styles.css").read_text(encoding="utf-8") == css.read_text(encoding="utf-8") + "\n"
    assert (site / "share-card.js").read_text(encoding="utf-8") == (
        publishers / "share_card.js"
    ).read_text(encoding="utf-8")


def test_appearance_choices_are_three_pressed_buttons() -> None:
    """自動 / 淺色 / 深色 are separate buttons, not one button that cycles."""
    root = Path(__file__).resolve().parents[2]
    js = (root / "site/install.js").read_text(encoding="utf-8")
    assert '["system", "light", "dark"].map' in js
    assert 'btn.setAttribute("aria-pressed"' in js
    assert "nextTheme" not in js
    css = (root / "site/styles.css").read_text(encoding="utf-8")
    assert '.reading-controls__theme[aria-pressed="true"]' in css


def test_every_site_page_declares_the_favicon_set() -> None:
    """Search engines look for a square icon that is a multiple of 48px on every page."""
    root = Path(__file__).resolve().parents[2]
    site = root / "site"
    pages = [p for p in site.rglob("*.html") if not p.name.startswith("google")]
    assert len(pages) > 20
    for page in pages:
        text = page.read_text(encoding="utf-8")
        prefix = "../" if page.parent.name == "en" else ""
        for name in ("favicon.svg", "favicon.ico", "icon-48.png", "icon-96.png", "icon-192.png"):
            assert f'rel="icon" href="{prefix}{name}?v=7"' in text, (page, name)
        assert f'rel="apple-touch-icon" href="{prefix}apple-touch-icon.png?v=7"' in text, page
        assert "icon-32.png" not in text, page
    brand = root / "src/daily_texts/inputs/brand"
    for name in ("favicon.svg", "favicon.ico", "icon-32.png", "icon-48.png", "icon-96.png", "icon-192.png"):
        assert (site / name).read_bytes() == (brand / name).read_bytes(), name


def test_favicon_ico_holds_16_32_and_48() -> None:
    import struct

    data = (Path(__file__).resolve().parents[2] / "site/favicon.ico").read_bytes()
    reserved, kind, count = struct.unpack("<HHH", data[:6])
    assert (reserved, kind) == (0, 1)
    sizes = set()
    for i in range(count):
        width, height = data[6 + 16 * i], data[7 + 16 * i]
        sizes.add((width or 256, height or 256))
    assert sizes == {(16, 16), (32, 32), (48, 48)}


def test_featured_day_keeps_today_when_later_pages_exist() -> None:
    days = [date(2026, 12, 31), date(2026, 12, 6), date(2026, 12, 1)]
    assert featured_day(days, today=date(2026, 12, 6)) == date(2026, 12, 6)
    assert featured_day([date(2026, 12, 31)], today=date(2026, 12, 6)) == date(2026, 12, 31)
    assert featured_day([], today=date(2026, 12, 6)) is None


def test_static_site_publisher_writes_day_and_index(tmp_path: Path) -> None:
    publisher = StaticSitePublisher(tmp_path)
    day = date(2026, 8, 1)
    result = asyncio.run(publisher.publish([], _sample(day)))

    assert result.success
    assert result.channel == "static_site"
    assert (tmp_path / "styles.css").is_file()
    day_page = tmp_path / "2026-08-01.html"
    assert day_page.is_file()
    html = day_page.read_text(encoding="utf-8")
    assert "我要熬煉他們。" in html
    assert "經文選讀" in html
    assert 'href="styles.css"' in html
    assert "day-nav--date" in html
    assert "day-nav--bottom" not in html
    assert "day-nav__home" not in html
    assert "前一日" in html
    assert "後一日" in html
    assert "day-nav__btn" in html
    assert "archive.html#2026-08-01" in html
    assert "day-nav--end" in html
    assert 'aria-live="polite"' in html
    assert 'class="tab" href="more.html"' in html
    assert 'class="tab" href="index.html"' not in html
    assert "原文連結" not in html
    assert "Moravian Daily Texts</a>" not in html

    index = (tmp_path / "index.html").read_text(encoding="utf-8")
    home_desc = (
        "每天一段舊約、一段新約經文和禱告，中英對照，可選和合本等多種譯本，適合個人讀經與家庭靈修。"
    )
    assert "2026-08-01.html" in index
    assert "<title>摩拉維亞每日箴言｜今日經文・每日靈修</title>" in index
    assert f'name="description" content="{home_desc}"' in index
    assert f'property="og:description" content="{home_desc}"' in index
    assert 'hreflang="x-default" href="https://mannatoday.github.io/daily-texts/"' in index
    assert 'hreflang="x-default" href="https://mannatoday.github.io/daily-texts/en/"' not in index
    assert "8 月 1 日每日靈修經文。舊約耶利米書 9:7，新約路加福音 22:40。" in html
    assert "Moravian Daily Texts · 中文整理" in index
    assert "以神的話開始每一天" in index
    brand_idx = index.index("摩拉維亞每日箴言")
    subtitle_idx = index.index("Moravian Daily Texts · 中文整理")
    lede_idx = index.index("以神的話開始每一天")
    assert brand_idx < subtitle_idx < lede_idx
    assert 'href="styles.css"' in index
    assert (tmp_path / "version.js").is_file()
    assert (tmp_path / "share.js").is_file()
    assert (tmp_path / "archive.html").is_file()
    assert 'id="bible-version"' in html
    assert "version.js" in html
    assert "share.js" in html
    assert 'src="practice.js"' in html
    assert html.index('src="practice.js"') < html.index('src="install.js"')
    assert "2026年8月1日 週六" in html
    assert 'aria-haspopup="dialog"' in html
    assert "2026-08-01" in (tmp_path / "dates.json").read_text(encoding="utf-8")
    assert 'id="share-day"' in html
    assert 'id="day-data"' in html
    assert 'data-verse="ot"' in html
    share_js = (tmp_path / "share.js").read_text(encoding="utf-8")
    assert "navigator.share" in share_js
    assert "mannatoday.github.io/daily-texts" in share_js
    assert "trackShare" in share_js
    assert "分享連結" in html
    assert "分享到 Facebook" not in html
    assert "sharer.php" not in share_js
    assert "下載圖卡" in html
    assert "複製文字" in html
    assert 'id="share-panel"' in html
    assert (tmp_path / "share-card.js").is_file()
    card_js = (tmp_path / "share-card.js").read_text(encoding="utf-8")
    assert "document.fonts" in card_js
    assert "canShare" in card_js
    assert "，。、；：？！" in card_js
    assert "© Evangelische Brüder-Unität – Herrnhuter Brüdergemeine · losungen.de" in card_js
    assert 'toDataURL("image/png")' in card_js
    assert "經文引自《和合本修訂版》，版權屬於香港聖經公會。" in html
    assert "經文引自《新譯本》，版權屬於環球聖經公會。" in html
    assert "經文引自《中文標準譯本》，版權屬於亞洲聖經協會。" in html
    version_js = (tmp_path / "version.js").read_text(encoding="utf-8")
    assert "language_switch" in version_js
    assert 'zh: "RCUV"' in version_js
    assert "dailyTexts.lang" in version_js
    assert "dailyTexts.bibleVersion" in version_js
    assert "navigator.language" not in version_js
    assert "navigator.language" not in html
    local_js = (tmp_path / "local-date.js").read_text(encoding="utf-8")
    assert "getFullYear" in local_js
    assert "getMonth" in local_js
    assert "getDate" in local_js
    assert "toISOString" not in local_js
    assert 'a[href="today.html"]' in local_js
    assert "is-after-local" in local_js
    assert "2026-08-01" in local_js
    assert "gtag" not in local_js
    assert "fetch(" not in local_js
    assert "XMLHttpRequest" not in local_js
    assert "navigator.language" not in local_js
    assert 'src="local-date.js"' in html
    assert 'src="local-date.js"' in index
    assert 'src="local-date.js"' in (tmp_path / "archive.html").read_text(encoding="utf-8")
    assert "bible_version" in version_js
    assert "function linkWithVersion" in version_js
    assert "dailyTextsLink" in version_js
    install_js = (tmp_path / "install.js").read_text(encoding="utf-8")
    assert "install_prompt" in install_js
    assert "reading-controls" in install_js
    assert "practice.js" in install_js
    assert (tmp_path / "practice.js").is_file()
    practice = (tmp_path / "practice.js").read_text(encoding="utf-8")
    assert "dailyTexts.notes" in practice
    assert "dailyTexts.noteUpdated" in practice
    assert "dailyTexts.daysRead" in practice
    assert "沒存成，儲存空間可能滿了" in practice
    assert "阿們" in practice
    assert 'track("practice_complete", { language: pageLang() })' in practice
    assert 'track("note_saved", { language: pageLang() })' in practice
    assert 'track("backup_export", { language: pageLang() })' in practice
    assert 'track("calendar_open", { language: pageLang() })' in practice
    assert "area.value" not in practice.split('track("note_saved"', 1)[1][:120]
    assert "showModal" in practice
    assert "dailyTextsLink" in practice
    assert "dailyTexts.textSize" in install_js
    assert "dailyTexts.theme" in html
    sw = (tmp_path / "sw.js").read_text(encoding="utf-8")
    assert "caches.open" in sw
    assert "share-card.js" in sw
    assert "today.html" in sw
    assert "local-date.js" in sw
    assert "這一天還沒有下載" in sw
    assert "daily-texts-v" not in sw
    assert 'var CACHE = "daily-texts-' in sw
    assert "fonts.googleapis" not in html
    assert "fonts/noto-serif-tc-400.woff2" in sw
    css = (tmp_path / "styles.css").read_text(encoding="utf-8")
    assert "noto-serif-tc-400.woff2" in css
    assert 'data-theme="dark"' in css
    assert "data-text-size" in css
    assert 'property="og:image"' in html
    assert (
        'property="og:image" content="https://mannatoday.github.io/daily-texts/og/2026-08-01.jpg"'
        in html
    )
    assert (
        'name="twitter:image" content="https://mannatoday.github.io/daily-texts/og/2026-08-01.jpg"'
        in html
    )
    english = (tmp_path / "en" / "2026-08-01.html").read_text(encoding="utf-8")
    assert (
        'property="og:image" content="https://mannatoday.github.io/daily-texts/og/en/2026-08-01.jpg"'
        in english
    )
    assert "Weitere Informationen finden Sie hier." in html
    assert "https://www.herrnhuter.de/" in html
    assert "https://www.losungen.de/" in html
    assert "Weitere Informationen finden Sie hier." in english
    assert "https://www.herrnhuter.de/" in english
    today = (tmp_path / "today.html").read_text(encoding="utf-8")
    assert "og/2026-08-01.jpg" in today
    assert 'content="https://mannatoday.github.io/daily-texts/og.png"' in index
    assert 'href="favicon.svg?v=7"' in html
    assert "traffic_type" in html
    assert "dailyTexts.notrack" in html
    assert "if (optedOut) return;" in html
    assert html.index("dailyTexts.notrack") < html.index("gtag/js?id=G-KK8K4PQW21")
    assert 'src="https://www.googletagmanager.com/gtag/js?id=G-KK8K4PQW21"' not in html
    assert (tmp_path / "og.png").is_file()
    assert (tmp_path / "icon-32.png").stat().st_size < 5_000
    assert (tmp_path / "icon-512.png").stat().st_size < 80_000
    manifest = (tmp_path / "site.webmanifest").read_text(encoding="utf-8")
    assert "icon-192.png" in manifest
    assert "icon.png" not in manifest
    assert '"name": "摩拉維亞每日箴言"' in manifest
    assert '"short_name": "摩拉維亞每日箴言"' in manifest
    assert '"lang": "zh-Hant"' in manifest
    assert '"short_name": "每日箴言"' not in manifest
    assert 'name="application-name" content="摩拉維亞每日箴言"' in html
    assert 'name="apple-mobile-web-app-title" content="摩拉維亞每日箴言"' in html
    assert 'content="每日箴言"' not in html
    assert "[閱讀 ·" not in html
    assert "reading__icon" in html
    assert 'class="aa-btn"' in html
    assert "[閱讀]" not in html
    assert 'data-ref=' in html
    assert "更多" in html
    assert 'href="archive.html"' in html
    assert 'href="notes.html"' in html
    assert "默想本" in html
    notes = (tmp_path / "notes.html").read_text(encoding="utf-8")
    assert "複製全部默想" in notes
    assert "匯出備份" in notes
    assert "匯入備份" in notes
    assert "只存在這台裝置" in notes
    assert "pagehide" in practice
    assert "Couldn't save" in practice
    assert "daily-texts-practice" in practice
    assert (tmp_path / "en" / "notes.html").is_file()
    assert "dailyTexts.noteRefs" in (tmp_path / "practice.js").read_text(encoding="utf-8")
    js = (tmp_path / "version.js").read_text(encoding="utf-8")
    assert "localStorage" in js
    assert "data-verse" in js
    assert "URLSearchParams" in js
    assert "reading__open" in js
    assert '"OCCBT"' in js
    assert '"CCBT"' not in js
    assert (tmp_path / "about.html").is_file()
    assert (tmp_path / "install.html").is_file()
    guide = (tmp_path / "install.html").read_text(encoding="utf-8")
    assert "如何把這個網站變成手機 App" in guide
    assert "加入主畫面" in guide
    assert "命名為「摩拉維亞每日箴言」" in guide
    assert "通知寫著摩拉維亞每日箴言已安裝" in guide
    assert "手機桌面上的摩拉維亞每日箴言圖示" in guide
    assert 'alt="通知寫著每日箴言已安裝"' not in guide
    assert 'alt="手機桌面上的每日箴言圖示"' not in guide
    assert "安裝應用程式" in guide
    en_guide = (tmp_path / "en" / "install.html").read_text(encoding="utf-8")
    assert "Name it Daily Texts, then tap Add at the top right." in en_guide
    assert "摩拉維亞每日箴言" not in en_guide
    assert 'name="apple-mobile-web-app-title" content="Daily Texts"' in en_guide
    assert 'name="application-name"' not in en_guide
    assert "進入「加到手機主頁」" not in guide
    assert "點最下方" not in guide
    assert "install/step1.jpg" not in guide
    assert "install/step2.jpg" in guide
    assert "install/installed.jpg" in guide
    assert (tmp_path / "install" / "step2.jpg").is_file()
    assert (tmp_path / "install" / "installed.jpg").is_file()
    assert 'class="tab install-trigger"' not in html
    assert 'href="install.html"' not in html
    about = (tmp_path / "about.html").read_text(encoding="utf-8")
    more = (tmp_path / "more.html").read_text(encoding="utf-8")
    sources = (tmp_path / "sources.html").read_text(encoding="utf-8")
    assert 'href="install.html"' in more
    assert "加到主畫面" in more
    assert "匯出備份" in more
    assert "同一天留較新的" in more
    assert 'href="https://forms.gle/nUYaKNCqsRAW6Da27"' in more
    assert 'target="_blank" rel="noopener noreferrer"' in more
    assert "回饋或聯絡" in more
    en_more = (tmp_path / "en" / "more.html").read_text(encoding="utf-8")
    assert "Feedback" in en_more
    assert "forms.gle/nUYaKNCqsRAW6Da27" in en_more
    assert "如何用於家庭靈修" in about
    assert "1731" in about
    assert "不是官方出版物" in sources
    assert "<h2>使用次數</h2>" not in sources
    assert "完成當天、存下默想、匯出備份、打開日曆" not in sources
    en_sources = (tmp_path / "en" / "sources.html").read_text(encoding="utf-8")
    assert "<h2>Usage counts</h2>" not in en_sources
    assert "Anonymous usage counts are measured with Google Analytics" not in en_sources
    assert "大約兩年可以讀完聖經一遍" in about
    assert "目前不是翻譯版" not in about
    assert "全世界使用授權" in sources
    assert "當代譯本" in sources
    assert "Biblica® 聖經，當代譯本™開放資源" in sources
    assert "creativecommons.org/licenses/by-sa/4.0" in sources
    assert "losungen.de" in sources
    assert "herrnhuter.de" in sources
    assert "了解更多" not in html
    assert "more.html" in html
    assert "跳至內容" in html
    assert 'href="more.html"' in about
    assert "← 更多" in about
    assert "← 首頁" not in about
    install = (tmp_path / "install.html").read_text(encoding="utf-8")
    assert "← 更多" in install
    assert "← 更多" in sources
    assert "歷日檔案" not in html
    assert 'class="today-open"' in index
    assert '<p class="verse-kicker">舊約</p>' in html
    assert '<p class="verse-kicker">新約</p>' in html
    assert '<p class="verse-kicker">舊約</p>' in index
    assert "我要熬煉他們。" in index
    assert "開始今日靈修" in index
    assert 'class="today-open__go"' in index
    assert 'class="site-brand"' in html
    assert "Unofficial English edition" not in html
    en_index = (tmp_path / "en" / "index.html").read_text(encoding="utf-8")
    assert "Unofficial English edition" in en_index
    assert "Begin today" in en_index and "devotion" in en_index
    assert "Moravian Daily Texts • English" not in en_index
    assert "以神的話開始每一天" in index
    assert "以神的話開始每一天" not in html
    assert 'href="today.html"' in index
    assert 'class="today-open" data-date="2026-08-01"' in index
    assert "<title>Moravian Daily Texts for Today</title>" in en_index
    assert 'hreflang="x-default" href="https://mannatoday.github.io/daily-texts/"' in en_index
    assert 'hreflang="zh-Hant" href="https://mannatoday.github.io/daily-texts/"' in en_index
    assert 'hreflang="en" href="https://mannatoday.github.io/daily-texts/en/"' in en_index
    assert "最近三天" in index
    assert 'href="archive.html"' in index
    assert "了解更多" not in index
    assert "losungen.de" in html
    assert "Herrnhuter Brüdergemeine" in html
    assert (tmp_path / "today.html").is_file()
    today = (tmp_path / "today.html").read_text(encoding="utf-8")
    day = (tmp_path / "2026-08-01.html").read_text(encoding="utf-8")
    assert "我要熬煉他們。" in today
    assert 'http-equiv="refresh"' not in today
    assert "<title>今日經文｜2026年8月1日｜摩拉維亞每日箴言</title>" in today
    assert "<title>今日經文｜2026年8月1日｜摩拉維亞每日箴言</title>" in day
    assert 'property="og:title" content="今日經文｜2026年8月1日｜摩拉維亞每日箴言"' in today
    assert today != day  # language toggle differs; body content matches
    assert 'rel="canonical" href="https://mannatoday.github.io/daily-texts/2026-08-01.html"' in today
    assert 'rel="canonical" href="https://mannatoday.github.io/daily-texts/today.html"' not in today
    assert 'data-href-en="en/today.html"' in today
    en_page = (tmp_path / "en" / "2026-08-01.html").read_text(encoding="utf-8")
    assert '<html lang="en"' in en_page
    assert "I will refine them." in en_page
    assert 'name="apple-mobile-web-app-title" content="Daily Texts"' in en_page
    assert 'name="application-name"' not in en_page
    assert "摩拉維亞每日箴言" not in en_page
    assert "<h2>Verses of the Day</h2>" in en_page
    assert 'class="prayer"' not in en_page
    assert (
        "August 1 daily reading. Old Testament Jeremiah 9:7, New Testament Luke 22:40."
        in en_page
    )
    assert 'rel="canonical" href="https://mannatoday.github.io/daily-texts/en/2026-08-01.html"' in en_page
    assert "<title>Moravian Daily Text – August 1, 2026</title>" in en_page
    assert 'hreflang="x-default" href="https://mannatoday.github.io/daily-texts/2026-08-01.html"' in en_page
    assert 'hreflang="x-default" href="https://mannatoday.github.io/daily-texts/en/2026-08-01.html"' not in en_page
    assert 'hreflang="zh-Hant"' in en_page
    assert 'hreflang="en"' in en_page
    assert 'href="../styles.css"' in en_page
    en_today = (tmp_path / "en" / "today.html").read_text(encoding="utf-8")
    assert "<title>Moravian Daily Text – August 1, 2026</title>" in en_today
    assert 'rel="canonical" href="https://mannatoday.github.io/daily-texts/en/2026-08-01.html"' in en_today
    assert "I will refine them." in en_today
    assert "about-blurb" not in today
    assert "了解更多" not in today
    assert "about-blurb" not in day
    assert "我要熬煉他們。" in day
    assert "losungen.de" in today

    archive = (tmp_path / "archive.html").read_text(encoding="utf-8")
    assert "歷日檔案" in archive
    assert 'data-date="2026-08-01"' in archive
    assert "2026-08-01.html" in archive
    assert "首頁" in archive
    assert "losungen.de" in archive
    assert "today.html" in archive

    sitemap = (tmp_path / "sitemap.xml").read_text(encoding="utf-8")
    assert "https://mannatoday.github.io/daily-texts/" in sitemap
    assert "https://mannatoday.github.io/daily-texts/en/" in sitemap
    assert "https://mannatoday.github.io/daily-texts/about.html" in sitemap
    assert "https://mannatoday.github.io/daily-texts/more.html" in sitemap
    assert "https://mannatoday.github.io/daily-texts/sources.html" in sitemap
    assert "https://mannatoday.github.io/daily-texts/en/about.html" in sitemap
    assert "https://mannatoday.github.io/daily-texts/archive.html" in sitemap
    assert "https://mannatoday.github.io/daily-texts/en/archive.html" in sitemap
    assert "https://mannatoday.github.io/daily-texts/2026-08-01.html" in sitemap
    assert "https://mannatoday.github.io/daily-texts/en/2026-08-01.html" in sitemap
    assert 'hreflang="zh-Hant"' in sitemap
    assert 'hreflang="en"' in sitemap
    assert 'hreflang="x-default" href="https://mannatoday.github.io/daily-texts/"' in sitemap
    assert 'hreflang="x-default" href="https://mannatoday.github.io/daily-texts/2026-08-01.html"' in sitemap
    assert 'hreflang="x-default" href="https://mannatoday.github.io/daily-texts/en/"' not in sitemap
    assert 'hreflang="x-default" href="https://mannatoday.github.io/daily-texts/en/2026-08-01.html"' not in sitemap
    assert "xhtml:link" in sitemap
    assert "today.html" not in sitemap
    assert "install.html" not in sitemap
    robots = (tmp_path / "robots.txt").read_text(encoding="utf-8")
    assert "Sitemap: https://mannatoday.github.io/daily-texts/sitemap.xml" in robots


def test_more_page_links_to_the_facebook_page(tmp_path: Path) -> None:
    """The More page (zh and en) offers a tappable link to the Facebook Page."""
    day = date(2026, 8, 1)
    publisher = StaticSitePublisher(tmp_path)
    asyncio.run(publisher.publish([], _sample(day)))
    fb = 'href="https://www.facebook.com/profile.php?id=61597144709713"'
    more = (tmp_path / "more.html").read_text(encoding="utf-8")
    assert fb in more
    assert "追蹤 Facebook 粉絲專頁" in more
    tag = more[more.index(fb) : more.index(">", more.index(fb))]
    assert 'target="_blank"' in tag
    assert "noopener" in tag
    row = more[more.index(fb) : more.index("</a>", more.index(fb))]
    assert "<svg" in row
    en_more = (tmp_path / "en" / "more.html").read_text(encoding="utf-8")
    assert fb in en_more
    assert "Follow us on Facebook" in en_more
    # The published copies carry the same link.
    site = Path(__file__).resolve().parents[2] / "site"
    for name in ("more.html", "en/more.html"):
        assert fb in (site / name).read_text(encoding="utf-8"), name



def test_advent_star_page_exists_in_both_languages(tmp_path: Path) -> None:
    """advent-star.html (zh and en) is a full site page with the search terms and attribution."""
    asyncio.run(StaticSitePublisher(tmp_path).publish([], _sample(date(2026, 8, 1))))
    base = "https://mannatoday.github.io/daily-texts"
    zh = (tmp_path / "advent-star.html").read_text(encoding="utf-8")
    en = (tmp_path / "en" / "advent-star.html").read_text(encoding="utf-8")
    for term in ("降臨節星星", "赫恩胡特星", "摩拉維亞之星"):
        assert term in zh
        assert term in zh[zh.index("<title>") : zh.index("</title>")] or term in zh[
            zh.index("<h1>") : zh.index("</h1>")
        ]
    assert "<h1>降臨節星星：赫恩胡特星（摩拉維亞之星）</h1>" in zh
    for term in ("Advent star", "Moravian star", "Herrnhut star"):
        assert term in en
    assert "<h1>Advent star: the Herrnhut (Moravian) star</h1>" in en
    assert f'<link rel="canonical" href="{base}/advent-star.html" />' in zh
    assert f'<link rel="canonical" href="{base}/en/advent-star.html" />' in en
    for page in (zh, en):
        assert f'hreflang="zh-Hant" href="{base}/advent-star.html"' in page
        assert f'hreflang="en" href="{base}/en/advent-star.html"' in page
        assert 'rel="icon" href="' in page and "?v=7" in page
        assert 'property="og:title"' in page
        assert 'name="description"' in page
        # Required attribution stays on every public page.
        assert 'href="https://www.herrnhuter.de/"' in page
        assert "Weitere Informationen finden Sie hier." in page
        assert 'href="https://www.losungen.de/"' in page
    # The three parts of the page, and the geometry facts.
    assert "星星的由來" in zh and "本站的降臨節星星怎麼玩" in zh and "為什麼是示意設計" in zh
    assert "24 道光芒" in zh and 'href="archive.html"' in zh
    assert "26 個面：18 個正方形和 8 個三角形" in zh
    assert "25 個尖角" in zh
    assert "12 月 1 日到 25 日" in zh
    assert "18 squares and 8 triangles" in en
    sitemap = (tmp_path / "sitemap.xml").read_text(encoding="utf-8")
    assert f"<loc>{base}/advent-star.html</loc>" in sitemap
    assert f"<loc>{base}/en/advent-star.html</loc>" in sitemap
    worker = (tmp_path / "sw.js").read_text(encoding="utf-8")
    assert '"advent-star.html"' in worker and '"en/advent-star.html"' in worker
    # The about page leads to it, and the star widget links to it.
    about = (tmp_path / "about.html").read_text(encoding="utf-8")
    en_about = (tmp_path / "en" / "about.html").read_text(encoding="utf-8")
    assert 'href="advent-star.html"' in about
    assert 'href="advent-star.html"' in en_about
    practice = (tmp_path / "practice.js").read_text(encoding="utf-8")
    assert 'more.href = "advent-star.html"' in practice
    assert "這顆星星的由來" in practice


def test_about_page_leads_with_a_summary_and_corrected_history(tmp_path: Path) -> None:
    """The first paragraph answers what this is; 1728 was a hymn stanza; verses are chosen ahead."""
    asyncio.run(StaticSitePublisher(tmp_path).publish([], _sample(date(2026, 8, 1))))
    about = (tmp_path / "about.html").read_text(encoding="utf-8")
    en_about = (tmp_path / "en" / "about.html").read_text(encoding="utf-8")
    lead = '<p class="about-lead">摩拉維亞每日箴言（Die Losungen，英文 Moravian Daily Texts）是自 1731 年印行的每日靈修讀本，每天包含一節舊約守望經文與一節新約教訓經文。'
    assert lead in about
    assert about.index(lead) < about.index("<h2>起源</h2>")
    assert "按台灣日期每天更新" in about
    assert about.index("<h1>") < about.index('class="about-lead"')
    en_lead = '<p class="about-lead">The Moravian Daily Texts (<em>Die Losungen</em>) is a daily devotional that has been printed since 1731.'
    assert en_lead in en_about
    assert en_about.index(en_lead) < en_about.index("<h2>Beginnings</h2>")
    # 3 May 1728: a hymn stanza, not a Bible verse.
    assert "Liebe hat ihn hergetrieben, Liebe riss ihn von dem Thron, und wir sollten ihn nicht lieben?" in about
    assert "愛將他催逼而來，愛使他離開寶座，我們豈不該愛他嗎？" in about
    assert "親岑多夫把一句聖經交給會眾" not in about
    assert "a hymn stanza" in en_about
    assert "gave the congregation a Bible verse" not in en_about
    # 1731: the title page, not "the cover".
    assert "這一版的書名頁引用了耶利米哀歌 3:23：「每早晨，這些都是新的；你的信實極其廣大！」並承諾每天有新的話語。" in about
    assert "耶利米哀歌 3:22–23" not in about
    assert "封面引用耶利米哀歌" not in about
    assert "The title page of that edition quoted Lamentations 3:23, “They are new every morning: great is thy faithfulness,” and promised a new word each day." in en_about
    assert "Lamentations 3:22–23" not in en_about
    # The verses are chosen ahead of each year; the watchword is drawn by lot years ahead.
    assert "每年的每日經文仍在德國赫恩胡特預先選定" in about
    assert "每天的聖經章節仍在德國赫恩胡特選定" not in about
    assert "2026 年 4 月在赫恩胡特抽出的，是 2029 年每一天的守望經文" in about
    assert "一千八百多節" in about
    assert "chosen ahead of time in Herrnhut" in en_about
    assert "the watchwords for every day of 2029 were drawn in Herrnhut" in en_about
    assert "more than 1,800 verses" in en_about
    # The about page points to the Advent star page.
    assert "<h2>降臨節星星</h2>" in about and 'href="advent-star.html"' in about



def test_static_site_publisher_prev_next_navigation(tmp_path: Path) -> None:
    publisher = StaticSitePublisher(tmp_path)
    asyncio.run(publisher.publish([], _sample(date(2026, 7, 31))))
    asyncio.run(publisher.publish([], _sample(date(2026, 8, 1))))

    aug = (tmp_path / "2026-08-01.html").read_text(encoding="utf-8")
    jul = (tmp_path / "2026-07-31.html").read_text(encoding="utf-8")
    assert 'href="2026-07-31.html"' in aug
    assert 'href="2026-08-01.html"' in jul
    en_aug = (tmp_path / "en" / "2026-08-01.html").read_text(encoding="utf-8")
    en_jul = (tmp_path / "en" / "2026-07-31.html").read_text(encoding="utf-8")
    assert 'href="2026-07-31.html"' in en_aug
    assert 'href="2026-08-01.html"' in en_jul
    assert "Previous" in en_aug
    assert "前一日" in aug


def test_static_site_publisher_index_lists_newest_first(tmp_path: Path) -> None:
    publisher = StaticSitePublisher(tmp_path)
    asyncio.run(publisher.publish([], _sample(date(2026, 7, 31))))
    asyncio.run(publisher.publish([], _sample(date(2026, 8, 1))))

    index = (tmp_path / "index.html").read_text(encoding="utf-8")
    pos_aug = index.index("2026-08-01.html")
    pos_jul = index.index("2026-07-31.html")
    assert pos_aug < pos_jul
    assert "我要熬煉他們。" in index
    assert "你們要禱告。" in index
    assert "最近三天" in index
    assert 'class="today-open"' in index
    en_index = (tmp_path / "en" / "index.html").read_text(encoding="utf-8")
    assert "I will refine them." in en_index
    assert "Pray." in en_index
    assert 'href="archive.html"' in index
    # Index only lists up to 3 recent days in the main list section title
    assert index.count("2026-08-01.html") >= 1
    assert index.count("2026-07-31.html") >= 1
    archive = (tmp_path / "archive.html").read_text(encoding="utf-8")
    assert "2026-08-01.html" in archive
    assert "2026-07-31.html" in archive
    assert 'class="cal"' in archive
    assert "2026 年 8 月" in archive
    assert "2026 年 7 月" in archive
    assert 'id="cal-2026-08" checked' in archive
    assert "依月份" in archive
    en_archive = (tmp_path / "en" / "archive.html").read_text(encoding="utf-8")
    assert "August 2026" in en_archive
    assert "July 2026" in en_archive
    assert "<h2>舊約</h2>" not in en_archive


def test_static_site_publisher_overwrites_same_day(tmp_path: Path) -> None:
    publisher = StaticSitePublisher(tmp_path)
    day = date(2026, 8, 1)
    asyncio.run(publisher.publish([], _sample(day)))
    first = (tmp_path / "2026-08-01.html").read_text(encoding="utf-8")

    updated = _sample(day)
    updated.ot.text_zh = "更新後的舊約。"
    asyncio.run(publisher.publish([], updated))
    second = (tmp_path / "2026-08-01.html").read_text(encoding="utf-8")

    assert "更新後的舊約。" in second
    assert second != first
    en_second = (tmp_path / "en" / "2026-08-01.html").read_text(encoding="utf-8")
    assert '<p class="verse" data-verse="ot">更新後的舊約。</p>' not in en_second
    assert '<p class="verse" data-verse="ot">I will refine them.</p>' in en_second
    # Still a single day page at the site root (English lives under en/).
    day_pages = list(tmp_path.glob("????-??-??.html"))
    assert len(day_pages) == 1
    assert len(list((tmp_path / "en").glob("????-??-??.html"))) == 1


def test_service_worker_precaches_the_coming_week(tmp_path: Path) -> None:
    publisher = StaticSitePublisher(tmp_path)
    today = date(2026, 11, 30)
    for offset in range(-1, 9):
        day = today + timedelta(days=offset)
        (tmp_path / f"{day.isoformat()}.html").write_text(day.isoformat(), encoding="utf-8")
        english = tmp_path / "en"
        english.mkdir(exist_ok=True)
        (english / f"{day.isoformat()}.html").write_text(day.isoformat(), encoding="utf-8")
    publisher._write_service_worker(today)
    sw = (tmp_path / "sw.js").read_text(encoding="utf-8")
    for offset in range(7):
        name = (today + timedelta(days=offset)).isoformat()
        assert f'"{name}.html"' in sw
        assert f'"en/{name}.html"' in sw
    assert (today + timedelta(days=7)).isoformat() not in sw
    assert (today - timedelta(days=1)).isoformat() not in sw
    first = sw
    (tmp_path / f"{today.isoformat()}.html").write_text("changed", encoding="utf-8")
    publisher._write_service_worker(today)
    assert (tmp_path / "sw.js").read_text(encoding="utf-8") != first
