# Handover — Swamp redesign (ground, water, trees, vegetation)

Started 2026-11-30 22:18 GMT-7 from the owner's 4 reference images (now in `reference_art/swamp/` on the swamp branches). Coordinated with `idle_coordinator`, art via `create_art_assets` + `create_ground_assets`. **Nothing is merged to `main`.** Tier 1/2 preview quality only; no tier-3 (final) renders without the owner's yes.

## Owner intake answers (2026-11-30)
- Palette: natural green swamp like the dioramas; glowing plants only as sparse accents.
- Trees: replace ALL swamp trees with the new set; owner decides later which are choppable.
- Water: existing water shader with a swamp setting + floating duckweed/lily-pad sprites (seeded, never baked).
- No creatures.
- Work in a new worktree; pause agents near 75% of the 5-hour window, resume after reset.

## Where things are
| Branch | Worktree | Content |
|---|---|---|
| `feat/swamp-art` | `.claude/worktrees/swamp-art` | Ground generator `tools/blender/ground_v8_swamp.py` (+ `_patch`, `_preview`), swamp water (`data/water.json`, `shaders/water.gdshader`, `scripts/world/water_view.gd` floaters), reed sheet support in `terrain_art.gd`/`world_map.gd`, sway off for swamp turf (`grass_sway.gdshader` `still_from`). Notes: `docs/plans/handoff_swamp_ground.md`. |
| `tmp/swamp-preview` | (same) | Preview sheet swaps (grass.png cols 82+, swamp_reeds.png, swamp_floaters.png) + `swamp_carpet` mapping. Throwaway. |
| `feat/swamp-flora` | `.claude/worktrees/swamp-flora` | `tools/blender/swamp_flora.py` (16 models), `swamp_flora_sheet.py`, `assets/rendered/swamp_flora.png/.json` (1.2 MB PNG), TerrainArt atlas source 5, `swamp_tree_name` spacing pick, test "swamp flora art". |

Pictures: `swamp-art/build/mockups/swamp_ground/` (ingame.png, crops, 6x6 patches) and `swamp-flora/build/mockups/swamp_flora/` (montage.png, ingame.png, ingame2.png).

## Status
- Ground + water tier 1: done. Mottled olive/ochre/dark-green turf, murky green water, lily pads and duckweed rafts. Open: banks are a thin sand strip (should be mossy mud with duckweed rims), reeds thin/sparse.
- Trees + plants: in game on their own branch. Cypresses spaced apart (≥3 cells), sage moss, saplings and twisted trees between. Open: twisted bark reads rust-orange.
- **Scheduled 06:14 GMT-7** (after the usage reset): one agent combines both branches on `tmp/swamp-combined`, fixes banks, reeds and bark colour, and takes 2-3 in-game frames. Results will be added here and sent to you.

## Update 2026-12-01 08:45 GMT-7 (owner awake, feedback applied)
- Owner: no mangrove roots, trees 1.5x taller, big cypress mostly dead -> done on `feat/swamp-flora` (f095951). Lively plants added (ferns, fiddlehead, lime moss, broadleaf, flowers, shrub), clustered, ~60/40 lively vs dead.
- Owner: ground flat/bland -> 18 tiles (one lumpy turf 82-90, mossy mud bank 91-99). Reeds mostly in the shallows along shore (owner).
- Combined preview: `tmp/swamp-combined` (merge 98c19f8, code 0b3641f, pictures 7d76123), frames in `swamp-art/build/mockups/swamp_combined/v2/`. Narrow tests pass; check.ps1 not run.
- Open: hummock relief only modestly visible in game; reed sheet now 4.48 MB PNG (before WebP); Godot segfaults now and then in the mountain thread during movie runs (seen by the agent; not investigated); dense tree stands hide the hero.

## Found on `main` (bug, not caused by this work)
The meadow ground merge reused `grass.png` columns 28-45, where the old swamp carpets lived, so the swamp on `main` today shows meadow lawn/flower tiles. The new swamp carpets live at columns 82+ and fix this once merged.

## Decisions for the owner (defaults I used in brackets)
1. **Approve the look** from the combined frames? (yes → tier 3: full-quality renders, about 30-40 min of Blender, then check.ps1 and merge.)
2. **Which trees are choppable?** [For now cypress, twisted and saplings block and can be chopped like today; stump, snag, log and plants are walk-through decor.]
3. **Tree density:** [Art-only spacing rule: a big cypress needs 3 free cells around it; world generation unchanged.] Want more open swamp (fewer TREE cells, a world-gen change) instead?
4. **Glow plants at night:** glow sprites are rendered but not wired (no glow path for terrain decor yet). Add one (small code task)? [Skipped.]
5. **Swamp turf no longer sways/parts around the hero** (sway smeared the busy turf into streaks). OK, or should the reeds alone sway? [Reeds are the only swaying swamp kind.]
6. **Size:** about +3 MB ground/reeds + ~0.3 MB trees (lossy WebP) — well inside the +15 MB ground budget.

## Usage log
- 5-hour window: two waves paused/split by the 70% guard (22:20-00:45 reached 68%; 01:14-02:16 reached ~65%). Weekly 16% → ~29%.

## Next actions
1. (06:14 auto) Combined preview agent, Sonnet, worktree swamp-art, branch `tmp/swamp-combined`: done when 2-3 clean frames + crops exist.
2. On owner yes: tier-3 renders of ground (`ground_v8_swamp.py`) and flora (`swamp_flora.py`) at full samples, repack sheets, `check.ps1 -Full`, merge both feature branches into `main`, delete tmp branches and worktrees.
3. Remove `WATER_SWAMP` tiles and `render_swamp.py` leftovers once the shader water is merged.

## Update 2026-12-01 ~09:25 GMT-7 (paused at 70% of the 5-hour window)
- Done in the swamp-art working tree on `tmp/swamp-combined` (not committed):
  - snag and leafy shrub removed (flora sheet 24 frames, 2.12 MB);
  - red glow on the mushroom and the glow reed tips;
  - reeds cut from 320 to 144 tiles (sheet 4.48 to 2.08 MB);
  - mud bank cut to 4 tiles (grass.png columns 91-94).
- Why the reed rows looked identical: only 9 of the 20 edge masks were rendered, and the rest were copies.
- Jagged shore: not fixed. The suspect is the swamp carpet under the sway shader, which has no coast clip, but the first try changed nothing. Notes are in `docs/plans/handoff_swamp_combined.md`.
- Resume is scheduled for 11:14 GMT-7, with an ETA of about 12:00 GMT-7 for the shore fix, the v3 sheet and the frames.

## Update 2026-12-01 12:25 GMT-7 (v3 delivered)
- The sheet cuts were committed by the agent (6a193dd, 3f5d379).
- Jagged shore: fixed by the coordinator (364e6ef).
  - Cause: the coast lookup used GLSL `%`, which wraps negative cell coordinates wrong, so every shore at negative coordinates read as dry land.
  - The sway shader also never clipped the carpet. It now clips the swamp carpet columns only; the meadow is unchanged.
  - This bug is also on `main` (in the reduced-motion carpet clip).
- Pictures are in `swamp-art/build/mockups/swamp_combined/v3/`: shore_before_after.png, frame_shore.png, swamp_sheet_v3.png.
- Narrow tests pass: water view, terrain and hero art build, swamp flora art.
- Remaining nit: a faint straight darker line inside the mud bank at 2x; it is hardly visible at 1x.

## Update 2026-12-01 ~16:00 GMT-7: approved, final, merged
- The owner approved the look. Tier-3 renders are done (128 samples, OIDN; 7b56cef).
- Grotto entrance is 2x (4x4 cells) with a green door glow matching the owner's reference (`reference_art/swamp/door_glow_reference.jpg`).
- Merged with main's town ground (1d7937d).
  - Swamp carpet columns moved to 154-166 of grass.png.
  - GroundBlend kind clash fixed: SWAMP_BANK 14 (PAVED is 13).
- `check.ps1 -Full` passed (311 tests); narrow re-test after the clash fix passed.
- Merged into main and pushed.
- Follow-up: `HANDOVER_tile_sheets.md` (grass.png is 21376 px wide; too large for phone GPUs).
- Still open for the owner:
  - which swamp trees are choppable;
  - tree density;
  - glow plants at night (the grotto door glow is wired; plant glow sprites are not).

## Update 2026-12-01 ~16:05 GMT-7: owner decisions applied
- **All swamp trees are choppable.** Cypress, twisted trees and saplings are TREE cells cut by normal lumberjacking. `tests/test_swamp_glow.gd` checks it.
- **Glow plants light up at night.** `SwampGlow` (`scripts/world/swamp_glow.gd`) gives each glow mushroom and glow reed in view a red additive sprite and a small red light pool, at night only.
  - The sprites are depth-sorted with their plant, so trees in front hide them.
  - At most 36 plants glow at once.
- Frame cost was not isolated (the profile is capped by vsync).
