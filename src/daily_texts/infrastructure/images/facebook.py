"""Schedule the daily card on a Facebook Page through the Graph API.

Posting is decided by the caller. This module never reads a token from disk.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx

from daily_texts.infrastructure.images.paths import CARD_VERSION, read_payload_file

GRAPH_VERSION = "v27.0"
# The Page at https://www.facebook.com/profile.php?id=61597144709713.
# Used when FB_PAGE_ID is unset. The token is never given a default.
DEFAULT_PAGE_ID = "61597144709713"
REQUIRED_SCOPES = ("pages_manage_posts", "pages_read_engagement")
TAIPEI = ZoneInfo("Asia/Taipei")
SCHEDULE_HOUR = 6
MIN_LEAD = timedelta(minutes=15)
MAX_LEAD = timedelta(days=30)
DEFAULT_AHEAD = 3
UTM = "utm_source=facebook&utm_medium=social&utm_campaign=daily_post"
SITE_PAGE = "https://mannatoday.github.io/daily-texts"
LOSUNGEN_CREDIT = "© Evangelische Brüder-Unität – Herrnhuter Brüdergemeine"
HERRNHUTER_URL = "https://www.herrnhuter.de"
LOSUNGEN_MORE_URL = "Weitere Informationen finden Sie hier: https://www.losungen.de"
HASHTAG = "#摩拉維亞每日箴言"
# One short line inviting readers to keep the site close for tomorrow.
RETURN_HINT = "📲 加到手機主畫面，每天早上一點就打開："
INSTALL_UTM = "utm_source=facebook&utm_medium=social&utm_campaign=daily_post_install"
INSTALL_PAGE_URL = f"{SITE_PAGE}/install.html?{INSTALL_UTM}"
_WEEKDAY = "一二三四五六日"
_OT_HAN_LIMIT = 60
_SENTENCE_END = "。！？"
_CJK_PUNCT = "，。、；：？！「」『』（）〔〕【】—…·・％《》〈〉“”"
TOKEN_CODES = {102, 190, 463, 467}
_HASHTAG = re.compile(r"(?:^|\s)#\S+")
_TOKEN_IN_TEXT = re.compile(r"(?i)(access_token=)[^&\s]+")
_UNSUPPORTED_FIELD = re.compile(r"nonexisting field \(([^)]+)\)", re.IGNORECASE)
# Page Post fields. A Photo from POST /photos has no `message`; its caption is `name`.
_LISTING_FIELDS = ("id", "message", "scheduled_publish_time", "is_published")


class GraphError(RuntimeError):
    def __init__(self, message: str, *, code: int | None = None, token: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.token = token


@dataclass(frozen=True)
class PlannedPost:
    day: date
    when: datetime
    action: str  # schedule | skip-state | skip-remote
    post_id: str = ""


def resolve_page_id(value: str | None) -> str:
    """Page id from a secret or variable, or the known Page when that is empty."""
    text = (value or "").strip()
    return text or DEFAULT_PAGE_ID


def _unix(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def _expiry_label(timestamp: int | None) -> str:
    if timestamp is None:
        return "not reported"
    if timestamp == 0:
        return "does not expire"
    moment = datetime.fromtimestamp(timestamp, tz=UTC)
    return moment.strftime("%Y-%m-%d %H:%M UTC")


def _scope_names(data: dict) -> list[str]:
    names: list[str] = []
    scopes = data.get("scopes")
    if isinstance(scopes, list):
        names.extend(str(item) for item in scopes if isinstance(item, str))
    granular = data.get("granular_scopes")
    if isinstance(granular, list):
        for item in granular:
            if isinstance(item, dict) and item.get("scope"):
                names.append(str(item["scope"]))
            elif isinstance(item, str):
                names.append(item)
    return names


def inspect_debug_data(data: dict, *, now: datetime) -> dict:
    """Public expiry summary from a debug_token `data` object.

    Raises when the token is invalid, already expired, or missing the Page
    posting permissions. `expires_at` of 0 means a long-lived token.
    """
    nested = data.get("error")
    if data.get("is_valid") is False or (
        isinstance(nested, dict) and is_token_error(
            {
                "code": nested.get("code") if isinstance(nested.get("code"), int) else None,
                "message": nested.get("message"),
                "type": nested.get("type"),
            }
        )
    ):
        detail = ""
        if isinstance(nested, dict):
            detail = str(nested.get("message") or "")
        raise GraphError(
            token_failure_message({"message": detail or "debug_token says the token is not valid"}),
            token=True,
        )
    now_ts = int(now.timestamp())
    expires = _unix(data.get("expires_at"))
    access = _unix(data.get("data_access_expires_at"))
    if expires is not None and expires > 0 and expires <= now_ts:
        raise GraphError(
            "Facebook Page token is expired. "
            f"debug_token expires_at is {_expiry_label(expires)}. "
            "Create a new long-lived Page access token and update the secret FB_PAGE_TOKEN.",
            token=True,
        )
    if access is not None and access > 0 and access <= now_ts:
        raise GraphError(
            "Facebook Page token data access has expired. "
            f"debug_token data_access_expires_at is {_expiry_label(access)}. "
            "Create a new long-lived Page access token and update the secret FB_PAGE_TOKEN.",
            token=True,
        )
    scopes = _scope_names(data)
    if scopes:
        missing = [scope for scope in REQUIRED_SCOPES if scope not in scopes]
        if missing:
            raise GraphError(
                "Facebook Page token is missing "
                + ", ".join(missing)
                + ". Create a new Page token with pages_manage_posts and "
                "pages_read_engagement, then update the secret FB_PAGE_TOKEN.",
                token=True,
            )
    return {
        "expires_at": expires,
        "expires_label": _expiry_label(expires),
        "data_access_expires_at": access,
        "data_access_label": _expiry_label(access),
    }


def format_token_check(summary: dict) -> str:
    """One log line. Never includes the token."""
    name = str(summary.get("name") or "the Page")
    page_id = str(summary.get("id") or "")
    if summary.get("debug_token") == "ok":
        expiry = (
            f"token {summary.get('expires_label')}; "
            f"data access {summary.get('data_access_label')}"
        )
    else:
        expiry = "debug_token expiry was not available"
    return f"Facebook token OK for {name} ({page_id}). {expiry}."


def taipei_now(now: datetime | None = None) -> datetime:
    if now is None:
        return datetime.now(TAIPEI)
    if now.tzinfo is None:
        return now.replace(tzinfo=TAIPEI)
    return now.astimezone(TAIPEI)


def page_url(day: date) -> str:
    return f"{SITE_PAGE}/{day.isoformat()}.html?{UTM}"


def scheduled_at(day: date, now: datetime) -> datetime | None:
    """06:00 Asia/Taipei on `day`, when that instant is still inside the API window."""
    moment = datetime(day.year, day.month, day.day, SCHEDULE_HOUR, 0, tzinfo=TAIPEI)
    current = taipei_now(now)
    lead = moment - current
    if lead < MIN_LEAD or lead > MAX_LEAD:
        return None
    return moment


def candidate_days(today: date, ahead: int, now: datetime) -> list[date]:
    """The next `ahead` mornings whose 06:00 is still schedulable."""
    if ahead < 1:
        return []
    found: list[date] = []
    for offset in range(31):
        day = today + timedelta(days=offset)
        if scheduled_at(day, now) is None:
            continue
        found.append(day)
        if len(found) >= ahead:
            break
    return found


def version_label(payload: dict, lang: str = "zh") -> str:
    code = CARD_VERSION[lang]
    key = "english_versions" if lang == "en" else "versions"
    for item in payload.get(key) or []:
        if isinstance(item, dict) and item.get("code") == code:
            return str(item.get("label") or code)
    return "和合本" if lang == "zh" else "KJV"


def reference_zh(payload: dict, role: str) -> str:
    block = payload.get(role) or {}
    if not isinstance(block, dict):
        return ""
    return str(block.get("reference_zh") or block.get("reference") or "").strip()


def _is_han(ch: str) -> bool:
    code = ord(ch)
    return (0x3400 <= code <= 0x9FFF) or (0xF900 <= code <= 0xFAFF)


def _prepare_verse(text: str) -> str:
    """Same spacing the share card uses, including the space before 神."""
    flat = re.sub(r"[ \t\u3000]*\n[ \t\u3000]*", " ", text or "")
    flat = re.sub(r"[ \t\u3000]+", " ", flat).strip()
    out: list[str] = []
    for index, ch in enumerate(flat):
        if ch != " ":
            out.append(ch)
            continue
        prev = out[-1] if out else ""
        nxt = flat[index + 1] if index + 1 < len(flat) else ""
        if not prev or not nxt:
            continue
        if nxt == "神":
            out.append(" ")
            continue
        prev_cjk = _is_han(prev) or prev in _CJK_PUNCT
        next_cjk = _is_han(nxt) or nxt in _CJK_PUNCT
        if prev_cjk and next_cjk:
            continue
        out.append(" ")
    return "".join(out)


def _han_count(text: str) -> int:
    return sum(1 for ch in text if _is_han(ch))


def _first_sentence(text: str) -> str:
    for index, ch in enumerate(text):
        if ch in _SENTENCE_END:
            return text[: index + 1]
    return ""


def caption_ot_text(text: str) -> str:
    """Old Testament line for the caption, in the card's wording.

    A verse longer than about 60 Chinese characters keeps its first complete
    sentence. With no 。！？ to stop at, the whole verse stays.
    """
    prepared = _prepare_verse(text)
    if _han_count(prepared) > _OT_HAN_LIMIT:
        sentence = _first_sentence(prepared)
        if sentence:
            return sentence
    return prepared


def _verse_text(payload: dict, role: str, code: str) -> str:
    block = payload.get(role) or {}
    if not isinstance(block, dict):
        return ""
    translations = block.get("translations") or {}
    if not isinstance(translations, dict):
        return ""
    return str(translations.get(code) or "").strip()


def caption_for(payload: dict) -> str:
    """Chinese caption: short date, the Old Testament watchword, link, credit.

    The quote is the same Chinese version the share card draws. The New
    Testament verse, the prayer, and private notes stay off the caption.
    """
    raw_day = str(payload.get("date") or "")
    day = date.fromisoformat(raw_day)
    label = version_label(payload, "zh")
    ot = caption_ot_text(_verse_text(payload, "ot", CARD_VERSION["zh"]))
    ref = reference_zh(payload, "ot")
    heading = f"{day.month}/{day.day}（{_WEEKDAY[day.weekday()]}）摩拉維亞每日箴言"
    lines = [
        heading,
        "",
        f"「{ot}」",
        f"—— {ref}",
        "",
        "📖 今日完整經文、讀經進度與禱告：",
        page_url(day),
        "",
        RETURN_HINT,
        INSTALL_PAGE_URL,
        "",
        f"{label}｜{LOSUNGEN_CREDIT}",
        HERRNHUTER_URL,
        LOSUNGEN_MORE_URL,
        HASHTAG,
    ]
    text = "\n".join(lines).strip() + "\n"
    if len(_HASHTAG.findall(text)) > 2:
        raise RuntimeError("Facebook caption has more than two hashtags")
    return text


def message_has_day(message: str, day: date) -> bool:
    return f"/{day.isoformat()}.html" in (message or "")


def matching_post_id(messages: list[tuple[str, str]], day: date) -> str:
    """First scheduled or published post whose message is this date's page."""
    for post_id, message in messages:
        if message_has_day(message, day):
            return post_id
    return ""


def load_state(path: Path) -> dict:
    if not path.is_file():
        return {"posts": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    posts = data.get("posts") if isinstance(data, dict) else None
    if not isinstance(posts, dict):
        posts = {}
    return {"posts": posts}


def save_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def redact_token(text: str, token: str = "") -> str:
    cleaned = text or ""
    if token:
        cleaned = cleaned.replace(token, "[redacted]")
    return _TOKEN_IN_TEXT.sub(r"\1[redacted]", cleaned)


def parse_error(response: httpx.Response, token: str = "") -> dict:
    message = ""
    code = None
    kind = ""
    try:
        body = response.json()
    except Exception:
        body = {}
    if isinstance(body, dict) and isinstance(body.get("error"), dict):
        err = body["error"]
        message = str(err.get("message") or "")
        code = err.get("code")
        kind = str(err.get("type") or "")
    if not message:
        message = response.text[:300]
    message = redact_token(message, token)[:300]
    return {"message": message, "code": code if isinstance(code, int) else None, "type": kind}


def is_token_error(err: dict) -> bool:
    if err.get("code") in TOKEN_CODES:
        return True
    kind = str(err.get("type") or "")
    message = str(err.get("message") or "").lower()
    if kind == "OAuthException" and "token" in message:
        return True
    return "expired" in message and "token" in message


def is_missing_object(err: dict) -> bool:
    if err.get("code") == 803:
        return True
    message = str(err.get("message") or "").lower()
    return "does not exist" in message or "unsupported get request" in message


def unsupported_field(err: dict) -> str:
    """Field named by `(#100) Tried accessing nonexisting field (message)`.

    Empty when the error is something else. Code 100 is also used for
    unrelated failures such as an unknown edge, so the message has to match.
    """
    if err.get("code") not in (None, 100):
        return ""
    match = _UNSUPPORTED_FIELD.search(str(err.get("message") or ""))
    return match.group(1) if match else ""


def listing_text(item: dict) -> str:
    """Caption text Graph stored for this scheduled or published photo.

    A Page Post keeps the caption in `message`. A Photo node keeps it in `name`.
    """
    message = str(item.get("message") or "").strip()
    if message:
        return message
    return str(item.get("name") or "").strip()


def _listing_rows(response: httpx.Response) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    body = response.json()
    data = body.get("data") if isinstance(body, dict) else None
    for item in data or []:
        if isinstance(item, dict):
            rows.append((str(item.get("id") or ""), listing_text(item)))
    return rows


def token_failure_message(err: dict) -> str:
    detail = err.get("message") or "the token was rejected"
    return (
        "Facebook Page access token was rejected. "
        "Create a new Page access token with pages_manage_posts and pages_read_engagement "
        "(pages_show_list as well, if the app asks for it), then update the Actions secret "
        f"FB_PAGE_TOKEN. Graph said: {detail}"
    )


def _error_from(response: httpx.Response, token: str) -> GraphError:
    err = parse_error(response, token)
    token_bad = is_token_error(err)
    if token_bad:
        message = token_failure_message(err)
    else:
        message = f"Facebook Graph API returned {response.status_code}: {err.get('message')}"
    return GraphError(message, code=err.get("code"), token=token_bad)


class PageGraph:
    def __init__(self, page_id: str, token: str, client: httpx.Client | None = None) -> None:
        self.page_id = resolve_page_id(page_id)
        self._token = token.strip()
        self._client = client or httpx.Client(timeout=60.0)
        self._owns_client = client is None

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def _url(self, path: str) -> str:
        return f"https://graph.facebook.com/{GRAPH_VERSION}/{path.lstrip('/')}"

    def _raise_for_status(self, response: httpx.Response) -> None:
        if response.status_code >= 400:
            raise _error_from(response, self._token)

    def check_token(self) -> dict:
        """Read-only check: GET /me, then debug_token expiry when Facebook allows it.

        Does not create or publish a post. A missing or rejected token raises
        GraphError so the workflow fails and GitHub emails the owner.
        """
        if not self._token:
            raise GraphError(
                "FB_PAGE_TOKEN is not set. Add the long-lived Page access token "
                "as the Actions secret FB_PAGE_TOKEN. Do not commit it.",
                token=True,
            )
        response = self._client.get(
            self._url("me"),
            params={"fields": "id,name", "access_token": self._token},
        )
        self._raise_for_status(response)
        data = response.json()
        got = str(data.get("id") or "")
        name = str(data.get("name") or "")
        if not got:
            raise GraphError(
                "GET /me did not return a Page id. "
                "FB_PAGE_TOKEN must be a Page access token, not a user token.",
                token=True,
            )
        if got != self.page_id:
            raise GraphError(
                f"FB_PAGE_TOKEN belongs to id {got} ({name}), but the Page id is {self.page_id}. "
                "Set the secret or variable FB_PAGE_ID to the id from GET /me, "
                f"or leave it unset to use {DEFAULT_PAGE_ID}.",
                token=True,
            )
        summary: dict = {
            "id": got,
            "name": name,
            "debug_token": "unavailable",
            "expires_label": "not reported",
            "data_access_label": "not reported",
        }
        debug = self._read_debug_token()
        if debug is not None:
            summary.update(debug)
            summary["debug_token"] = "ok"
        return summary

    def _read_debug_token(self) -> dict | None:
        """Expiry from debug_token. None when that call needs an app token."""
        response = self._client.get(
            self._url("debug_token"),
            params={"input_token": self._token, "access_token": self._token},
        )
        if response.status_code >= 400:
            err = parse_error(response, self._token)
            if is_token_error(err):
                raise _error_from(response, self._token)
            return None
        body = response.json()
        data = body.get("data") if isinstance(body, dict) else None
        if not isinstance(data, dict):
            return None
        return inspect_debug_data(data, now=datetime.now(UTC))

    def list_messages(self) -> list[tuple[str, str]]:
        found: list[tuple[str, str]] = []
        for edge in ("scheduled_posts", "published_posts"):
            found.extend(self._edge_messages(edge))
        return found

    def _edge_messages(self, edge: str) -> list[tuple[str, str]]:
        response = self._get_listing(f"{self.page_id}/{edge}")
        if response.status_code >= 400:
            err = parse_error(response, self._token)
            if is_token_error(err):
                raise _error_from(response, self._token)
            if edge == "scheduled_posts":
                return self._feed_messages()
            raise _error_from(response, self._token)
        return _listing_rows(response)

    def _feed_messages(self) -> list[tuple[str, str]]:
        response = self._get_listing(f"{self.page_id}/feed")
        self._raise_for_status(response)
        return _listing_rows(response)

    def _get_listing(self, path: str) -> httpx.Response:
        """GET a Page edge, dropping any field that node type does not have.

        `scheduled_posts` and `published_posts` are Page Posts, and `message`
        is valid there. The ids in `data/fb_schedule.json` are Photo ids from
        `POST /photos`. A Photo has no `message`. If an edge rejects `message`,
        retry with the Photo caption field `name` so the date URL is still
        visible to the idempotency check.
        """
        fields = list(_LISTING_FIELDS)
        dropped: set[str] = set()
        while True:
            response = self._client.get(
                self._url(path),
                params={
                    "fields": ",".join(fields),
                    "limit": "100",
                    "access_token": self._token,
                },
            )
            if response.status_code < 400:
                return response
            err = parse_error(response, self._token)
            field = unsupported_field(err)
            if not field or field not in fields or field in dropped:
                return response
            dropped.add(field)
            fields.remove(field)
            if field == "message" and "name" not in fields:
                fields.append("name")
            if not fields:
                return response

    def post_exists(self, post_id: str) -> bool:
        """Whether this id is still a Post or the Photo we uploaded.

        `POST /{page-id}/photos` returns a Photo id. On this Page that id is
        what gets stored as `post_id` (it matches `photo_id` in
        `data/fb_schedule.json`). Photo has no `message` or `is_published`.
        Requesting them returns
        `(#100) Tried accessing nonexisting field (message)` even though the
        photo is still scheduled. `id` exists on both Photo and Page Post.
        """
        response = self._client.get(
            self._url(post_id),
            params={"fields": "id", "access_token": self._token},
        )
        if response.status_code < 400:
            return True
        err = parse_error(response, self._token)
        if is_token_error(err):
            raise _error_from(response, self._token)
        if is_missing_object(err):
            return False
        if unsupported_field(err):
            # The node was found. The field we asked for is absent on its type.
            # Treat it as present so this day is not scheduled a second time.
            return True
        raise _error_from(response, self._token)

    def publish_photo(self, image: bytes, caption: str) -> dict:
        """Publish one photo now. No scheduled_publish_time."""
        response = self._client.post(
            self._url(f"{self.page_id}/photos"),
            data={
                "caption": caption,
                "published": "true",
                "access_token": self._token,
            },
            files={"source": ("daily-text.jpg", image, "image/jpeg")},
        )
        self._raise_for_status(response)
        body = response.json()
        if not isinstance(body, dict) or not (body.get("post_id") or body.get("id")):
            raise GraphError("Facebook accepted the upload but returned no post id.")
        return body

    def schedule_photo(self, image: bytes, caption: str, when: datetime) -> dict:
        # published=false plus scheduled_publish_time. temporary=true cannot be scheduled.
        response = self._client.post(
            self._url(f"{self.page_id}/photos"),
            data={
                "caption": caption,
                "published": "false",
                "scheduled_publish_time": str(int(when.timestamp())),
                "access_token": self._token,
            },
            files={"source": ("daily-text.jpg", image, "image/jpeg")},
        )
        self._raise_for_status(response)
        body = response.json()
        if not isinstance(body, dict) or not (body.get("post_id") or body.get("id")):
            raise GraphError("Facebook accepted the upload but returned no post id.")
        return body


def plan_posts(
    days: list[date],
    state: dict,
    remote: list[tuple[str, str]],
    now: datetime,
    *,
    existing: dict[str, bool] | None = None,
) -> list[PlannedPost]:
    """Decide which mornings still need a post. Does not call the network."""
    posts = state.get("posts") or {}
    planned: list[PlannedPost] = []
    for day in days:
        when = scheduled_at(day, now)
        if when is None:
            continue
        key = day.isoformat()
        entry = posts.get(key) if isinstance(posts, dict) else None
        if isinstance(entry, dict) and entry.get("post_id"):
            still_there = True if existing is None else bool(existing.get(key))
            if still_there:
                planned.append(
                    PlannedPost(day, when, "skip-state", post_id=str(entry.get("post_id")))
                )
                continue
        remote_id = ""
        for post_id, message in remote:
            if message_has_day(message, day):
                remote_id = post_id
                break
        if remote_id:
            planned.append(PlannedPost(day, when, "skip-remote", post_id=remote_id))
            continue
        planned.append(PlannedPost(day, when, "schedule", post_id=""))
    return planned


def caption_from_page(path: Path) -> str:
    return caption_for(read_payload_file(path))
