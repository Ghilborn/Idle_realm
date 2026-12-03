# Handoff: mine and cave art (walls, floor, buttresses), 2026-12-02

State (worktree `.claude/worktrees/mine_redesign`, branch `feat/mine-redesign`)
- **Walls** (`tools/blender/mine_walls.py`, `scripts/world/mine_walls.gd`, `data/mine_walls.json`): dual grid, one sprite per cell corner, key = states (F/L/T) of the 4 cells, variant = corner mod 2 (torus noise period 2). 31 keys x 4 = 124 pieces, `assets/rendered/mine/mine_walls.png/.json` (4080x1220, art scale 2.0).
  - Rock is **cubes of 1/32 u** (owner's pick), the approved `mine_rock32.py wall_b2()` face (domain-warped columns, slanted cracks, strata, clip 0.38), with every noise periodic in S = U - V. Contour = iso-line of the bilinear corner values + wandering foot line. Top: ragged solid line (opening of radius 3 cubes), thin cap, fade to black over the top 25% in whole cubes, rock deeper than ~0.15-0.3 u behind the face black.
  - Pieces are rendered in game coordinates and mirrored in y at render time (`mirror_y`): Blender's y is the game's y flipped.
- **Floor** `mine_floor.png` (P = 3 torus, 1/32 cubes, ~1/3 of the old pebbles; the 4th column is a clear tile for rock cells). `TerrainArt` source `MINE_SOURCE` (rows from `MINE_ROW` = 200).
- **Buttresses** `mine_buttress.png/.json` (15 ribs, face towards +y; flipped for +x faces) placed by `MineWalls.buttress_spots` (hash minimum along tall back-wall feet, clear of portals/track/timbers/torches/ore). Sorted 6 px in front of the contour point.
- **Ore and crystals** overlays `mine_ore.png/.json` (smooth look, not yet restyled to cubes). PropArt skips drawing mine ore/crystal when the sheet exists.
- Tests: `tests/test_mine_walls.gd` (states, keys covered, buttress spots), registered in `tests/run_tests.gd`.

Commands (art scale 2.0 needed)
```
set KIT_ART_SCALE=2.0
blender -b --python tools/blender/mine_walls.py -- pieces <work dir>      (~7 min, resumable)
blender -b --python tools/blender/mine_walls.py -- assemble <work dir>
blender -b --python tools/blender/mine_walls.py -- floor assets/rendered/mine/mine_floor.png
blender -b --python tools/blender/mine_walls.py -- buttress               (15 ribs)
blender -b --python tools/blender/mine_walls.py -- overlays                (ore + crystals)
python tools/blender/kit_imports.py --mine ; set lossy_quality=0.8 in the three .import files ; Godot --import
Godot --headless --script res://tools/mine_wall_keys.gd -- --write       (after the F/L/T rule or MineLayout changes)
```
Frames: `shoot.ps1`-style run with a temporary `override.cfg` (see CLAUDE.md), `-- --nosave --seed=7 --start=mine:2 [--zoom=0.6]`, ore spot `--cell=159822,-160046 --zoom=1.0`. Mock-ups and crops: `build/mockups/mine_v2/` (`rock32_*`, `voxel_options`, `port_ab`, `crops/`), generators `mine_rock32.py`, `mine_voxel_options.py`, `mine_rock_options.py`.

Wave 4 (props, placeholders until then)
- Wall torch (iron bracket, caged flame, FireFx + LightGlow like the crypt; 2 facings), timber shoring and tunnel mouth (2 facings each), decline, stalagmite groups (4-6 variants), minecart, rubble, smelter, rails strip, surface mine entrance and cave mouth. Build them as 1/32 cubes in the same grey-brown palette (and timber in `palette` style) so they sit with the walls.
- Restyle ore chunks and crystals as cubes; re-check them against the new wall face.
- Hero behind a tall wall: not reproducible with the L/T rule (floor within ~1.8 cells screen-up makes rock a low rim); check the see-through circle on tall pieces and on buttresses once props stand against walls.

Known issues
- Small dark triangles at rim/floor junctions in older frames were not traced (fog tiles over ore cells are the suspect; not tested).
- Buttress join to the wall face is passable at 2x but the root and the foot line are visible on close look.
- Wall height and relief are a little lower than the mock-up's; `face_depth` and `Hl` in `vox_scene` are the knobs.
