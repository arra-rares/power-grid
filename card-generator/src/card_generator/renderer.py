"""Drawing surface and layout helpers shared by the card templates."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

from PIL import Image, ImageDraw

from .assets import IconLibrary, font_for_height, load_cover, rasterize_svg
from .config import Color, Config, IconText, SymbolCard
from .models import Card, Rect


class LayoutError(Exception):
    """Content does not fit in its configured area."""


def layout_row(sizes: Sequence[tuple[float, float]], gaps: Sequence[float], area_x: float,
               area_width: float, center_y: float, min_scale: float,
               align: str = "center", max_overlap: float = 0) -> list[Rect]:
    """Place boxes side by side. If they are too wide, first let neighbours overlap by up
    to `max_overlap` of their width, then shrink all of them together."""
    if not sizes:
        return []
    excess = sum(w for w, _ in sizes) + sum(gaps) - area_width
    if excess > 0 and max_overlap and gaps:
        limit = max_overlap * min(w for w, _ in sizes)
        gaps = [max(gap - excess / len(gaps), -limit) for gap in gaps]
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
    """An icon, optionally with text on top, or just text, at a fixed position."""

    icon: str | None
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


def symbol_row(card: SymbolCard, config: Config, icons: IconLibrary) -> list[Placement]:
    """The centred symbols of utility and event cards, plus the optional corner symbol."""
    row, number, scale = config.symbol_row, config.number, config.card.dpi / 25.4
    sizes = []
    for item in card.items or []:
        if item.icon:
            height = item.height or row.height
            sizes.append((height * icons.aspect(item.icon), height))
        else:
            height = item.height or number.height
            left, _, right, _ = font_for_height(number.font, height * scale).getbbox(item.text)
            sizes.append(((right - left) / scale + 2 * number.outline, height + 2 * number.outline))
    rects = layout_row(sizes, [row.gap] * (len(sizes) - 1), row.x, row.width, row.center_y,
                       row.min_scale)
    result = [Placement(i.icon, r if i.icon else replace(r, y=r.y + number.offset_y), i.text)
              for i, r in zip(card.items or [], rects)]
    if card.corner:
        result.append(corner_placement(config, icons, card.corner))
    return result


def format_rank(rank: str) -> str:
    return f"{int(rank):02d}"


def rank_rect(config: Config, text: str) -> Rect:
    rank, scale = config.rank, config.card.dpi / 25.4
    font = font_for_height(rank.font, rank.height * scale)
    left, _, right, _ = font.getbbox(text)
    extra = 2 * rank.outline + rank.shadow
    return Rect(rank.x, rank.y, (right - left) / scale + extra, rank.height + extra)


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

    def illustration(self, card: Card, with_band: bool) -> None:
        cfg = self.config.illustration
        box = cfg.bounds if with_band else cfg.full_bounds
        fit = cfg.fit_for(card.filename)
        box = replace(box, y=box.y + fit.offset_y)
        left, top = self._x(box.x), self._y(box.y)
        art = load_cover(self.config.paths.illustrations / card.illustration,
                         self._x(box.right) - left, self._y(box.bottom) - top,
                         fit.anchor_x, fit.anchor_y, fit.zoom)
        self.image.paste(art, (left, top), art if art.mode == "RGBA" else None)

    def frame(self, band: Sequence[Color] | None) -> None:
        """Draw the frame out to the bleed edge and, inside it, the band (one stripe per colour)."""
        full, frame, w = self.config.card.full, self.config.frame, self.config.window
        r = frame.corner_radius if frame.border else 0
        window = (f"M{w.x + r} {w.y} H{w.right - r} A{r} {r} 0 0 1 {w.right} {w.y + r} "
                  f"V{w.bottom - r} A{r} {r} 0 0 1 {w.right - r} {w.bottom} "
                  f"H{w.x + r} A{r} {r} 0 0 1 {w.x} {w.bottom - r} "
                  f"V{w.y + r} A{r} {r} 0 0 1 {w.x + r} {w.y} Z")
        line = f'stroke="{frame.keyline_color}" stroke-width="{frame.keyline}"'
        parts = []
        if band:
            top, stripe = self.config.artwork(True).bottom, self.config.band.height / len(band)
            # each stripe runs to the bottom, so no artwork shines through between two of them
            parts = [f'<rect x="{w.x}" y="{top + i * stripe}" width="{w.width}" '
                     f'height="{w.bottom - top - i * stripe}" fill="{color}"/>'
                     for i, color in enumerate(band)]
            parts.append(f'<path d="M{w.x} {top} H{w.right}" {line}/>')
        outer = f"M{full.x} {full.y} H{full.right} V{full.bottom} H{full.x} Z"
        parts.append(f'<path d="{outer} {window}" fill="{frame.color}" fill-rule="evenodd"/>')
        parts.append(f'<path d="{window}" fill="none" {line}/>')
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{full.x} {full.y} '
               f'{full.width} {full.height}">{"".join(parts)}</svg>')
        overlay = rasterize_svg(svg, *self.image.size)
        self.image.paste(overlay, (0, 0), overlay)

    def rank(self, text: str) -> None:
        rank = self.config.rank
        rect = rank_rect(self.config, text)
        x = rect.x + (rect.width - rank.shadow) / 2
        y = rect.y + (rect.height - rank.shadow) / 2
        for offset, color in ((rank.shadow, rank.outline_color), (0, rank.color)):
            self._text(text, x + offset, y + offset, rank.height, None, rank.font, color,
                       rank.outline, rank.outline_color)

    def place(self, item: Placement) -> None:
        rect = item.rect
        if item.icon is None:
            n = self.config.number
            outline = n.outline * min(1, rect.height / (n.height + 2 * n.outline))
            self._text(item.text, rect.x + rect.width / 2, rect.y + rect.height / 2,
                       rect.height - 2 * outline, rect.width - 2 * outline, n.font, n.color,
                       outline, n.outline_color)
            return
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
