# Handover — Corrupted Oasis Dungeon ("The Sunken Maw") & Crimson Wendigo Boss

Updated 2026-12-02 ~10:22 GMT-7 on branch `feat/desert-overhaul` (worktree `A:\IdleRealm\.claude\worktrees\desert_overhaul`), cleanly merged with `origin/main` (`d0050f6`, 4096 px tile-sheet repack + swamp glow) at commit `86828c6`. Coordinated with `idle_coordinator` + `create_art_assets`. **Tier-3 production complete & committed on `feat/desert-overhaul` (not yet merged into `main` or pushed).**

## Owner Decisions Locked
- **Surface Entrance POI (`corrupted_oasis`):** Standalone rare desert POI (`radius [24, 26]`, total diameter ~56–60 cells), **2× scaled `12×12` gaping crimson sinkhole pit (`crater_pit`, `1229×636` px)** where the hole itself IS the dungeon entrance (glowing door art removed), smooth downhill empty-lakebed depression (`0.0` → `-1.65` levels), shader-blended cracked charcoal scorched earth inside `r <= 20–22` feathering gradually into clean normal desert outside (`r >= 31`), cyan-fissured obsidian fins, purple thorny vines, charred reused desert flora, and **zero buried sandstone ruins** (`48.5`-cell exclusion radius). North crater rim shoulder band fixed via `DesertDunes.crater_collar_weight_at()` + 3×3 neighborhood caches in `DesertOases`.
- **Dungeon Interior (`corrupted_oasis`):** Large 3-level sprawling temple-cavern (`60×60`, danger 8), crimson & shadow lighting only (no green mist), golden `SHORE_SAND` floor with `SandUnderfill`, warm sandstone cavern walls, carved stone stairs, smooth metaball glossy crimson blood-red pools (blocking scenery, no floor traps), purple thorny vines, charred reused flora/ruins, and **corrupted shader-rehued Ophidians** (`corrupted_ophidian_{warrior,slinger,shaman}`, 0 KB duplicate sheets).
- **Boss (`crimson_wendigo`, Level 3):** Navajo-Wendigo-inspired predator rebuilt at **2× voxel resolution (`VOX_SIZE = 1/168 u`, 4.73M voxels)** with shorter legs, longer gaunt torso, sculpted non-cylindrical bony/sinewy arms & elbow spurs, 22-fanged skull mask with crimson forehead mark, 95%+ pure bone antlers with delicate crimson bead charms, pale-bone claws with subtle crimson tips, crisp Navajo diamond loincloth, **quadrupedal all-fours stance & crawl**, **one-arm sweeping swipe & one-arm lunge/bite launched from all fours**, curved strafe-dashes with crimson afterimages, normal bite damage + bleed (**NO lifesteal**), Phase 2 Frenzy `<50% HP`, existing `is_boss=true` loot table, `"name_height": 170.0`.

## Tier-3 Production Assets & APK Footprint (Lossy WebP `mode=1, q=0.49`)
Every exported PNG is strictly `<= 4096 px` and verified by `tests/test_tile_sheets.gd`:
- **Corrupted Oasis Kit (`assets/rendered/buildings3/corrupted_oasis{,_glow}.{png,json}`):** `128 spp, ss=2, OIDN` (`405.4s`), `1882×780` px (12 pieces + 3 additive glows):
  - `corrupted_oasis.png` `.ctex`: **129.8 KB** (`VP8X`)
  - `corrupted_oasis_glow.png` `.ctex`: **184.3 KB** (`VP8X`)
  - Subtotal: **314.1 KB**
- **Crimson Wendigo Boss (`assets/rendered/layers/crimson_wendigo{,_1,_2}.png`, `crimson_wendigo.json`):** 8 dirs × 32 bespoke frames = **256 frames**, `20 spp, ss=1, OIDN` (`1,380.5s`):
  - `crimson_wendigo.png` (`4096×4069`) `.ctex`: **3,523.3 KB** (`VP8X`)
  - `crimson_wendigo_1.png` (`4096×4092`) `.ctex`: **3,552.2 KB** (`VP8X`)
  - `crimson_wendigo_2.png` (`4096×1100`) `.ctex`: **841.3 KB** (`VP8X`)
  - Subtotal: **7.92 MB** (matching `bog_witch` at `7.70 MB`)
- **Zero-duplication reuse:** Flat sand, oasis grass/reeds/ferns, dungeon stairs, charred flora/ruins, and Corrupted Ophidians add **0 KB** of duplicate sheets.

## Verification
- `tests/run_tests.gd -- --only="tile sheets,corrupted oasis"`: **6/6 suites PASSED (604 checks)**, including strict `<= 4096 px` PNG guard across all 3 Wendigo pages and merged `origin/main` sheets (`grass.png` 32-col fold, `terrain_2.png`, `swamp_reeds.png` 2-block fold).
- Live 720×1280 captures verified spot-by-spot:
  - Surface crater (black-band-free): `build/mockups/desert_dungeon/ingame_v5/crater_200_wide_fixed.png`
  - Live Level 3 Sanctum & Boss Combat (256-frame quadrupedal Wendigo): `build/mockups/desert_dungeon/final_tier3/wendigo_live_{sanctum,combat}.png`

## Quick Play-Test Commands
```powershell
# Surface Corrupted Oasis crater entrance
C:\Godot\Godot_v4.7.2-stable_win64_console.exe --path A:\IdleRealm\.claude\worktrees\desert_overhaul -- --seed=7 --start=corrupted_oasis

# Dungeon Level 1 temple-cavern
C:\Godot\Godot_v4.7.2-stable_win64_console.exe --path A:\IdleRealm\.claude\worktrees\desert_overhaul -- --seed=7 --start=corrupted_cave:1

# Level 3 Crimson Wendigo boss sanctum
C:\Godot\Godot_v4.7.2-stable_win64_console.exe --path A:\IdleRealm\.claude\worktrees\desert_overhaul -- --seed=7 --start=wendigo_boss

# Live Wendigo combat showcase (geared hero vs Crimson Wendigo)
C:\Godot\Godot_v4.7.2-stable_win64_console.exe --path A:\IdleRealm\.claude\worktrees\desert_overhaul -- --seed=7 --demo=crimson_wendigo
```

## Remaining Before Merging to `main`
- Owner sign-off on live Tier-3 captures, optional `tools\check.ps1 -Full` pre-merge sweep, merge `feat/desert-overhaul` into `main`, and push when requested.

**Update 2026-12-10:** the boss art was replaced by the crouching TRELLIS wendigo (stance 6, run 8, one-claw lunge `wide_slash` 6, two-hand slam `lunge_bite` 8, die 6; 34 columns). The 256-frame model, its scripts (`build_crimson_wendigo.py`, `export_wendigo.py`, `wendigo_rig.py`) and the old sheets are gone. Re-make: see `tools/blender/desert_boss/export_wendigo_crouch.py` and CLAUDE.md.
