"""Plain data shared by all stages."""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from pathlib import PurePath


@dataclass(frozen=True)
class Card:
    """One CSV row. Values stay as written; interpretation happens later."""

    row: int
    filename: str
    card_type: str
    rank: str = ""
    resources: str = ""
    consumption: str = ""
    cities: str = ""
    variant: str = ""
    plus: str = ""
    special: str = ""
    illustration: str = ""
    family: str = ""  # optional column: palette override

    @property
    def stem(self) -> str:
        return PurePath(self.filename).stem


@dataclass(frozen=True)
class Requirement:
    """`quantity` units of one resource kind (a kind may be a flexible hybrid)."""

    kind: str
    quantity: int


@dataclass(frozen=True)
class Rect:
    """Millimetres, origin at the top-left corner of the finished card."""

    x: float
    y: float
    width: float
    height: float

    @property
    def right(self) -> float:
        return self.x + self.width

    @property
    def bottom(self) -> float:
        return self.y + self.height

    def contains(self, other: Rect, eps: float = 1e-6) -> bool:
        return (
            other.x >= self.x - eps and other.y >= self.y - eps
            and other.right <= self.right + eps and other.bottom <= self.bottom + eps
        )

    def overlaps(self, other: Rect, eps: float = 1e-6) -> bool:
        return (
            self.x < other.right - eps and other.x < self.right - eps
            and self.y < other.bottom - eps and other.y < self.bottom - eps
        )


class Code(StrEnum):
    """Issue categories; the values are the keys used in the generation report."""

    MISSING_ILLUSTRATION = "missing_illustrations"
    MISSING_ASSET = "missing_graphical_assets"
    INVALID_RESOURCES = "invalid_resource_rules"
    UNRESOLVED_PLUS = "unresolved_plus_modifiers"
    MISSING_METADATA = "missing_required_metadata"
    INVALID_METADATA = "invalid_metadata"
    DUPLICATE_ID = "duplicate_identifiers"
    OUTPUT_COLLISION = "output_filename_collisions"
    UNSUPPORTED_TYPE = "unsupported_card_categories"


@dataclass(frozen=True)
class Issue:
    """A problem with one card. All issues fail strict mode; `skip` ones also
    prevent the card from being rendered in preview mode."""

    card: Card
    code: Code
    message: str
    skip: bool = True
