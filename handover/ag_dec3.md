# Antigravity Handover — Dec 3 (`feat/desert-overhaul`)

## Branch & Status
- **Worktree:** `A:\IdleRealm\.claude\worktrees\desert_overhaul`
- **Branch:** `feat/desert-overhaul` (merged `origin/main` through `49430ce`)
- **Remote:** Pushed to `origin/feat/desert-overhaul`
- **Tests:** `levels connect`, `mine walls`, and `corrupted oasis` passed (3,489 checks) on `cbdad41`. `tile sheets` and `mines` passed earlier in the session.

## What's Included

1. **Desert Biome Overhaul**
   - Continuous smooth height-mapped sand dunes (`DesertDunes`, `DuneMeshView`, `dune_terrain.gdshader`) with `desert_ripple_normal.png`.
   - Rare sunken lush oases (`DesertOases`) with translucent `WaterView`, noise-feathered grass-to-sand blend, choppable date palms, and shader-rehued reeds/ferns.
   - Tier-3 `desert_flora.png` and `desert_ruins.png` (315 KB WebP `.ctex` total).

2. **Corrupted Oasis Surface POI (`corrupted_oasis` / "Sunken Maw")**
   - 2× scaled `12×12` gaping crimson sinkhole (`crater_pit`) as the dungeon entrance (no glowing door arch).
   - Smooth downhill empty-lakebed depression (`-1.65` levels), continuous shader-blended cracked charcoal scorched earth feathering into desert sand, and zero nearby buried ruins.
   - Outward-facing cyan obsidian fins, dense charred palm grove (`r = 7.4..18.5`) with one clear framed entrance path.

3. **Corrupted Oasis Dungeon ("The Sunken Maw")**
   - Uses `MineLayout` organic caverns/tunnels (`72×72`, 3 levels) and 1/32 dual-grid `MineWalls` tinted with `MineWalls.OASIS_WALL_TINT`.
   - Uses `MineProps` `tunnel_mouth` (Level 1) and `decline` slopes (no stairs), plus **50% smaller** caged-lantern wall torches (`torch_a/b` re-rendered at `28×65` art px in `mine_props.png`) along tall back walls.
   - Level 3 **colossal open boss cavern** (`radius 17.5–19.5`) with **100% cracked volcanic scorched-earth floor**; outer caverns keep golden sand + subtle indoor sand dunes.
   - Zero palm trees, zero blood water, minimal logs, and all dungeon props placed clear of and sorted in front of rock walls (`+14.5 px` underground Y-sort).

4. **Crimson Wendigo Boss (`crimson_wendigo`, Level 3)**
   - Rebuilt at 2× voxel resolution (`1/168 u`), quadrupedal all-fours stance/crawl, 256 frames (`8 dirs × 32 frames`, `512×512`, 3 pages ≤ 4096 px, `7.92 MB` WebP `.ctex`).
   - One-arm wide swipe & one-arm lunge/bite from all fours, curved dancer strafe-dashes, normal bite + bleed (no lifesteal), Phase 2 Frenzy `<50% HP`.

## Merge Note for `main`
- When merging `feat/desert-overhaul` into `main`, bump `SaveGame.VERSION` to `8` (`main` is already at `7`).

## Quick Play-Test Commands
Base: `C:\Godot\Godot_v4.7.2-stable_win64_console.exe --path A:\IdleRealm\.claude\worktrees\desert_overhaul`
- Surface crater: `-- --seed=7 --start=corrupted_oasis`
- Dungeon Level 1 (`tunnel_mouth`): `-- --seed=7 --start=corrupted_cave:1`
- Dungeon Level 1 (`decline`): `-- --seed=7 --start=corrupted_cave:1 --decline=1`
- Level 3 scorched boss cavern: `-- --seed=7 --start=wendigo_boss`
- Live Wendigo fight: `-- --seed=7 --demo=crimson_wendigo`
