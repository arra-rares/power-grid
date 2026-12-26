"""Utility template: purchase cost plus the symbol row configured for the card."""
from __future__ import annotations

from ..assets import IconLibrary
from ..config import Config
from ..models import Card
from ..renderer import Canvas, Placement, format_rank, symbol_row


def plan(card: Card, config: Config, icons: IconLibrary) -> list[Placement]:
    return symbol_row(config.utility.cards[card.special], config, icons)


def render(card: Card, config: Config, icons: IconLibrary) -> Canvas:
    canvas = Canvas(config, icons)
    band = card.family or config.utility.cards[card.special].band
    canvas.illustration(card, with_band=band is not None)
    canvas.frame(config.palette[band] if band else None)
    if int(card.rank) or not config.utility.hide_zero_cost:
        canvas.rank(format_rank(card.rank))
    for item in plan(card, config, icons):
        canvas.place(item)
    return canvas
