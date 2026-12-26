"""Loading of SVG icons, fonts and illustrations. Source files are only ever read."""
from __future__ import annotations

import io
import math
import re
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

import resvg_py
from PIL import Image, ImageFont

_PROBE_SIZE = 1000


class AssetError(Exception):
    pass


def rasterize_svg(svg: str, width: int, height: int) -> Image.Image:
    data = bytes(resvg_py.svg_to_bytes(
        svg_string=svg, width=width, height=height, skip_system_fonts=True))
    with Image.open(io.BytesIO(data)) as image:
        return image.convert("RGBA")


class IconLibrary:
    """SVG files by name; `coal` is `<folder>/coal.svg`."""

    def __init__(self, folder: Path):
        self.folder = folder
        self._sources: dict[str, tuple[str, float]] = {}
        self._images: dict[tuple[str, int], Image.Image] = {}

    def _source(self, name: str) -> tuple[str, float]:
        if name not in self._sources:
            path = self.folder / f"{name}.svg"
            try:
                svg = path.read_text(encoding="utf-8")
                view_box = ET.fromstring(svg).get("viewBox", "")
                _, _, width, height = map(float, re.split(r"[\s,]+", view_box.strip()))
                if not (width > 0 and height > 0):
                    raise ValueError("empty viewBox")
                rasterize_svg(svg, 16, 16)
            except FileNotFoundError:
                raise AssetError(f"icon not found: {path}") from None
            except (OSError, ValueError, ET.ParseError) as error:
                raise AssetError(f"invalid icon {path}: {error}") from error
            self._sources[name] = (svg, width / height)
        return self._sources[name]

    def aspect(self, name: str) -> float:
        """Width divided by height."""
        return self._source(name)[1]

    def image(self, name: str, height_px: int) -> Image.Image:
        key = (name, height_px)
        if key not in self._images:
            svg, aspect = self._source(name)
            self._images[key] = rasterize_svg(svg, max(1, round(height_px * aspect)), height_px)
        return self._images[key]


@lru_cache(maxsize=None)
def _digit_height_ratio(font: Path) -> float:
    _, top, _, bottom = ImageFont.truetype(font, _PROBE_SIZE).getbbox("0")
    return (bottom - top) / _PROBE_SIZE


@lru_cache(maxsize=None)
def font_for_height(font: Path, digit_height_px: float) -> ImageFont.FreeTypeFont:
    """Font sized so that the digit 0 is `digit_height_px` tall."""
    return ImageFont.truetype(font, max(1, digit_height_px / _digit_height_ratio(font)))


def check_illustration(path: Path) -> None:
    if not path.is_file():
        raise AssetError(f"illustration not found: {path.name}")
    try:
        with Image.open(path) as image:
            image.verify()
    except Exception as error:  # Pillow raises many types for damaged files
        raise AssetError(f"unreadable illustration {path.name}: {error}") from error


def load_cover(path: Path, width: int, height: int,
               anchor_x: float, anchor_y: float, zoom: float) -> Image.Image:
    """Scale an illustration to cover width x height, cropping but never distorting."""
    with Image.open(path) as source:
        image = source.convert("RGBA") if "A" in source.getbands() else source.convert("RGB")
    scale = max(width / image.width, height / image.height) * zoom
    crop_w = min(width / scale, image.width)
    crop_h = min(height / scale, image.height)
    left = (image.width - crop_w) * anchor_x
    top = (image.height - crop_h) * anchor_y
    assert math.isclose(crop_w / crop_h, width / height, rel_tol=1e-6)
    return image.resize((width, height), Image.Resampling.LANCZOS,
                        box=(left, top, left + crop_w, top + crop_h))
