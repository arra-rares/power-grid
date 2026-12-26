"""Utility template: purchase cost plus the symbol row configured for the card."""
from __future__ import annotations

from ..assets import IconLibrary
from ..config import Config
from ..models import Card
from ..renderer import Canvas, Placement, corner_placement, format_rank, layout_row


def plan(card: Card, config: Config, icons: IconLibrary) -> list[Placement]:
    cfg = config.utility
    spec = cfg.cards[card.special]
    heights = [cfg.arrow_height if i.icon == config.arrow.icon else cfg.height for i in spec.items]
    sizes = [(h * icons.aspect(i.icon), h) for i, h in zip(spec.items, heights)]
    rects = layout_row(sizes, [cfg.gap] * (len(sizes) - 1), cfg.x, cfg.width,
                       config.band.center_y, cfg.min_scale)
    result = [Placement(i.icon, r, i.text) for i, r in zip(spec.items, rects)]
    if spec.corner:
        result.append(corner_placement(config, icons, spec.corner))
    return result


def render(card: Card, config: Config, icons: IconLibrary) -> Canvas:
    canvas = Canvas(config, icons)
    canvas.illustration(card, config.illustration.bounds)
    canvas.frame(config.palette[card.family or config.utility.palette], with_band=True)
    if int(card.rank) or not config.utility.hide_zero_cost:
        canvas.rank(format_rank(card.rank))
    for item in plan(card, config, icons):
        canvas.place(item)
    return canvas
