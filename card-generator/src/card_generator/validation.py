"""Layout and catalog validation, performed before anything is rendered."""
from __future__ import annotations

import re
from collections import Counter

from .assets import AssetError, IconLibrary, check_illustration
from .config import Config, ConfigError
from .models import Card, Code, Issue, Rect
from .print_layout import page_grid
from .renderer import LayoutError, corner_placement, placed, rank_rect
from .renderers import OUTPUT_FOLDERS, TEMPLATES, plant
from .resources import ResourceError


def check_layout(config: Config, icons: IconLibrary) -> None:
    """Raise ConfigError if configured elements collide or leave their area."""
    card, safe = config.card, config.card.safe
    if safe.width <= 0 or safe.height <= 0:
        raise ConfigError("card.safe_margin: no safe area is left")
    for with_band in (True, False):
        window = config.window(with_band)
        if window.width <= 0 or window.height <= 0:
            raise ConfigError("frame/band: no room is left for the illustration")
        name, bounds = (("illustration", config.illustration.bounds) if with_band
                        else ("event", config.event.bounds))
        if not bounds.contains(window):
            raise ConfigError(f"{name}.bounds: must contain the whole illustration window")

    band = Rect(0, card.height - config.band.height, card.width, config.band.height)
    res, util, center = config.resource_icons, config.utility, config.band.center_y
    boxes = {
        "rank": rank_rect(config, "00"),
        "resource_icons": Rect(res.x, center - res.height / 2, res.width, res.height),
        "utility": Rect(util.x, center - util.height / 2, util.width, util.height),
    }
    try:  # a missing icon is reported per card, so it is not a layout error
        for name in ("arrow", "house"):
            spec = getattr(config, name)
            boxes[name] = placed(icons, spec.icon, spec.x, center, spec.height).rect
        bonus = config.bonus
        boxes["bonus"] = placed(icons, config.house.icon, card.width - bonus.right - bonus.height,
                                bonus.center_y, bonus.height).rect
        boxes["corner_symbol"] = corner_placement(config, icons, config.plus_icons.green).rect
    except AssetError:
        pass
    for name, box in boxes.items():
        if not safe.contains(box):
            raise ConfigError(f"{name}: extends outside the safe area")
        if name not in ("rank", "corner_symbol", "bonus") and not band.contains(box):
            raise ConfigError(f"{name}: extends outside the information band")
    for a, b in (("resource_icons", "arrow"), ("arrow", "house"), ("resource_icons", "house"),
                 ("rank", "corner_symbol"), ("bonus", "house"), ("bonus", "corner_symbol")):
        if a in boxes and b in boxes and boxes[a].overlaps(boxes[b]):
            raise ConfigError(f"{a} and {b} overlap")
    for name in config.print.papers:
        page_grid(config, name)


def validate_cards(cards: list[Card], config: Config, icons: IconLibrary) -> list[Issue]:
    ids = Counter(card.filename.casefold() for card in cards)
    outputs = Counter((card.card_type, card.stem.casefold()) for card in cards)
    issues = []
    for card in cards:
        found = _check_card(card, config, icons)
        if card.filename and ids[card.filename.casefold()] > 1:
            found.append((Code.DUPLICATE_ID, f"filename '{card.filename}' is not unique", True))
        elif card.filename and outputs[card.card_type, card.stem.casefold()] > 1:
            found.append((Code.OUTPUT_COLLISION, f"several cards would write '{card.stem}.png'", True))
        issues += [Issue(card, *entry) for entry in found]
    return issues


def _check_card(card: Card, config: Config, icons: IconLibrary) -> list[tuple[Code, str, bool]]:
    found: list[tuple[Code, str, bool]] = []

    def add(code: Code, message: str, skip: bool = True) -> None:
        found.append((code, message, skip))

    if not card.filename:
        add(Code.MISSING_METADATA, "filename is empty")
    elif re.search(r'[<>:"/\\|?*\x00-\x1f]', card.filename) or not card.stem.strip("."):
        add(Code.INVALID_METADATA, "filename is not a plain file name")

    if card.card_type not in OUTPUT_FOLDERS:
        add(Code.UNSUPPORTED_TYPE, f"unsupported card_type '{card.card_type}'")
        return found

    if not card.illustration:
        add(Code.MISSING_ILLUSTRATION, "no illustration assigned")
    else:
        try:
            check_illustration(config.paths.illustrations / card.illustration)
        except AssetError as error:
            add(Code.MISSING_ILLUSTRATION, str(error))

    if card.family and card.family not in config.palette:
        add(Code.INVALID_METADATA, f"family '{card.family}' is not defined in the palette")

    before_plan = len(found)
    if card.card_type in ("plant", "utility"):
        _check_number(card.rank, "rank", 0, 99, add)
    if card.card_type == "plant":
        _check_number(card.cities, "cities", 1, 99, add)
        if card.special and card.special not in config.special_plants:
            add(Code.MISSING_METADATA, f"special '{card.special}' is not defined in special_plants")
        else:
            try:
                plant.requirements(card, config)
            except ResourceError as error:
                add(Code.INVALID_RESOURCES, str(error))
    elif card.card_type == "utility":
        if not card.special:
            add(Code.MISSING_METADATA, "special is empty")
        elif card.special not in config.utility.cards:
            add(Code.MISSING_METADATA, f"special '{card.special}' is not defined in utility.cards")

    if len(found) == before_plan:
        try:
            for item in TEMPLATES[card.card_type].plan(card, config, icons):
                if not config.card.safe.contains(item.rect):
                    raise LayoutError(f"symbol '{item.icon}' extends outside the safe area")
        except AssetError as error:
            add(Code.MISSING_ASSET, str(error))
        except LayoutError as error:
            add(Code.INVALID_RESOURCES, str(error))

    if card.card_type != "plant":
        if card.plus not in ("", "X"):
            add(Code.INVALID_METADATA, f"plus '{card.plus}' is not supported on {card.card_type} cards")
    elif card.plus in ("", "unknown"):
        add(Code.UNRESOLVED_PLUS, f"plus is '{card.plus}'; expected X, red or green", skip=False)
    elif card.plus not in ("X", "red", "green"):
        add(Code.INVALID_METADATA, f"plus '{card.plus}' is not X, red, green or unknown")
    return found


def _check_number(value: str, name: str, low: int, high: int, add) -> None:
    if not value:
        add(Code.MISSING_METADATA, f"{name} is empty")
    elif not (value.isascii() and value.isdigit()) or not low <= int(value) <= high:
        add(Code.INVALID_METADATA, f"{name} '{value}' is not a whole number from {low} to {high}")
