# Merge notes: tile sheets now at most 4096 px (main 63d5a3f, 2026-12-02)

For any branch started before 63d5a3f (e.g. `feat/desert-overhaul`) that touches ground art or ground code. Merge `main` into the branch, then follow these rules.

## Why
Phone GPUs can't load textures over 4096 px (many stop at 8192, all support 4096). `grass.png` was 21376 px wide, so ground drew black or crashed on most phones. Every sheet is now at most 4096 px. A test fails `check.ps1` if any exported PNG goes over that (`tests/test_tile_sheets.gd`, no allow list).

## What changed
| Sheet | Before | Now | How code addresses it |
|---|---|---|---|
| `grass.png` | 21376x128, one row | 4096x768, 32 cells a row, cells in index order | `TerrainArt.grass_cell(index) -> Vector2i` and `grass_index(cell)`. `GRASS_COLS = 32`. `SWAMP_BANK_TILE` is now `SWAMP_BANK_FIRST` (an index). |
| `terrain.png` | 2560x4992, rows 0-38 | rows 0-31 (2560x4096), plus `terrain_2.png` holding rows 32-38 (paving masks), atlas source `SOURCE_B` = 7 | Keep old (col,row) constants. Place tiles through `TerrainArt.put_ground`; look them up with `sheet_source(at)` / `sheet_cell(at)` (old (col,row) in, source id / cell on that sheet out). Never `set_cell(..., SOURCE, row>=32 coords)` directly. |
| `tall_grass.png` | 1024x5120 | 2048x2560, two slot blocks side by side | `TerrainArt.fold_tall(...)` (TALL_PER = 10) |
| `swamp_reeds.png` | 1024x4608 | 2048x2304, two slot blocks | `fold_tall` (REED_PER = 9) |
| `characters/` | 13 old sheets | deleted (clothes, leather/steel armour, male_head1-3, mace, dagger, fishing_rod, pickaxe, skeleton, bog_ghoul, goblin_shaman) | They resolve to `rendered/layers/`. The ids in data files are unchanged. |

- **`shaders/grass_sway.gdshader`:** `still_from` is now a linear cell index (`tile.y * cols + tile.x`), not a column. If you add still (non-swaying) grass kinds, put them at the end of the grass index range.
- **Blender composers:** load and save sheets through `tools/blender/common.py`: `load_grass` / `save_grass`, `load_terrain` / `save_terrain`, `fold_slots`. They read and write the folded layouts, so don't write the old strip.
- **New grass cells:** append them at the end of the index range, which adds rows when needed (max 4096 px tall).
- **New terrain rows:** add them to `terrain_2.png` (source 7). All atlas sources must exist when the TileSet is created.
- **Startup:** the game logs the GPU's max texture size and warns if a loaded sheet is bigger.

## Likely conflicts for the desert branch
`scripts/world/terrain_art.gd`, `world_map.gd` (ground `set_cell` sites), `ground_blend.gd` (`_kind_pixels`, `_turf_pixels`, `_meadow_pixels` read grass cells through `grass_cell`), `shaders/grass_sway.gdshader`, `tools/blender/common.py`.

When resolving:
1. Keep both sides.
2. Route any new desert grass or terrain lookups through the functions above.
3. If the branch changed `grass.png` or `terrain.png`, rebuild them with the composers and helpers above, rather than taking either side's PNG.
4. Run `tools\check.ps1 -Only="tile sheets"`, then the fast check.
