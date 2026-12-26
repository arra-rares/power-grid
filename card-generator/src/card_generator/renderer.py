"""Drawing surface and layout helpers shared by the card templates."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from PIL import Image, ImageDraw

from .assets import IconLibrary, font_for_height, load_cover, rasterize_svg
from .config import Color, Config, IconText
from .models import Card, Rect


class LayoutError(Exception):
    """Content does not fit in its configured area."""


def layout_row(sizes: Sequence[tuple[float, float]], gaps: Sequence[float], area_x: float,
               area_width: float, center_y: float, min_scale: float,
               align: str = "center") -> list[Rect]:
    """Place boxes side by side, shrinking all of them together if necessary."""
    if not sizes:
        return []
    natural = sum(w for w, _ in sizes) + sum(gaps)
    scale = min(1.0, area_width / natural)
    if scale < min_scale:
        raise LayoutError(
            f"symbols need scale {scale:.2f} to fit {area_width:g} mm, minimum is {min_scale:g}")
    slack = area_width - natural * scale
    x = area_x + {"left": 0, "center": slack / 2, "right": slack}[align]
    rects = []
    for (width, height), gap in zip(sizes, [*gaps, 0]):
        rects.append(Rect(x, center_y - height * scale / 2, width * scale, height * scale))
        x += (width + gap) * scale
    return rects


@dataclass(frozen=True)
class Placement:
    """An icon, optionally with text on top, at a fixed position."""

    icon: str
    rect: Rect
    text: str | None = None


def placed(icons: IconLibrary, name: str, x: float, center_y: float, height: float,
           text: str | None = None) -> Placement:
    return Placement(
        name, Rect(x, center_y - height / 2, height * icons.aspect(name), height), text)


def corner_placement(config: Config, icons: IconLibrary, name: str) -> Placement:
    corner = config.corner_symbol
    width = corner.height * icons.aspect(name)
    x = config.card.width - corner.right - width
    return Placement(name, Rect(x, corner.y, width, corner.height))


def format_rank(rank: str) -> str:
    return f"{int(rank):02d}"


def rank_rect(config: Config, text: str) -> Rect:
    rank, scale = config.rank, config.card.dpi / 25.4
    font = font_for_height(rank.font, rank.height * scale)
    left, _, right, _ = font.getbbox(text)
    return Rect(rank.x, rank.y, (right - left) / scale + 2 * rank.outline,
                rank.height + 2 * rank.outline)


class Canvas:
    """A card image including bleed, addressed in millimetres from the cut corner."""

    def __init__(self, config: Config, icons: IconLibrary):
        self.config, self.icons = config, icons
        full = config.card.full
        self.image = Image.new(
            "RGB", (config.card.px(full.width), config.card.px(full.height)), "white")

    def _x(self, mm: float) -> int:
        return self.config.card.px(mm + self.config.card.bleed)

    _y = _x

    def illustration(self, card: Card, box: Rect) -> None:
        fit = self.config.illustration.fit_for(card.filename)
        left, top = self._x(box.x), self._y(box.y)
        art = load_cover(self.config.paths.illustrations / card.illustration,
                         self._x(box.right) - left, self._y(box.bottom) - top,
                         fit.anchor_x, fit.anchor_y, fit.zoom)
        self.image.paste(art, (left, top), art if art.mode == "RGBA" else None)

    def frame(self, color: Color, with_band: bool) -> None:
        """Fill everything outside the illustration window, out to the bleed edge."""
        full, frame = self.config.card.full, self.config.frame
        w = self.config.window(with_band)
        r = min(frame.corner_radius, w.width / 2, w.height / 2)
        if frame.border == 0:
            r = 0
        window = (f"M{w.x + r} {w.y} H{w.right - r} A{r} {r} 0 0 1 {w.right} {w.y + r} "
                  f"V{w.bottom - r} A{r} {r} 0 0 1 {w.right - r} {w.bottom} "
                  f"H{w.x + r} A{r} {r} 0 0 1 {w.x} {w.bottom - r} "
                  f"V{w.y + r} A{r} {r} 0 0 1 {w.x + r} {w.y} Z")
        outer = f"M{full.x} {full.y} H{full.right} V{full.bottom} H{full.x} Z"
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" '
               f'viewBox="{full.x} {full.y} {full.width} {full.height}">'
               f'<path d="{outer} {window}" fill="{color}" fill-rule="evenodd"/>'
               f'<path d="{window}" fill="none" stroke="{frame.keyline_color}" '
               f'stroke-width="{frame.keyline}"/></svg>')
        overlay = rasterize_svg(svg, *self.image.size)
        self.image.paste(overlay, (0, 0), overlay)

    def rank(self, text: str) -> None:
        rank = self.config.rank
        rect = rank_rect(self.config, text)
        self._text(text, rect.x + rect.width / 2, rect.y + rect.height / 2, rank.height,
                   None, rank.font, rank.color, rank.outline, rank.outline_color)

    def place(self, item: Placement) -> None:
        rect = item.rect
        icon = self.icons.image(item.icon, max(1, self.config.card.px(rect.height)))
        self.image.paste(icon, (self._x(rect.x), self._y(rect.y)), icon)
        if item.text is not None:
            t: IconText = self.config.icon_text[item.icon]
            self._text(item.text, rect.x + t.x * rect.width, rect.y + t.y * rect.height,
                       t.height * rect.height, t.max_width * rect.width, t.font, t.color,
                       t.outline * rect.height, t.outline_color)

    def _text(self, text: str, center_x: float, center_y: float, height: float,
              max_width: float | None, font_path, color: Color, outline: float,
              outline_color: Color) -> None:
        scale = self.config.card.dpi / 25.4
        font = font_for_height(font_path, height * scale)
        left, _, right, _ = font.getbbox(text)
        if max_width is not None and right - left > max_width * scale:
            font = font_for_height(font_path, height * scale * max_width * scale / (right - left))
            left, _, right, _ = font.getbbox(text)
        _, top, _, bottom = font.getbbox("0")  # same baseline for every digit
        position = (round(self._x(center_x) - (left + right) / 2),
                    round(self._y(center_y) - (top + bottom) / 2))
        ImageDraw.Draw(self.image).text(position, text, font=font, fill=color,
                                        stroke_width=round(outline * scale),
                                        stroke_fill=outline_color)


def crop_to_trim(image: Image.Image, config: Config) -> Image.Image:
    """Finished-size card cut out of an image that includes bleed."""
    size, offset = config.card, config.card.px(config.card.bleed)
    return image.crop((offset, offset, offset + size.px(size.width), offset + size.px(size.height)))
