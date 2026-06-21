#!/usr/bin/env python3
"""ClipGrab MCP server.

Saves the image currently on the system clipboard to a file (PNG or JPG) so
that AI agents — which can read image files but often cannot access the system
clipboard — can simply open the saved file.

Tools:
  save_clipboard_image(directory?, filename?, image_format?) ->
      writes the clipboard image to <directory>/<filename>.<png|jpg> and
      returns the absolute path.
  clipboard_has_image() -> True if the clipboard currently holds an image.

By default images are written to the current working directory (the folder the
agent runs from); this can be overridden per call or via the
CLIPGRAB_DEFAULT_DIR environment variable.
"""
from __future__ import annotations

import datetime as _dt
import io
import os
import shutil
import subprocess
from pathlib import Path

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("clipgrab")


# --------------------------------------------------------------------------- #
# Clipboard access
# --------------------------------------------------------------------------- #
def read_clipboard_image():
    """Return a PIL.Image from the clipboard, or None.

    Uses Pillow's ImageGrab where supported (Windows / macOS, and Linux with a
    recent Pillow). Falls back to native CLI helpers on Linux when ImageGrab is
    not available. A list result (file paths) is treated as "no image".
    """
    try:
        from PIL import ImageGrab
    except ImportError:
        return _linux_clipboard_image_fallback()

    try:
        grabbed = ImageGrab.grabclipboard()
    except Exception:
        return _linux_clipboard_image_fallback()

    if isinstance(grabbed, list):
        return None
    return grabbed


def _linux_clipboard_image_fallback():
    """Try wl-paste / xclip to pull a PNG out of the clipboard on Linux."""
    from PIL import Image

    candidates = []
    if shutil.which("wl-paste"):
        candidates.append(["wl-paste", "--type", "image/png"])
    if shutil.which("xclip"):
        candidates.append(
            ["xclip", "-selection", "clipboard", "-t", "image/png", "-o"]
        )

    for cmd in candidates:
        try:
            result = subprocess.run(cmd, capture_output=True, timeout=10)
        except Exception:
            continue
        if result.returncode == 0 and result.stdout:
            try:
                return Image.open(io.BytesIO(result.stdout))
            except Exception:
                continue
    return None


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _default_directory() -> Path:
    """Folder used when the caller does not specify one.

    Defaults to the current working directory (the folder the user/agent runs
    from). Can be overridden by setting CLIPGRAB_DEFAULT_DIR.
    """
    override = os.environ.get("CLIPGRAB_DEFAULT_DIR")
    return Path(override).expanduser() if override else Path.cwd()


def _resolve_directory(directory: str | None) -> Path:
    target = Path(directory).expanduser() if directory else _default_directory()
    target.mkdir(parents=True, exist_ok=True)
    return target


def _normalise_format(image_format: str | None, filename: str | None) -> str:
    fmt = (image_format or "").strip().lower()
    if not fmt and filename:
        fmt = Path(filename).suffix.lstrip(".").lower()
    if fmt in ("jpg", "jpeg"):
        return "jpg"
    return "png"


# --------------------------------------------------------------------------- #
# Tools
# --------------------------------------------------------------------------- #
@mcp.tool()
def save_clipboard_image(
    directory: str | None = None,
    filename: str | None = None,
    image_format: str = "png",
) -> str:
    """Save the image currently on the system clipboard to a file.

    Args:
        directory: Folder to write into. Defaults to the current working
            directory (the folder the user is in). Created if missing.
        filename: Output file name. If omitted, a timestamped name is used.
            Any extension is overridden to match ``image_format``.
        image_format: ``"png"`` (default) or ``"jpg"``.

    Returns:
        The absolute path of the written image file.

    Raises:
        RuntimeError: if the clipboard does not contain an image.
    """
    image = read_clipboard_image()
    if image is None:
        raise RuntimeError(
            "Clipboard does not contain an image (copy an image and try again)."
        )

    fmt = _normalise_format(image_format, filename)
    out_dir = _resolve_directory(directory)

    if filename:
        stem = Path(filename).stem or "clipboard"
    else:
        stem = _dt.datetime.now().strftime("clipboard-%Y%m%d-%H%M%S")

    out_path = out_dir / f"{stem}.{fmt}"

    if fmt == "jpg" and image.mode in ("RGBA", "P", "LA"):
        image = image.convert("RGB")

    image.save(out_path, format="JPEG" if fmt == "jpg" else "PNG")
    return str(out_path.resolve())


@mcp.tool()
def clipboard_has_image() -> bool:
    """Return True if the system clipboard currently holds an image."""
    return read_clipboard_image() is not None


def main() -> None:
    os.environ.setdefault("PYTHONUNBUFFERED", "1")
    mcp.run()


if __name__ == "__main__":
    main()
