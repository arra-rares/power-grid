"""Configuration checks and symbol placement."""
import pytest

from card_generator.config import ConfigError
from card_generator.renderer import LayoutError, layout_row
from card_generator.renderers import TEMPLATES, plant
from card_generator.validation import check_layout


def names(items):
    return [item.icon for item in items]


def test_default_layout_is_valid(config, icons):
    check_layout(config, icons)


@pytest.mark.parametrize("changes", [
    {"house.x": 58},                       # leaves the safe area
    {"arrow.x": 28},                       # overlaps the resource area
    {"rank.x": 1},
    {"illustration.overrides": {"a.png": {"offset_y": -20}}},
    {"frame.color": "green"},
    {"bonus.shift": 1},                    # overlaps the house
    {"symbol_row.width": 70},
    {"event.cards.coal.band": "nope"},
    {"event.cards.coal.items": [{"height": 5}]},
    {"band.height": 70},
    {"resource_icons.max_overlap": 1},
    {"resources.coal+oil.spaced": "yes"},
    {"illustration.bounds.width": 40},
    {"illustration.full_bounds.y": -3},
    {"print.spacing": 1},                  # crop marks would touch the neighbour
    {"print.papers": {"A7": {"width": 74, "height": 105}}},
    {"card.width": "70"},
    {"palette.coal": ["brown"]},
    {"resource_icons.min_scale": 0},
    {"frame.borderr": 3},
    {"resources.coal.palette": "nope"},
])
def test_bad_configuration_is_rejected(make_config, icons, changes):
    with pytest.raises(ConfigError):
        check_layout(make_config(changes), icons)


def test_symbols_per_card(make_cards, config, icons):
    shown = {c.stem: names(TEMPLATES[c.card_type].plan(c, config, icons)) for c in make_cards()}
    assert shown["001_3c_1"] == ["coal"] * 3 + ["arrow", "house"]
    assert shown["008_3og_2"] == ["oil_garbage"] * 3 + ["arrow", "house"]
    assert shown["009_3co_2b"] == ["coal_oil"] * 3 + ["arrow", "house"]
    assert shown["010_h_1"] == ["arrow", "house"]
    assert shown["033_3hyb_6"] == ["any"] * 3 + ["arrow", "house"]
    assert shown["045_1u1h_7"] == ["uranium", "any", "arrow", "house"]
    assert shown["046_2c_7+"] == ["coal"] * 2 + ["arrow", "house", "plus_green"]
    assert shown["059_copy_6"] == ["copy", "arrow", "house"]
    assert shown["event_tax"] == ["bolt", None, "euro", "step", "step"]
    assert shown["util_010_battery"] == ["battery", "arrow", "house", "star"]


def test_plus_modifiers(make_cards, config, icons):
    row = "a.png,plant,1,coal,1,1,,{},,art.png\n"
    for plus, extra in (("X", []), ("unknown", []), ("red", ["plus_red"]), ("green", ["plus_green"]),
                        ("green_x", ["x_green"])):
        [card] = make_cards(row.format(plus))
        assert names(plant.plan(card, config, icons))[3:] == extra


@pytest.mark.parametrize("resource, quantity", [
    *((r, q) for r in ("coal", "uranium") for q in range(1, 7)),
    *((r, q) for r in ("coal+oil", "any") for q in range(1, 5)),
])
def test_symbols_stay_readable(make_cards, config, icons, resource, quantity):
    [card] = make_cards(f"a.png,plant,1,{resource},{quantity},9,,red,,art.png\n")
    rects = [item.rect for item in plant.plan(card, config, icons)]
    assert all(config.card.safe.contains(r) for r in rects)
    symbols, others = sorted(rects[:quantity], key=lambda r: r.x), rects[quantity:]
    assert not any(a.overlaps(b) for a in others for b in rects if a is not b)
    limit = config.resource_icons.max_overlap * symbols[0].width
    assert all(a.right - b.x <= limit + 1e-6 for a, b in zip(symbols, symbols[1:]))


@pytest.mark.parametrize("resource, quantity", [("coal+oil", "3"), ("any", "2"), ("uranium;any", "1;1")])
def test_hybrid_symbols_have_a_clear_gap(make_cards, config, icons, resource, quantity):
    [card] = make_cards(f"a.png,plant,1,{resource},{quantity},9,,X,,art.png\n")
    row = [item.rect for item in plant.consumption_row(card, config, icons)]
    assert all(b.x - a.right >= 1.4 for a, b in zip(row, row[1:]))


def test_too_many_hybrid_symbols_are_reported(make_cards, config, icons):
    [card] = make_cards("a.png,plant,1,coal+oil,5,9,,X,,art.png\n")
    with pytest.raises(LayoutError):
        plant.plan(card, config, icons)


def test_bonus_symbol(make_cards, config, icons):
    [card] = make_cards("a.png,plant,42,uranium,1,6,,green,uranium_bonus,art.png\n")
    items = plant.plan(card, config, icons)
    assert names(items) == ["uranium", "arrow", "house", "separator", "uranium", "plus_green"]
    assert items[4].rect.x > items[2].rect.right
    assert not any(a.rect.overlaps(b.rect) for i, a in enumerate(items) for b in items[i + 1:])


def test_event_without_band_has_only_the_event_symbol(make_cards, config, icons):
    [card] = make_cards("a.png,event,,,,,,X,level3,art.png\n")
    assert names(TEMPLATES["event"].plan(card, config, icons)) == ["bolt"]


def test_house_position_is_constant(make_cards, config, icons):
    houses = {i.rect for c in make_cards() if c.card_type == "plant"
              for i in plant.plan(c, config, icons) if i.icon == "house"}
    assert len(houses) == 1


def test_row_overlaps_before_shrinking():
    rects = layout_row([(10, 10)] * 2, [0], 0, 18, 0, 0.5, max_overlap=0.3)
    assert [(r.x, r.width) for r in rects] == [(0, 10), (8, 10)]


def test_same_frame_on_every_card(make_cards, config, icons):
    corners = {TEMPLATES[c.card_type].render(c, config, icons).image.getpixel((5, 450))
               for c in make_cards()}
    assert corners == {tuple(bytes.fromhex(config.frame.color[1:]))}


def test_hybrid_band_has_one_stripe_per_colour(make_cards, config, icons):
    [card] = make_cards("a.png,plant,9,coal+oil,1,2,,X,,art.png\n")
    image = TEMPLATES["plant"].render(card, config, icons).image
    x = config.card.px(config.card.bleed + 62)
    found = [image.getpixel((x, config.card.px(config.card.bleed + y))) for y in (57, 63)]
    assert found == [tuple(bytes.fromhex(c[1:])) for c in config.palette["coal_oil"]]


def test_row_overflow_is_an_error():
    assert layout_row([(10, 10)] * 2, [0], 0, 10, 0, 0.5)[1].width == 5
    with pytest.raises(LayoutError):
        layout_row([(10, 10)] * 2, [0], 0, 9, 0, 0.5)
