# Handoff: mine props wave 4 (2026-12-03)

Done (uncommitted, worktree `mine_redesign`)
- Generator `tools/blender/mine_props_mockup.py`: mock-up commands `pscene`, `psheet`, `pdecline`, `pall`; production sprites `psprites` (needs `KIT_ART_SCALE=2.0`, ~2 min) -> `assets/rendered/mine/mine_props.png/.json` (torch_a/b, timber_a/b, mouth_a/b, decline_a/b, cart_x/y, stal_0..5; `_a` faces +y, `_b` faces +x; origin = face midpoint / cell centre; json has `flames`). `.import` set to lossy WebP 0.8 (`python tools/blender/kit_imports.py --mine`, then set lossy_quality=0.8 in all `assets/rendered/mine/*.import`).
- Decline redone: framed cut in the wall like the mouth, steep stepped ramp (drop 36 cubes over 60) into a black hole, plank-lined, no roof on the floor.
- Game: `scripts/world/mine_props.gd` (sheet loader, facings, stalagmite variants, `plan_track` = smooth rail curve), `PropArt._draw_mine` / `_draw_rails` (hooked after `_draw_sprite`, only for props with meta `mine`), `PoiManager._mine_props` (meta `mine`, rails pieces incl. cells the smoothed curve crosses, one minecart per mine on a straight stretch), `data/mine_walls.json` `ore_overlays: false` (MineWalls.overlays_ready false -> PropArt's old ore_vein outcrop and crystal polygons are drawn; gameplay ore untouched).
- Test: `tests/test_mine_walls.gd props` (registered in run_tests.gd).
- Frames: `build/mockups/mine_v2/ingame_props_{mouth,decline,default,ore,tunnel}.png`, copies `ingame_walls_{default,tunnel,ore}_r7.png`.

Open
- `tools/check.ps1` (fast) was started in the background, log `build/check_props2.log`; result not yet read when this was written.
- Torch sprite reads small and cluttered at game scale (16x32 px); the PropArt `_flame` blob (scale 0.3) sits on top of it. Torches on rim-facing walls (face (0,-1)/(-1,0)) and portals/timbers whose wall faces away fall back to the old code-drawn placeholder.
- Stalagmite and cart sprites not inspected in game.
- APK size not built; imported mine sheets total about 0.4 MB.

Round 2 (2026-12-03, owner feedback)
- Hero = 142 art px (1.8 u, 58 cubes). Mouth, decline and timber are now 1.3x: opening 41 x 75 cubes (1.3 x 2.35 u), posts 7 cubes, timber 46 wide x 70 tall (consts `OW, HK, PW` in `tools/blender/mine_props_mockup.py`). Sprites re-rendered (`psprites`).
- Walls: `tools/blender/mine_walls.py` frame 136 x 410, anchor (68, 370), tall walls up to 3.4 u (`HlB = 0.42 + 2.78 * wb`, `nz` 3.4 u); 124 pieces re-rendered (13 min) and assembled: sheet 4080 x 2050. `hide_offsets` unchanged, so tall walls now hide more floor behind them (the see-through circle covers the hero).
- Decline: rails end 2 cells short of the decline cell (stop beam across the top of the slope, built into the decline sprite); `PoiManager._mine_props` drops those track cells.
- Tests: `--only=mine` 11 passed (props test fixed: overlays flag was missing from mine_walls.gd, rail-gap test now checks shared end points); `--only="tile sheets"` passed. No check.ps1 run for round 2 (owner).
