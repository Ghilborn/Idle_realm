# Handover: ground overhaul (meadows + water), 2026-11-29

## Goal and standard
The owner asked to redesign every ground tile: lush, detailed, nothing flat. Grass and crops part around the hero (shader overlay). Water is a full shader: see-through with the bed visible, deeper water turns deep blue, the surface moves. Start with the meadows (grassland) only. Budget: +15 MB APK.
- Quality rules: `.claude/skills/create_ground_assets/SKILL.md` (voxels at 1/84 u, one palette per family, torus variants, height blends, water rules).
- Plan and intake answers: `docs/plans/ground_redesign.md`.
- References: `reference_art/water/`. Grass v5 build B was approved.

## Branches (worktrees under `.claude/worktrees/`). Nothing is merged to main.
| Branch | Tip | Worktree | What |
|---|---|---|---|
| feat/ground-meadow-art | 068ce55 | agent-a70df80d588c1f262 | generators ground_v5/v6 (grass B, dirt, desert sand v6.2), mock-ups `build/mockups/ground_meadow/` |
| feat/ground-meadow-grass2 | 213bc42 | agent-a98a93916f6e9a1ab | ground_v7.py: double-height tall grass (`tall_grass.png`, own atlas source 4, 128x256 cells, 16 masks + 4 concave corners, back/front halves), carpet on bank cells, seaweed (`--seaweed`) |
| feat/ground-water | ac756dc | — | water shader, WaterView, CoastField (async SDF coast), data/water.json, tests |
| **feat/ground-integrate** | 7b6e0f2 | agent-a1c7b2a84306f40a6 | **water + grass2 combined; the branch to finish.** Coast rim, lakebed = sand torus variants (x mod 3, y mod 2), seaweed 1 in 6 inland water cells (seeded hash, density in water.json) |
| feat/ground-sway | 32b7a84 | agent-adfbdefa39431f9f7 | grass_sway.gdshader + GrassSway, about 0.2 ms; `--nosway`, `--start=field` |
| tmp/ground-preview | 901ab7c | — | throwaway, never merge |

**The new sheets are not committed anywhere in assets/.** The preview sheets are in `build/ground_preview_sheets/`:
- `terrain.png`, `terrain.json`, `grass.png`, `tall_grass.png`, `seaweed.png`;
- `README.txt` says where each goes.

To take a picture, copy them into `assets/rendered/` and run `--import`. Take the shot, then restore the sheets and run `--import` again.
- Test spot: `--seed=7 --cell=106,148`.
- Latest shots: `<integrate worktree>/build/mockups/ground_water/v6_integrated.png` (+ `_crop2x`).

## Owner decisions
- Grass is v5 build B voxels; tall grass is double height and blends into short grass.
- The lakebed and the bank are the **desert sand** (keep the sand bank, 2026-11-29).
- Seaweed is separate sprites, sparse.
- Weekly production stop is at 96%; the handover is written before 98%.

## Status
**Done (on branches):**
- meadow carpet and tall grass;
- smooth CoastField waterline;
- black band fixed (the bed tile was missing from the TileSet);
- tan grid lines fixed (bank cells had sand ground under the carpet);
- sand lakebed and seaweed;
- async coast build at baseline frame times;
- sway.

**Open (in priority order):**
1. **Grid pattern along the shore.** A thin sand line runs along one diamond edge on the grass at the top left of the lake in v6. Two agent attempts failed to find the cause. Suspects: a GroundBlend fringe page (sand/turf edge drawn per cell), a bank cell whose ground is still sand under a cut carpet, or the rim mask's cell edge. See the progress notes below.
2. One seaweed in the v6 crop looks bluish, as if it is on the surface; check the draw order and the tint.
3. Tall grass: one long diagonal edge is still straight, and the colour doesn't mix with the carpet.
4. Re-film the sway on the new grass. Merge the sway branch into integrate.
5. Tier-3 full renders. Commit the sheets to `assets/rendered/` and run `create_art_assets` §5. Report MB (about +4.7 MB so far).
6. Run `tools\check.ps1 -Full` once on integrate, then merge to main **only with the owner's OK**. Clean up branches and worktrees.
7. Commit the skill edits on main: `create_ground_assets/` (new), the `create_art_assets` pointer, `idle_coordinator` 96%, `docs/plans/ground_redesign.md`.
8. Later: lakebeds that slope down (`docs/plans/lake_plan.md`, if written); other biomes.

## Next three actions
1. Sonnet, integrate worktree: find and remove the shore grid line. Done when a 2x crop at the test spot shows no straight cell-edge lines.
2. Sonnet, integrate: merge feat/ground-sway, film the sway on the new grass, and fix the seaweed tint.
3. After the owner says yes: tier-3 renders, commit the sheets, `-Full` check, merge.

## Usage
About 2-3% of the weekly limit per fix-and-reshoot round. The 5-hour window lasted about 4 rounds.

## Progress notes (overnight)
- 2026-11-29 ~9:30 pm PT: handover written and skill notes added (create_ground_assets §5). The 5-hour window is at 94%, so the shore-grid work resumes after the reset (a one-shot timer at 00:57 local, session-only; if the session closed, start from "Next three actions" #1). Weekly is at 93%.
- 2026-11-30 ~1:05 am PT (weekly 95%, stopped before the 96% limit):
  - **Shore grid line: cause found, not fixed.** The water agent's layer cycle (new dev flag `--hidecycle` on feat/ground-integrate, 69f33f5) showed that only hiding the Ground layer removes the line.
    - I measured the preview `terrain.png`: the GRASS ground cells (e.g. (0,1), (3,2)) have alpha ≈ 0.47 along the diamond edge and only ≈ 0.97 inside. The sand cells (6,15) are fully opaque (1.0).
    - So wherever the carpet is thinner (the long carpet on bank cells by the lake), what lies under the ground layer shows through the half-transparent diamond edges as a thin light line.
    - **Fix (next action #1):** in the grass2 generator's compose step (`tools/blender/ground_v7.py` / the sheet writer), make every ground (non-carpet) cell fully opaque inside its diamond plus a 1 px bleed past the edge (alpha 1, colour un-premultiplied or edge-extended). Then re-export `build/ground_preview_sheets/terrain.png` and reshoot at `--seed=7 --cell=106,148`. Check every other ground family (dirt, cobble, road) the same way. Measuring script: `edge.gd` (load the sheet, compare mean alpha at diamond distance 0.94-1.0 against <0.8).
  - `docs/plans/lake_plan.md` written: sloping lakebeds by drawing the bed in the water shader with a depth-driven drop (from the CoastField SDF), blur and fog. Optional sloped bank tiles later. Not started.
  - `create_ground_assets` §5 "Lessons" added. Add the opaque-ground-cell rule there too once it is confirmed.
- 2026-11-30 morning: **shore grid line fixed.**
  - `ground_v7_preview.py` `opaque_ground()` composites each ground cell's soft edge over the cell's mean colour and makes the diamond opaque, plus a 1 px bleed (feat/ground-meadow-grass2 65ea9e1; `--fix-only in out` fixes an existing sheet).
  - `build/ground_preview_sheets/terrain.png` is re-exported with it.
  - Shot: `<integrate worktree>/build/mockups/ground_water/v7_integrated.png` (+ `_crop2x`). There are no lines along the shore.
  - New small issue: a few seaweed sprites stand right at the waterline, over the sand. They should stay at least a cell inland of the CoastField contour.
- 2026-11-30 ~8:00 am PT, **stopped at 96% weekly.** Owner flagged short dark-green "grass streaks" lying across the sand at the waterline (annotated v7 crop). Not fixed yet; the cause is narrowed down.
  - Ruled out: the ground-cell bleed (removed, grass2 242247c, preview terrain.png rebuilt without it), the carpet, the tall-grass layers, WaterView, the seaweed, blend pages A, C and D (runs with `--hide=N`, feat/ground-integrate 5933017).
  - Probe (`--probe=70,725`, frame 199, seed 7 test spot): the streak lies on the edge between water cell (116,151) and grass cell (116,150). The pictures are saved as `build/mockups/ground_water/pic_*.png` in the integrate worktree.
    - The water cell's coast picture (blend page 0, page 103) paints a small grass sliver in its right corner.
    - Grass cell (116,150) has a full grass fringe on page 0 (page 102). Its coast picture on page 1 (page 103 (5,4)) came back **empty**, so `mask_for(cell, false)` returned 0 although its water neighbour is below the rim.
    - So the two sides of that edge disagree, and the sliver shows.
  - **Next:**
    1. Print `CoastField.mask_for` for 116,150 (false) and 116,151 (true): the nine values, lo/hi, rim and the chunk of each.
    2. If the cells read different chunks' fields (blur cut at a chunk border), sample the field across chunks.
    3. If `lo >= rim + 0.1` drops a picture that is still needed, use the same rule on both sides.
    4. Then reshoot (crop 20,670 240x240 at 2x).
  - 5933017 also lets coast pictures reach 0.06 cell past their diamond (made the streak fainter). Keep or drop it after the real fix. Not run through check.ps1.
- 2026-11-30 ~8:20 am PT, **stopped at 97% weekly (owner said fix now; stopped to stay under 98%).** The streaks are still there. Also ruled out (each tried, reshot, reverted):
  - carpet on water cells beside land;
  - GroundBlend `_kind_pixels` made opaque over the diamond.
  - Zoomed evidence (8x crops at screen 50,712 of `h*_run/f00000199.png` in the integrate worktree):
    - the streak disappears only when the Ground layer or blend layer index 1 (`world.blends[1]`) is hidden;
    - hiding `blends[1]` turns the whole spot to grass, because `blends[1]` paints the sand and lakebed over the grass ground;
    - so the streak is grass ground showing where that coast picture's alpha `a = 1 - smoothstep(rim-0.06, rim, s)` is low, i.e. where the field says s ≥ rim (land) inside the sand band.
  - **Leading suspect:** a bilinear saddle. With land at two diagonal cell centres and water at the other two, bilinear interpolation makes a thin "land" neck across the sand band. The water/sand side and the carpet clip (`coast_clip.gdshaderinc`, same bilinear) agree, so it looks like a grass ridge.
  - **Try next:** subtract a saddle term in both `GroundBlend._make_coast` and `coast_grass_cover`: `s -= k * abs(a - b - c + d) * 4 * tx*(1-tx) * ty*(1-ty)` (k about 0.5; zero on square edges, so neighbouring cells still agree). Or blur the field more (`data/water.json` sigma) so diagonal-only land cells don't happen. Reshoot: preview sheets swapped in, crop 20,670 240x240 at 2x and an 8x zoom at 50,712 40x20.
  - Sheets restored; integrate branch at 5933017 (+ nothing uncommitted).
- 2026-11-30 ~8:30 am PT: **shore grass streaks fixed** (owner: "fix it, ignore usage").
  - Found by painting the grass ground cells magenta in a throwaway sheet: the streaks turned magenta. They were the grass ground cells' soft overhang past their diamond (alpha ~0.44), lying over the neighbouring sand.
  - `opaque_ground()` now cuts every ground cell exactly at its diamond (opaque inside, clear outside); grass2 commit above. `build/ground_preview_sheets/terrain.png` is rebuilt from `build/g2/sheets3/terrain.png`.
  - Shot: `v13_integrated.png` (+ `_crop2x`) in the integrate worktree.
  - The saddle and carpet-on-water attempts were reverted.
  - Still to do when the real sheets are rendered (tier 3): apply the same cut in the sheet writer, and check that dirt and sand relief poking over a cell's top edge isn't lost.
  - Lesson for the skill: to find what draws a line, paint the suspect tiles magenta. That beat hiding layers, which kept pointing at whatever layer sat underneath.

### 2026-11-30, morning: short grass removed from the open meadow
- `feat/ground-integrate` 1 commit (terrain_art.gd `_meadow_open`): open meadow cells always use long grass; short grass stays only beside roads, water, marsh, floors, gardens and in town.
- Flower cells re-rendered on a long-grass base (grass agent, `feat/ground-meadow-grass2` 7a8f0a2; in `build/ground_preview_sheets/grass.png`), so drifts sit level with the long grass.
- Shot: `build/mockups/ground_water/v14_integrated.png` + `v14_flowers_crop2x.png` (integrate worktree). `--only=terrain` passes; full check not run yet.

### 2026-11-30, 8:20 am PT: merged to main (owner: "Merge all with main")
- Merged feat/ground-integrate (contains feat/ground-water and feat/ground-meadow-art), feat/ground-meadow-grass2 and feat/ground-sway into main. The approved preview sheets from `build/ground_preview_sheets/` are now the game's art in `assets/rendered/`: terrain.png, grass.png, tall_grass.png and seaweed.png, +4.65 MB of PNG.
- `tools\check.ps1 -Full` on merged main: 306 tests passed, boots clean (2,175 s).
- Mock-ups copied to `build/mockups/ground_{water,meadow,sway}/` in the main checkout.
- Still open: seaweed at the waterline, the tall-grass straight diagonal and colour mixing at its edge, a sway re-film on the new grass, lake_plan.md (sloped lakebed) if approved. Other biomes' ground is not started.
- Cleanup still to do: remove the agent worktrees and delete feat/ground-*, tmp/g2-frame, tmp/ground-preview and worktree-agent-* branches. The tmp branches hold preview-only commits.
