from __future__ import annotations

import io

import pytest

from daily_texts.infrastructure.images.check import assert_margin_clear

pytest.importorskip("PIL")


def _png(color: tuple[int, int, int], mark: tuple[int, int] | None = None) -> bytes:
    from PIL import Image

    image = Image.new("RGB", (200, 200), color)
    if mark is not None:
        image.putpixel(mark, (0, 0, 0))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_clear_margin_passes() -> None:
    assert_margin_clear(_png((0xF7, 0xF6, 0xF2)))


def test_ink_on_the_crop_fails() -> None:
    with pytest.raises(RuntimeError, match="margin"):
        assert_margin_clear(_png((0xF7, 0xF6, 0xF2), mark=(1, 1)))


def test_ink_inside_the_frame_passes() -> None:
    assert_margin_clear(_png((0xF7, 0xF6, 0xF2), mark=(20, 20)))
