"""Event template: artwork and border only."""
from __future__ import annotations

from ..assets import IconLibrary
from ..config import Config
from ..models import Card
from ..renderer import Canvas, Placement


def plan(card: Card, config: Config, icons: IconLibrary) -> list[Placement]:
    return []


def render(card: Card, config: Config, icons: IconLibrary) -> Canvas:
    canvas = Canvas(config, icons)
    canvas.illustration(card, config.event.bounds)
    canvas.frame(config.palette[card.family or config.event.palette], with_band=False)
    return canvas
