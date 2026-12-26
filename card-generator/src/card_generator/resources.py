"""Interpretation of the CSV `resources` and `consumption` columns."""
from __future__ import annotations

from collections.abc import Iterable

from .models import Requirement


class ResourceError(ValueError):
    pass


def _key(combination: str) -> tuple[str, ...]:
    return tuple(sorted(part.strip() for part in combination.split("+")))


def parse_requirements(
    resources: str, consumption: str, known_kinds: Iterable[str]
) -> list[Requirement]:
    """Return the separate requirements of a plant; empty for resource-free plants.

    `coal+oil` / `2`  -> two units, each either coal or oil
    `uranium;any` / `1;1` -> one uranium AND one unit of anything
    """
    if not resources:
        raise ResourceError("resources is empty (use 'none' for resource-free plants)")
    if not consumption:
        raise ResourceError(f"consumption is empty for resources '{resources}'")
    if resources == "none":
        if consumption != "0":
            raise ResourceError(f"resource-free plant has consumption '{consumption}'")
        return []

    kinds = {_key(kind): kind for kind in known_kinds}
    groups, quantities = resources.split(";"), consumption.split(";")
    if len(groups) != len(quantities):
        raise ResourceError(
            f"resources '{resources}' and consumption '{consumption}' have different lengths"
        )
    requirements = []
    for group, quantity in zip(groups, quantities):
        kind = kinds.get(_key(group))
        if kind is None:
            raise ResourceError(f"unknown resource combination '{group.strip()}'")
        quantity = quantity.strip()
        if not (quantity.isascii() and quantity.isdigit()) or int(quantity) < 1:
            raise ResourceError(f"invalid quantity '{quantity}' for '{group.strip()}'")
        requirements.append(Requirement(kind, int(quantity)))
    return requirements
