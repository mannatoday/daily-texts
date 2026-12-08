from __future__ import annotations

from datetime import UTC, datetime

from daily_texts.watchdog import scheduled_expect_date


def test_on_time_cron_uses_that_utc_date() -> None:
    # 05:00 UTC is 13:00 Asia/Taipei on the same calendar date.
    now = datetime(2026, 12, 8, 5, 0, tzinfo=UTC)
    assert scheduled_expect_date(now) == "2026-12-08"


def test_late_run_after_taipei_midnight_keeps_the_cron_date() -> None:
    # Run 48106556415 started at 16:29 UTC on 2026-12-08, which is 00:29
    # Asia/Taipei on 2026-12-09. The homepage still correctly showed 12/08.
    now = datetime(2026, 12, 8, 16, 29, tzinfo=UTC)
    assert scheduled_expect_date(now) == "2026-12-08"
    midnight = datetime(2026, 12, 8, 16, 0, tzinfo=UTC)
    assert scheduled_expect_date(midnight) == "2026-12-08"


def test_delay_past_utc_midnight_still_belongs_to_the_previous_cron() -> None:
    now = datetime(2026, 12, 9, 2, 0, tzinfo=UTC)
    assert scheduled_expect_date(now) == "2026-12-08"


def test_next_cron_checks_the_new_utc_date() -> None:
    now = datetime(2026, 12, 9, 5, 0, tzinfo=UTC)
    assert scheduled_expect_date(now) == "2026-12-09"
