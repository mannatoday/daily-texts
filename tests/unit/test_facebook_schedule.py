from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx

from daily_texts.infrastructure.images.facebook import (
    DEFAULT_PAGE_ID,
    HASHTAG,
    LOSUNGEN_CREDIT,
    GraphError,
    PageGraph,
    candidate_days,
    caption_for,
    format_token_check,
    inspect_debug_data,
    load_state,
    message_has_day,
    plan_posts,
    redact_token,
    resolve_page_id,
    scheduled_at,
)
from daily_texts.infrastructure.images.job import publish_facebook_now, run_facebook
from daily_texts.infrastructure.images.paths import rewrite_og_tags

TAIPEI = ZoneInfo("Asia/Taipei")


def _payload() -> dict:
    return {
        "date": "2026-12-08",
        "date_title_zh": "2026 年 12 月 8 日（星期二）",
        "versions": [{"code": "CUV", "label": "和合本"}, {"code": "RCUV", "label": "和合本修訂版"}],
        "ot": {
            "reference": "Psalm 96:2",
            "reference_zh": "詩篇 96:2",
            "translations": {
                "CUV": "要向耶和華歌唱，稱頌他的名！天天傳揚他的救恩！",
                "RCUV": "修訂版舊約",
            },
        },
        "nt": {
            "reference": "Romans 12:1",
            "reference_zh": "羅馬書 12:1",
            "translations": {"CUV": "UNIQUE_VERSE_TEXT_NT", "RCUV": "修訂版新約"},
        },
        "prayer": "UNIQUE_PRAYER_TEXT",
    }


def test_caption_quotes_the_ot_watchword_only() -> None:
    text = caption_for(_payload())
    assert text == (
        "12/8（二）摩拉維亞每日箴言\n"
        "\n"
        "「要向耶和華歌唱，稱頌他的名！天天傳揚他的救恩！」\n"
        "—— 詩篇 96:2\n"
        "\n"
        "📖 今日完整經文、讀經進度與禱告：\n"
        "https://mannatoday.github.io/daily-texts/2026-12-08.html"
        "?utm_source=facebook&utm_medium=social&utm_campaign=daily_post\n"
        "\n"
        "📲 加到手機主畫面，每天早上一點就打開：\n"
        "https://mannatoday.github.io/daily-texts/install.html"
        "?utm_source=facebook&utm_medium=social&utm_campaign=daily_post_install\n"
        "\n"
        f"和合本｜{LOSUNGEN_CREDIT}\n"
        "https://www.herrnhuter.de\n"
        "Weitere Informationen finden Sie hier: https://www.losungen.de\n"
        f"{HASHTAG}\n"
    )
    assert "今天的舊約與新約箴言" not in text
    assert "羅馬書" not in text
    assert "UNIQUE_VERSE_TEXT_NT" not in text
    assert "UNIQUE_PRAYER_TEXT" not in text
    assert "修訂版" not in text
    assert text.count("#") == 1


def test_long_ot_stops_at_the_first_sentence() -> None:
    payload = _payload()
    sentence = "甲" * 20 + "。"
    payload["ot"]["translations"]["CUV"] = sentence + ("乙" * 50) + "。"
    text = caption_for(payload)
    assert f"「{sentence}」" in text
    assert "乙" not in text


def test_long_ot_without_a_stop_is_not_cut_mid_sentence() -> None:
    verse = "丙" * 80
    payload = _payload()
    payload["ot"]["translations"]["CUV"] = verse
    assert f"「{verse}」" in caption_for(payload)


def test_caption_keeps_the_space_before_shen() -> None:
    payload = _payload()
    payload["date"] = "2026-12-10"
    payload["ot"]["reference_zh"] = "詩篇 66:16"
    payload["ot"]["translations"]["CUV"] = "凡敬畏 神的人，你們都來聽！我要述說他為我所行的事。"
    text = caption_for(payload)
    assert text.splitlines()[0] == "12/10（四）摩拉維亞每日箴言"
    assert "「凡敬畏 神的人，你們都來聽！我要述說他為我所行的事。」" in text


def test_schedule_window_skips_a_morning_that_already_passed() -> None:
    early = datetime(2026, 12, 7, 3, 0, tzinfo=TAIPEI)
    days = candidate_days(early.date(), 3, early)
    assert [day.isoformat() for day in days] == ["2026-12-07", "2026-12-08", "2026-12-09"]
    assert scheduled_at(days[0], early) == datetime(2026, 12, 7, 6, 0, tzinfo=TAIPEI)

    late = datetime(2026, 12, 7, 10, 0, tzinfo=TAIPEI)
    later = candidate_days(late.date(), 3, late)
    assert [day.isoformat() for day in later] == ["2026-12-08", "2026-12-09", "2026-12-10"]
    almost = datetime(2026, 12, 7, 5, 50, tzinfo=TAIPEI)
    assert scheduled_at(almost.date(), almost) is None


def test_plan_skips_state_and_remote_captions() -> None:
    now = datetime(2026, 12, 7, 3, 0, tzinfo=TAIPEI)
    days = candidate_days(now.date(), 3, now)
    state = {"posts": {"2026-12-07": {"post_id": "111_222"}}}
    remote = [("333_444", "see https://mannatoday.github.io/daily-texts/2026-12-08.html?utm_source=facebook")]
    planned = plan_posts(days, state, remote, now)
    actions = {item.day.isoformat(): item.action for item in planned}
    assert actions == {
        "2026-12-07": "skip-state",
        "2026-12-08": "skip-remote",
        "2026-12-09": "schedule",
    }
    assert message_has_day(remote[0][1], days[1])


def test_deleted_state_post_can_be_scheduled_again() -> None:
    now = datetime(2026, 12, 7, 3, 0, tzinfo=TAIPEI)
    days = candidate_days(now.date(), 1, now)
    state = {"posts": {"2026-12-07": {"post_id": "111_222"}}}
    planned = plan_posts(days, state, [], now, existing={"2026-12-07": False})
    assert planned[0].action == "schedule"


def test_expired_token_fails_with_a_clear_message() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            400,
            json={
                "error": {
                    "message": "Error validating access token: session has expired",
                    "type": "OAuthException",
                    "code": 190,
                }
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    graph = PageGraph("123", "secret-token", client=client)
    try:
        graph.check_token()
    except GraphError as exc:
        assert exc.token
        assert "FB_PAGE_TOKEN" in str(exc)
        assert "secret-token" not in str(exc)
        assert "expired" in str(exc)
    else:
        raise AssertionError("expected GraphError")
    finally:
        graph.close()
    assert "secret-token" not in redact_token("access_token=secret-token&a=1", "secret-token")


def test_schedule_posts_once_and_skips_the_next_run(tmp_path: Path) -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        calls.append(f"{request.method} {path}")
        if path.endswith("/me"):
            return httpx.Response(200, json={"id": "999", "name": "Daily Texts"})
        if path.endswith("/scheduled_posts") or path.endswith("/published_posts"):
            return httpx.Response(200, json={"data": []})
        if path.endswith("/photos") and request.method == "POST":
            body = request.read().decode("utf-8", errors="replace")
            assert "published" in body
            assert "UNIQUE_VERSE_TEXT_OT" not in body
            assert "secret-token" not in body or "access_token" in body
            return httpx.Response(200, json={"id": "555", "post_id": "999_555"})
        if path.endswith("/999_555"):
            return httpx.Response(200, json={"id": "999_555", "message": "2026-12-08.html"})
        return httpx.Response(404, json={"error": {"message": "no", "code": 100}})

    page = tmp_path / "site" / "2026-12-08.html"
    page.parent.mkdir()
    # The schedule test below does not render; this file is unused until a live run.
    page.write_text("<html></html>", encoding="utf-8")
    state_path = tmp_path / "fb_schedule.json"
    now = datetime(2026, 12, 8, 1, 0, tzinfo=TAIPEI)
    client = httpx.Client(transport=httpx.MockTransport(handler))
    graph = PageGraph("999", "secret-token", client=client)
    try:
        rows = run_facebook(
            site_dir=tmp_path / "site",
            state_path=state_path,
            artifact_dir=tmp_path / "out",
            ahead=1,
            dry_run=False,
            now=now,
            page_id="999",
            token="secret-token",
            plan_only=True,
            graph=graph,
        )
    finally:
        graph.close()
    assert rows[0]["action"] == "schedule"
    assert rows[0]["date"] == "2026-12-08"
    saved = load_state(state_path)
    assert saved["posts"] == {} or "2026-12-08" not in saved["posts"]
    assert any(call.endswith("/me") for call in calls)
    assert not any(call.endswith("/photos") for call in calls)


def test_schedule_photo_is_unpublished() -> None:
    seen: dict[str, bytes] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = request.read()
        return httpx.Response(200, json={"id": "555", "post_id": "999_555"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    graph = PageGraph("999", "secret-token", client=client)
    when = datetime(2026, 12, 8, 6, 0, tzinfo=TAIPEI)
    try:
        body = graph.schedule_photo(b"\x89PNG\r\n", "詩篇 96:2\n今天的舊約與新約箴言。", when)
    finally:
        graph.close()
    assert body["post_id"] == "999_555"
    raw = seen["body"]
    assert b'name="published"' in raw
    assert b"false" in raw
    assert b'filename="daily-text.jpg"' in raw
    assert b"image/jpeg" in raw
    assert b'name="scheduled_publish_time"' in raw
    assert str(int(when.timestamp())).encode() in raw
    assert b"temporary" not in raw
    utc = when.astimezone(ZoneInfo("UTC"))
    assert (utc.hour, utc.minute) == (22, 0)
    assert utc.day == 7


def _token_handler(page_id: str = DEFAULT_PAGE_ID, debug: dict | None = None):
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(f"{request.method} {request.url.path}")
        if request.url.path.endswith("/me"):
            return httpx.Response(200, json={"id": page_id, "name": "Daily Texts"})
        if request.url.path.endswith("/debug_token"):
            if debug is None:
                return httpx.Response(
                    400,
                    json={"error": {"message": "app token required", "code": 100}},
                )
            return httpx.Response(200, json={"data": debug})
        if request.method == "POST":
            return httpx.Response(500, json={"error": {"message": "posted", "code": 1}})
        return httpx.Response(200, json={"data": []})

    return calls, handler


def test_unset_page_id_uses_the_known_page() -> None:
    assert resolve_page_id("") == DEFAULT_PAGE_ID
    assert resolve_page_id(None) == "61597144709713"
    assert resolve_page_id(" 42 ") == "42"
    graph = PageGraph("", "token")
    assert graph.page_id == DEFAULT_PAGE_ID
    graph.close()


def test_debug_token_expiry_and_never_expires() -> None:
    now = datetime(2026, 12, 7, 3, 0, tzinfo=TAIPEI)
    open_ended = inspect_debug_data(
        {
            "is_valid": True,
            "expires_at": 0,
            "data_access_expires_at": 0,
            "scopes": ["pages_manage_posts", "pages_read_engagement"],
        },
        now=now,
    )
    assert open_ended["expires_label"] == "does not expire"
    expired = int(datetime(2026, 1, 1, tzinfo=TAIPEI).timestamp())
    try:
        inspect_debug_data({"is_valid": True, "expires_at": expired}, now=now)
    except GraphError as exc:
        assert exc.token
        assert "FB_PAGE_TOKEN" in str(exc)
    else:
        raise AssertionError("expected an expired token to fail")


def test_dry_run_checks_the_token_and_does_not_post(tmp_path: Path) -> None:
    calls, handler = _token_handler(
        debug={
            "is_valid": True,
            "expires_at": 0,
            "data_access_expires_at": 0,
            "scopes": ["pages_manage_posts", "pages_read_engagement"],
        }
    )
    client = httpx.Client(transport=httpx.MockTransport(handler))
    graph = PageGraph("", "secret-token", client=client)
    now = datetime(2026, 12, 8, 1, 0, tzinfo=TAIPEI)
    try:
        rows = run_facebook(
            site_dir=tmp_path / "site",
            state_path=tmp_path / "fb_schedule.json",
            artifact_dir=tmp_path / "out",
            ahead=1,
            dry_run=True,
            now=now,
            plan_only=True,
            graph=graph,
        )
    finally:
        graph.close()
    assert rows[0]["action"] == "schedule"
    assert any(call.endswith("/me") for call in calls)
    assert any(call.endswith("/debug_token") for call in calls)
    assert not any(call.endswith("/photos") for call in calls)
    plan = json.loads((tmp_path / "out" / "plan.json").read_text(encoding="utf-8"))
    assert plan["render"] is True
    assert plan["token"]["id"] == DEFAULT_PAGE_ID
    assert plan["token"]["expires_label"] == "does not expire"
    line = format_token_check(plan["token"])
    assert "Daily Texts" in line
    assert "secret-token" not in line
    assert "does not expire" in line


def _day_page(path: Path, day: str = "2026-12-08") -> None:
    payload = {
        "date": day,
        "versions": [{"code": "CUV", "label": "和合本"}],
        "ot": {
            "reference_zh": "詩篇 96:2",
            "translations": {"CUV": "要向耶和華歌唱，稱頌他的名！"},
        },
        "nt": {
            "reference_zh": "羅馬書 12:1",
            "translations": {"CUV": "新約不要出現"},
        },
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(payload, ensure_ascii=False)
    path.write_text(
        f'<script type="application/json" id="day-data">{body}</script>',
        encoding="utf-8",
    )


def _graph(handler, page_id: str = "999") -> PageGraph:
    client = httpx.Client(transport=httpx.MockTransport(handler))
    return PageGraph(page_id, "secret-token", client=client)


def _me(page_id: str = "999") -> httpx.Response:
    return httpx.Response(200, json={"id": page_id, "name": "Daily Texts"})


def test_publish_photo_is_immediate_and_unscheduled() -> None:
    seen: dict[str, bytes] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = request.read()
        return httpx.Response(200, json={"id": "555", "post_id": "999_555"})

    graph = _graph(handler)
    try:
        body = graph.publish_photo(b"\x89PNG\r\n", "12/8 詩篇 96:2")
    finally:
        graph.close()
    raw = seen["body"]
    assert body["post_id"] == "999_555"
    assert b'name="published"' in raw
    assert b"true" in raw
    assert b"scheduled_publish_time" not in raw
    assert b"false" not in raw
    assert b'filename="daily-text.jpg"' in raw
    assert b"image/jpeg" in raw


def test_publish_now_skips_a_day_already_on_the_page(tmp_path: Path) -> None:
    posted = "https://mannatoday.github.io/daily-texts/2026-12-08.html?utm_source=facebook"
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        calls.append(f"{request.method} {path}")
        if path.endswith("/me"):
            return _me()
        if path.endswith("/debug_token"):
            return httpx.Response(400, json={"error": {"message": "app token", "code": 100}})
        if path.endswith("/scheduled_posts"):
            return httpx.Response(200, json={"data": []})
        if path.endswith("/published_posts"):
            return httpx.Response(200, json={"data": [{"id": "999_1", "message": posted}]})
        if request.method == "POST":
            raise AssertionError("publish-now posted a duplicate")
        return httpx.Response(404, json={"error": {"message": "no", "code": 100}})

    graph = _graph(handler)
    try:
        rows = publish_facebook_now(
            site_dir=tmp_path / "site",
            artifact_dir=tmp_path / "out",
            day=datetime(2026, 12, 8).date(),
            dry_run=False,
            graph=graph,
        )
    finally:
        graph.close()
    assert rows == [{"date": "2026-12-08", "action": "skip-remote", "post_id": "999_1"}]
    assert not any(call.endswith("/photos") for call in calls)


def test_publish_now_skips_via_the_feed_fallback(tmp_path: Path) -> None:
    posted = "see /2026-12-08.html on the page"

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/me"):
            return _me()
        if path.endswith("/debug_token"):
            return httpx.Response(400, json={"error": {"message": "app token", "code": 100}})
        if path.endswith("/scheduled_posts"):
            return httpx.Response(400, json={"error": {"message": "unknown edge", "code": 100}})
        if path.endswith("/feed"):
            return httpx.Response(200, json={"data": [{"id": "999_2", "message": posted}]})
        if path.endswith("/published_posts"):
            return httpx.Response(200, json={"data": []})
        if request.method == "POST":
            raise AssertionError("publish-now posted a duplicate")
        return httpx.Response(404, json={"error": {"message": "no", "code": 100}})

    graph = _graph(handler)
    try:
        rows = publish_facebook_now(
            site_dir=tmp_path / "site",
            artifact_dir=tmp_path / "out",
            day=datetime(2026, 12, 8).date(),
            dry_run=False,
            graph=graph,
        )
    finally:
        graph.close()
    assert rows[0]["action"] == "skip-remote"
    assert rows[0]["post_id"] == "999_2"


def test_publish_now_posts_when_the_day_is_absent(tmp_path: Path, capsys) -> None:
    seen: dict[str, bytes] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/me"):
            return _me()
        if path.endswith("/debug_token"):
            return httpx.Response(400, json={"error": {"message": "app token", "code": 100}})
        if path.endswith("/scheduled_posts") or path.endswith("/published_posts"):
            return httpx.Response(200, json={"data": []})
        if path.endswith("/photos") and request.method == "POST":
            seen["body"] = request.read()
            return httpx.Response(200, json={"id": "555", "post_id": "999_555"})
        return httpx.Response(404, json={"error": {"message": "no", "code": 100}})

    _day_page(tmp_path / "site" / "2026-12-08.html")
    graph = _graph(handler)
    try:
        rows = publish_facebook_now(
            site_dir=tmp_path / "site",
            artifact_dir=tmp_path / "out",
            day=datetime(2026, 12, 8).date(),
            dry_run=False,
            graph=graph,
            png_loader=lambda _page: b"\x89PNG\r\n",
        )
    finally:
        graph.close()
    raw = seen["body"]
    assert rows[0]["action"] == "published"
    assert rows[0]["post_id"] == "999_555"
    assert b'name="published"' in raw
    assert b"true" in raw
    assert b"scheduled_publish_time" not in raw
    assert b'filename="daily-text.jpg"' in raw
    assert b"image/jpeg" in raw
    assert "新約不要出現" not in raw.decode("utf-8", errors="replace")
    assert "Skip 2026-12-08" not in capsys.readouterr().out


def test_publish_now_dry_run_does_not_post(tmp_path: Path) -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(f"{request.method} {request.url.path}")
        if request.url.path.endswith("/me"):
            return _me()
        if request.url.path.endswith("/debug_token"):
            return httpx.Response(400, json={"error": {"message": "app token", "code": 100}})
        if request.method == "POST":
            raise AssertionError("dry run published")
        return httpx.Response(200, json={"data": []})

    _day_page(tmp_path / "site" / "2026-12-08.html")
    graph = _graph(handler)
    try:
        rows = publish_facebook_now(
            site_dir=tmp_path / "site",
            artifact_dir=tmp_path / "out",
            day=datetime(2026, 12, 8).date(),
            dry_run=True,
            graph=graph,
            png_loader=lambda _page: b"\x89PNG\r\n",
        )
    finally:
        graph.close()
    assert rows[0]["action"] == "publish"
    assert any(call.endswith("/me") for call in calls)
    assert not any("/scheduled_posts" in call or call.endswith("/photos") for call in calls)
    caption = (tmp_path / "out" / "2026-12-08-caption.txt").read_text(encoding="utf-8")
    assert caption.startswith("12/8（二）摩拉維亞每日箴言\n")
    assert "「要向耶和華歌唱，稱頌他的名！」" in caption


def test_rewrite_og_tags_keeps_the_description_as_alt() -> None:
    html = (
        '<meta property="og:description" content="12 月 8 日。舊約詩篇 96:2。" />\n'
        '<meta property="og:image" content="https://mannatoday.github.io/daily-texts/og.png" />\n'
        '<meta property="og:image:alt" content="摩拉維亞每日箴言" />\n'
        '<meta name="twitter:image" content="https://mannatoday.github.io/daily-texts/og.png" />\n'
    )
    updated = rewrite_og_tags(html, "https://mannatoday.github.io/daily-texts/og/2026-12-08.jpg")
    assert "og/2026-12-08.jpg" in updated
    assert "og.png" not in updated
    assert 'og:image:alt" content="12 月 8 日。舊約詩篇 96:2。"' in updated


def test_new_modules_do_not_send_note_text_to_analytics() -> None:
    root = Path(__file__).resolve().parents[2] / "src" / "daily_texts" / "infrastructure" / "images"
    for path in root.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "gtag" not in text
        assert "note_saved" not in text


_PHOTO_ID = "122102737995571490"
_FIELD_ERROR = {
    "error": {
        "message": "(#100) Tried accessing nonexisting field (message)",
        "type": "OAuthException",
        "code": 100,
    }
}


def _field_error(field: str) -> httpx.Response:
    body = {
        "error": {
            "message": f"(#100) Tried accessing nonexisting field ({field})",
            "type": "OAuthException",
            "code": 100,
        }
    }
    return httpx.Response(400, json=body)


def test_stored_photo_id_is_still_present_without_requesting_message() -> None:
    """The ids in fb_schedule.json are Photo ids. Photo has no message field."""
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        fields = request.url.params.get("fields") or ""
        seen.append(fields)
        if "message" in fields.split(","):
            return httpx.Response(400, json=_FIELD_ERROR)
        assert fields == "id"
        return httpx.Response(200, json={"id": _PHOTO_ID})

    graph = _graph(handler)
    try:
        assert graph.post_exists(_PHOTO_ID) is True
    finally:
        graph.close()
    assert seen == ["id"]


def test_deleted_photo_is_absent() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            400,
            json={
                "error": {
                    "message": "(#803) Some of the aliases you requested do not exist",
                    "code": 803,
                }
            },
        )

    graph = _graph(handler)
    try:
        assert graph.post_exists(_PHOTO_ID) is False
    finally:
        graph.close()


def test_schedule_skips_a_stored_photo_and_does_not_post_again(tmp_path: Path) -> None:
    """Reproduces runs 48002705506, 48008495351, and 48018758322.

    scheduled_posts itself returned 200. The next call, GET of the Photo id
    with fields=id,message,is_published, returned 400. That must count as
    already scheduled.
    """
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        fields = request.url.params.get("fields") or ""
        calls.append(f"{request.method} {path} {fields}")
        if path.endswith("/me"):
            return _me()
        if path.endswith("/debug_token"):
            return httpx.Response(400, json={"error": {"message": "app token", "code": 100}})
        if path.endswith("/scheduled_posts") or path.endswith("/published_posts"):
            return httpx.Response(200, json={"data": []})
        if path.rstrip("/").endswith(_PHOTO_ID):
            if fields != "id":
                return httpx.Response(400, json=_FIELD_ERROR)
            return httpx.Response(200, json={"id": _PHOTO_ID})
        if request.method == "POST":
            raise AssertionError("scheduled a duplicate of a photo that is still on the Page")
        return httpx.Response(404, json={"error": {"message": "no", "code": 100}})

    state_path = tmp_path / "fb_schedule.json"
    state_path.write_text(
        json.dumps(
            {
                "posts": {
                    "2026-12-09": {
                        "post_id": _PHOTO_ID,
                        "photo_id": _PHOTO_ID,
                        "scheduled_publish_time": "2026-12-09T06:00:00+08:00",
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    graph = _graph(handler)
    now = datetime(2026, 12, 8, 14, 30, tzinfo=TAIPEI)
    try:
        rows = run_facebook(
            site_dir=tmp_path / "site",
            state_path=state_path,
            artifact_dir=tmp_path / "out",
            ahead=1,
            dry_run=False,
            now=now,
            plan_only=True,
            graph=graph,
        )
    finally:
        graph.close()
    assert rows == [
        {
            "date": "2026-12-09",
            "action": "skip-state",
            "scheduled_publish_time": "2026-12-09T06:00:00+08:00",
            "post_id": _PHOTO_ID,
        }
    ]
    photo_calls = [call for call in calls if _PHOTO_ID in call]
    assert photo_calls == [f"GET /v27.0/{_PHOTO_ID} id"]
    assert not any(call.startswith("POST") for call in calls)


def test_deleted_photo_still_matches_a_scheduled_caption(tmp_path: Path) -> None:
    posted = "https://mannatoday.github.io/daily-texts/2026-12-09.html?utm_source=facebook"

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/me"):
            return _me()
        if path.endswith("/debug_token"):
            return httpx.Response(400, json={"error": {"message": "app token", "code": 100}})
        if path.endswith("/scheduled_posts"):
            return httpx.Response(200, json={"data": [{"id": "999_9", "message": posted}]})
        if path.endswith("/published_posts"):
            return httpx.Response(200, json={"data": []})
        if path.rstrip("/").endswith(_PHOTO_ID):
            return httpx.Response(
                400,
                json={
                    "error": {
                        "message": "Unsupported get request. Object does not exist",
                        "code": 100,
                    }
                },
            )
        if request.method == "POST":
            raise AssertionError("scheduled a duplicate of a caption already on scheduled_posts")
        return httpx.Response(404, json={"error": {"message": "no", "code": 100}})

    state_path = tmp_path / "fb_schedule.json"
    state_path.write_text(
        json.dumps({"posts": {"2026-12-09": {"post_id": _PHOTO_ID}}}),
        encoding="utf-8",
    )
    graph = _graph(handler)
    now = datetime(2026, 12, 8, 14, 30, tzinfo=TAIPEI)
    try:
        rows = run_facebook(
            site_dir=tmp_path / "site",
            state_path=state_path,
            artifact_dir=tmp_path / "out",
            ahead=1,
            dry_run=False,
            now=now,
            plan_only=True,
            graph=graph,
        )
    finally:
        graph.close()
    assert rows[0]["action"] == "skip-remote"
    assert rows[0]["post_id"] == "999_9"


def test_listing_retries_without_message_and_reads_the_photo_caption() -> None:
    posted = "https://mannatoday.github.io/daily-texts/2026-12-09.html?utm_source=facebook"
    calls: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        fields = request.url.params.get("fields") or ""
        calls.append((path, fields))
        if path.endswith("/scheduled_posts"):
            names = fields.split(",")
            if "message" in names:
                return _field_error("message")
            assert "name" in names
            return httpx.Response(200, json={"data": [{"id": "photo_1", "name": posted}]})
        if path.endswith("/published_posts"):
            return httpx.Response(200, json={"data": []})
        if path.endswith("/feed"):
            raise AssertionError("scheduled_posts rejected message; feed is the wrong fallback")
        return httpx.Response(404, json={"error": {"message": "no", "code": 100}})

    graph = _graph(handler)
    try:
        found = graph.list_messages()
    finally:
        graph.close()
    assert found == [("photo_1", posted)]
    assert message_has_day(found[0][1], datetime(2026, 12, 9).date())
    scheduled = [fields for path, fields in calls if path.endswith("/scheduled_posts")]
    assert scheduled == [
        "id,message,scheduled_publish_time,is_published",
        "id,scheduled_publish_time,is_published,name",
    ]


def test_caption_links_to_the_date_page_and_invites_readers_back() -> None:
    """The link is that day's date page (with the usual UTM), followed by the add-to-home line."""
    payload = _payload()
    payload["date"] = "2026-12-15"
    lines = caption_for(payload).splitlines()
    link = lines.index("📖 今日完整經文、讀經進度與禱告：") + 1
    assert lines[link] == (
        "https://mannatoday.github.io/daily-texts/2026-12-15.html"
        "?utm_source=facebook&utm_medium=social&utm_campaign=daily_post"
    )
    assert "today.html" not in "\n".join(lines)
    assert lines[link + 1] == ""
    assert lines[link + 2] == "📲 加到手機主畫面，每天早上一點就打開："
    assert lines[link + 3] == (
        "https://mannatoday.github.io/daily-texts/install.html"
        "?utm_source=facebook&utm_medium=social&utm_campaign=daily_post_install"
    )
    credit = next(i for i, line in enumerate(lines) if LOSUNGEN_CREDIT in line)
    assert lines[credit + 1] == "https://www.herrnhuter.de"
    assert lines[credit + 2] == "Weitere Informationen finden Sie hier: https://www.losungen.de"
