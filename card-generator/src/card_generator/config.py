"""Typed view of layout.yaml. The dataclasses mirror the YAML structure exactly."""
from __future__ import annotations

import re
import types
import typing
from dataclasses import dataclass, fields, is_dataclass
from pathlib import Path
from typing import Literal, NewType

import yaml

from .models import Rect

Color = NewType("Color", str)
MM_PER_INCH = 25.4


class ConfigError(Exception):
    """The layout configuration is invalid."""


@dataclass(frozen=True)
class Paths:
    cards_csv: Path
    illustrations: Path
    icons: Path


@dataclass(frozen=True)
class CardSize:
    width: float
    height: float
    bleed: float
    safe_margin: float
    dpi: int

    @property
    def trim(self) -> Rect:
        return Rect(0, 0, self.width, self.height)

    @property
    def full(self) -> Rect:
        """Finished card plus bleed."""
        b = self.bleed
        return Rect(-b, -b, self.width + 2 * b, self.height + 2 * b)

    @property
    def safe(self) -> Rect:
        m = self.safe_margin
        return Rect(m, m, self.width - 2 * m, self.height - 2 * m)

    def px(self, mm: float) -> int:
        return round(mm * self.dpi / MM_PER_INCH)


@dataclass(frozen=True)
class Frame:
    border: float
    corner_radius: float
    keyline: float
    keyline_color: Color


@dataclass(frozen=True)
class Fit:
    anchor_x: float
    anchor_y: float
    zoom: float


@dataclass(frozen=True)
class Illustration:
    bounds: Rect
    anchor_x: float
    anchor_y: float
    zoom: float
    overrides: dict[str, dict[str, float]]

    def fit_for(self, filename: str) -> Fit:
        base = {"anchor_x": self.anchor_x, "anchor_y": self.anchor_y, "zoom": self.zoom}
        return Fit(**(base | self.overrides.get(filename, {})))


@dataclass(frozen=True)
class Rank:
    x: float
    y: float
    height: float
    font: Path
    color: Color
    outline: float
    outline_color: Color


@dataclass(frozen=True)
class CornerSymbol:
    right: float
    y: float
    height: float


@dataclass(frozen=True)
class PlusIcons:
    green: str
    red: str


@dataclass(frozen=True)
class Band:
    height: float
    center_y: float


@dataclass(frozen=True)
class ResourceIcons:
    x: float
    width: float
    height: float
    gap: float
    group_gap: float
    separator: str
    separator_height: float
    min_scale: float
    align: Literal["left", "center", "right"]


@dataclass(frozen=True)
class PlacedIcon:
    icon: str
    x: float
    height: float


@dataclass(frozen=True)
class IconText:
    x: float
    y: float
    height: float
    max_width: float
    outline: float
    color: Color
    outline_color: Color
    font: Path


@dataclass(frozen=True)
class ResourceKind:
    icon: str
    palette: str


@dataclass(frozen=True)
class SpecialPlant:
    palette: str | None
    symbol: str | None
    bonus: str | None = None


@dataclass(frozen=True)
class Bonus:
    right: float
    center_y: float
    height: float
    plus_icon: str
    plus_height: float
    gap: float


@dataclass(frozen=True)
class Event:
    palette: str
    bounds: Rect


@dataclass(frozen=True)
class Item:
    icon: str
    text: str | None = None


@dataclass(frozen=True)
class UtilityCard:
    corner: str | None
    items: list[Item]


@dataclass(frozen=True)
class Utility:
    palette: str
    hide_zero_cost: bool
    x: float
    width: float
    height: float
    gap: float
    min_scale: float
    arrow_height: float
    cards: dict[str, UtilityCard]


@dataclass(frozen=True)
class Paper:
    width: float
    height: float


@dataclass(frozen=True)
class Print:
    papers: dict[str, Paper]
    margin: float
    spacing: float
    crop_mark_length: float
    crop_mark_offset: float
    crop_mark_width: float
    image_format: Literal["jpeg", "png"]
    jpeg_quality: int


@dataclass(frozen=True)
class Config:
    paths: Paths
    card: CardSize
    frame: Frame
    illustration: Illustration
    rank: Rank
    corner_symbol: CornerSymbol
    plus_icons: PlusIcons
    band: Band
    resource_icons: ResourceIcons
    arrow: PlacedIcon
    house: PlacedIcon
    icon_text: dict[str, IconText]
    palette: dict[str, Color]
    resources: dict[str, ResourceKind]
    special_plants: dict[str, SpecialPlant]
    bonus: Bonus
    event: Event
    utility: Utility
    print: Print

    def window(self, with_band: bool) -> Rect:
        """Visible illustration area."""
        card, border = self.card, self.frame.border
        bottom = self.band.height if with_band else border
        if border == 0:  # borderless: the artwork itself runs into the bleed
            full = card.full
            height = (card.height - bottom if with_band else full.bottom) - full.y
            return Rect(full.x, full.y, full.width, height)
        return Rect(border, border, card.width - 2 * border, card.height - border - bottom)


def load_config(path: Path) -> Config:
    try:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
        raise ConfigError(f"cannot read {path}: {error}") from error
    return parse_config(data, Path(path).resolve().parent)


def parse_config(data: object, base: Path) -> Config:
    config = _convert(Config, data, "", base)
    _check_values(config)
    return config


def _convert(kind, value, where: str, base: Path):
    """Convert plain YAML data to `kind`, rejecting anything unexpected."""

    def fail(expected: str):
        raise ConfigError(f"{where or 'configuration'}: expected {expected}, got {value!r}")

    origin, args = typing.get_origin(kind), typing.get_args(kind)
    if is_dataclass(kind):
        if not isinstance(value, dict):
            fail("a mapping")
        hints = typing.get_type_hints(kind)
        prefix = f"{where}." if where else ""
        required = {f.name for f in fields(kind) if f.default is not None}
        for name in sorted(required - value.keys()):
            raise ConfigError(f"{prefix}{name}: missing")
        for name in value:
            if name not in hints:
                raise ConfigError(f"{prefix}{name}: unknown setting")
        return kind(**{n: _convert(hints[n], v, prefix + n, base) for n, v in value.items()})
    if origin is dict:
        if not isinstance(value, dict):
            fail("a mapping")
        for key in value:
            if not isinstance(key, str):
                raise ConfigError(f"{where}: key {key!r} must be quoted")
        return {k: _convert(args[1], v, f"{where}.{k}", base) for k, v in value.items()}
    if origin is list:
        if not isinstance(value, list) or not value:
            fail("a non-empty list")
        return [_convert(args[0], v, f"{where}[{i}]", base) for i, v in enumerate(value)]
    if origin is types.UnionType:  # only `X | None` is used
        return None if value is None else _convert(args[0], value, where, base)
    if origin is Literal:
        return value if value in args else fail(" or ".join(args))
    if kind is Color:
        ok = isinstance(value, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", value)
        return value if ok else fail('a colour like "#1a2b3c"')
    if kind is bool:
        return value if isinstance(value, bool) else fail("true or false")
    if kind in (float, int):
        allowed = (int, float) if kind is float else (int,)
        signed = where.endswith(("bounds.x", "bounds.y"))  # may start inside the bleed
        if (isinstance(value, bool) or not isinstance(value, allowed)
                or not (-1e6 if signed else 0) <= value < 1e6):
            fail("a non-negative number" if kind is float else "a non-negative integer")
        return value
    if not isinstance(value, str) or not value:
        fail("a quoted text value")
    return (base / value).resolve() if kind is Path else value


def _check_values(c: Config) -> None:
    def require(condition: bool, message: str) -> None:
        if not condition:
            raise ConfigError(message)

    positive = {
        "card.width": c.card.width, "card.height": c.card.height, "card.dpi": c.card.dpi,
        "rank.height": c.rank.height, "corner_symbol.height": c.corner_symbol.height,
        "resource_icons.height": c.resource_icons.height,
        "resource_icons.separator_height": c.resource_icons.separator_height,
        "bonus.height": c.bonus.height, "bonus.plus_height": c.bonus.plus_height,
        "arrow.height": c.arrow.height, "house.height": c.house.height,
        "utility.height": c.utility.height, "utility.arrow_height": c.utility.arrow_height,
        **{f"icon_text.{k}.height": t.height for k, t in c.icon_text.items()},
        **{f"icon_text.{k}.max_width": t.max_width for k, t in c.icon_text.items()},
    }
    for name, value in positive.items():
        require(value > 0, f"{name}: must be greater than 0")
    for name, scale in (("resource_icons", c.resource_icons.min_scale),
                        ("utility", c.utility.min_scale)):
        require(0 < scale <= 1, f"{name}.min_scale: must be in (0, 1]")
    require(1 <= c.print.jpeg_quality <= 100, "print.jpeg_quality: must be 1-100")
    require(bool(c.print.papers), "print.papers: at least one paper size is required")
    for name in c.print.papers:
        require(re.fullmatch(r"[\w-]+", name) is not None, f"print.papers: bad name {name!r}")
    require(c.rank.font.is_file(), f"rank.font: file not found: {c.rank.font}")
    for name, text in c.icon_text.items():
        require(text.font.is_file(), f"icon_text.{name}.font: file not found: {text.font}")

    for name, override in c.illustration.overrides.items():
        unknown = override.keys() - {"anchor_x", "anchor_y", "zoom"}
        require(not unknown, f"illustration.overrides.{name}: unknown {sorted(unknown)}")
    for name in ["", *c.illustration.overrides]:
        fit = c.illustration.fit_for(name)
        where = f"illustration.overrides.{name}" if name else "illustration"
        require(fit.zoom >= 1, f"{where}.zoom: must be at least 1")
        require(max(fit.anchor_x, fit.anchor_y) <= 1, f"{where}: anchors must be 0-1")

    used = {f"resources.{k}": r.palette for k, r in c.resources.items()}
    used |= {f"special_plants.{k}": s.palette for k, s in c.special_plants.items() if s.palette}
    used |= {"event": c.event.palette, "utility": c.utility.palette, "resource-free plants": "none"}
    for where, name in used.items():
        require(name in c.palette, f"{where}: palette '{name}' is not defined")
    for name, card in c.utility.cards.items():
        for item in card.items:
            require(item.text is None or item.icon in c.icon_text,
                    f"utility.cards.{name}: icon '{item.icon}' has text but no icon_text entry")
    require(c.house.icon in c.icon_text, f"icon_text.{c.house.icon}: missing")
