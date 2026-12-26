"""Power plant template."""
from __future__ import annotations

from dataclasses import replace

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
    width = cfg.width - (config.bonus.shift if special and special.bonus else 0)

    if special and special.symbol:
        size = (cfg.height * icons.aspect(special.symbol), cfg.height)
        [rect] = layout_row([size], [], cfg.x, width, cfg.center_y, cfg.min_scale, "right")
        return [Placement(special.symbol, rect)]

    names: list[str] = []
    lifts: list[float] = []
    gaps: list[float] = []
    needs = [(config.resources[n.kind], n.quantity) for n in requirements(card, config)]
    for index, (kind, quantity) in enumerate(needs):
        if index:
            gaps.append(cfg.group_gap)
        names += [kind.icon] * quantity
        lifts += [kind.stagger * (i % 2) if quantity > 2 else 0 for i in range(quantity)]
        gaps += [cfg.group_gap if kind.spaced else cfg.gap] * (quantity - 1)
    apart = len(needs) > 1 or any(kind.spaced for kind, _ in needs)
    sizes = [(cfg.height * icons.aspect(n), cfg.height) for n in names]
    rects = layout_row(sizes, gaps, cfg.x, width, cfg.center_y, cfg.min_scale, "right",
                       0 if apart else cfg.max_overlap)
    if apart and rects and rects[0].height < cfg.height:  # small icons line up with the arrow
        rects = [replace(r, y=r.y + config.arrow.center_y - cfg.center_y) for r in rects]
    row = [Placement(n, replace(r, y=r.y - lift)) for n, r, lift in zip(names, rects, lifts)]
    # raised icons stand behind their neighbours, lowered ones in front
    return [row[i] for i in sorted(range(len(row)), key=lambda i: (-lifts[i], i))]


def bonus_row(icon: str, config: Config, icons: IconLibrary) -> list[Placement]:
    cfg = config.bonus
    plus = placed(icons, cfg.plus_icon, cfg.x, cfg.center_y, cfg.plus_height)
    return [plus, placed(icons, icon, plus.rect.right + cfg.gap, cfg.center_y, cfg.height)]


def plan(card: Card, config: Config, icons: IconLibrary) -> list[Placement]:
    special = config.special_plants.get(card.special)
    bonus = special.bonus if special else None
    shift = config.bonus.shift if bonus else 0
    arrow, house = config.arrow, config.house
    result = consumption_row(card, config, icons)
    result.append(placed(icons, arrow.icon, arrow.x - shift, arrow.center_y, arrow.height))
    result.append(placed(icons, house.icon, house.x - shift, house.center_y, house.height,
                         str(int(card.cities))))
    if bonus:
        result += bonus_row(bonus, config, icons)
    if card.plus in config.plus_icons:
        result.append(corner_placement(config, icons, config.plus_icons[card.plus]))
    return result


def render(card: Card, config: Config, icons: IconLibrary) -> Canvas:
    canvas = Canvas(config, icons)
    canvas.illustration(card, with_band=True)
    canvas.frame(config.palette[palette_name(card, config)])
    canvas.rank(format_rank(card.rank))
    for item in plan(card, config, icons):
        canvas.place(item)
    return canvas
