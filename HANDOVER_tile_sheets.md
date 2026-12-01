# Handover: asset sheets too large for phone GPUs

Written 2026-12-01 by the coordinator, after the swamp + town-ground merge. Not started. This is a self-contained task.

## Problem
Every texture the game loads must fit the GPU's maximum 2D texture size.
- **PC:** the dev PC allows 16384 or 32768, so everything looks fine there.
- **Android:**
  - OpenGL ES 3.0 / Vulkan only guarantee **4096**.
  - Many current Adreno chips allow 16384.
  - A lot of Mali and PowerVR phones stop at **8192** (older ones at 4096).
- **What happens when a texture is too large:** Godot fails to create it (the tiles draw black or empty), or the driver crashes.
- `grass.png` is a single strip **21376 px wide**. It was already 19712 px on `main` before the swamp merge, so it is broken on most phones today. It is hard to see on PC.

**Target:** no imported texture over **4096 px** on either side, which is safe on every Android GPU. Where 4096 is very costly, 8192 at most, and only with a startup check (see "Guard" below).

## Inventory (all 713 PNGs under `assets/`, 2026-12-01; only those over 4096 px)
| Sheet | Size (px) | PNG MB | Over | Notes |
|---|---|---|---|---|
| `rendered/grass.png` | 21376 x 128 | 1.96 | **16384** | One row of 167 carpet cells (128 px). Must be fixed first. |
| `rendered/characters/steel_armor.png` | 8192 x 2048 | 2.94 | 4096 | Character layer sheets (`render_characters.py`). |
| `rendered/characters/bog_ghoul.png` | 8192 x 2048 | 2.73 | 4096 | Monster. |
| `rendered/characters/skeleton.png` | 8192 x 2048 | 2.68 | 4096 | Monster. |
| `rendered/characters/goblin_shaman.png` | 8192 x 2048 | 2.65 | 4096 | Monster. |
| `rendered/characters/clothes.png` | 8192 x 2048 | 2.64 | 4096 | Old fallback body (CLAUDE.md). |
| `rendered/characters/leather_armor.png` | 8192 x 2048 | 2.63 | 4096 | |
| `rendered/characters/male_head1-3.png` | 8192 x 2048 | 0.6-0.8 | 4096 | Old fallback heads. |
| `rendered/characters/mace.png`, `dagger.png` | 8192 x 2048 | 0.5-0.6 | 4096 | Weapons. |
| `rendered/terrain.png` | 2560 x 4992 | 7.75 | 4096 | 39 rows of 128 px. |
| `rendered/tall_grass.png` | 1024 x 5120 | 3.18 | 4096 | Double-height tall kinds. |
| `rendered/swamp_reeds.png` | 1024 x 4608 | 2.07 | 4096 | 18 rows x back/front halves. |

Everything else is 4096 or smaller: the hero/townsfolk layers in `rendered/layers/`, the building kit sheets, items, flora and so on.

**Re-run the inventory:**
```
blender -b --python <scratch>/sizes.py -- A:/IdleRealm/assets
```
`sizes.py` walks the folder, loads each PNG and prints the ones over 4096 px. A copy of the logic belongs in `tools/` as part of this task.

Also look at sheets made at run time: `Image.create` / `ImageTexture` in code. These include GroundBlend pages, WaterView chunk fields, the coast texture (192 px) and `HeroSprites.build_cached`. Check that none of them can grow past the limit.

## Plan (in this order)
1. **Guard first.**
   - Add a test in `tests/`, run by `check.ps1`. It walks every `.png` under `assets/` that is part of the export, reads the size from the `.import` metadata or by loading it, and fails over 4096. Keep an explicit allow-list (8192) only for sheets that will wait.
   - At startup, log `RenderingServer` / `RenderingDevice` `LIMIT_MAX_TEXTURE_SIZE_2D`, and warn if a loaded atlas exceeds it.
2. **Fix `grass.png`** (urgent; affects every biome's carpet):
   - Fold the strip into a grid, for example 32 columns x 6 rows = 4096 x 768.
   - Every place that addresses the grass atlas by `Vector2i(col, 0)` must go through one mapping, for example `TerrainArt.grass_cell(index) -> Vector2i(index % 32, index / 32)`. Places to cover:
     - `terrain_art.gd`: carpet, meadow, short, long and swamp columns, `SWAMP_CARPET_FIRST`, `SWAMP_BANK_TILE`, `swamp_carpet`;
     - `ground_blend.gd`: `_kind_pixels` reads `SWAMP_BANK_TILE`, and `_turf_pixels` / `_meadow_pixels` read grass cells;
     - `world_map.gd`: the TileSet creation for `GRASS_SOURCE`;
     - the town-ground lawn and carpet code;
     - tools that compose the sheet: `terrain_compose.py`, `ground_v8_preview.py`, the meadow and town-ground composers. Grep for `grass.png`.
   - **Shader trap:** `shaders/grass_sway.gdshader` uses `tile.x >= still_from`, the atlas column, to keep the swamp turf still and to clip it at the coast. It also derives `tile` from `UV * texsz / cell_px`. After the fold the column alone means nothing. Use a linear index (`tile.y * cols + tile.x`), or keep the still kinds in their own rows and test `tile.y`.
   - Layout tip: one row per family (base, flowers, short, long, town lawns, swamp turf, swamp mud). New kinds then append without moving the others.
   - **Saves:** carpets are not saved (they are drawn from the world), so no save migration should be needed. Check that `SaveGame` does not store atlas coordinates.
3. **Character sheets** (8192 x 2048 = 32 frames x 256 px?):
   - Confirm the frame size and how `HeroSprites` / monster loaders slice them.
   - Options: split each sheet into 2 files of 4096 x 2048 (frames 0-15 and 16-31), or 8 direction rows into separate files.
   - Old fallbacks (`clothes`, `male_head1-3`) may be droppable from the export if the new hero layers cover them. Check `Hero.HAIR_LAYERS` / `HeroLook` before removing anything, and ask the owner.
4. **`terrain.png`, `tall_grass.png`, `swamp_reeds.png`:**
   - Re-flow to at most 4096 tall: wider columns, or a second sheet as a new atlas source.
   - `terrain.png` is addressed by (col, row) everywhere through `TerrainArt`, so a second source is cleaner than reflowing.
   - **Never change a TileSet while playing:** all sources must exist at TileSet creation.
5. **Verify:**
   - `check.ps1 -Full`.
   - In-game frames at 720x1280 of a meadow, a town street, a swamp shore and a hero close-up, compared with the current ones. Crop at 2x and confirm there are no shifted tiles.
   - An Android build: `tools/build_android.ps1`. Test on a real Mali/8192 phone if the owner has one.

## Notes
- **Owner rules:** judge in game; no visible change to any art (this is a repack only); report APK size before and after.
- **Same-number clash:** the swamp + town merge hit a clash where two ground-blend kinds shared an ID (`SWAMP_BANK` and `PAVED` both 13; fixed by making `SWAMP_BANK` 14). A cheap test that all `GroundBlend` kind constants are unique would stop that recurring.
- **Estimate:** grass fold plus guard is about 1 Sonnet session (2-3 h with checks). Character sheets and terrain are another 1-2.
