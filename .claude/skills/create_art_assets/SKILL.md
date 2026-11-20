---
name: create_art_assets
description: Make or change art for Idle Realm (voxel models rendered in Blender to sprite layers, terrain, props, buildings, items, FX). Use for any new model, re-style, detail pass or re-render. Covers the approval ladder (cheap mock-ups first), token and render-time limits, and when to ask the owner.
---

# Creating art assets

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

APK size follows **sheet pixels, not voxel count** (one voxel = 2x2 sheet px today; sheets are
rendered at 2x display size). Finer voxels inside the same frame size are nearly free; bigger
frames cost the square of the scale. Report the size change of any change you make.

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
| 1. Still | ONE model, ONE direction (SE), standing, samples 8, no denoise, game size; next to the current version. | < 2 min render |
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
