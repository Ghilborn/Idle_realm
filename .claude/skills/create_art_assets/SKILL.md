---
name: create_art_assets
description: Make or change art for Idle Realm (voxel models rendered in Blender to sprite layers, terrain, props, buildings, items, FX). Use for any new model, re-style, detail pass or re-render. Covers the approval ladder (cheap mock-ups first), token and render-time limits, and when to ask the owner.
---

# Creating art assets

> **Ground tiles and water:** also load the `create_ground_assets` skill; its quality defaults
> (voxels at 1/84u, one palette per family, seamless variants, water rules) apply on top of this one.
>
> **From a TRELLIS .glb** (Colab, `tools/colab/`): also load the `create_trellis_asset` skill (the draugr
> pipeline: clean, voxelise, rig, weapon layers, export, wire into the game).

All art is original, procedural voxel models built in Blender 5.3 (`A:\Tools\blender\blender.exe`,
scripts in `tools/blender/`), rendered to 2D sprite atlases the game stacks at run time.

**No fixed reference style.** The look is not tied to Ultima Online or any one game; aim for the
highest quality the references show. Fixed technical frame only (so sheets match): pre-rendered
isometric, light from the upper left, models sized relative to the hero. Everything else (palette,
materials, detail level, mood) comes from the owner's reference images and approved mock-ups in
`build/mockups/`; check those before designing.

**Reference images first.** When planning any new model, look or re-style, ask the owner for
reference images before tier 0, after first looking in `reference_art/` (the owner's folder for all
asset examples, by subject; new ones are saved there too, e.g. `reference_art/<subject>/`). Ask what
to take from each (palette, shapes, materials, detail, lighting). If they have none, offer 2-4
concrete reference directions to choose from. References guide the look only; never copy them.

## 0. Quality standard: "A 2.0" (owner decision, 2026-11-21) — applies to ALL new art

Every asset (buildings, props, furniture, terrain, characters, monsters, items, FX) is built and
rendered at the **"A 2.0" level of detail** chosen at gate G7 (`build/mockups/kit2/g7_zoom.png`,
row A2.0; spec in `docs/art/building_kit_v3.md` and `docs/plans/town_overhaul_finish.md` §7):
- **Density a:** fine voxels, about 1/3 of kit v2's (footprint voxel 1/66 world unit, height voxel
  = 1 sheet px at scale 2.0); about 1.4 screen px per voxel at the default zoom. Never the old
  chunky 3-px voxels.
- **Art scale 2.0:** sheets rendered at 2x world pixels, each sheet JSON carries `"scale": 2.0`,
  drawn at 1/2 under camera zoom 2.
- **Real Cycles lighting**, fixed in world space: warm key from the upper left, cool sky fill,
  bounce from an invisible ground, AO; OIDN denoise. No flat emission shading.
- **Pieces that tile** (kit parts, terrain) use the G8 method: render with real neighbours visible,
  keep only the pixels the piece owns (object-index pass); shadows cast across pieces become
  multiply **shadow sprites**; dusk/night is the day sheet darkened in game plus additive
  share-normalised **glow sprites** (no separate dusk sheets). Reuse `tools/blender/kit3_*`.
- **Material relief:** layered roof courses with shadow lips, timber standing proud of plaster,
  recessed windows with mullions, recessed mortar, rounded cobbles; colour varies only within
  each material's own hue (no moss or green on buildings).
- **Buildings and town:** design inspiration is `reference_art/cities/Garden District.png`
  (dark layered slate, deep timber, bay windows, dormers, chimneys, porches, stone steps,
  lanterns, warm lit windows; dusk is the signature mood). Every building type and district is
  remodelled in that spirit, varied per district, never copied.
- **Judge in game.** A tier counts as approved only from an in-game screenshot at real phone size
  (or an exact 1:1 phone-pixel frame), never from a Blender still alone.

APK size follows **sheet pixels, not voxel count**. Finer voxels inside the same frame size are
nearly free; bigger frames cost the square of the scale (scale 2.0 = 1.78x the pixels of 1.5).
Report the size change of any change you make.

## 1. Ask first, don't guess

Stop and ask the owner (AskUserQuestion, 2-4 concrete options) when:
- the look, colours, proportions or silhouette are not pinned down by the request or a mock-up;
- a choice changes APK size by more than ~5 MB or a full batch takes more than ~30 min;
- two approaches are plausible (e.g. mirror directions vs. render all 8).
Never ask about things you can measure or that CLAUDE.md already settles.

## 2. Approval ladder (cheapest first; climb only after a yes)

| Tier | What | Cost limit |
|---|---|---|
| 0. Spec | A few lines: what changes, palette, size vs. hero, est. MB and render time. | text only |
| 1. Still | ONE model, ONE direction (SE), standing, samples 8-16 with denoise, at A 2.0, as a 1:1 phone-pixel frame next to the current version and the reference. | < 2 min render |
| 2. Sheet | Approved model, 8 directions + one animation strip (`--rows=`, `--dirs=`, `--anims=`). | < 10 min render |
| 3. Batch | Every variant / layer, real settings. Only after the owner approves tier 2. | run in background |

- Owner approval is required before tier 3 for every new model or new look (project rule).
- Show the owner a mock-up with `SendUserFile` (display `render`); show before/after side by side
  in one montage (`tools/blender/montage.py`), not separate images.
- Reuse the existing preview scripts (`hero_model_preview.py`, `npc_preview.py`,
  `voxel_preview.py`, `voxel_review.py`, ...) with arguments; add a flag to them rather than
  writing a new one-off script per idea.

## 3. Token limits

- Look at an image yourself only when you must judge it; crop to the area in question and keep
  it under ~512 px wide (`tools/blender/crop.py`, `half.py`). Never open full atlases (4096 px).
- Let the owner judge looks; you judge only obvious defects (holes, clipping, wrong anchor).
- Run Blender with output filtered: `... 2>&1 | grep -E "Error|Traceback|saved|Time" | tail -20`.
  Never print Blender's full log or the per-frame progress.
- Measure sizes with `du`/`ls -l`, not by opening files. Don't read large render scripts whole;
  grep for the function you need.
- At most one mock-up iteration per owner message unless they ask for variants.

## 4. Render-time limits (owner's PC)

- `common.reset()` uses CUDA if present, else CPU. On CPU, cap threads so the PC stays usable:
  `scene.render.threads_mode = "FIXED"; scene.render.threads = max(1, os.cpu_count() - 2)`.
- Mock-ups: samples 8-16, `ss=1`, one direction, one frame. Full quality only at tier 3.
- Render only what changed: one layer, `--rows=`/`--dirs=`/`--anims=` subsets; never re-render
  unchanged layers "to be safe".
- Anything over ~2 min runs with `run_in_background`; tell the owner the estimate first. Over
  ~30 min total: ask (section 1).
- Keep throwaway output in the scratchpad or a work dir, not `assets/`. Only approved art goes in
  `assets/rendered/`.

## 5. Finishing a batch

1. Run `powershell -ExecutionPolicy Bypass -File tools\check.ps1` (imports the new PNGs).
2. Report: APK/asset size before -> after, render time, anything skipped.
3. New third-party input -> `CREDITS.md`. Update CLAUDE.md's art section if a command or flag changed.
4. Commit. For an APK: bump the version and name it `IdleRealm-test-v<version>.apk` (see handover).
