"""CSV parsing."""
from __future__ import annotations

import csv
from dataclasses import fields
from pathlib import Path

from .models import Card


class CatalogError(Exception):
    """The CSV cannot be read as a card catalog."""


COLUMNS = [f.name for f in fields(Card) if f.name != "row"]
OPTIONAL_COLUMNS = {"family"}


def load_cards(path: Path) -> list[Card]:
    try:
        with open(path, encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle, strict=True)
            header = reader.fieldnames or []
            missing = [c for c in COLUMNS if c not in header and c not in OPTIONAL_COLUMNS]
            unknown = [c for c in header if c not in COLUMNS]
            if missing:
                raise CatalogError(f"{path}: missing columns: {', '.join(missing)}")
            if unknown or len(set(header)) != len(header):
                raise CatalogError(f"{path}: unknown or repeated columns in header: {header}")
            cards = []
            for record in reader:
                if None in record or None in record.values():
                    raise CatalogError(f"{path}:{reader.line_num}: wrong number of fields")
                values = {key: value.strip() for key, value in record.items()}
                if any(values.values()):
                    cards.append(Card(row=reader.line_num, **values))
    except (OSError, UnicodeDecodeError, csv.Error) as error:
        raise CatalogError(f"cannot read {path}: {error}") from error
    if not cards:
        raise CatalogError(f"{path}: the catalog is empty")
    return cards
