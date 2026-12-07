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

    roll = sub.add_parser(
        "roll-front",
        help="Point index and today at the Taipei date without refetching verses",
    )
    roll.add_argument(
        "--date",
        type=_parse_date,
        default=None,
        help="Taipei date YYYY-MM-DD (default: today in Asia/Taipei)",
    )
    roll.add_argument("--site", type=str, default=None, help="Site directory (default: SITE_DIR)")
    roll.add_argument("-v", "--verbose", action="store_true")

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

    images = sub.add_parser(
        "images",
        help="Render the 1080×1350 share card and per-day Open Graph images",
    )
    images.add_argument("--date", type=_parse_date, default=None, help="One day YYYY-MM-DD")
    images.add_argument("--all", action="store_true", help="Every dated page already in the site")
    images.add_argument("--site", type=str, default=None, help="Site directory (default: SITE_DIR)")
    images.add_argument(
        "--compare",
        type=str,
        default=None,
        help="Write a browser-vs-server comparison of --date into this directory",
    )
    images.add_argument("-v", "--verbose", action="store_true")

    facebook = sub.add_parser(
        "facebook",
        help="Schedule Page cards. Publishing stays off unless FB_AUTOPOST_ENABLED=true",
    )
    facebook.add_argument(
        "--dry-run",
        action="store_true",
        help="Check the Page token, write the card and caption, and do not publish.",
    )
    facebook.add_argument(
        "--plan-only",
        action="store_true",
        help="Decide which days need a post and write plan.json. Do not render.",
    )
    facebook.add_argument("--ahead", type=int, default=3, help="How many 06:00 mornings to cover")
    facebook.add_argument(
        "--date",
        type=_parse_date,
        default=None,
        help="Day to publish now, YYYY-MM-DD. Requires --publish-now.",
    )
    facebook.add_argument(
        "--publish-now",
        action="store_true",
        help="Publish --date immediately. Does not set scheduled_publish_time.",
    )
    facebook.add_argument("--site", type=str, default=None)
    facebook.add_argument("--state", type=str, default=None, help="Schedule state JSON")
    facebook.add_argument("--artifact-dir", type=str, default=None)
    facebook.add_argument("-v", "--verbose", action="store_true")

    args = parser.parse_args(argv)
    _configure_logging(verbose=args.verbose)

    if args.command == "fetch":
        asyncio.run(_cmd_fetch(args))
    elif args.command == "roll-front":
        _cmd_roll_front(args)
    elif args.command == "run-scheduler":
        run_scheduler(verbose=args.verbose)
    elif args.command == "backfill":
        asyncio.run(_cmd_backfill(args))
    elif args.command == "draft-en-prayers":
        asyncio.run(_cmd_draft_en_prayers(args))
    elif args.command == "images":
        _cmd_images(args)
    elif args.command == "facebook":
        _cmd_facebook(args)
    else:
        parser.error(f"Unknown command: {args.command}")


def _cmd_roll_front(args: argparse.Namespace) -> None:
    from pathlib import Path

    from daily_texts.infrastructure.publishers.static_site import StaticSitePublisher

    settings = Settings()
    site = Path(args.site) if args.site else settings.site_dir
    publisher = StaticSitePublisher(site, earliest_date=settings.site_earliest_date)
    shown = publisher.roll_front(today=args.date)
    if shown is None:
        raise SystemExit("No day pages to feature")
    print(f"Front pages now show {shown.isoformat()}")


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


def _cmd_images(args: argparse.Namespace) -> None:
    from pathlib import Path

    from daily_texts.infrastructure.images.job import (
        compare_with_browser,
        render_all_published,
        render_days,
    )

    site = Path(args.site) if args.site else Settings().site_dir
    if args.all:
        days = render_all_published(site)
        print(f"Rendered {len(days)} published day(s) into {site}")
    elif args.date is not None:
        render_days(site, [args.date])
        print(f"Rendered {args.date.isoformat()} into {site}")
    else:
        raise SystemExit("Pass --date YYYY-MM-DD or --all")
    if args.compare:
        if args.date is None:
            raise SystemExit("--compare needs --date")
        report = compare_with_browser(site, args.date, Path(args.compare))
        for key, value in report.items():
            print(f"{key}: {value}")


def _cmd_facebook(args: argparse.Namespace) -> None:
    import json
    import os
    from pathlib import Path

    from daily_texts.infrastructure.images.facebook import GraphError, format_token_check
    from daily_texts.infrastructure.images.job import publish_facebook_now, run_facebook

    if args.publish_now and args.date is None:
        print("::error::--publish-now requires --date YYYY-MM-DD")
        raise SystemExit(1)
    if args.date is not None and not args.publish_now:
        print("::error::--date is only used with --publish-now")
        raise SystemExit(1)

    if not args.dry_run and os.environ.get("FB_AUTOPOST_ENABLED") != "true":
        message = (
            "Refusing to publish to Facebook. "
            "Set the repository variable FB_AUTOPOST_ENABLED to true. "
            "A dry run still checks the Page token with GET /me and does not publish."
        )
        print(f"::error::{message}")
        raise SystemExit(1)

    site = Path(args.site) if args.site else Settings().site_dir
    state = Path(args.state) if args.state else Path("data/fb_schedule.json")
    artifact = Path(args.artifact_dir) if args.artifact_dir else Path("output/facebook")
    page_id = os.environ.get("FB_PAGE_ID", "")
    token = os.environ.get("FB_PAGE_TOKEN", "")
    try:
        if args.publish_now:
            rows = publish_facebook_now(
                site_dir=site,
                artifact_dir=artifact,
                day=args.date,
                dry_run=args.dry_run,
                page_id=page_id,
                token=token,
            )
        else:
            rows = run_facebook(
                site_dir=site,
                state_path=state,
                artifact_dir=artifact,
                ahead=args.ahead,
                dry_run=args.dry_run,
                page_id=page_id,
                token=token,
                plan_only=args.plan_only,
            )
    except GraphError as exc:
        print(f"::error::{exc}")
        raise SystemExit(1) from exc

    render = bool(rows) and (
        args.dry_run or any(row["action"] in {"schedule", "publish"} for row in rows)
    )
    for row in rows:
        when = row.get("scheduled_publish_time")
        when_bit = f" at {when}" if when else ""
        posted = f" post_id={row['post_id']}" if row.get("post_id") else ""
        print(f"{row['date']} {row['action']}{when_bit}{posted}")
    if not rows:
        print("No 06:00 Asia/Taipei slot is still inside the scheduling window.")
    plan_path = artifact / "plan.json"
    if plan_path.is_file():
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
        token_summary = plan.get("token") or {}
        if token_summary:
            print(format_token_check(token_summary))
    print(f"render={str(render).lower()}")
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as handle:
            handle.write(f"render={str(render).lower()}\n")
    print(f"Wrote {artifact / 'plan.json'}")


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
