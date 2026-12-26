"""Event template: artwork, event symbol and the symbol row configured for the card."""
from __future__ import annotations

from ..assets import IconLibrary
from ..config import Config
from ..models import Card, Rect
from ..renderer import Canvas, Placement, symbol_row


def plan(card: Card, config: Config, icons: IconLibrary) -> list[Placement]:
    mark = config.event_symbol
    rect = Rect(mark.x, mark.y, mark.height * icons.aspect(mark.icon), mark.height)
    return [Placement(mark.icon, rect), *symbol_row(config.event.cards[card.special], config, icons)]


def render(card: Card, config: Config, icons: IconLibrary) -> Canvas:
    canvas = Canvas(config, icons)
    band = card.family or config.event.cards[card.special].band
    canvas.illustration(card, with_band=band is not None)
    canvas.frame(config.palette[band] if band else None)
    for item in plan(card, config, icons):
        canvas.place(item)
    return canvas
