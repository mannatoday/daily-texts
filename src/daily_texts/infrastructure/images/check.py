"""Pixel checks for a rendered card. Text must stay off the outer margin."""

from __future__ import annotations

import io

# Light theme background from share_card.js.
LIGHT_BG = (0xF7, 0xF6, 0xF2)


def assert_margin_clear(
    png: bytes,
    *,
    bg: tuple[int, int, int] = LIGHT_BG,
    edge: int = 8,
    tolerance: int = 18,
) -> None:
    """Raise when ink sits in the outer `edge` pixels.

    Side bearings may enter the layout's 8% margin. They must not reach the
    crop, or a long verse is cut off.
    """
    from PIL import Image

    image = Image.open(io.BytesIO(png)).convert("RGB")
    width, height = image.size
    margin_x = edge
    margin_y = edge
    pixels = image.load()
    bad = 0

    def off(x: int, y: int) -> None:
        nonlocal bad
        red, green, blue = pixels[x, y]
        if (
            abs(red - bg[0]) > tolerance
            or abs(green - bg[1]) > tolerance
            or abs(blue - bg[2]) > tolerance
        ):
            bad += 1

    for x in range(width):
        for y in range(margin_y):
            off(x, y)
        for y in range(height - margin_y, height):
            off(x, y)
    for y in range(margin_y, height - margin_y):
        for x in range(margin_x):
            off(x, y)
        for x in range(width - margin_x, width):
            off(x, y)
    if bad:
        raise RuntimeError(
            f"Verse ink crossed the card margin ({bad} pixels on a {width}×{height} image)."
        )
