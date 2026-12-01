from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from datetime import date, datetime

from daily_texts.composition.container import build_container
from daily_texts.infrastructure.config import Settings
from daily_texts.presentation.scheduler import run_scheduler


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="daily-texts", description="Moravian Daily Texts pipeline")
    sub = parser.add_subparsers(dest="command", required=True)

    fetch = sub.add_parser("fetch", help="Fetch and localize today's (or a given) daily text")
    fetch.add_argument("--date", type=_parse_date, default=None, help="Target date YYYY-MM-DD")
    fetch.add_argument(
        "--expect-date",
        type=_parse_date,
        default=None,
        help="Skip (soft) when fetched page date does not match YYYY-MM-DD",
    )
    fetch.add_argument(
        "--fail-on-skip",
        action="store_true",
        help="Exit with status 1 when the run is skipped (useful in CI)",
    )
    fetch.add_argument("--force", action="store_true", help="Overwrite existing output")
    fetch.add_argument(
        "--formats",
        type=str,
        default=None,
        help="Comma-separated formats: markdown,html,text,json",
    )
    fetch.add_argument("-v", "--verbose", action="store_true")

    sched = sub.add_parser("run-scheduler", help="Run the daily cron scheduler")
    sched.add_argument("-v", "--verbose", action="store_true")

    backfill = sub.add_parser(
        "backfill",
        help="Populate the local verse cache for the whole dataset (one-time, online)",
    )
    backfill.add_argument(
        "--from", dest="start", type=_parse_date, default=None, help="Start date YYYY-MM-DD"
    )
    backfill.add_argument(
        "--to", dest="end", type=_parse_date, default=None, help="End date YYYY-MM-DD"
    )
    backfill.add_argument(
        "--days",
        type=str,
        default=None,
        help="Days CSV to read (default: the dataset provider's 2026 table)",
    )
    backfill.add_argument(
        "--delay",
        type=float,
        default=0.3,
        help="Seconds to wait between network lookups (avoid API.Bible rate limits)",
    )
    backfill.add_argument("-v", "--verbose", action="store_true")

    draft = sub.add_parser(
        "draft-en-prayers",
        help="Batch-draft English prayers into the review table (never run at publish time)",
    )
    draft.add_argument("--start", type=_parse_date, required=True, help="Start date YYYY-MM-DD")
    draft.add_argument("--end", type=_parse_date, required=True, help="End date YYYY-MM-DD")
    draft.add_argument("--days", type=str, default=None, help="Days CSV (default: the 2026 table)")
    draft.add_argument("--sources", type=str, default=None, help="sources.csv path")
    draft.add_argument("--pairings", type=str, default=None, help="Pairings CSV with match_keyword")
    draft.add_argument("--review", type=str, default=None, help="review_en.csv path")
    draft.add_argument("--cache", type=str, default=None, help="Verse cache JSON (KJV text)")
    draft.add_argument(
        "--redraft",
        action="store_true",
        help="Replace draft rows. Approved and rejected rows are kept either way.",
    )
    draft.add_argument("-v", "--verbose", action="store_true")

    args = parser.parse_args(argv)
    _configure_logging(verbose=args.verbose)

    if args.command == "fetch":
        asyncio.run(_cmd_fetch(args))
    elif args.command == "run-scheduler":
        run_scheduler(verbose=args.verbose)
    elif args.command == "backfill":
        asyncio.run(_cmd_backfill(args))
    elif args.command == "draft-en-prayers":
        asyncio.run(_cmd_draft_en_prayers(args))
    else:
        parser.error(f"Unknown command: {args.command}")


async def _cmd_fetch(args: argparse.Namespace) -> None:
    settings = Settings()
    if args.formats:
        settings.formats = [f.strip() for f in args.formats.split(",") if f.strip()]  # type: ignore[assignment]

    container = build_container(settings)
    try:
        result = await container.use_case.run(
            args.date,
            force=args.force,
            expect_date=args.expect_date,
        )
        _save_verse_cache(container.bible)
    finally:
        await container.aclose()

    if result.skipped:
        logging.getLogger(__name__).warning("Skipped: %s", result.skip_reason)
        print(result.skip_reason)
        if args.fail_on_skip:
            raise SystemExit(1)
        return

    out_dir = settings.output_dir / result.raw.date.isoformat()
    print(f"Fetched {result.raw.date_display}")
    print(f"Wrote {len(result.outputs)} file(s) to {out_dir}")
    for item in result.outputs:
        print(f"  - {item.filename}")


async def _cmd_backfill(args: argparse.Namespace) -> None:
    from pathlib import Path

    from daily_texts.application.use_cases.backfill_cache import backfill_verse_cache
    from daily_texts.infrastructure.providers.dataset import _DAYS_CSV

    settings = Settings()
    # Backfill must reach the network to fill the cache, regardless of env.
    settings.bible_offline = False
    days_csv = Path(args.days) if args.days else _DAYS_CSV
    container = build_container(settings)
    try:
        blanks = await backfill_verse_cache(
            container.bible,
            days_csv,
            start=args.start,
            end=args.end,
            delay_seconds=args.delay,
        )
    finally:
        await container.aclose()

    print(f"Verse cache written to {settings.verse_cache_path}")
    if blanks:
        print(f"WARNING: {len(blanks)} reference(s) still have no NIV text:")
        for day, role, reference in blanks:
            print(f"  - {day} {role} {reference}")
    else:
        print("All references have NIV text.")


async def _cmd_draft_en_prayers(args: argparse.Namespace) -> None:
    from pathlib import Path

    from daily_texts.application.use_cases.draft_en_prayers import (
        DEFAULT_CACHE,
        DEFAULT_DAYS,
        DEFAULT_PAIRINGS,
        DEFAULT_REVIEW,
        DEFAULT_SOURCES,
        draft_en_prayers,
    )

    report = await draft_en_prayers(
        start=args.start,
        end=args.end,
        days_path=Path(args.days) if args.days else DEFAULT_DAYS,
        sources_path=Path(args.sources) if args.sources else DEFAULT_SOURCES,
        pairings_path=Path(args.pairings) if args.pairings else DEFAULT_PAIRINGS,
        review_path=Path(args.review) if args.review else DEFAULT_REVIEW,
        cache_path=Path(args.cache) if args.cache else DEFAULT_CACHE,
        redraft=args.redraft,
    )
    print(f"Wrote {len(report.written)} row(s): {', '.join(report.written) or '(none)'}")
    if report.skipped:
        print(f"Kept {len(report.skipped)} row(s) already reviewed or drafted.")
    if report.failed:
        print(f"WARNING: {len(report.failed)} day(s) were not drafted:")
        for day, error in report.failed:
            print(f"  - {day}: {error}")
        raise SystemExit(1)


def _save_verse_cache(bible: object) -> None:
    save = getattr(bible, "save", None)
    if callable(save):
        save()


def _parse_date(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()


def _configure_logging(*, verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
    )


if __name__ == "__main__":
    main()
