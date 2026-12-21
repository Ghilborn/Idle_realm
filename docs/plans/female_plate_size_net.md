# Female plate test art: true net download size

Measured 2026-12-20, read-only. Sizes are Godot imported textures (`.godot/imported/*.ctex`, lossy WebP for these sheets), which is what the APK ships, plus the sheet `.json` indexes. Not source PNG sizes. MB = 10^6 bytes.

## What was compared

Loadout: female hero, full plate set (chest, legs, feet, hands, head, waist), sword, pickaxe, torch (off hand), spell focus.

- **New**: what `build/anim_new/ingame1/install.py on` writes: 239 page PNGs (about 187 source sheets plus masks, alias copies) and 56 `.json` indexes (`meshy_f_*`, 2x scale). Imported sizes read from the ctex files made by the earlier test import (all 239 found, none estimated).
- **Old A (git HEAD)**: `hero_f_*` stack: `hero_f_base`, `hero_f_hair_ponytail(_hat)`, `hero_f_{armor,boots,gloves,legs}_plate`, plus shared `sword`, `pickaxe`, `torch`, `spell_focus` sheets, with their masks, `_sit` and `_fish` sheets and json. HEAD has no `meshy_f_*` at all, so in HEAD `HeroLook.is_meshy(true)` is false and this stack is what is drawn.
- **Old B (working tree)**: the uncommitted `meshy_f_*` layers (Dec 17, 192 px frames) that the game draws in this tree (`is_meshy` true). The `hero_f_*` files are deleted there. Same loadout: `body`, `body_h3`, `head3_bald/plate`, `plate_*`, `arms` and class sheets, `sword`, `pickaxe`, `torch`, `spell_focus`. Their ctex sizes read from `.godot/imported` (nothing missing).

## Headline

| | MB |
|---|---|
| Old A (HEAD `hero_f`) | 12.3 |
| Old B (working-tree `meshy_f`) | 11.8 |
| New, as `install.py on` writes it | 80.7 (79.3 pages + 1.4 json) |
| New, de-duplicated (see below) | about 67.6 |
| **Net vs A, as installed / de-duplicated** | **+68.4 / +55.3** |
| Net vs B, as installed / de-duplicated | +68.9 / +55.8 |

The earlier "+79 MB" was the new set alone. The old set it replaces is only 12 MB, so the true net is about +68 MB, or about +55 MB once duplicates are removed.

Duplicates in the installed set: the installer copies `body_h3` to `body` (9.85 MB), `body_h3_fish` to `body_fish` (2.11 MB), and `torch` / `torch_flame` to their `_torch` copies (about 0.8 MB, estimated: 0.48 measured for one of the two aliases, the other assumed similar). Json duplicates about 0.3 MB (estimated). If the loader points at one sheet these go away. The de-duplicated figure is therefore partly estimated, about 12.9 MB removed.

## By group (MB, imported, masks included)

| Group | Old A | Old B | New (installed) |
|---|---|---|---|
| Body (incl. fish and sit) | 4.28 | 3.2 (+1.24 arms, shown below) | 23.9 (11.96 of it duplicate copies) |
| Hair | 2.14 | 0.3 | 2.9 |
| Plate pieces (chest, legs, feet, hands, head, waist) | 4.79 | 6.6 (incl. head, class variants) | 32.0 |
| Plate arm layers (`plate_*_arm_l/r`) | 0 | 0 | 10.4 |
| Bare arms (`arm_l` / `arm_r`; B: `arms` sheets) | 0 | 1.24 | 6.3 |
| Head sprite (`head3_bald`, `head3_plate`) | 0 | 0.1 | 0 |
| Weapons (sword, pickaxe) | 0.78 | 0.2 | 1.9 |
| Torch | 0.27 | 0.2 | 1.4 |
| Spell focus (plain + focus pose) | 0.02 | 0.0 | 0.4 |
| **Total (incl. json)** | **12.3** | **11.8** | **79.3 + 1.4 json** |

Sub-categories inside those totals:

| Sub-category | Old A | Old B | New |
|---|---|---|---|
| Mask sheets | 0.97 | 0.9 (plus 0.1 arms) | 7.6 |
| `_fish` variants | 0.92 | 2.5 (plus 0.2 arms) | 12.4 (4.2 body, 5.3 plate, 1.4 plate arms, 0.9 arms, 0.5 hair) |
| `_sit` sheets | 0.39 | none | none (new set has no sit pose) |
| Bow / shield / pole / book class sheets | 0 | 1.3 (plate) + 0.5 (arms) | 0 (not in the test set) |
| `torch` pose sheets (left arm, pieces) | n/a | in plain sheets | 2.3 |
| `focus` pose sheets | n/a | none | 1.4 |
| Arm layers `arm_l` / `arm_r` and `plate_*_arm_*` (offhand/main hand) | 0 | 0 | 16.7 |

Old A and B have no separate arm layers (the sleeves are in the chest piece or in one `arms` sheet), so the 16.7 MB of split arm layers is wholly additional.

## 10 largest new sheets (imported)

| Sheet | MB |
|---|---|
| meshy_f_body_cast_0 | 2.50 |
| meshy_f_body_h3_cast_0 | 2.50 |
| meshy_f_body_fight_0 | 2.47 |
| meshy_f_body_h3_fight_0 | 2.47 |
| meshy_f_plate_legs_fight_0 | 2.39 |
| meshy_f_plate_legs_cast_0 | 2.31 |
| meshy_f_body_work_0 | 1.90 |
| meshy_f_body_fish_work_0 | 1.90 |
| meshy_f_body_h3_work_0 | 1.90 |
| meshy_f_body_h3_fish_work_0 | 1.90 |

Six of the ten are copies of the same body pages (`body` and `body_h3`, plus fish copies).

## If frames were cut

Method: new size (pages and json) scaled linearly by the fraction of frames kept, old set unchanged. This is an estimate: WebP size is close to proportional to pixel area, but page padding, per-page overhead and the fixed 1.4 MB json structure are not modelled, so a real re-render could land somewhat higher.

| Frames kept | New installed | Net vs A | Net vs B | New de-duplicated | Net vs A | Net vs B |
|---|---|---|---|---|---|---|
| 100% | 80.7 | +68.4 | +68.9 | 67.6 | +55.3 | +55.8 |
| 70% | 56.5 | +44.2 | +44.7 | 47.3 | +35.0 | +35.5 |
| 50% | 40.3 | +28.0 | +28.5 | 33.8 | +21.5 | +22.0 |
| 30% | 24.2 | +11.9 | +12.4 | 20.3 | +8.0 | +8.5 |

## Not measured or estimated

- Torch alias duplication and json duplication (see above): estimated.
- Frame-cut rows: linear scaling, not re-encoded.
- The new set has no sit sheets, no bow / shield / pole / book class sheets and covers only the plate outfit: if rendered later, the new total grows (old B's class sheets are about 1.8 MB for plate plus arms, so likely several MB at the new scale; not estimated further). Old A's `hero_f_*` for other outfits are not counted on either side.
- Exported APK size was not built. ctex size is what the export packs; the APK adds some zip overhead (WebP barely compresses).
- Old A sheets `sword`, `pickaxe`, `torch`, `spell_focus` are shared with the male hero in HEAD; they would stay in the game for him, so the real saving from removing them is lower than counted here (about 1.1 MB in total).
