# Mine and cave redesign (branch `feat/mine-redesign`)

Started 2026-12-02. Worktree `.claude/worktrees/mine_redesign`. References: `reference_art/dungeons/mine_cavern_reference.jpg` (cavern), `wall_torch_reference.jpg` (torch). Approved mock-up: look C, `build/mockups/mine_v2/v2_C.png` (`tools/blender/mine_v2_mockup.py -- scene C`).

## Owner decisions
- Rock voxels at **1/168 u** (sub-pixel at phone scale: the rock's shape carries the look).
- Natural cave walls, never blocky rectangles. Back walls (screen-up side of the floor) are **~1.5 tiles** tall and rise round the tunnel mouths. Front walls are cut to a low broken rim. **Black above the walls.**
- **No stairs** in caves or mines. Level 1 is entered through a timber-framed tunnel mouth; deeper levels through a covered, timber-framed tunnel sloping down. Both open into back walls.
- Organic caverns (4-6 per level) joined by winding 2-3 cell tunnels (layout maps approved as shown).
- **Floors are open:**
  - timber shoring stands along the walls;
  - stalagmites are at the wall feet, plus rare groups of 2-4 on the floor;
  - no crystals on floors; few crystals overall, in walls only, with the ore.
- **No campfires. Wall torches only** (iron bracket on the rock, caged flame, per the reference).
- Plain caves share the walls and floor; timber, rails, torches and the cart are in mines only. The smelter is on level 1 only.

## Architecture
1. **Layout:** `MineLayout` (`scripts/world/mine_layout.gd`, `data/mine_layout.json`) replaces the cave/mine generation in `dungeons.gd`. It keeps the layout keys and the portal routing (`up` = tunnel mouth, `down` = decline). The world never builds a level on the main thread in one go (over 5 ms).
2. **Walls:** `MineWalls` (new, modelled on `dungeon_kit.gd`) draws dual-grid wall sprites, Y-sorted under `WorldMap`.
   - Each cell is F (floor), L (rock that would hide floor screen-up of it, so a low rim) or T (tall back wall).
   - One piece per cell corner. Its key is the states of the 4 cells round it.
   - Variant = (corner.x mod P, corner.y mod P), with P = 2 (torus noise, so neighbours always match).
   - Rock far from floor stays black (no sprite).
   - Mineable ore and the rare crystals are overlay sprites on wall faces.
   - `CaveEdges` is no longer used for caves or mines.
3. **Art:** `tools/blender/mine_kit.py` holds the look-C generators. A sheet renderer draws every key that occurs (enumerated from many generated levels) x P² variants, with the G8 method (real neighbours, keep owned pixels) and black-fading tops, at art scale 2.0. Output: `assets/rendered/mine/*.png` + `.json`, each at most 4096 px, imported as lossy WebP.
   - Floor: cave dirt on a P = 3 torus.
   - Cart track: a rail strip built in grid space under the iso transform (no per-cell rail tiles).
4. **Props:**
   - wall torch (2 back-wall facings, `FireFx` + `LightGlow` like the crypt);
   - timber shoring and tunnel mouth (2 facings each);
   - decline (2 facings);
   - stalagmite groups (4-6 variants);
   - minecart, rubble, smelter;
   - later: the surface mine entrance and cave mouth.
5. **Lighting:** the existing underground `CanvasModulate` (`Lighting.ambient_color`) plus the hero's torch and the wall-torch `PointLight2D`s.

## Waves
| Wave | What | Who | State |
|---|---|---|---|
| 1 | Mock-ups A/B/C, layout maps | Sonnet x2 | done, C approved |
| 2 | MineLayout in game, walk-in entry, decline, placement rules, saves, tests | Sonnet (gameplay) | running; note `docs/plans/handoff_mine_gameplay.md` |
| 3 | Wall pieces + floor sheet, `MineWalls` renderer | Sonnet (art) | built (wave 3c): voxel rock at **1/32 u cubes** (owner's pick), the approved "b2" face. Pieces: `KIT_ART_SCALE=2.0 blender -b --python tools/blender/mine_walls.py -- pieces <work>` then `-- assemble <work>`; floor `-- floor assets/rendered/mine/mine_floor.png` (P = 3 torus, 1/32 cubes, ~1/3 of the old pebbles); buttress sprites `-- buttress` (15 ribs, `mine_buttress.png/.json`); ore/crystal overlays `-- overlays`. Keys: `tools/mine_wall_keys.gd --write`. Then `python tools/blender/kit_imports.py --mine` (lossy WebP, set lossy_quality 0.8) and `Godot --import`. Wall contour = marching-squares iso-line of the 4 cell values (bilinear, shifted 0.1 into the floor) plus torus noise (period 2, cube hash mod 64); relief 0-12 cubes (columnar ridges, Voronoi cracks, soft strata), ragged top fading to black in whole cubes, thin cap, rock deeper than ~0.5 u not drawn (pure black), floor cubes carry on under recesses. Buttresses: `MineWalls.buttress_spots` (hash minimum along tall back-wall feet, clear of portals/track/timbers/torches/ore), sorted 6 px in front of the contour point. Frames `build/mockups/mine_v2/ingame_walls_*.png` (older rounds `_r1`, `_r2`). |
| 3c | **Approved 2026-12-02**: visible 1/32 u cubes, b2 jagged columnar face, trimmed ragged top fading to black, wandering foot line, and a seeded pool of 14 rough buttress ribs as their own sprites (reach ≤ 0.4 u). Floor re-voxelised at 1/32 with fewer pebbles. Mock-ups: `build/mockups/mine_v2/rock32_buttresses*.png`, `rock32_buttress_sheet.png` (`tools/blender/mine_rock32.py`) | Sonnet (art) | in production |
| 3d | In-game match. Rounds e7e9418 and 957a3c0 still missed the mock-up. Root cause: the piece generator (`mine_walls.py` vox_scene) had its own rock field. Fix: port `mine_rock32.wall_b2` 1:1, made torus-periodic, gated by an A/B strip (`port_ab.png`) | Sonnet (art) | done (fd0e2f8, crown fix 041dd91). Known gaps: wall a bit shorter and darker than the mock-up; the top band and rims show faint vertical stripes. Notes: `handoff_mine_art.md` |
| 3b | Rock material redo. Owner, 2026-12-02: the look-C vertical striations "look like strips or hair". New look: chunky stepped blocks and horizontal ledges, as in the reference. Steps: 3 options in `rock_options.png`, the owner picks one, then re-render with the round-2 geometry fixes (top fades to black, no rim notches, black interior) | Sonnet (art) | options mock-up running |
| 4a | Props mock-up: `build/mockups/mine_v2/props_scene_2x.png` and `props_sheet.png` (`tools/blender/mine_props_mockup.py -- pall`, KIT_ART_SCALE=1.4286). Weak points to fix in production: the decline reads like a shed porch (needs a steeper visible ramp and a dark hole); the crystal looks detached; ore is a little busy; stalagmites are pale | Sonnet | sent to the owner 2026-12-02, awaiting approval; production after the weekly reset (Dec 7) |
| 4 | Props (torch, timber, mouths, decline, stalagmites, cart, crystals, ore) and the surface entrance. **Rails must be continuous, with curved turns**: the current per-cell straight lines are placeholders that break at every turn | Sonnet (art) | after the wall look is approved |
| 5 | Full check, APK size report, merge to main | coordinator | |

Budget: mine art at most +6 MB APK. Every Godot run has a timeout. Long tests run only when they touch dungeons, mining or the hero's travel.
