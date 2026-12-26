"""Catalog generation: validate, render, print, report."""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from .assets import IconLibrary
from .config import Config
from .models import Card, Code, Issue
from .print_layout import encode_for_pdf, write_pdf
from .renderer import crop_to_trim
from .renderers import OUTPUT_FOLDERS, TEMPLATES
from .validation import check_layout, validate_cards

REPORT = "generation_report.json"
FAILED_REPORT = "validation_report.json"


@dataclass(frozen=True)
class Result:
    ok: bool
    issues: list[Issue]
    report: dict
    report_path: Path


def validate(cards: list[Card], config: Config) -> tuple[IconLibrary, list[Issue]]:
    icons = IconLibrary(config.paths.icons)
    check_layout(config, icons)
    return icons, validate_cards(cards, config, icons)


def generate(cards: list[Card], config: Config, output: Path, mode: str) -> Result:
    icons, issues = validate(cards, config)
    output.mkdir(parents=True, exist_ok=True)
    if mode == "strict" and issues:
        # Leave any earlier deck and its report alone; they still belong together.
        report = _report(cards, issues, mode, "validation_failed", [], {}, {})
        _write_json(output / FAILED_REPORT, report)
        return Result(False, issues, report, output / FAILED_REPORT)

    skipped = {issue.card for issue in issues if issue.skip}
    renderable = [card for card in cards if card not in skipped]
    # Build everything aside first, so an unexpected failure cannot leave a partial deck.
    with tempfile.TemporaryDirectory(dir=output, prefix=".build-") as temp:
        build = Path(temp)
        for folder in (*OUTPUT_FOLDERS.values(), "print"):
            (build / folder).mkdir()

        def render(card: Card) -> bytes:
            image = TEMPLATES[card.card_type].render(card, config, icons).image
            dpi = (config.card.dpi, config.card.dpi)
            crop_to_trim(image, config).save(build / _card_path(card), "PNG", dpi=dpi)
            return encode_for_pdf(image, config)

        with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 1)) as pool:
            images = list(pool.map(render, renderable))
        pages, pdfs = {}, {}
        for paper in config.print.papers if images else ():
            pdfs[paper] = f"print/deck_{paper}.pdf"
            pages[paper] = write_pdf(build / pdfs[paper], images, config, paper)

        report = _report(cards, issues, mode, "complete" if not skipped else "incomplete",
                         renderable, pdfs, pages)
        _remove_previous(output)
        for relative in [*(_card_path(c) for c in renderable), *pdfs.values()]:
            (output / relative).parent.mkdir(exist_ok=True)
            shutil.move(build / relative, output / relative)
        _write_json(output / REPORT, report)
    return Result(True, issues, report, output / REPORT)


def _card_path(card: Card) -> str:
    return f"{OUTPUT_FOLDERS[card.card_type]}/{card.stem}.png"


def _remove_previous(output: Path) -> None:
    """Delete exactly the files that the previous run reported as its output."""
    (output / FAILED_REPORT).unlink(missing_ok=True)
    try:
        previous = json.loads((output / REPORT).read_text(encoding="utf-8"))
        files = [*previous["output_files"]["cards"].values(), *previous["output_files"]["pdfs"].values()]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return
    allowed = {(output / folder).resolve() for folder in (*OUTPUT_FOLDERS.values(), "print")}
    for name in files:
        path = (output / str(name)).resolve()
        if path.parent in allowed and path.suffix in (".png", ".pdf"):
            path.unlink(missing_ok=True)


def _report(cards: list[Card], issues: list[Issue], mode: str, status: str,
            rendered: list[Card], pdfs: dict[str, str], pages: dict[str, int]) -> dict:
    reasons: dict[Card, list[str]] = {}
    for issue in issues:
        if issue.skip:
            reasons.setdefault(issue.card, []).append(issue.message)
    if status == "validation_failed":  # nothing was rendered, whatever the reason
        skipped = [{"filename": c.filename, "row": c.row,
                    "reasons": [i.message for i in issues if i.card == c]
                    or ["strict validation of the catalog failed"]} for c in cards]
    else:
        skipped = [{"filename": c.filename, "row": c.row, "reasons": r} for c, r in reasons.items()]
    return {
        "mode": mode,
        "status": status,
        "summary": {
            "total_entries": len(cards),
            "rendered": len(rendered),
            "skipped": len(skipped),
            "issues": len(issues),
        },
        "skipped_cards": skipped,
        "issues": {
            code.value: [{"filename": i.card.filename, "row": i.card.row, "message": i.message}
                         for i in issues if i.code is code]
            for code in Code
        },
        "output_files": {"cards": {c.filename: _card_path(c) for c in rendered}, "pdfs": pdfs},
        "pdf_page_counts": pages,
    }


def _write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8", newline="\n")
