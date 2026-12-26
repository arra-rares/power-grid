from dataclasses import replace
from pathlib import Path

import pytest
import yaml
from PIL import Image

from card_generator.assets import IconLibrary
from card_generator.config import load_config, parse_config
from card_generator.loader import load_cards

ROOT = Path(__file__).resolve().parents[1]
LAYOUT = ROOT / "config" / "layout.yaml"

# Representative rows of the supplied catalog (copied, so tests survive CSV edits).
HEADER = "filename,card_type,rank,resources,consumption,cities,variant,plus,special,illustration\n"
GOOD_ROWS = """\
001_3c_1.png,plant,001,coal,3,1,,X,,art.png
003_2o_1.png,plant,003,oil,2,1,,X,,art.png
003_2c_1.png,plant,003,coal,2,1,,X,,art.png
008_3og_2.png,plant,008,oil+garbage,3,2,,X,,art.png
009_3co_2b.png,plant,009,coal+oil,3,2,b,X,,art.png
010_h_1.png,plant,010,none,0,1,,X,,art.png
031_6c_6.png,plant,031,coal,6,6,,X,,art.png
033_3hyb_6.png,plant,033,coal+oil+garbage+uranium,3,6,,X,super_hybrid,art.png
045_1u1h_7.png,plant,045,uranium;any,1;1,7,,X,uranium_and_any,art.png
046_2c_7+.png,plant,046,coal,2,7,,green,,art.png
059_copy_6.png,plant,059,,,6,,X,copy,art.png
event_tax.jpg,event,,,,,,X,tax,art.png
util_010_battery.jpg,utility,010,,,,,X,battery,art.png
"""
UNKNOWN_PLUS = "050_2u_8+.png,plant,050,uranium,2,8,,unknown,,art.png\n"
NO_ART = "event_level3.png,event,,,,,,X,level3,\n"


@pytest.fixture(scope="session")
def art_folder(tmp_path_factory):
    folder = tmp_path_factory.mktemp("art")
    Image.linear_gradient("L").convert("RGB").resize((300, 300)).save(folder / "art.png")
    return folder


@pytest.fixture(scope="session")
def config(art_folder):
    loaded = load_config(LAYOUT)
    return replace(loaded, paths=replace(loaded.paths, illustrations=art_folder))


@pytest.fixture(scope="session")
def icons(config):
    return IconLibrary(config.paths.icons)


@pytest.fixture
def make_config():
    """Load the layout with some settings changed: make_config({"card.dpi": 100})."""
    def build(changes):
        data = yaml.safe_load(LAYOUT.read_text(encoding="utf-8"))
        for dotted, value in changes.items():
            *parents, last = dotted.split(".")
            node = data
            for key in parents:
                node = node[key]
            node[last] = value
        return parse_config(data, LAYOUT.parent)
    return build


@pytest.fixture
def make_cards(tmp_path):
    def build(rows=GOOD_ROWS, header=HEADER):
        path = tmp_path / "cards.csv"
        path.write_text(header + rows, encoding="utf-8")
        return load_cards(path)
    return build
