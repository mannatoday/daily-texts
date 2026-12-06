from __future__ import annotations

from datetime import date

from daily_texts.domain.models import LocalizedDailyText, LocalizedWatchword
from daily_texts.infrastructure.formatters.html import HtmlFormatter
from daily_texts.infrastructure.formatters.markdown import MarkdownFormatter
from daily_texts.infrastructure.formatters.plain_text import PlainTextFormatter


def _sample() -> LocalizedDailyText:
    return LocalizedDailyText(
        date=date(2026, 8, 1),
        date_display="Saturday, August 1, 2026",
        psalm="Psalm 91:1–8",
        readings=["Joshua 8:30–9:27", "Luke 12:49–59"],
        ot=LocalizedWatchword(
            reference="Jeremiah 9:7",
            reference_zh="耶利米書 9:7",
            text_en="I will now refine and test them.",
            text_zh="看哪，我要熬煉他們，試驗他們。",
        ),
        nt=LocalizedWatchword(
            reference="Luke 22:40",
            reference_zh="路加福音 22:40",
            text_en="Pray that you may not come into the time of trial.",
            text_zh="你們要禱告，免得陷入試探。",
        ),
        prayer_en="Great I Am... Amen.",
        prayer_zh="偉大的自有永有者……阿們。",
        source_url="https://www.moravian.org/the-daily-texts/",
    )


def test_markdown_formatter_includes_sections() -> None:
    out = MarkdownFormatter().format(_sample(), include_source_link=True)
    assert out.filename == "daily-text.md"
    assert out.content.startswith("# 2026 年 8 月 1 日（星期六）\n")
    assert "## 舊約" in out.content
    assert "## 新約" in out.content
    assert "## 今日禱文" in out.content
    assert "## 經文選讀" in out.content
    assert "詩篇 91:1–8" in out.content
    assert "約書亞記 8:30–9:27" in out.content
    assert "路加福音 12:49–59" in out.content
    assert "耶利米書 9:7" in out.content
    assert "moravian.org" in out.content
    prayer_idx = out.content.index("## 今日禱文")
    lectionary_idx = out.content.index("## 經文選讀")
    source_idx = out.content.index("## 原文連結")
    assert prayer_idx < lectionary_idx < source_idx


def test_html_formatter() -> None:
    out = HtmlFormatter().format(_sample(), include_source_link=False)
    assert out.filename == "daily-text.html"
    assert "<title>2026 年 8 月 1 日（星期六） · 摩拉維亞每日箴言</title>" in out.content
    assert (
        'content="8 月 1 日每日靈修經文。舊約耶利米書 9:7，新約路加福音 22:40。"'
        in out.content
    )
    assert "<h1>2026 年 8 月 1 日（星期六）</h1>" in out.content
    assert "<h2>舊約</h2>" in out.content
    assert "<h2>新約</h2>" in out.content
    assert "<h2>經文選讀</h2>" in out.content
    assert 'class="verse"' in out.content
    assert "詩篇 91:1–8" in out.content
    assert "約書亞記 8:30–9:27" in out.content
    assert "路加福音 12:49–59" in out.content
    # Standalone HTML (no site stylesheet) keeps plain refs without the picker.
    assert "bible-version" not in out.content
    assert "version.js" not in out.content
    assert "原文連結" not in out.content
    assert "color-scheme" in out.content
    assert "複製經文" not in out.content
    assert "data-copy-scripture" not in out.content
    assert 'id="share-day"' not in out.content
    assert "share.js" not in out.content
    prayer_idx = out.content.index("<h2>今日禱文</h2>")
    lectionary_idx = out.content.index("<h2>經文選讀</h2>")
    assert prayer_idx < lectionary_idx


def test_html_formatter_site_mode_has_version_aware_links() -> None:
    sample = _sample()
    sample.ot.translations = {"RCUV": sample.ot.text_zh, "CUV": "和合舊約。"}
    sample.nt.translations = {"RCUV": sample.nt.text_zh}
    out = HtmlFormatter().format(
        sample,
        include_source_link=False,
        stylesheet_href="styles.css",
    )
    assert 'id="bible-version"' in out.content
    assert "dailyTexts.theme" in out.content
    assert "dailyTexts.textSize" in out.content
    assert 'value="RCUV" selected' in out.content
    assert "version.js" in out.content
    assert 'id="day-data"' in out.content
    assert 'data-verse="ot"' in out.content
    assert 'data-verse="nt"' in out.content
    assert '<p class="verse-kicker">舊約</p>' in out.content
    assert '<p class="verse-kicker">新約</p>' in out.content
    assert out.content.index("舊約") < out.content.index('data-verse="ot"')
    assert out.content.index("新約") < out.content.index('data-verse="nt"')
    assert "和合舊約。" in out.content  # embedded in day-data JSON
    assert 'value="OCCBT">當代譯本</option>' in out.content
    assert 'value="RCUV" selected' in out.content
    assert '"CCBT"' not in out.content
    assert "bible-version-hint" not in out.content
    assert "[閱讀 ·" not in out.content
    assert "reading__icon" in out.content
    assert "[閱讀]" not in out.content
    assert "today.html" in out.content
    assert 'class="tab__label"' in out.content
    assert "<h2>每日經文</h2>" in out.content
    assert "<h2>舊約</h2>" not in out.content
    assert "<h2>Verses of the Day</h2>" not in out.content
    assert ">更多</span>" in out.content
    assert ">首頁</span>" not in out.content
    assert 'id="share-day"' in out.content
    assert "share.js" in out.content
    assert 'class="day-share"' in out.content
    assert 'aria-label="分享今日經文"' in out.content
    assert ">分享</span>" in out.content
    prayer_idx = out.content.index('class="prayer-block"')
    share_idx = out.content.index('id="share-day"')
    readings_idx = out.content.index("經文選讀")
    assert prayer_idx < share_idx < readings_idx
    group_open = out.content.index('class="day-share"')
    group_close = out.content.index("</div>", share_idx)
    assert group_open < prayer_idx < share_idx < group_close < readings_idx
    assert 'class="tab" href="archive.html"' in out.content
    assert "<h2>每日經文</h2>" in out.content
    assert "<h2>Verses of the Day</h2>" not in out.content
    assert "prayer-block" in out.content
    assert "data-set-lang=\"en\"" in out.content
    assert "english_versions" in out.content
    assert "詩篇 91:1–8" in out.content
    assert 'data-ref="Psalm 91:1-8"' in out.content or 'data-ref="Psalm 91:1–8"' in out.content
    assert "version=RCU17TS" in out.content
    assert "環球聖經譯本" in out.content
    assert "經文引自《環球聖經譯本》，版權屬於環球聖經公會。" in out.content
    assert "<title>今日經文｜2026年8月1日｜摩拉維亞每日箴言</title>" in out.content
    assert 'src="local-date.js"' in out.content
    assert "navigator.language" not in out.content
    assert "navigator.languages" not in out.content
    assert 'lang="zh-Hant"' in out.content
    assert 'data-page-lang="zh"' in out.content
    assert 'name="application-name" content="摩拉維亞每日箴言"' in out.content
    assert 'name="apple-mobile-web-app-title" content="摩拉維亞每日箴言"' in out.content
    assert 'content="每日箴言"' not in out.content


def test_html_formatter_english_site_page_bakes_english_verse() -> None:
    sample = _sample()
    sample.ot.translations = {"NIV": "I will refine them, NIV.", "KJV": "I will refine them, KJV."}
    sample.nt.translations = {"NIV": "Pray, NIV."}
    out = HtmlFormatter().format(
        sample,
        include_source_link=False,
        stylesheet_href="styles.css",
        lang="en",
        asset_prefix="../",
        href_zh="../2026-08-01.html",
        href_en="2026-08-01.html",
        canonical_href="https://mannatoday.github.io/daily-texts/en/2026-08-01.html",
        alternate_zh="https://mannatoday.github.io/daily-texts/2026-08-01.html",
        alternate_en="https://mannatoday.github.io/daily-texts/en/2026-08-01.html",
    )
    html = out.content
    assert '<html lang="en"' in html
    assert 'data-page-lang="en"' in html
    assert "<title>Moravian Daily Text – August 1, 2026</title>" in html
    assert 'property="og:title" content="Moravian Daily Text – August 1, 2026"' in html
    assert 'src="../local-date.js"' in html
    assert (
        'content="August 1 daily reading. Old Testament Jeremiah 9:7, New Testament Luke 22:40."'
        in html
    )
    assert '<p class="verse" data-verse="ot">I will refine them, NIV.</p>' in html
    assert '<p class="verse" data-verse="nt">Pray, NIV.</p>' in html
    assert '<p class="verse-kicker">Old Testament</p>' in html
    assert '<p class="verse-kicker">New Testament</p>' in html
    assert "<h2>Verses of the Day</h2>" in html
    assert "<h2>New Testament</h2>" not in html
    assert 'class="prayer"' not in html
    assert 'rel="canonical" href="https://mannatoday.github.io/daily-texts/en/2026-08-01.html"' in html
    assert 'hreflang="zh-Hant" href="https://mannatoday.github.io/daily-texts/2026-08-01.html"' in html
    assert 'hreflang="en" href="https://mannatoday.github.io/daily-texts/en/2026-08-01.html"' in html
    assert 'hreflang="x-default" href="https://mannatoday.github.io/daily-texts/2026-08-01.html"' in html
    assert 'href="../styles.css"' in html
    select = html[html.index("<select") : html.index("</select>")]
    assert 'value="NIV" selected' in select
    assert "和合本" not in select
    assert 'href="../2026-08-01.html"' in html
    assert 'name="apple-mobile-web-app-title" content="Daily Texts"' in html
    assert 'name="application-name"' not in html
    assert "摩拉維亞每日箴言" not in html


def test_plain_text_formatter() -> None:
    out = PlainTextFormatter().format(_sample(), include_source_link=True)
    assert out.filename == "daily-text.txt"
    assert out.content.startswith("2026 年 8 月 1 日（星期六）\n")
    assert "【舊約】" in out.content
    assert "【今日禱文】" in out.content
    assert "【經文選讀】" in out.content
    assert "詩篇 91:1–8" in out.content
    assert "約書亞記 8:30–9:27" in out.content
    assert "路加福音 12:49–59" in out.content
    # Lectionary comes after prayer, before source link
    prayer_idx = out.content.index("【今日禱文】")
    lectionary_idx = out.content.index("【經文選讀】")
    source_idx = out.content.index("【原文連結】")
    assert prayer_idx < lectionary_idx < source_idx
