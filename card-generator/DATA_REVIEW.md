# Catalog review (2026-12-26)

`data/cards.csv` was compared with the original card images by eye and corrected.

## Corrected, with renamed card

The scans in `assets/cards`, `assets/cards/1650` and `assets/cards/first try` were renamed too.

| Was | Now | Change |
|---|---|---|
| `002_o_1+` | `002_1o_1+` | consumption empty → 1 |
| `005_3co_3+` | `005_3co_2+` | cities 3 → 2 |
| `006_2g_2` | `006_1g_2` | consumption 2 → 1 |
| `007_3o_3` | `007_2o_2` | consumption 3 → 2, cities 3 → 2 |
| `009_3co_2b` | `009_3c_2b` | coal+oil → coal, illustration `coal+oil_03` → `coal_03` |
| `012_1co_2` | `012_2co_2` | consumption 1 → 2 |
| `014_2g_2` | `014_1g_2` | consumption 2 → 1 |
| `025_2c_2b` | `025_2c_5b` | cities 2 → 5 |
| `031_6c_6` | `031_3c_6` | consumption 6 → 3 |
| `060_h_8` | `060_h_8+` | plus X → red |
| `util_000_city` | `util_010_city` | rank 000 → 010 |

## Market events

There are only two of these cards; "+3 all" and "-3 all" never existed (confirmed by the deck owner).

| Was | Now | Meaning |
|---|---|---|
| `event_-3_all` | `event_lowest` (`event_-3.png`) | the cheapest resource loses 3 |
| `event_+3_all` | `event_highest` (`event_+3.png`) | the most expensive resource gains 3 |
| `event_lowest` | row removed | its scan shows a +3 card, so it is now `event_highest_b.jpg` |

## Corrected, same name

- Plus modifiers, as decided by the deck owner: `green` up to card 39, `red` from card 40 (the scans show
  green there too). `001_h_1+` has its own mark, `green_x`: a green X in a white circle, as on the original.
- `033_3hyb_6` → `hybrid_01.png`, `045_1u1h_7` → `hybrid_03.png` (both had no illustration).
- `event_level3` → `step_3.png` (had no illustration).
- `042_1u_6+`: special → `uranium_bonus`, for the "+ uranium" printed on the original.
- Hydro artwork moved to the cards that are dams on the originals: `021_h_2` → `hydro_02`,
  `022_h_3` → `hydro_03`, `046_h_6` → `hydro_04` (were `clean_03`, `clean_03`, `clean_07`).
  `039_h_5` (was `clean_06`) shares `hydro_04`, the closest match.
- `015_h_2+`, `016_h_2+`, `017_h_2+`, `018_h_2+` are wind plants on the originals. They had `hydro_02`,
  `hydro_03`, `hydro_03`, `hydro_04` and now use the same artwork as the cards without a plus.
- New column `family`: `hydro` for the five dams, `experimental` for `001_h_1+`, `050_h_6`, `060_h_8+`.

`util_000_devils_eye` shows cost 00, as decided by the deck owner; the original shows no cost.
