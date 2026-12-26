"""Print-ready PDF pages. All dimensions are physical; nothing is scaled to fit."""
from __future__ import annotations

import io
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from PIL import Image
from reportlab import rl_config
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas as PdfCanvas

from .config import Config, ConfigError
from .models import Rect

rl_config.useA85 = 0  # raw binary streams instead of 25 % larger ASCII ones


@dataclass(frozen=True)
class PageGrid:
    page_width: float
    page_height: float
    slots: list[Rect]  # finished card areas, origin at the page's top-left corner


def page_grid(config: Config, paper_name: str) -> PageGrid:
    """Best grid for a paper size; portrait wins ties."""
    p, card, paper = config.print, config.card, config.print.papers[paper_name]
    reach = p.crop_mark_offset + p.crop_mark_length
    if p.spacing < reach:
        raise ConfigError("print.spacing: crop marks would reach into the neighbouring bleed area "
                          f"(needs at least {reach:g} mm)")
    cell_w, cell_h = card.full.width, card.full.height

    def count(available: float, cell: float) -> int:
        usable = available - 2 * (p.margin + reach)
        return max(0, int((usable + p.spacing + 1e-9) // (cell + p.spacing)))

    options = []
    for width, height in ((paper.width, paper.height), (paper.height, paper.width)):
        options.append((width, height, count(width, cell_w), count(height, cell_h)))
    width, height, columns, rows = max(options, key=lambda o: o[2] * o[3])
    if not columns * rows:
        raise ConfigError(f"print.papers.{paper_name}: not even one card fits on the page")

    left = (width - columns * cell_w - (columns - 1) * p.spacing) / 2 + card.bleed
    top = (height - rows * cell_h - (rows - 1) * p.spacing) / 2 + card.bleed
    slots = [Rect(left + c * (cell_w + p.spacing), top + r * (cell_h + p.spacing),
                  card.width, card.height)
             for r in range(rows) for c in range(columns)]
    return PageGrid(width, height, slots)


def crop_marks(slot: Rect, config: Config) -> list[tuple[float, float, float, float]]:
    """Eight lines (x1, y1, x2, y2) pointing at the corners of a finished card."""
    p = config.print
    near = config.card.bleed + p.crop_mark_offset
    far = near + p.crop_mark_length
    marks = []
    for y in (slot.y, slot.bottom):
        marks += [(slot.x - far, y, slot.x - near, y), (slot.right + near, y, slot.right + far, y)]
    for x in (slot.x, slot.right):
        marks += [(x, slot.y - far, x, slot.y - near), (x, slot.bottom + near, x, slot.bottom + far)]
    return marks


def encode_for_pdf(image: Image.Image, config: Config) -> bytes:
    buffer = io.BytesIO()
    if config.print.image_format == "jpeg":
        image.save(buffer, "JPEG", quality=config.print.jpeg_quality, subsampling=0)
    else:
        image.save(buffer, "PNG", compress_level=1)
    return buffer.getvalue()


def write_pdf(path: Path, images: Sequence[bytes], config: Config, paper_name: str) -> int:
    """Write the encoded bleed-size card images; returns the number of pages."""
    grid, bleed = page_grid(config, paper_name), config.card.bleed
    height = grid.page_height
    pdf = PdfCanvas(str(path), pagesize=(grid.page_width * mm, height * mm), invariant=1)
    pdf.setTitle(f"Power Grid deck - {paper_name}")
    pdf.setViewerPreference("PrintScaling", "None")
    per_page = len(grid.slots)
    pages = [images[i:i + per_page] for i in range(0, len(images), per_page)]
    for page in pages:
        pdf.setLineWidth(config.print.crop_mark_width * mm)
        for data, slot in zip(page, grid.slots):
            w, h = slot.width + 2 * bleed, slot.height + 2 * bleed
            pdf.drawImage(ImageReader(io.BytesIO(data)), (slot.x - bleed) * mm,
                          (height - slot.bottom - bleed) * mm, w * mm, h * mm)
            for x1, y1, x2, y2 in crop_marks(slot, config):
                pdf.line(x1 * mm, (height - y1) * mm, x2 * mm, (height - y2) * mm)
        pdf.showPage()
    pdf.save()
    return len(pages)
