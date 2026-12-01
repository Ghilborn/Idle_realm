---
name: create_ground_assets
description: Make or change ground tiles for Idle Realm (grass, long grass, flowers, dirt, sand, shore, fields/crops, lakebed, swamp, snow, any biome's ground) and the water shader. Use for any new ground kind, biome ground pass, re-style or re-render. Sets the owner-approved ground quality (voxels at 1/84u, one palette, seamless variants, smooth blending) as the default. Builds on create_art_assets.
---

# Creating ground assets

Ground tiles are art, so **`create_art_assets` still applies** (approval ladder, token and render
limits, ask-first rules, batch finishing). This skill adds the ground-specific defaults the owner
approved on 2026-11-29 (meadows, grass v5 build B). Use them without asking; ask only when a task
needs to break one.

## 1. Quality default (owner-approved)

- **Voxels at 1/84 u** (≈0.0119 u per voxel), the same density as the swamp enemies
  (`swamp_enemies/swamp_common.py` `VOX_SIZE`). Never coarser. Shapes are designed *for* that grid:
  slender pieces that taper by stepping to 1-voxel tips, with varied lean and curve. Chunky
  blades (wide boxes) were rejected as "very blocky"; smooth mesh blades were shown and not chosen.
- **Nothing flat.** Every tile carries relief: blades, clods, stones, twigs, ripples, furrows.
- **One system per family.** All grass kinds (base, short, flowering, long) share one green
  palette, one shading model and one blade style; they differ only in height and density. The
  same rule applies to each other family (soils, sands, crops). Colour varies only within the
  material's own hue.
- **Height blends, never steps.** Tall kinds (long grass, crops) thin out and shorten over a full
  cell towards every edge that meets a shorter kind (edge masks: all 16, concave corners too).
- **Flowers read at phone size:** big enough, saturated (white, yellow, violet, pink), sitting on
  top of the blades.
- **No visible tiling.** Build each kind on a P x P torus (P=3 for low ground, 2 for tall); the game
  picks the variant by `(x mod P, y mod P)`, so every neighbour seam matches. No repeated landmark
  pieces. Check 6x6 patches.
- **Fixed frame:** Cycles, warm key from the upper left, cool fill, AO, OIDN; art scale 2.0
  (128 px cells, 64x32 diamonds in game units); supersample then box-filter down.
- **Budget:** the whole ground redesign stays within **+15 MB** APK. Report MB per batch.

## 2. Water (shader, not tiles)

`shaders/water.gdshader`, `scripts/world/water_view.gd`, every value in `data/water.json`
(branch `feat/ground-water` until merged). References: `reference_art/water/`.
- See-through: the lakebed tile (`TerrainArt.WATER_BED`) shows clearly in the shallows. Darker
  teal shallows, then turquoise, then a dark saturated blue, with only a small jump from shallow to
  deep. Depth comes from `WaterSystem.depth`; ponds deepen with distance from the shore.
- Moving surface from several rotated, domain-warped wave layers: never grid-aligned, never
  per-cell patterns. Glints are lit from the upper left.
- Foam is thin, faint, slightly blue and broken, never a white outline.
- The water stops exactly at the smooth `GroundBlend.shore` coastline. It never tints grass or
  bank, and never shows stepped diamond edges.
- Cost about equal to the old static water (measure with `tools/prof_frames.gd --secs=15`).

## 3. Sway overlay

Grass and crops move through `shaders/grass_sway.gdshader` + `GrassSway` (`data/sway.json`,
branch `feat/ground-sway` until merged). Wind and parting around the hero, springing back; off
with reduced motion. New tall kinds must keep their blades above the tile foot, so the shader can
bend them. Budget: under 1 ms over baseline.

## 4. Workflow

1. Look in `reference_art/` (ground, water, the biome). Ask for references only for a *new* look
   (a new biome's palette); the quality rules above are already settled.
2. Generator: the ground script on `feat/ground-meadow-art` (`tools/blender/ground_v5.py`, build B;
   older `ground_hd*`/`ground_v4*` are history). Extend it with a kind or biome; don't fork it.
   Absolute output paths only. Use mesh copies, never `bpy.ops` per voxel.
3. Tier 1 = new tiles only (no comparison unless asked) + 6x6 patches + one **in-game** 720x1280
   frame. Make the frame on a throwaway `tmp/ground-preview` branch: swap the cells into
   `terrain.png`/`grass.png`, then restore the sheets and run `--import`. Meadow test spot:
   `--seed=7 --cell=106,148` (lake, short and long grass); fields: `--start=farmhouse`.
4. The owner judges from the in-game frame. Before showing it, look at it yourself and list
   honestly anything off (seams, old art still showing, stand-ins).
   **Check spot by spot before anything reaches the owner** (owner rule, 2026-11-30, after a passed
   frame that still showed every reported fault):
   - Never accept an agent's "fixed" from its text or a whole-frame glance.
   - For every issue the owner reported (each circled spot) and every claimed fix, look at a 2x crop
     of that exact spot yourself. Have the agent produce the crops, or crop with a script.
   - Check joins and edges in particular: where walls meet each other, wall feet inside and outside,
     where floor meets ground, kerbs, and tile seams.
   - Confirm the frame's md5 differs from the last round.
   - When showing the owner, say per issue: fixed (crop shows it), not fixed, or not checked. Don't
     send a frame you haven't checked spot by spot.
5. Tier 3 (full set) only after a yes; then follow `create_art_assets` §5. A shore/lakebed change
   also needs a water re-check, and a tall-kind change a sway re-check.

## 5. Lessons from the meadow pass (check these every time)

**No grid lines or squares.** Every straight diamond-edge line the owner saw came from data, not from art:
- A cell's ground under a cut or partial carpet must be the same family as the carpet (grass under grass). Sand or bare ground under a carpet shows as a tan grid line along cell edges.
- Every cell that can show must have its carpet. Bank cells without carpet showed as lighter squares; only cells actually touching water stay bare.
- Ground (non-carpet) cells must be fully opaque inside their diamond, plus a 1 px bleed past the edge. The meadow grass cells came out with alpha ≈ 0.47 on the edge, and wherever the carpet thinned, a light line showed along cell edges. Measure the mean alpha near the diamond edge before every export.
- Every tile the code asks for must exist in the TileSet. A missing cell draws black or empty.
- GroundBlend fringe pages are made from each kind's first atlas tile. After a re-palette, check that no fringe still carries the old colours or a tint (`_meadow_pixels` / `_bloom_pixels` once caused light streaks).
- A coast, rim or blend line must follow a smooth field (CoastField SDF), never per-cell diamonds or a 3x3/5x5 kernel. Both of those stepped.
- Ground cells are also clear *outside* their diamond. A soft overhang (alpha ~0.44) lay over the neighbouring sand as grass streaks.
- To find a line, first paint the suspect tiles magenta in a throwaway sheet and reshoot. Whatever turns magenta owns the line. Hiding layers misleads, because it points at whatever lies underneath. Second method: hide layers one at a time (ground, blend pages, carpet, tall grass, water) and reshoot a 2x crop. The layer whose removal kills the line owns it.

**Height blending.**
- Tall kinds are double-height cells (128x256) with back and front halves; the front half covers the hero.
- They thin and shorten over a full cell into short grass, with all 16 edge masks plus 4 concave corners.
- Edges are ragged (irregular fall-off, stray tufts), never one straight line along a diagonal.
- At the edge, tall grass mixes its colour with the carpet next to it.

**Colour matching.**
- One palette and one shading model for the whole family, so the carpet, flowers, short grass, tall grass and fringes all sit in one green.
- Judge shade steps in an in-game frame, not on the sheet.
- Soils and sand are vibrant, not dark, with no dark damp blotches.
- The lakebed reuses the sand ground's torus variants. Underwater detail (seaweed) is separate sparse sprites placed by a seeded hash, never baked into a repeating bed tile.

**Previewing.** Agents' new sheets live only in their worktrees until tier 3. Export them to `build/ground_preview_sheets/` (with a README of atlas sources and paths) so another branch can take a combined in-game shot.

## 6. Where things live

- Sheets: `assets/rendered/terrain.png` (+`terrain.json` scale 2.0) and `grass.png` (carpet:
  plain 0-5,11; flowers 6-10; short 16-21; long 22-27). Fields are row 14, shores row 15, the
  lakebed cell (18,15). Mapping is in `scripts/world/terrain_art.gd`.
- Plan and history: `docs/plans/ground_redesign.md`. Owner-approved mock-ups:
  `build/mockups/ground_meadow/` (v5_compare, v5_ingame_B) and `build/mockups/ground_water/`.
- Never change a TileSet while playing. New ground blends go through `GroundBlend` pages.
