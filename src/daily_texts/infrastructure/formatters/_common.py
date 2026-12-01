from __future__ import annotations

from datetime import date
from urllib.parse import quote

from daily_texts.domain.models import LocalizedDailyText
from daily_texts.domain.references import localize_reference

_WEEKDAYS_ZH = ("星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日")
_WEEKDAYS_EN = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
_MONTHS_EN = (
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


def format_date_zh(day: date) -> str:
    """Chinese date like ``2026 年 8 月 1 日（星期六）``."""
    return f"{day.year} 年 {day.month} 月 {day.day} 日（{_WEEKDAYS_ZH[day.weekday()]}）"


_SHORT_WEEK_ZH = ("一", "二", "三", "四", "五", "六", "日")
_SHORT_WEEK_EN = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_SHORT_MONTH_EN = (
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)


def short_date(day: date, lang: str) -> str:
    """Compact date for the day-nav pill. The year stays visible across archives."""
    if lang == "en":
        return (
            f"{_SHORT_WEEK_EN[day.weekday()]}, "
            f"{_SHORT_MONTH_EN[day.month - 1]} {day.day}, {day.year}"
        )
    return f"{day.year}年{day.month}月{day.day}日 週{_SHORT_WEEK_ZH[day.weekday()]}"


def format_date_en(day: date) -> str:
    """English date like ``Saturday, August 1, 2026``."""
    return f"{_WEEKDAYS_EN[day.weekday()]}, {_MONTHS_EN[day.month - 1]} {day.day}, {day.year}"


def date_title_zh(content: LocalizedDailyText) -> str:
    title = format_date_zh(content.date)
    church = content.metadata.get("church_year_label")
    if church:
        return f"{title}（{church}）"
    return title


def date_title_en(content: LocalizedDailyText) -> str:
    title = format_date_en(content.date)
    church = str(content.metadata.get("church_year_label_en") or "").strip()
    if not church:
        existing = str(content.metadata.get("church_year_label") or "").strip()
        if existing and not any("\u4e00" <= char <= "\u9fff" for char in existing):
            church = existing
    if church:
        return f"{title} ({church})"
    return title


def prayer_citation(content: LocalizedDailyText) -> str:
    return str(content.metadata.get("prayer_citation") or "").strip()


def prayer_media_url(content: LocalizedDailyText) -> str:
    """Optional recording for a sung third text (hymn). Empty for prose."""
    return str(content.metadata.get("prayer_media_url") or "").strip()


def lectionary_lines(content: LocalizedDailyText) -> list[str]:
    return [zh for zh, _en in lectionary_entries(content)]


def lectionary_entries(content: LocalizedDailyText) -> list[tuple[str, str]]:
    """Return ``(zh_label, english_reference)`` pairs for lectionary readings."""
    entries: list[tuple[str, str]] = []
    if content.psalm:
        entries.append((localize_reference(content.psalm), content.psalm))
    for reading in content.readings:
        entries.append((localize_reference(reading), reading))
    return entries


def biblegateway_url(reference: str, *, version: str = "CUV") -> str:
    """Bible Gateway passage URL for the given English reference and version code."""
    cleaned = reference.strip().replace("–", "-").replace("—", "-")
    return (
        "https://www.biblegateway.com/passage/"
        f"?search={quote(cleaned)}&version={quote(version)}"
    )


def biblegateway_cuv_url(reference: str) -> str:
    """Bible Gateway link for Traditional Chinese Union Version (和合本)."""
    return biblegateway_url(reference, version="CUV")
