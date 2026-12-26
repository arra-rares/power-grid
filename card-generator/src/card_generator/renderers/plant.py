"""Power plant template."""
from __future__ import annotations

from ..assets import IconLibrary
from ..config import Config
from ..models import Card, Requirement
from ..renderer import (Canvas, Placement, corner_placement, format_rank, layout_row, placed)
from ..resources import ResourceError, parse_requirements


def requirements(card: Card, config: Config) -> list[Requirement]:
    special = config.special_plants.get(card.special)
    if special and special.symbol:
        if card.resources or card.consumption:
            raise ResourceError(f"'{card.special}' plants must leave resources and consumption empty")
        return []
    return parse_requirements(card.resources, card.consumption, config.resources)


def palette_name(card: Card, config: Config) -> str:
    special = config.special_plants.get(card.special)
    if card.family:
        return card.family
    if special and special.palette:
        return special.palette
    needs = requirements(card, config)
    return config.resources[needs[0].kind].palette if needs else "none"


def consumption_row(card: Card, config: Config, icons: IconLibrary) -> list[Placement]:
    cfg = config.resource_icons
    special = config.special_plants.get(card.special)
    names: list[str] = [special.symbol] if special and special.symbol else []
    gaps: list[float] = []
    for index, need in enumerate(requirements(card, config)):
        if index:
            names.append(cfg.separator)
            gaps += [cfg.group_gap, cfg.group_gap]
        names += [config.resources[need.kind].icon] * need.quantity
        gaps += [cfg.gap] * (need.quantity - 1)
    heights = [cfg.separator_height if n == cfg.separator else cfg.height for n in names]
    sizes = [(h * icons.aspect(n), h) for n, h in zip(names, heights)]
    rects = layout_row(sizes, gaps, cfg.x, cfg.width, config.band.center_y, cfg.min_scale, cfg.align)
    return [Placement(n, r) for n, r in zip(names, rects)]


def bonus_row(icon: str, config: Config, icons: IconLibrary) -> list[Placement]:
    cfg = config.bonus
    width = cfg.height * icons.aspect(icon)
    plus_width = cfg.plus_height * icons.aspect(cfg.plus_icon)
    x = config.card.width - cfg.right - width
    return [placed(icons, cfg.plus_icon, x - cfg.gap - plus_width, cfg.center_y, cfg.plus_height),
            placed(icons, icon, x, cfg.center_y, cfg.height)]


def plan(card: Card, config: Config, icons: IconLibrary) -> list[Placement]:
    center_y = config.band.center_y
    result = consumption_row(card, config, icons)
    result.append(placed(icons, config.arrow.icon, config.arrow.x, center_y, config.arrow.height))
    result.append(placed(icons, config.house.icon, config.house.x, center_y, config.house.height,
                         str(int(card.cities))))
    special = config.special_plants.get(card.special)
    if special and special.bonus:
        result += bonus_row(special.bonus, config, icons)
    if card.plus in ("red", "green"):
        result.append(corner_placement(config, icons, getattr(config.plus_icons, card.plus)))
    return result


def render(card: Card, config: Config, icons: IconLibrary) -> Canvas:
    canvas = Canvas(config, icons)
    canvas.illustration(card, config.illustration.bounds)
    canvas.frame(config.palette[palette_name(card, config)], with_band=True)
    canvas.rank(format_rank(card.rank))
    for item in plan(card, config, icons):
        canvas.place(item)
    return canvas
