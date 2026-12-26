"""CSV parsing, resource rules and catalog validation."""
import pytest

from card_generator.loader import CatalogError
from card_generator.models import Code, Requirement
from card_generator.renderer import format_rank
from card_generator.resources import ResourceError, parse_requirements
from card_generator.validation import validate_cards
from conftest import GOOD_ROWS, HEADER, NO_ART, UNKNOWN_PLUS

KINDS = ["coal", "oil", "garbage", "uranium", "coal+oil", "oil+garbage",
         "coal+oil+garbage+uranium", "any"]


def codes(cards, config, icons):
    return [(i.card.filename, i.code) for i in validate_cards(cards, config, icons)]


def test_csv_values_and_leading_zeros_are_preserved(make_cards):
    card = make_cards()[4]
    assert (card.filename, card.stem) == ("009_3co_2b.png", "009_3co_2b")
    assert (card.rank, card.variant, card.resources) == ("009", "b", "coal+oil")


def test_optional_family_column(make_cards, config, icons):
    header = HEADER.strip() + ",family\n"
    good = make_cards("007_h_1.png,plant,007,none,0,1,,X,,art.png,hydro\n", header)
    assert codes(good, config, icons) == []
    bad = make_cards("007_h_1.png,plant,007,none,0,1,,X,,art.png,lunar\n", header)
    assert codes(bad, config, icons) == [("007_h_1.png", Code.INVALID_METADATA)]


@pytest.mark.parametrize("header, rows", [
    (HEADER.replace(",plus", ""), "a.png,plant,1,coal,1,1,,,art.png\n"),
    (HEADER, "a.png,plant,1\n"),
    (HEADER, ""),
    (HEADER.replace("cities", "towns"), GOOD_ROWS),
])
def test_malformed_csv_is_rejected(make_cards, header, rows):
    with pytest.raises(CatalogError):
        make_cards(rows, header)


@pytest.mark.parametrize("rank, shown", [("000", "00"), ("001", "01"), ("010", "10"), ("060", "60"), ("8", "08")])
def test_two_digit_rank(rank, shown):
    assert format_rank(rank) == shown


@pytest.mark.parametrize("resources, consumption, expected", [
    ("coal", "3", [Requirement("coal", 3)]),
    ("coal+oil", "2", [Requirement("coal+oil", 2)]),
    ("garbage+oil", "3", [Requirement("oil+garbage", 3)]),
    ("uranium;any", "1;1", [Requirement("uranium", 1), Requirement("any", 1)]),
    ("none", "0", []),
])
def test_requirements(resources, consumption, expected):
    assert parse_requirements(resources, consumption, KINDS) == expected


@pytest.mark.parametrize("resources, consumption", [
    ("", ""), ("oil", ""), ("coal", "0"), ("coal", "-1"), ("coal", "x"), ("none", "1"),
    ("uranium;any", "1"), ("wood", "1"), ("coal+uranium", "1"),
])
def test_invalid_requirements(resources, consumption):
    with pytest.raises(ResourceError):
        parse_requirements(resources, consumption, KINDS)


def test_representative_cards_are_valid(make_cards, config, icons):
    """Includes duplicate ranks (003) and one illustration shared by every card."""
    assert validate_cards(make_cards(), config, icons) == []


def test_unknown_plus_is_reported_but_renderable(make_cards, config, icons):
    [issue] = validate_cards(make_cards(UNKNOWN_PLUS), config, icons)
    assert issue.code is Code.UNRESOLVED_PLUS and not issue.skip


@pytest.mark.parametrize("rows, code", [
    (NO_ART, Code.MISSING_ILLUSTRATION),
    ("a.png,plant,1,coal,1,1,,X,,nope.png\n", Code.MISSING_ILLUSTRATION),
    ("a.png,plant,1,oil,,1,,X,,art.png\n", Code.INVALID_RESOURCES),
    ("a.png,plant,1,coal,30,1,,X,,art.png\n", Code.INVALID_RESOURCES),
    ("a.png,plant,1,coal,1,1,,X,copy,art.png\n", Code.INVALID_RESOURCES),
    ("a.png,plant,,coal,1,1,,X,,art.png\n", Code.MISSING_METADATA),
    ("a.png,plant,1,coal,1,,,X,,art.png\n", Code.MISSING_METADATA),
    ("a.png,plant,1,coal,1,1,,X,mystery,art.png\n", Code.MISSING_METADATA),
    ("a.png,utility,1,,,,,X,mystery,art.png\n", Code.MISSING_METADATA),
    ("a.png,event,,,,,,X,mystery,art.png\n", Code.MISSING_METADATA),
    ("a.png,plant,133,coal,1,1,,X,,art.png\n", Code.INVALID_METADATA),
    ("a.png,plant,1,coal,1,1,,blue,,art.png\n", Code.INVALID_METADATA),
    ("../a.png,plant,1,coal,1,1,,X,,art.png\n", Code.INVALID_METADATA),
    ("a.png,dragon,1,coal,1,1,,X,,art.png\n", Code.UNSUPPORTED_TYPE),
])
def test_blocking_issues(make_cards, config, icons, rows, code):
    [issue] = validate_cards(make_cards(rows), config, icons)
    assert issue.code is code and issue.skip


def test_duplicate_identifiers_and_output_collisions(make_cards, config, icons):
    row = "{},event,,,,,,X,level3,art.png\n"
    duplicate = make_cards(row.format("a.png") * 2)
    assert codes(duplicate, config, icons) == [("a.png", Code.DUPLICATE_ID)] * 2
    collision = make_cards(row.format("a.png") + row.format("a.jpg"))
    assert {code for _, code in codes(collision, config, icons)} == {Code.OUTPUT_COLLISION}


def test_missing_icon_is_reported(make_cards, config, tmp_path):
    from card_generator.assets import IconLibrary
    found = codes(make_cards(GOOD_ROWS.splitlines()[0]), config, IconLibrary(tmp_path))
    assert found == [("001_3c_1.png", Code.MISSING_ASSET)]
