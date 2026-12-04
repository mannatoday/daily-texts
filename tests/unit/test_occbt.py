from __future__ import annotations

import json
import zipfile
from pathlib import Path

import httpx
import pytest

from daily_texts.application.use_cases.backfill_cache import _lookup_version
from daily_texts.domain.bible_versions import (
    DEFAULT_VERSION,
    FHL_VERSION_CODES,
    NON_FHL_VERSION_CODES,
    VERSION_NOTICES,
    lookup_version,
)
from daily_texts.domain.exceptions import BibleLookupError
from daily_texts.infrastructure.bible.english import RoutingBibleService
from daily_texts.infrastructure.bible.occbt import OccbtBibleService, index_from_usfm
from daily_texts.infrastructure.config import Settings

_DATASET = Path(__file__).resolve().parents[2] / "src" / "daily_texts" / "inputs" / "dataset"
_JOHN_3_20 = (
    "這樣，我們必知道自己屬於真理，即使我們心中自責，也可以在上帝面前安心，"
    "因為上帝比我們的心大，祂洞悉一切。"
)

_USFM = """\
\\id GEN
\\c 1
\\s1 上帝創造天地
\\p
\\v 1 太初，上帝創造了天地。
\\v 5 這是第一日\\f + \\fr 1:5 \\ft 或譯一日。\\f*。
\\c 12
\\p
\\v 6 \\pn 亞伯蘭\\pn*來到橡樹\\f + \\fr 12:6 \\ft 註\\xt 13·18\\f*那裡。
\\id PSA
\\c 103
\\q1
\\v 2 第二節。
\\q1
\\v 3 第三節。
\\q1
\\v 4 第四節。
\\c 105
\\q1
\\v 5-6 五和六。
\\q1
\\v 7 第七。
\\id SNG
\\c 1
\\v 4 奔跑吧！
\\sp 少女：
\\q1 我們快樂。
\\v 7 第七節。
\\sp 少女：
\\q1
\\v 8 第八節。
\\id DEU
\\c 27
\\v 15 「咒詛！」
\\pr 全體民眾要回答說，『阿們！』
"""


def _index():
    index = None
    # index_from_usfm reads one \\id. Split the fixture into books.
    for chunk in _USFM.split("\\id ")[1:]:
        index = index_from_usfm("\\id " + chunk, index)
    return index


def test_parser_strips_notes_and_keeps_verse_words() -> None:
    index = _index()
    assert index.lookup("Genesis 1:1") == "太初，上帝創造了天地。"
    assert index.lookup("Genesis 1:5") == "這是第一日。"
    assert index.lookup("Genesis 12:6") == "亞伯蘭來到橡樹那裡。"
    assert index.lookup("Deuteronomy 27:15") == "「咒詛！」 全體民眾要回答說，『阿們！』"
    assert " r " not in index.lookup("Deuteronomy 27:15")


def test_parser_joins_ranges_without_duplicating_or_skipping() -> None:
    index = _index()
    assert index.lookup("Psalm 103:2,4") == "第二節。 第四節。"
    assert "第三節" not in index.lookup("Psalm 103:2,4")
    assert index.lookup("Psalm 105:5") == "五和六。"
    assert index.lookup("Psalm 105:5-6") == "五和六。"
    assert index.merged_notes("Psalm 105:5") == ["Psalm 105:5 uses combined PSA 105:5-6"]
    assert index.merged_notes("Psalm 105:5-6") == []


def test_parser_keeps_speaker_with_the_verse_it_introduces() -> None:
    index = _index()
    assert index.lookup("Song of Solomon 1:4") == "奔跑吧！ 少女： 我們快樂。"
    assert index.lookup("Song of Solomon 1:8") == "少女：第八節。"
    assert "少女" not in index.lookup("Song of Solomon 1:7")


class _Fake:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    async def lookup(self, reference: str, *, version: str = "rcuv") -> str:
        self.calls.append((version, reference))
        return f"{version}:{reference}"


@pytest.mark.asyncio
async def test_routing_sends_occbt_to_the_open_text_not_fhl() -> None:
    fhl = _Fake()
    occbt = _Fake()
    routing = RoutingBibleService(fhl, _Fake(), _Fake(), _Fake(), occbt)
    text = await routing.lookup("John 3:16", version="occbt")
    assert text == "occbt:John 3:16"
    assert occbt.calls == [("occbt", "John 3:16")]
    assert fhl.calls == []
    assert await routing.lookup("John 3:16", version="rcuv") == "rcuv:John 3:16"
    assert fhl.calls == [("rcuv", "John 3:16")]


def test_occbt_is_a_non_fhl_version_and_default_stays_rcuv() -> None:
    assert DEFAULT_VERSION == "RCUV"
    assert lookup_version("OCCBT") == "occbt"
    assert _lookup_version("OCCBT") == "occbt"
    assert _lookup_version("RCUV") == "rcuv"
    assert _lookup_version("NIV") == "niv"
    assert "OCCBT" not in FHL_VERSION_CODES
    assert NON_FHL_VERSION_CODES["OCCBT"] == "occbt"
    notice = VERSION_NOTICES["OCCBT"]
    assert "Biblica® 聖經，當代譯本™開放資源" in notice
    assert "版權所有©1979, 2005, 2007, 2012, 2023 Biblica, Inc." in notice
    assert "Biblica® Open Chinese Contemporary Bible™ (Traditional Script)" in notice
    assert "Copyright © 1979, 2005, 2007, 2012, 2023 by Biblica, Inc." in notice
    assert "https://creativecommons.org/licenses/by-sa/4.0" in notice
    assert "未作改動" in notice


@pytest.mark.asyncio
async def test_service_reads_a_local_usfm_zip_without_a_key(tmp_path: Path) -> None:
    path = tmp_path / "occbt.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("01-GENcmncbt.usfm", "\\id GEN\n\\c 1\n\\v 1 太初，上帝創造了天地。\n")
    settings = Settings(occbt_usfm_path=str(path), occbt_usfm_url="http://unused.example")
    client = httpx.AsyncClient()
    service = OccbtBibleService(client, settings)
    assert await service.lookup("Genesis 1:1") == "太初，上帝創造了天地。"
    with pytest.raises(BibleLookupError, match="does not serve"):
        await service.lookup("Genesis 1:1", version="rcuv")
    await client.aclose()


def test_verse_caches_have_occbt_for_every_reference() -> None:
    for name in ("verse_cache_2026.json", "verse_cache_2027.json"):
        path = _DATASET / name
        data = json.loads(path.read_text(encoding="utf-8"))
        occbt = data["occbt"]
        refs: set[str] = set()
        for version, bucket in data.items():
            if version == "occbt":
                continue
            refs.update(bucket)
        missing = [
            ref
            for ref in sorted(refs)
            if not str((occbt.get(ref) or {}).get("text") or "").strip()
        ]
        assert missing == []
        blob = "".join(str(entry["text"]) for entry in occbt.values())
        assert "祂" in blob
        assert "为" not in blob
    john = json.loads(
        (_DATASET / "verse_cache_2026.json").read_text(encoding="utf-8")
    )
    assert john["occbt"]["1 John 3:20"]["text"] == _JOHN_3_20
