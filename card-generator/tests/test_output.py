"""End-to-end generation, image sizes and PDF geometry."""
import hashlib
import json

import pymupdf
import pytest
from PIL import Image

from card_generator import cli
from card_generator.assets import load_cover
from card_generator.pipeline import generate
from card_generator.print_layout import crop_marks, page_grid
from conftest import GOOD_ROWS, LAYOUT, NO_ART, UNKNOWN_PLUS

MM = 72 / 25.4


def snapshot(folder):
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in folder.rglob("*") if p.is_file()}


def test_strict_generation_is_complete_and_deterministic(make_cards, config, tmp_path, art_folder):
    art_before, cards = snapshot(art_folder), make_cards()
    first = generate(cards, config, tmp_path / "a", "strict")
    generate(cards, config, tmp_path / "b", "strict")
    assert first.ok and first.report["status"] == "complete"
    files = snapshot(tmp_path / "a")
    assert files == snapshot(tmp_path / "b")
    assert {"plants/046_2c_7+.png", "events/event_tax.png", "utilities/util_010_battery.png",
            "print/deck_A4.pdf", "print/deck_A3.pdf", "generation_report.json"} <= files.keys()
    assert len(files) == len(cards) + 3
    assert snapshot(art_folder) == art_before
    with Image.open(tmp_path / "a/plants/001_3c_1.png") as image:
        assert image.size == (827, 827)
        assert image.info["dpi"] == pytest.approx((300, 300), abs=0.1)


def test_strict_failure_generates_nothing(make_cards, config, tmp_path):
    out = tmp_path / "out"
    result = generate(make_cards(GOOD_ROWS + UNKNOWN_PLUS), config, out, "strict")
    assert not result.ok
    assert list(snapshot(out)) == ["validation_report.json"]
    assert result.report["summary"] == {
        "total_entries": 14, "rendered": 0, "skipped": 14, "issues": 1}


def test_preview_skips_and_replaces_earlier_output(make_cards, config, tmp_path):
    out = tmp_path / "out"
    generate(make_cards(), config, out, "strict")
    (out / "plants" / "mine.png").write_bytes(b"not generated")
    result = generate(make_cards(UNKNOWN_PLUS + NO_ART), config, out, "preview")
    assert result.report["status"] == "incomplete"
    assert [c["filename"] for c in result.report["skipped_cards"]] == ["event_level3.png"]
    assert set(snapshot(out)) == {"plants/050_2u_8+.png", "plants/mine.png", "print/deck_A4.pdf",
                                  "print/deck_A3.pdf", "generation_report.json"}
    report = json.loads((out / "generation_report.json").read_text(encoding="utf-8"))
    assert len(report["issues"]["unresolved_plus_modifiers"]) == 1
    assert len(report["issues"]["missing_illustrations"]) == 1


@pytest.mark.parametrize("paper, size, per_page", [("A4", (210, 297), 6), ("A3", (297, 420), 15)])
def test_pdf_geometry(make_cards, config, tmp_path, paper, size, per_page):
    rows = "".join(f"e{i}.png,event,,,,,,X,level3,art.png\n" for i in range(16))
    result = generate(make_cards(rows), config, tmp_path / "out", "strict")
    with pymupdf.open(tmp_path / f"out/print/deck_{paper}.pdf") as pdf:
        assert len(pdf) == result.report["pdf_page_counts"][paper] == -(-16 // per_page)
        page = pdf[0]
        assert (page.rect.width / MM, page.rect.height / MM) == pytest.approx(size, abs=0.01)
        boxes = [pymupdf.Rect(i["bbox"]) for i in page.get_image_info()]
        lines = [pymupdf.Rect(d["rect"]) for d in page.get_drawings()]
    assert len(boxes) == per_page and lines
    for box in boxes:
        assert (box.width / MM, box.height / MM) == pytest.approx((76, 76), abs=0.01)
        for line in lines:  # no crop mark touches any artwork, bleed included
            assert (line.x1 <= box.x0 or line.x0 >= box.x1
                    or line.y1 <= box.y0 or line.y0 >= box.y1)
    for i, a in enumerate(boxes):
        assert all((a & b).is_empty for b in boxes[i + 1:])


def test_crop_marks_align_with_cut_edges(config):
    slot = page_grid(config, "A4").slots[0]
    marks = crop_marks(slot, config)
    assert len(marks) == 8
    for x1, y1, x2, y2 in marks:
        if y1 == y2:
            assert y1 in (slot.y, slot.bottom)
            assert max(x1, x2) <= slot.x - 3 or min(x1, x2) >= slot.right + 3
        else:
            assert x1 == x2 and x1 in (slot.x, slot.right)
            assert max(y1, y2) <= slot.y - 3 or min(y1, y2) >= slot.bottom + 3


def test_cover_fit_crops_without_distortion(tmp_path):
    source = Image.new("RGB", (400, 200), "red")
    source.paste("blue", (150, 50, 250, 150))  # centred 100 px square
    source.save(tmp_path / "wide.png")
    fitted = load_cover(tmp_path / "wide.png", 100, 100, 0.5, 0.5, 1)
    assert fitted.size == (100, 100)
    blue = Image.eval(fitted.getchannel("B"), lambda v: 255 if v > 127 else 0)
    assert blue.getbbox() == (25, 25, 75, 75)


def test_cli_exit_codes(tmp_path, capsys):
    csv = tmp_path / "bad.csv"
    csv.write_text("nope\n", encoding="utf-8")
    assert cli.main(["validate", "--config", str(LAYOUT), "--csv", str(csv)]) == 2
    csv.write_text("filename,card_type,rank,resources,consumption,cities,variant,plus,special,"
                   "illustration\n" + NO_ART, encoding="utf-8")
    assert cli.main(["validate", "--config", str(LAYOUT), "--csv", str(csv)]) == 1
    assert "no illustration assigned" in capsys.readouterr().err
