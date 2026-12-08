"""Date the Daily Watchdog should verify.

The cron in `.github/workflows/daily-watchdog.yml` is 05:00 UTC, which is
13:00 Asia/Taipei on that same UTC date, after Daily Publish's 19:00, 21:00,
and 23:00 UTC windows. GitHub may start the job many hours late. After
16:00 UTC, Taipei is already the next calendar day. The date this module
returns is the UTC date of that 05:00 cron, so a late start still checks the
page Daily Publish should have produced by 13:00 Taipei.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

# Matches `cron: "0 5 * * *"` in daily-watchdog.yml.
WATCHDOG_HOUR_UTC = 5


def scheduled_expect_date(now: datetime, *, hour_utc: int = WATCHDOG_HOUR_UTC) -> str:
    """UTC calendar date of the watchdog cron this run belongs to."""
    if now.tzinfo is None:
        moment = now.replace(tzinfo=UTC)
    else:
        moment = now.astimezone(UTC)
    if moment.hour < hour_utc:
        day = (moment - timedelta(days=1)).date()
    else:
        day = moment.date()
    return day.isoformat()
