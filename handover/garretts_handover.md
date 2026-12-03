# Garrett's handover: mine and cave redesign (2026-12-03)

## Where things stand

- The mine redesign is merged into `main` at 684ff1e (a fast-forward of `feat/mine-redesign`).
- Plan: `docs/plans/mine_redesign.md`. Notes: `docs/plans/handoff_mine_art.md` (walls, floor, buttresses) and `docs/plans/handoff_mine_props.md` (props, rails, torches).

What is in the game:

- **Walls:** natural voxel walls (1/32 u cubes, the approved "b2" face), up to 3.4 u tall.
- **Buttresses:** jutting rib columns along the walls.
- **Walk-in entrance:** a tunnel mouth, with no stairs.
- **Decline:** a timber-framed slope down to the next level, with a stop beam where the rails end.
- **Timber supports:** they stand along the walls and are taller than the hero.
- **Rails:** smooth curves, drawn in code with sleepers.
- **Torches:** iron caged-lantern wall torches, on tall back walls only.
- **Ore:** mineable ore is drawn with the ore-node prop; there is no ore or crystal wall art.

### Owner rules

- **Tests:** do not run `tools/check.ps1` (fast or full) on the mine work. Verify with `Godot --headless --path . --script res://tests/run_tests.gd -- --only=mine`, and add `--only="tile sheets"` when sheet sizes change.
- **Art:** follow the mine look decisions in `docs/plans/mine_redesign.md`:
  - no crystals or ore art on walls;
  - floors stay open;
  - timber and torches go along the walls only;
  - no campfires.

## Tasks from the owner

1. **Make cave and mine torches 50% smaller.**
   - The sprite is `torch` in `assets/rendered/mine/mine_props.png`, made by `tools/blender/mine_props_mockup.py` `torch()`.
   - Halve the sprite and scale `FireFx` and `LightGlow` to match (code in `scripts/world/prop_art.gd`, `_draw_mine`).
   - Check the mount height still suits the wall.
2. **The see-through circle must not affect mine cart rails or other ground art.**
   - The hero's see-through circle currently cuts into the rails, which are drawn in code by `PropArt._draw_rails`, and into other ground-level art.
   - Limit the circle to tall wall pieces, buttresses and other upright art.

## Follow-up work (weak spots found in review)

3. **Hero drawn behind timber and torches.** Timber and torches sort 24 px nearer than their cell (`sort_shift`), so they always show in front of the rock. A hero standing right in front of one is drawn behind it. Find a sort that keeps them in front of the rock but behind a hero who is nearer.
4. **Torches overlap timber.** Placement does not keep torches clear of timber beams. Add a spacing rule in `PoiManager._mine_props`.
5. **Torch bracket.** The lower iron strap reads as a grey block at 1x. Torches are also far apart: check the spacing after task 1, and get a frame with several torches (`--start=mine:1 --torch=N`).
6. **The decline looks like a plank-lined pit**, not a ramp going down. It needs a clearer slope down into the dark.
7. **Rails look slightly wobbly on long curves** (seen in `--torch=2`, seed 7). Smooth more, or fit a spline through fewer points (`MineProps.plan_track`).
8. **Caves and other mine areas have not been re-checked with the taller walls.** Shoot plain caves (`--start=cave:1`, `--start=cave:2`) and a few mine levels, then look for:
   - the see-through circle on the tall pieces;
   - a hero standing behind a tall wall;
   - buttress joins.
9. **Not yet inspected in game:** the minecart, the stalagmite groups and the ore-node fallback, all on cave floors. Take 2x crops.
10. **Wall face detail:**
    - faint vertical stripes in the top band and on the rims;
    - the root of the buttress join is visible up close;
    - small dark triangles at rim and floor joins, seen in older frames and not traced yet.
11. **Still to build:** the surface mine entrance and cave mouth (the outside view), plus rubble and the smelter in the new style.
12. **Wave 5:** an APK size report (budget: mine art at most +6 MB) and an Android test on a phone. Wave 5 in the plan also called for a full test run before the merge. The owner waived that, so the full suite has not been run since wave 3d; plan one when the owner allows.
13. **Old branch:** when `feat/desert-overhaul` merges, its save format must move to `SaveGame.VERSION` 8, because `main` is already at 7.

## Useful commands

- Start in a mine: `C:\Godot\Godot_v4.7.2-stable_win64.exe --path . -- --nosave --seed=7 --start=mine:1`. Add `--torch=2` to stand by a torch, or `--zoom=0.6`.
- Re-render the props sheet: `KIT_ART_SCALE=1.4286 blender -b --python tools/blender/mine_props_mockup.py -- psprites`, then `Godot --import`.
- Re-render the wall pieces (about 13 min): see `docs/plans/handoff_mine_art.md`.
- Crop a frame at 2x: `Godot --headless --path . --script res://tools/crop_png.gd -- in.png out.png x y w h 2`.
