"""Rebuild the self-hosted Noto Serif TC files in this directory.

The committed files are a subset of Noto Serif CJK TC (OFL), weight 400 and
500, covering the characters already used on the site plus common punctuation.
Download Regular and Medium from the noto-cjk Traditional Chinese OTFs, then:

    python -m daily_texts.infrastructure.fonts.subset Regular.otf Medium.otf

Requires fontTools and brotli. Glyphs missing from the subset fall back to
the next family in the stylesheet.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_EXTRA = "，。、；：？！「」『』（）〔〕【】—…·・％《》〈〉“”‘’～"


def characters(root: Path) -> str:
    found: set[str] = set(_EXTRA)
    for path in root.rglob("*"):
        if path.suffix.lower() not in {".html", ".js", ".css", ".py"}:
            continue
        if "fonts" in path.parts:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        found.update(ch for ch in text if ch.isprintable())
    return "".join(sorted(found))


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("usage: python -m daily_texts.infrastructure.fonts.subset Regular.otf Medium.otf")
    root = Path.cwd()
    chars = _HERE / "_chars.txt"
    chars.write_text(characters(root), encoding="utf-8")
    outputs = ("noto-serif-tc-400.woff2", "noto-serif-tc-500.woff2")
    for source, name in zip(sys.argv[1:], outputs, strict=True):
        subprocess.run(
            [
                "pyftsubset",
                source,
                f"--text-file={chars}",
                "--flavor=woff2",
                f"--output-file={_HERE / name}",
                "--layout-features=kern,liga",
                "--glyph-names",
                "--symbol-cmap",
                "--legacy-cmap",
                "--notdef-glyph",
                "--notdef-outline",
                "--recommended-glyphs",
                "--name-IDs=*",
                "--drop-tables+=DSIG",
            ],
            check=True,
        )
    chars.unlink()


if __name__ == "__main__":
    main()
