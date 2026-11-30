# Lake plan: lakebeds that slope down

Status: proposal, not started. Owner request, 2026-11-29. Builds on `feat/ground-integrate`:
- the water shader;
- the CoastField SDF;
- a sand lakebed (sand torus variants) with seaweed sprites.

## Problem
Today the lakebed is the flat sand ground with a see-through water polygon on top. The bed tiles sit at the same height and scale as dry land, so the lake reads as a tinted puddle rather than a basin. Depth shows only through colour (`WaterSystem.depth` turns the tint deep blue).

## Goal
The bed visibly descends from the shore:
- the sand runs down under the waterline;
- deep areas look further away (lower, darker, softer);
- the shore has a sloped bank face under the water.

Pathing, height levels and the save format don't change. The cost stays close to today's water (`prof_frames --secs=15`).

## Options
| | How | Art | Cost | Risk |
|---|---|---|---|---|
| **A. Shader depth (recommended first)** | The water shader draws the bed itself instead of letting the ground show through. It samples the sand sheet at a UV shifted *up-screen* by `depth * k` (the bed lies lower, so it is seen higher in the isometric view), scales the sample slightly smaller with depth, and blurs, darkens and fogs it by depth. The ground layer under water cells is hidden (or drawn black). | none | one more texture read + blur taps per water pixel | a mismatch at the waterline: the shift must be 0 at the CoastField contour and grow smoothly (use the SDF, not cell depth) |
| B. Sloped bank tiles | A Blender-rendered underwater slope strip (sand falling away, 16 masks + concave corners, like the tall-grass edges) on the first 1-2 cells inside the coast. Deep cells use a "far bed" sand variant (finer, darker). | about 40 tiles, 1/84 u voxels, about +0.5 MB | none at run time | still per-cell, so it needs the CoastField smoothing to avoid diamond steps |
| C. Negative height levels | Use `heights.gd` levels below 0 for lake cells and draw walls. | cliff art | pathing, NavGrid, saves | too heavy; rejected |

## Recommendation
Do A, then add B only if the bank still looks flat in game.

A1. **Depth field:** extend CoastField with a smooth "distance inside water" (SDF already exists; clamp and ease it, `data/water.json` `bed_drop_px`, `bed_drop_curve`). Pass it to the water shader as the existing coast texture's second channel. No new texture.

A2. **Bed sampling in the shader:**
- `bed_uv = world_uv + vec2(0, -drop(depth))`;
- read the sand atlas through a small lookup (cell → torus variant), the same as the ground;
- blur radius and darkening rise with depth;
- seaweed sprites get the same vertical drop and fog, so they sit *on* the bed.

A3. **Waterline:** at SDF 0 the drop is 0, so the sand bank joins the bed with no seam. Over the first ~0.5 cell the drop grows fastest, which gives the "bank falls away" look. Add a thin darker band (the shadow of the bank lip) driven by the drop gradient.

A4. **Refraction and motion:** add a small wobble of `bed_uv` from the existing wave normals (0.5-1 px). It sells the depth at almost no cost.

A5. **Tests:**
- `tests/test_water_view.gd`: drop is 0 at the coast, grows monotonically with depth, and is the same for the same seed.
- Frame time within +0.3 ms of v6 at the test spot.

## Approval steps (create_ground_assets ladder)
1. Tier 1: A1-A3 on the integrate branch. Shots: in game at `--seed=7 --cell=106,148` plus a 2x crop, and one big lake (find with `tools/map_mountains.gd`-style overview or `--start=shore`). Owner judges.
2. Then A4, then decide on B.

Estimate: A is about 1.5-2 h Sonnet (shader + CoastField channel + tests); B is about 1 h plus a 5 min render.

## Files
- `shaders/water.gdshader`
- `scripts/world/water_view.gd`
- CoastField (in `ground_blend` / its own script on the branch)
- `data/water.json`
- `tests/test_water_view.gd`
- B only: `tools/blender/ground_v7.py` (`--bank`) and `terrain_art.gd`
