# Handover — Corrupted Oasis Dungeon ("The Sunken Maw") & Crimson Wendigo Boss

Written 2026-12-01 ~23:12 GMT-7 on branch `feat/desert-overhaul` (worktree `A:\IdleRealm\.claude\worktrees\desert_overhaul`, stacked cleanly on top of committed Desert Overhaul `1b26d77`). Coordinated with `idle_coordinator` + `create_art_assets`. **Not committed yet on top of `1b26d77` and not merged to `main`; Tier-1 previews only pending morning owner approval.**

## Owner Decisions Locked
- **Dungeon:** `"corrupted_oasis"` ("Sunken Maw"), large 3-level sprawling temple-cavern (`60×60`, danger 8), crimson & shadow lighting only (no green mist), blocking blood-red pools & decorative/blocking purple thorny vines (no floor traps).
- **Surface Entrance:** Standalone rare desert POI (`corrupted_oasis`, 28% per empty desert region), crimson-glowing sinkhole crater + volumetric smoke, scorched earth, purple vines, cyan-fissured obsidian fins, charred reused `desert_flora` & weathered reused `desert_ruins`.
- **Enemies:** Corrupted shader-rehued Ophidians (`corrupted_ophidian_{warrior,slinger,shaman}`, 0 MB extra sheets).
- **Boss:** `"crimson_wendigo"` — Navajo Wendigo-inspired colossal `bog_witch`-scale boss (`2.48×` hero = `345v`, `1/84 u`, `FRAME=512`), 8 dirs × 32 bespoke dancer frames (`stance 4, run 10, wide_slash 6, lunge_bite 6, die 6`), 3-move dancer combo (curved strafe-dashes with crimson afterimages, wide AOE claw slash + bleed, telegraphed predator lunge, normal bite damage + bleed with **NO lifesteal**, Phase 2 frenzy `<50% HP`), existing `is_boss=true` loot table.

## Status
**Done (uncommitted in worktree `desert_overhaul`, all tests passing):**
- **Wendigo Boss Model & Rig (`tools/blender/desert_boss/`):** `build_crimson_wendigo.py`, `wendigo_rig.py`, `export_wendigo.py` (663,925 voxels at `1/84 u`, 29-bone rig, 0/4 & 0/18 clipping). Previews: `build/mockups/desert_dungeon/wendigo_tier1_{montage,detail2x}.png`, `wendigo_se_anim_strip.png`.
- **Corrupted Oasis Kit (`tools/blender/corrupted_oasis_kit.py`):** 13 pieces + 4 additive glows rendered at Tier-1 (`assets/rendered/buildings3/corrupted_oasis.{png,json}`, `corrupted_oasis_glow.{png,json}`, `1907×467` px). Preview: `corrupted_kit_tier1_montage.png`.
- **Engine Systems:** `data/{dungeons,pois,monsters,art}.json`, `scripts/world/{dungeons,pois,poi_manager,cave_edges,desert_dunes,lighting,terrain_art,roads,prop_art}.gd`, `scripts/combat/{monster,monster_spawner}.gd`, `scripts/magic/spell_fx.gd`, `scripts/hero/{hero_sprites,hero}.gd`, `scripts/main.gd`, `shaders/corrupted_{prop,monster}.gdshader`, `tests/test_corrupted_oasis.gd` (**PASS #315, 260 checks**).
- **In-Game v2 Captures (`build/mockups/desert_dungeon/ingame_v2/`):** `entrance_v2.png`, `cavern_l1_v2.png`, `boss_sanctum_v2.png`, `corrupted_oasis_ingame_showcase.png`, `corrupted_oasis_spot_check_2x.png`.

**Open (for morning after owner approval):**
1. Smooth `BloodPoolFloor` shorelines (currently 3×3 sub-diamond steps visible at 2×).
2. Deduplicate double boss spawn in `--start=wendigo_boss` / `--demo=crimson_wendigo` and trace the 1 remaining `Invalid polygon data, triangulation failed.` warning in `SpellFx` during live boss combat.
3. Run Tier-3 renders: `export_wendigo.py -- --tier=3` (~20 min at `24 spp, ss=2, OIDN`, `<=4096 px`/page, lossy WebP) + `corrupted_oasis_kit.py -- --tier=3` (~4–5 min, `128 spp, ss=2`, lossy WebP).
4. Capture final in-game Level 3 Wendigo boss & combat VFX frames with the real 256-frame sheet, commit cleanly on `feat/desert-overhaul`, and run `tools\check.ps1 -Full` before merging to `main` (if approved).

## Next Three Actions (After Morning Approval)
1. **Code Polish (inherit, ~5 min):** Smooth `BloodPoolFloor` curves (`cave_edges.gd`), dedup boss spawn (`main.gd`), fix `SpellFx` polygon triangulation (`spell_fx.gd`), re-run `corrupted oasis` test.
2. **Tier-3 Renders & WebP Import (~25 min):** Run `corrupted_oasis_kit.py -- --tier=3` and `export_wendigo.py -- --tier=3`, apply lossy WebP `.import` settings, re-import in Godot, verify all pages `<=4096 px` and capture final live Wendigo boss sanctum & combat frames.
3. **Verify & Commit:** Run targeted tests (or `check.ps1 -Full` if merging to `main`), clean temp mockups, commit on `feat/desert-overhaul` (and merge to `main` only on owner OK).
