"""JPEG bytes for newly rendered share cards and Open Graph images.

The canvas still draws a PNG. The file that is stored and uploaded is a
progressive RGB JPEG so a day's picture is about 60–100KB instead of ~200KB.
"""

from __future__ import annotations

import io

JPEG_QUALITY = 85


def encode_jpeg(png: bytes, *, quality: int = JPEG_QUALITY) -> bytes:
    """Encode one rendered card as progressive RGB JPEG.

    4:4:4 keeps the small copyright line from being smeared by chroma
    subsampling. The background is flat, so the file stays small at quality 85.
    """
    from PIL import Image

    image = Image.open(io.BytesIO(png)).convert("RGB")
    buffer = io.BytesIO()
    image.save(
        buffer,
        format="JPEG",
        quality=quality,
        progressive=True,
        optimize=True,
        subsampling=0,
    )
    return buffer.getvalue()
