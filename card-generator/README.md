# Power Grid card generator

Generates the whole physical card deck (one PNG per card, print-ready A4 and A3 PDFs and a JSON
report) from the card CSV, the standalone illustrations, SVG symbols and one YAML layout file.
It runs offline and never writes to the source illustrations or original card images.

## Install

Python 3.11 or newer, from this folder:

```
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
```

## Use

```
python -m card_generator validate
python -m card_generator render --mode strict
python -m card_generator render --mode preview
```

| Option | Default |
|---|---|
| `--config` | `config/layout.yaml` |
| `--csv` | `paths.cards_csv` in the layout file (`data/cards.csv`) |
| `--output` | `output/` |
| `--mode` | `strict` |

Exit codes: `0` success, `1` validation failed, `2` unusable arguments, CSV or configuration.
A preview run that skips cards still returns `0`; check `status` in the report.

**Strict** generates nothing unless every card is valid. On failure it writes
`validation_report.json` and leaves an earlier deck untouched. **Preview** renders what it can:
unresolved plus modifiers are omitted with a warning, and cards with other problems are skipped.

```
output/
    plants/  events/  utilities/     finished-size PNGs (no bleed)
    print/deck_A4.pdf, deck_A3.pdf   70 x 70 mm cards, 3 mm bleed, crop marks
    generation_report.json
```

Each successful run replaces the files listed in the previous report, so removed cards do not linger.
Print the PDFs at **100 % / actual size**.

## Change things

| To change | Edit |
|---|---|
| Card values, illustration assignment, new ordinary cards | `data/cards.csv` |
| Colours, positions, sizes, fonts, cropping, paper, crop marks | `config/layout.yaml` |
| Illustrations | `assets/illustrations/`, named in the `illustration` column of the CSV |
| Symbols | `assets/icons/*.svg` (each needs a `viewBox`) |
| A new resource combination | an entry in `resources` in the YAML, plus its SVG |
| A new special plant, utility or event card | an entry in `special_plants`, `utility.cards` or `event.cards` in the YAML |

Per-card artwork cropping goes in `illustration.overrides`, keyed by CSV filename.

### CSV rules

- `resources`: `a+b` is a flexible hybrid and `consumption` is the total. `a;b` lists separate
  mandatory requirements with matching quantities, e.g. `uranium;any` with `1;1`.
- Resource-free plants use `none` and `0`.
- `plus`: `green` (plants up to 39), `red` (from 40), `green_x` (only card 01 with the mouse), `X` for
  no plus, or `unknown` (blank also counts as unresolved). The three marks have different effects in the
  game. Their symbols are set in `plus_icons` in the YAML.
- `family` (optional column): a palette name that overrides the colour of the band. The catalog uses `hydro`
  and `experimental` for resource-free plants that are not wind.

## Design decisions

The cards follow the original Power Grid look.

- **Frame**: the same dark green on every card (`frame.color`), with a thin black line around a rounded
  window. The originals use green or grey frames. The frame also fills the bleed.
- **Band**: sits inside the window. Its colours follow the originals, including stripes for hybrids:
  brown/black for coal/oil, four stripes for cards 33 and 41, a rainbow for card 45.
  Oil/garbage has no original of this style, so it uses yellow/black in the same way.
- **Symbols and digits** are redrawn after the originals. As there, they rise above the band, stand next
  to the arrow, and overlap slightly when there are three. `tools/make_digits_font.py` builds the font.
- **Hybrids** have a "+" between their symbols (`plus_between`), so that each symbol reads as one resource
  of either kind. The originals have none, and there the symbols look like one heap to pay in full. Up to
  four fit; more are reported as an error.
- **Any-resource symbols**: cards 33 and 41 show the four stacked resources, once per resource to pay.
  The original card 41 has flames on an orange band. Card 45 shows uranium "+" the stack instead of
  the original's prism, which does not say what to pay.
- **Events** have a purple band, a colour no resource, clean energy or utility uses, and the lightning
  bolt of the originals. The band says what happens: "-3" and a barrel removes 3 oil from the market.
  The homemade originals showed a house instead, which reads as "powers 3 cities". The coins on the
  +3 and -3 cards mean the most expensive and the cheapest resource.
- **Copy symbol**: two overlapping plant cards. The original only has the text "Kopie".
- **Plus and star** share the top-right corner. The star is on every utility card.
- **Utility symbols** are transcribed from the original cards into `utility.cards`. The rank column is
  the purchase cost.
- **Bonus symbol**: card 42 shows "+ uranium" after the house (`special = uranium_bonus`); its arrow and
  house move left to make room, as on the original.
- **Artwork** is shifted up slightly so the band does not cover the foot of the buildings.
- **PDF images** are JPEG quality 95 without chroma subsampling; set `print.image_format: png` for
  lossless.
- **resvg** (`resvg_py`) replaces CairoSVG because it needs no separate Cairo installation on Windows.

## Code

`loader` (CSV) → `validation` (with `resources`) → `renderers/{plant,event,utility}` (using
`renderer` and `assets`) → `print_layout` (PDF). `pipeline` ties them together, `cli` is the
entry point and `config` is the typed YAML schema.

Tests: `python -m pytest`

Corrections made to the catalog are listed in [DATA_REVIEW.md](DATA_REVIEW.md).
