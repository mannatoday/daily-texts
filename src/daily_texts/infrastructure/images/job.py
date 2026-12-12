"""Build per-day images and run the Facebook schedule."""

from __future__ import annotations

import asyncio
import json
from datetime import date, datetime
from pathlib import Path

from daily_texts.infrastructure.images.encode import encode_jpeg
from daily_texts.infrastructure.images.facebook import (
    DEFAULT_AHEAD,
    PageGraph,
    PlannedPost,
    candidate_days,
    caption_for,
    load_state,
    matching_post_id,
    plan_posts,
    resolve_page_id,
    save_state,
    scheduled_at,
    taipei_now,
)
from daily_texts.infrastructure.images.paths import (
    CARD_HEIGHT,
    CARD_WIDTH,
    OG_HEIGHT,
    OG_WIDTH,
    apply_og_tags,
    canonical_day,
    card_path,
    listed_days,
    og_image_path,
    og_image_url,
    page_path,
    read_payload_file,
)
from daily_texts.infrastructure.images.render import CardRenderer

_COMPARE_JS_GAP = 16


def render_published_day(renderer: CardRenderer, site_dir: Path, day: date) -> dict[str, Path]:
    """Write the Chinese share card and both language OG images for one published day."""
    written: dict[str, Path] = {}
    zh = page_path(site_dir, day, "zh")
    en = page_path(site_dir, day, "en")
    if not zh.is_file():
        raise FileNotFoundError(f"missing {zh}")
    card_png, _meta = renderer.render(zh, width=CARD_WIDTH, height=CARD_HEIGHT)
    card_dest = card_path(site_dir, day)
    _write_bytes(card_dest, encode_jpeg(card_png))
    written["card"] = card_dest

    og_png, _og_meta = renderer.render(zh, width=OG_WIDTH, height=OG_HEIGHT)
    og_dest = og_image_path(site_dir, day, "zh")
    _write_bytes(og_dest, encode_jpeg(og_png))
    written["og"] = og_dest
    apply_og_tags(zh, og_image_url(day, "zh"))
    _sync_today(site_dir, day, "zh")

    if en.is_file():
        en_png, _en_meta = renderer.render(en, width=OG_WIDTH, height=OG_HEIGHT)
        en_dest = og_image_path(site_dir, day, "en")
        _write_bytes(en_dest, encode_jpeg(en_png))
        written["og_en"] = en_dest
        apply_og_tags(en, og_image_url(day, "en"))
        _sync_today(site_dir, day, "en")
    return written


def render_days(site_dir: Path, days: list[date]) -> list[date]:
    if not days:
        return []
    with CardRenderer() as renderer:
        for day in days:
            render_published_day(renderer, site_dir, day)
    _refresh_service_worker(site_dir)
    return days


def render_all_published(site_dir: Path) -> list[date]:
    return render_days(site_dir, listed_days(site_dir))


def compare_with_browser(site_dir: Path, day: date, dest: Path) -> dict[str, str]:
    """Write the browser card, the server card, and a side-by-side image."""
    import io

    from PIL import Image, ImageChops

    html = page_path(site_dir, day, "zh")
    dest.mkdir(parents=True, exist_ok=True)
    with CardRenderer() as renderer:
        browser = renderer.render_browser_card(html)
        server, meta = renderer.render(html, width=CARD_WIDTH, height=CARD_HEIGHT)
    browser_path = dest / f"{day.isoformat()}-browser.png"
    server_path = dest / f"{day.isoformat()}-server.png"
    side_path = dest / f"{day.isoformat()}-compare.png"
    _write_bytes(browser_path, browser)
    _write_bytes(server_path, server)
    left = Image.open(io.BytesIO(browser)).convert("RGB")
    right = Image.open(io.BytesIO(server)).convert("RGB")
    if left.size != right.size:
        raise RuntimeError(f"browser card is {left.size}, server card is {right.size}")
    diff = ImageChops.difference(left, right)
    changed = 0
    total = left.size[0] * left.size[1]
    for pixel in diff.getdata():
        if pixel[0] > 12 or pixel[1] > 12 or pixel[2] > 12:
            changed += 1
    canvas = Image.new("RGB", (left.width * 2 + _COMPARE_JS_GAP, left.height), (255, 255, 255))
    canvas.paste(left, (0, 0))
    canvas.paste(right, (left.width + _COMPARE_JS_GAP, 0))
    canvas.save(side_path, format="PNG", optimize=True)
    ratio = changed / total if total else 1
    return {
        "browser": str(browser_path),
        "server": str(server_path),
        "compare": str(side_path),
        "different_pixels": str(changed),
        "difference_ratio": f"{ratio:.6f}",
        "version": str(meta.get("code") or ""),
        "excerpted": str(bool(meta.get("excerpted"))),
    }


def materialize_page(day: date, dest: Path) -> Path:
    """Build one dated page from the offline dataset into `dest`, not the live site."""
    from daily_texts.composition.container import build_container
    from daily_texts.infrastructure.config import Settings

    dest = dest.resolve()
    live = Path("site").resolve()
    if dest == live or live in dest.parents or dest in live.parents:
        raise RuntimeError("refusing to write an unpublished day into the live site directory")
    settings = Settings()
    settings.site_dir = dest
    settings.output_dir = dest / "output"
    settings.bible_offline = True
    settings.publishers = ["static_site"]
    settings.formats = ["html"]
    settings.include_source_link = False
    settings.provider = "dataset"

    async def _run() -> None:
        container = build_container(settings)
        try:
            result = await container.use_case.run(day, force=True)
        finally:
            await container.aclose()
        if result.skipped:
            raise RuntimeError(result.skip_reason or f"could not build {day.isoformat()}")

    asyncio.run(_run())
    page = dest / f"{day.isoformat()}.html"
    if not page.is_file():
        raise FileNotFoundError(f"dataset build did not write {page.name}")
    return page


def _page_for_schedule(site_dir: Path, day: date, scratch: Path) -> Path:
    live = page_path(site_dir, day, "zh")
    if live.is_file():
        return live
    return materialize_page(day, scratch / day.isoformat())


def publish_facebook_now(
    *,
    site_dir: Path,
    artifact_dir: Path,
    day: date,
    dry_run: bool = True,
    page_id: str = "",
    token: str = "",
    graph: PageGraph | None = None,
    png_loader=None,
) -> list[dict]:
    """Publish one day's card immediately. No scheduled_publish_time.

    A dry run checks the token and writes the card and caption, and does not
    list or publish. A real run looks at scheduled posts, published posts,
    and the feed fallback, and skips when that date is already there.
    """
    client = graph
    owns = False
    if client is None:
        client = PageGraph(resolve_page_id(page_id), token)
        owns = True
    try:
        token_check = client.check_token()
        existing = ""
        if not dry_run:
            existing = matching_post_id(client.list_messages(), day)
        artifact_dir.mkdir(parents=True, exist_ok=True)
        if existing:
            print(
                f"Skip {day.isoformat()}: Facebook already has this day "
                f"(post {existing})."
            )
            summary = [{"date": day.isoformat(), "action": "skip-remote", "post_id": existing}]
            _write_plan(artifact_dir, summary, render=False, token_check=token_check)
            return summary
        page = _page_for_schedule(site_dir, day, artifact_dir / "scratch")
        caption = caption_for(read_payload_file(page))
        _write_text(artifact_dir / f"{day.isoformat()}-caption.txt", caption)
        if png_loader is None:
            with CardRenderer() as renderer:
                png, _meta = renderer.render(page, width=CARD_WIDTH, height=CARD_HEIGHT)
            image = encode_jpeg(png)
        else:
            image = png_loader(page)
        _write_bytes(artifact_dir / f"{day.isoformat()}.jpg", image)
        if dry_run:
            summary = [{"date": day.isoformat(), "action": "publish", "post_id": ""}]
            _write_plan(artifact_dir, summary, render=True, token_check=token_check)
            return summary
        body = client.publish_photo(image, caption)
        post_id = str(body.get("post_id") or body.get("id") or "")
        print(f"Published {day.isoformat()} now (post {post_id}).")
        summary = [{"date": day.isoformat(), "action": "published", "post_id": post_id}]
        _write_plan(artifact_dir, summary, render=True, token_check=token_check)
        return summary
    finally:
        if owns:
            client.close()


def run_facebook(
    *,
    site_dir: Path,
    state_path: Path,
    artifact_dir: Path,
    ahead: int = DEFAULT_AHEAD,
    dry_run: bool = True,
    now: datetime | None = None,
    page_id: str = "",
    token: str = "",
    plan_only: bool = False,
    graph: PageGraph | None = None,
) -> list[dict]:
    """Plan, and unless plan_only, render cards. Post only when dry_run is false.

    A dry run still calls GET /me and, when Facebook allows it, debug_token.
    Those calls do not publish.
    """
    current = taipei_now(now)
    today = current.date()
    days = candidate_days(today, ahead, current)
    state = load_state(state_path)
    remote: list[tuple[str, str]] = []
    existing: dict[str, bool] = {}
    client = graph
    owns = False
    if client is None:
        client = PageGraph(resolve_page_id(page_id), token)
        owns = True
    token_check: dict = {}
    try:
        token_check = client.check_token()
        if not dry_run:
            remote = client.list_messages()
            posts = state.get("posts") or {}
            for day in days:
                entry = posts.get(day.isoformat()) if isinstance(posts, dict) else None
                post_id = str(entry.get("post_id") or "") if isinstance(entry, dict) else ""
                if post_id:
                    existing[day.isoformat()] = client.post_exists(post_id)
        planned = plan_posts(days, state, remote, current, existing=existing or None)
        if not dry_run:
            _adopt_remote(state, planned)
            save_state(state_path, state)
        artifact_dir.mkdir(parents=True, exist_ok=True)
        summary = [_plan_row(item) for item in planned]
        will_render = _needs_render(summary, dry_run)
        if plan_only or not will_render:
            _write_plan(artifact_dir, summary, render=will_render, token_check=token_check)
            return summary

        scratch = artifact_dir / "scratch"
        with CardRenderer() as renderer:
            for item in planned:
                page = _page_for_schedule(site_dir, item.day, scratch)
                payload = read_payload_file(page)
                caption = caption_for(payload)
                _write_text(artifact_dir / f"{item.day.isoformat()}-caption.txt", caption)
                if item.action != "schedule" and not dry_run:
                    continue
                png, _meta = renderer.render(page, width=CARD_WIDTH, height=CARD_HEIGHT)
                image = encode_jpeg(png)
                _write_bytes(artifact_dir / f"{item.day.isoformat()}.jpg", image)
                if dry_run or item.action != "schedule":
                    continue
                when = scheduled_at(item.day, current)
                if when is None:
                    continue
                body = client.schedule_photo(image, caption, when)
                state.setdefault("posts", {})[item.day.isoformat()] = {
                    "post_id": str(body.get("post_id") or body.get("id") or ""),
                    "photo_id": str(body.get("id") or ""),
                    "scheduled_publish_time": when.isoformat(),
                }
                save_state(state_path, state)
                for row in summary:
                    if row["date"] == item.day.isoformat():
                        row["action"] = "scheduled"
                        row["post_id"] = state["posts"][item.day.isoformat()]["post_id"]
        _write_plan(artifact_dir, summary, render=True, token_check=token_check)
        return summary
    finally:
        if owns:
            client.close()


def _needs_render(summary: list[dict], dry_run: bool) -> bool:
    if not summary:
        return False
    if dry_run:
        return True
    return any(row["action"] == "schedule" for row in summary)


def _adopt_remote(state: dict, planned: list[PlannedPost]) -> None:
    posts = state.setdefault("posts", {})
    for item in planned:
        if item.action == "skip-remote" and item.post_id:
            posts[item.day.isoformat()] = {
                "post_id": item.post_id,
                "photo_id": "",
                "scheduled_publish_time": item.when.isoformat(),
            }
        if item.action == "schedule":
            posts.pop(item.day.isoformat(), None)


def _plan_row(item: PlannedPost) -> dict:
    return {
        "date": item.day.isoformat(),
        "action": item.action,
        "scheduled_publish_time": item.when.isoformat(),
        "post_id": item.post_id,
    }


def _write_plan(
    dest: Path,
    summary: list[dict],
    *,
    render: bool,
    token_check: dict | None = None,
) -> None:
    payload = {"render": render, "posts": summary, "token": token_check or {}}
    _write_text(dest / "plan.json", json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def _sync_today(site_dir: Path, day: date, lang: str) -> None:
    path = site_dir / "en" / "today.html" if lang == "en" else site_dir / "today.html"
    if not path.is_file():
        return
    html = path.read_text(encoding="utf-8")
    if canonical_day(html) != day:
        return
    apply_og_tags(path, og_image_url(day, lang))


def _refresh_service_worker(site_dir: Path) -> None:
    from daily_texts.infrastructure.publishers.static_site import StaticSitePublisher

    today = datetime.now(taipei_zone()).date()
    StaticSitePublisher(site_dir)._write_service_worker(today)


def taipei_zone():
    from daily_texts.infrastructure.images.facebook import TAIPEI

    return TAIPEI


def _write_bytes(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
