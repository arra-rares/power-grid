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
| `--csv` | `paths.cards_csv` in the layout file (`../assets/cards/cards_mapped.csv`) |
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
| Card values, illustration assignment, new ordinary cards | the CSV |
| Colours, positions, sizes, fonts, cropping, paper, crop marks | `config/layout.yaml` |
| Symbols | `assets/icons/*.svg` (each needs a `viewBox`) |
| A new resource combination | an entry in `resources` in the YAML, plus its SVG |
| A new special plant or utility card | an entry in `special_plants` or `utility.cards` in the YAML |

Per-card artwork cropping goes in `illustration.overrides`, keyed by CSV filename.

### CSV rules

- `resources`: `a+b` is a flexible hybrid and `consumption` is the total. `a;b` lists separate
  mandatory requirements with matching quantities, e.g. `uranium;any` with `1;1`.
- Resource-free plants use `none` and `0`.
- `plus`: `X`, `red`, `green` or `unknown` (blank also counts as unresolved).
- `family` (optional column): a palette name that overrides the card's colour. The catalog uses `hydro`
  and `experimental` for resource-free plants that are not wind.

## Design decisions

- **Colours** were sampled from the original scans and brightened, because the scans are dark.
  The originals use two-tone or rainbow bands for hybrids. A solid band was requested, so coal/oil is
  slate, oil/garbage is olive and uranium-plus-any is purple. Any-resource is orange, as on original
  card 41. Copy is teal, events are ivory and utilities are blue-grey.
- **Any-resource symbol**: a tile with all four resources, based on the original deposit card.
- **Copy symbol**: two overlapping plant cards. The original only has the text "Kopie".
- **Plus and star** share the top-right corner. The star follows the original utility cards.
- **Utility symbols** are transcribed from the original cards into `utility.cards`. The rank column is
  the purchase cost; `000` means no cost and is not drawn (`utility.hide_zero_cost`).
- **Bonus symbol**: original card 42 shows "+ uranium" after the house. It is drawn above the house so
  that the house keeps its position (`special = uranium_bonus`).
- **Bleed** is the border colour, since the border surrounds the artwork. With `frame.border: 0`
  the artwork itself runs into the bleed.
- **Artwork** is shifted up slightly so the band does not cover the foot of the buildings.
- **PDF images** are JPEG quality 95 without chroma subsampling; set `print.image_format: png` for
  lossless.
- **resvg** (`resvg_py`) replaces CairoSVG because it needs no separate Cairo installation on Windows.
- The digits use [Anton](https://fonts.google.com/specimen/Anton) (SIL Open Font License, included).

## Code

`loader` (CSV) → `validation` (with `resources`) → `renderers/{plant,event,utility}` (using
`renderer` and `assets`) → `print_layout` (PDF). `pipeline` ties them together, `cli` is the
entry point and `config` is the typed YAML schema.

Tests: `python -m pytest`

Corrections made to the catalog are listed in [DATA_REVIEW.md](DATA_REVIEW.md).
