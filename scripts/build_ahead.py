"""Keep a buffer of dated pages built ahead of the Taiwan day.

Daily Publish runs late on GitHub some days. The home page and today.html
choose the Taiwan day when they are opened, so they need that day's page to
exist already. This command builds every day from the Taiwan day through
``days`` days after it that is not built yet, from the offline dataset and
verse cache. Days that already exist are left alone, so reruns change
nothing. It stops before the first day whose prayer is not chosen yet
(no ``third_text_id`` in the dataset), so a placeholder prayer is never
published ahead of its day.

Prints one line per day it built (YYYY-MM-DD) on stdout; build logs go to stderr so the workflow can render
that day's share card and Open Graph images.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

DEFAULT_DAYS = 21


def dataset_dir() -> Path:
    import daily_texts

    return Path(daily_texts.__file__).resolve().parent / "inputs" / "dataset"


def planned_days() -> dict[str, str]:
    """date -> third_text_id for every day in the dataset files."""
    out: dict[str, str] = {}
    for path in sorted(dataset_dir().glob("days_*.csv")):
        with path.open(encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                day = (row.get("date") or "").strip()
                if day:
                    out[day] = (row.get("third_text_id") or "").strip()
    return out


def days_to_build(site: Path, today: date, days: int) -> tuple[list[date], date | None]:
    plan = planned_days()
    todo: list[date] = []
    stopped: date | None = None
    for offset in range(days + 1):
        day = today + timedelta(days=offset)
        key = day.isoformat()
        if key not in plan or not plan[key]:
            stopped = day
            break
        if not (site / f"{key}.html").is_file() or not (site / "en" / f"{key}.html").is_file():
            todo.append(day)
    return todo, stopped


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", default="site")
    parser.add_argument("--days", type=int, default=DEFAULT_DAYS)
    parser.add_argument(
        "--date",
        default=None,
        help="Taiwan day YYYY-MM-DD (default: today in Asia/Taipei)",
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    site = Path(args.site)
    today = (
        date.fromisoformat(args.date)
        if args.date
        else datetime.now(ZoneInfo("Asia/Taipei")).date()
    )
    todo, stopped = days_to_build(site, today, max(args.days, 0))
    if stopped is not None:
        print(
            f"Buffer stops before {stopped.isoformat()}: no prayer chosen yet or not in the dataset.",
            file=sys.stderr,
        )
    if args.dry_run:
        for day in todo:
            print(day.isoformat())
        return 0

    from daily_texts.presentation.cli import main as cli_main

    for day in todo:
        key = day.isoformat()
        try:
            with contextlib.redirect_stdout(sys.stderr):
                cli_main(["fetch", "--date", key, "--expect-date", key, "--fail-on-skip"])
        except SystemExit as exc:
            if exc.code not in (0, None):
                print(
                    f"::warning::Could not build {key} ahead (exit {exc.code}).",
                    file=sys.stderr,
                )
                continue
        if (site / f"{key}.html").is_file():
            print(key)
        else:
            print(f"::warning::{key}.html was not written.", file=sys.stderr)
    # A missing future day does not fail today's publish; the next run retries.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
