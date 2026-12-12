"""Render share cards with the same canvas code the browser uses.

Headless Chromium loads the dated page, the self-hosted Noto Serif TC files,
and share-card.js. Layout and drawing stay in that file, so a server card
uses the same line breaks as the share-image panel.
"""

from __future__ import annotations

import base64
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from daily_texts.infrastructure.images.check import assert_margin_clear
from daily_texts.infrastructure.images.paths import CARD_VERSION

_LAUNCH_ARGS = ("--font-render-hinting=none", "--disable-dev-shm-usage")

_PRELOAD_FONTS = """
async () => {
  if (!document.fonts) return;
  await document.fonts.ready;
  await Promise.all([
    document.fonts.load('500 72px "Noto Serif TC"'),
    document.fonts.load('400 32px "Noto Serif TC"'),
    document.fonts.load('500 28px "Noto Serif TC"'),
    document.fonts.load('400 20px "Noto Serif TC"')
  ]);
}
"""

_RENDER_JS = """
async (opts) => {
  if (!window.dailyTextsShareCard) {
    await new Promise((resolve, reject) => {
      const current = document.querySelector('script[src*="share.js"]');
      const src = current
        ? new URL("share-card.js", current.src).href
        : "share-card.js";
      const script = document.createElement("script");
      script.src = src;
      script.onload = () => resolve();
      script.onerror = () => reject(new Error("share-card.js failed to load"));
      document.head.appendChild(script);
    });
  }
  const api = window.dailyTextsShareCard;
  if (!api || !api.cardSpec || !api.layoutCard || !api.draw) {
    throw new Error("share-card.js is missing cardSpec/draw");
  }
  const spec = api.cardSpec();
  spec.width = opts.width;
  spec.height = opts.height;
  const canvas = document.getElementById("share-card-canvas");
  if (!canvas) throw new Error("page has no share-card canvas");
  const ctx = canvas.getContext("2d");
  const measure = (text, size, weight) => {
    ctx.font = (weight || 400) + " " + size + 'px "Noto Serif TC", "Songti TC", serif';
    return ctx.measureText(text || "").width;
  };
  const layout = api.layoutCard(spec, measure);
  canvas.width = layout.width;
  canvas.height = layout.height;
  api.draw(ctx, layout);
  return {
    png: canvas.toDataURL("image/png"),
    width: layout.width,
    height: layout.height,
    code: spec.code,
    versionLabel: spec.versionLabel,
    otChars: (spec.ot || "").length,
    ntChars: (spec.nt || "").length,
    excerpted: !!layout.excerpted
  };
}
"""

_BROWSER_CARD_JS = """
async () => {
  const open = document.getElementById("share-day");
  const image = document.querySelector("[data-share=image]");
  if (!open || !image) throw new Error("share panel is missing");
  open.click();
  image.click();
  const started = Date.now();
  while (Date.now() - started < 8000) {
    const canvas = document.getElementById("share-card-canvas");
    if (canvas && canvas.width === 1080 && canvas.height === 1350) {
      return canvas.toDataURL("image/png");
    }
    await new Promise((resolve) => setTimeout(resolve, 50));
  }
  throw new Error("browser card did not finish drawing");
}
"""


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        return


def _decode_png(data_url: str) -> bytes:
    comma = data_url.find(",")
    if comma < 0 or not data_url.startswith("data:image/png"):
        raise RuntimeError("canvas did not return a PNG")
    return base64.b64decode(data_url[comma + 1 :])


def _site_root(html_path: Path) -> Path:
    path = html_path.resolve()
    if path.parent.name == "en":
        return path.parent.parent
    return path.parent


def _launch(playwright: object) -> object:
    chromium = playwright.chromium  # type: ignore[attr-defined]
    try:
        return chromium.launch(channel="chrome", args=list(_LAUNCH_ARGS))
    except Exception:
        return chromium.launch(args=list(_LAUNCH_ARGS))


class CardRenderer:
    """One Chromium and one local file server, reused across days."""

    def __init__(self) -> None:
        self._playwright = None
        self._browser = None
        self._servers: dict[Path, tuple[ThreadingHTTPServer, int]] = {}

    def __enter__(self) -> CardRenderer:
        from playwright.sync_api import sync_playwright

        self._playwright = sync_playwright().start()
        self._browser = _launch(self._playwright)
        return self

    def __exit__(self, *exc: object) -> None:
        if self._browser is not None:
            self._browser.close()
        if self._playwright is not None:
            self._playwright.stop()
        for server, _port in self._servers.values():
            server.shutdown()
        self._servers.clear()

    def _port(self, root: Path) -> int:
        root = root.resolve()
        cached = self._servers.get(root)
        if cached:
            return cached[1]
        handler = partial(_QuietHandler, directory=str(root))
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        port = int(server.server_address[1])
        self._servers[root] = (server, port)
        return port

    def _open(self, html_path: Path):
        if self._browser is None:
            raise RuntimeError("CardRenderer must be used as a context manager")
        root = _site_root(html_path)
        port = self._port(root)
        rel = html_path.resolve().relative_to(root).as_posix()
        page = self._browser.new_page(
            viewport={"width": 1280, "height": 900},
            device_scale_factor=1,
            locale="zh-TW",
        )
        page.route("**/*", _local_only)
        page.goto(f"http://127.0.0.1:{port}/{rel}", wait_until="load")
        page.evaluate(_PRELOAD_FONTS)
        return page

    def render(self, html_path: Path, *, width: int, height: int) -> tuple[bytes, dict]:
        page = self._open(html_path)
        try:
            result = page.evaluate(_RENDER_JS, {"width": width, "height": height})
        finally:
            page.close()
        if not isinstance(result, dict):
            raise RuntimeError("card renderer returned no image")
        png = _decode_png(str(result.get("png") or ""))
        got_w = int(result.get("width") or 0)
        got_h = int(result.get("height") or 0)
        if got_w != width or got_h != height:
            raise RuntimeError(f"card is {got_w}×{got_h}, expected {width}×{height}")
        lang = "en" if html_path.parent.name == "en" else "zh"
        expected = CARD_VERSION[lang]
        code = str(result.get("code") or "")
        if code != expected:
            raise RuntimeError(f"{html_path.name} card used {code}, expected {expected}")
        if int(result.get("otChars") or 0) < 1 or int(result.get("ntChars") or 0) < 1:
            raise RuntimeError(f"{html_path.name} is missing an Old or New Testament verse")
        assert_margin_clear(png)
        return png, result

    def render_browser_card(self, html_path: Path) -> bytes:
        """Open the share panel and export the canvas the button draws."""
        page = self._open(html_path)
        try:
            data_url = page.evaluate(_BROWSER_CARD_JS)
        finally:
            page.close()
        png = _decode_png(str(data_url or ""))
        assert_margin_clear(png)
        return png


def _local_only(route) -> None:
    url = route.request.url
    if url.startswith("http://127.0.0.1") or url.startswith("http://localhost"):
        route.continue_()
        return
    route.abort()
