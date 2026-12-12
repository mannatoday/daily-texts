"""Losungen credit on captions, footers, share cards, and JPEG card files."""

from __future__ import annotations

import io
import json
import shutil
import subprocess
from datetime import date
from pathlib import Path

import pytest

from daily_texts.infrastructure.formatters.html import losungen_attribution_html
from daily_texts.infrastructure.images.encode import JPEG_QUALITY, encode_jpeg
from daily_texts.infrastructure.images.facebook import (
    HERRNHUTER_URL,
    LOSUNGEN_CREDIT,
    LOSUNGEN_MORE_URL,
    caption_for,
)
from daily_texts.infrastructure.images.paths import card_path, og_image_path, og_image_url

ROOT = Path(__file__).resolve().parents[2]
CREDIT = "© Evangelische Brüder-Unität – Herrnhuter Brüdergemeine · losungen.de"
PHRASE = "Weitere Informationen finden Sie hier."

_LAYOUT_JS = r"""
const api = require(process.argv[1]);
function measure(text, size) {
  let width = 0;
  for (const ch of Array.from(text || "")) {
    const code = ch.codePointAt(0);
    if (ch === " ") width += size * 0.33;
    else if (code > 0x2e80) width += size;
    else width += size * 0.55;
  }
  return width;
}
function bottom(item) {
  if (item.kind === "rule") return item.y + item.h;
  return item.y + item.lines.length * item.size * item.lineHeight;
}
function check(name, layout) {
  let credit = null;
  let rule = null;
  for (const item of layout.items) {
    if (item.kind === "rule") rule = item;
    if (item.kind === "text" && item.lines.join(" ").includes("losungen.de")) credit = item;
  }
  if (!credit) throw new Error(name + ": missing credit line");
  if (!rule) throw new Error(name + ": missing footer rule");
  if (credit.y < rule.y) throw new Error(name + ": credit sits above the rule");
  if (credit.size > 20) throw new Error(name + ": credit is larger than 20px");
  for (const item of layout.items) {
    const end = bottom(item);
    if (end > layout.height - 8) {
      throw new Error(name + ": ink crossed the crop at " + end);
    }
    if (item === credit || item.kind === "rule" || item.y >= rule.y) continue;
    if (end > rule.y + 0.5) {
      throw new Error(name + ": verse overlaps the footer (" + end + " > " + rule.y + ")");
    }
  }
}
const long = "甲".repeat(500);
const notice = [
  "Scripture quotations taken from The Holy Bible, New International Version.",
  "Copyright by Biblica, Inc. Used by permission. All rights reserved worldwide."
].join(" ");
const cases = [
  {
    name: "short-card",
    width: 1080,
    height: 1350,
    ot: "要向耶和華歌唱。",
    nt: "所以弟兄們，我以神的慈悲勸你們。"
  },
  { name: "long-card", width: 1080, height: 1350, ot: long, nt: long },
  { name: "long-og", width: 1200, height: 630, ot: long, nt: long, notice },
  {
    name: "long-story",
    width: 1080,
    height: 1920,
    ot: long,
    nt: long,
    prayer: "求你使我們在你的光中同行，並款待困苦的人。"
  },
  { name: "dark", width: 1080, height: 1350, ot: long, nt: long, dark: true }
];
const results = [];
for (const item of cases) {
  const layout = api.layoutCard({
    width: item.width,
    height: item.height,
    english: false,
    dark: !!item.dark,
    content: item.prayer ? "prayer" : "both",
    date: "2026 年 12 月 12 日",
    brand: "摩拉維亞每日箴言",
    url: "mannatoday.github.io/daily-texts",
    ot: item.ot,
    nt: item.nt,
    otRef: "詩篇 96:2",
    ntRef: "羅馬書 12:1",
    prayer: item.prayer || "",
    prayerSource: item.prayer ? "禱文" : "",
    versionLabel: "和合本",
    notice: item.notice || "",
    excerpted: false
  }, measure);
  check(item.name, layout);
  results.push({ name: item.name, excerpted: layout.excerpted, height: layout.height });
}
if (api.LOSUNGEN_CREDIT !== process.argv[2]) {
  throw new Error("credit string drifted");
}
process.stdout.write(JSON.stringify(results));
"""


def _payload() -> dict:
    return {
        "date": "2026-12-12",
        "versions": [{"code": "CUV", "label": "和合本"}],
        "ot": {
            "reference_zh": "詩篇 96:2",
            "translations": {"CUV": "要向耶和華歌唱，稱頌他的名！"},
        },
        "nt": {"reference_zh": "羅馬書 12:1", "translations": {"CUV": "新約不要出現"}},
    }


def test_caption_puts_plain_urls_under_the_copyright_line() -> None:
    lines = caption_for(_payload()).splitlines()
    credit = f"和合本｜{LOSUNGEN_CREDIT}"
    assert lines[lines.index(credit) + 1] == HERRNHUTER_URL
    assert lines[lines.index(credit) + 2] == LOSUNGEN_MORE_URL
    assert HERRNHUTER_URL == "https://www.herrnhuter.de"
    assert LOSUNGEN_MORE_URL == "Weitere Informationen finden Sie hier: https://www.losungen.de"


def test_attribution_html_uses_the_required_sentence() -> None:
    for lang in ("zh", "en"):
        html = losungen_attribution_html(lang)
        assert "https://www.herrnhuter.de/" in html
        assert "https://www.losungen.de/" in html
        assert PHRASE in html
        assert "Evangelische Brüder-Unität – Herrnhuter Brüdergemeine" in html


def test_published_footers_include_the_required_sentence() -> None:
    missing: list[str] = []
    for path in (ROOT / "site").rglob("*.html"):
        text = path.read_text(encoding="utf-8")
        if "foot-attribution" not in text:
            continue
        if PHRASE not in text or "herrnhuter.de" not in text or "losungen.de" not in text:
            missing.append(path.relative_to(ROOT).as_posix())
    assert missing == []


def test_new_card_paths_are_jpeg() -> None:
    day = date(2026, 12, 12)
    assert card_path(Path("site"), day).name == "2026-12-12.jpg"
    assert og_image_path(Path("site"), day, "zh").name == "2026-12-12.jpg"
    assert og_image_path(Path("site"), day, "en") == Path("site/og/en/2026-12-12.jpg")
    assert og_image_url(day, "zh").endswith("/og/2026-12-12.jpg")
    assert og_image_url(day, "en").endswith("/og/en/2026-12-12.jpg")


def test_encode_jpeg_is_progressive_rgb() -> None:
    pytest.importorskip("PIL")
    from PIL import Image

    image = Image.new("RGB", (1080, 1350), (0xF7, 0xF6, 0xF2))
    for x in range(80, 900):
        for y in range(200, 240):
            image.putpixel((x, y), (0x16, 0x16, 0x13))
    png = io.BytesIO()
    image.save(png, format="PNG")
    jpeg = encode_jpeg(png.getvalue())
    assert jpeg[:2] == b"\xff\xd8"
    assert jpeg[-2:] == b"\xff\xd9"
    opened = Image.open(io.BytesIO(jpeg))
    assert opened.format == "JPEG"
    assert opened.mode == "RGB"
    assert opened.size == (1080, 1350)
    assert opened.info.get("progressive")
    assert JPEG_QUALITY == 85


def test_share_card_draws_the_credit_clear_of_the_verse() -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is required to run share-card layout")
    source = ROOT / "src/daily_texts/infrastructure/publishers/share_card.js"
    published = ROOT / "site/share-card.js"
    assert published.read_text(encoding="utf-8") == source.read_text(encoding="utf-8")
    assert CREDIT in source.read_text(encoding="utf-8")
    completed = subprocess.run(
        [node, "-e", _LAYOUT_JS, str(source), CREDIT],
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    results = json.loads(completed.stdout)
    assert {row["name"] for row in results} == {
        "short-card",
        "long-card",
        "long-og",
        "long-story",
        "dark",
    }
    assert all(row["excerpted"] for row in results if row["name"].startswith("long"))
