# Baked skirt cloth: how the sprite pipeline uses it (2026-12-15)

Tool: `tools/blender/char_pipeline/cloth_bake.py`, rules `cloth_rules.json` (one entry per outfit: piece, driver cone, Cloth settings, blend_z).

    blender -b --python tools/blender/char_pipeline/cloth_bake.py -- female <outfit> <clip> <out_dir> [--ncyc=3] [--ramp=12] [--hold=10]

Output `<out_dir>/<outfit>_<clip>_cloth.npz` (+ `.json` with bake seconds, seam_cm, max displacement):
- `pos`    float32 (frames, verts, 3): WORLD-space vertex positions of the detailed skirt piece (same vertex order as the piece mesh in `outfit_<outfit>_rigged.blend`).
- `frames` float32 (frames,): the clip frame number of each baked frame (loops: f0..f1 inclusive; the last frame equals the first up to one sim step, DROP IT when building a loop of N frames).
- `driver`, `driver_rest`: the low-poly simulated cone (debug only).

Use in a render loop (sprite_render / sprite_vox), per clip frame `f`:

    import cloth_bake as CB
    baked = CB.load_baked(path)                       # once per clip
    for m in piece.modifiers:                         # once: the armature skin of that piece is replaced by the bake
        if m.type == "ARMATURE": m.show_viewport = m.show_render = False
    ...
    scene.frame_set(f)                                # the rig, body and other pieces follow the action as before
    CB.apply_frame(piece, baked, f)                   # sets the piece's vertices (object space) to the baked positions

A voxeliser that reads the evaluated mesh gets the cloth shape automatically after `apply_frame`. Frames between baked ones are interpolated linearly; sprite frame sampling must use the same clip frame numbers as the bake (the bake is per integer clip frame). Pieces without a cloth entry (everything but the four skirts/aprons) keep normal armature skinning. Above `blend_z` (waistband, bib) the bake is the armature skin, so no seam against the rigid top.

Determinism: the pose is driven by hand from a fixed rest -> clip ramp, so the same inputs give the same frames (Blender's cloth solver is deterministic on one machine and build). Re-bake whenever the skirt mesh, skin weights, body or clip changes. Loops: 3 cycles are simulated, the last two are cross-faded (P[i] = (1-s) B[i] + s A[i]) so the loop closes. One-shots (Roll_Dodge...) start from rest, ramp into the first pose and hold 10 frames before the recorded clip.

Round 9 additions: `cloth_rules.json` per outfit may hold `hem_follow {leg_max, power, half_width, pin}` (driver weights = the skirt's skin rule, lower rows soft-pinned to that skin so the skirt keeps its length and legs push it out, not up) and `pin_rows`. Keep `hem_follow` equal to the piece's `skirt` rule in `skin_rules.json`. The farmer apron has a rear leather panel (`add_rear` in `fit_rules.json`, built by `fit_extras.add_bib`). Known defect: in Walking, when a thigh lifts, a hole opens at the hip under the waistband of magic/fancy3 (the pin outranks the thigh collision); lowering the pin makes the skirt hike up instead.

## Round 10 (2026-12-15): kinematic solver "kin" replaces the cloth simulation

All four Whimsical skirts/aprons now use the **kin** solver (no Blender Cloth, no history). `cloth_bake.py` picks it
whenever the outfit's entry in `cloth_rules.json` has a `kin` block (`--solver=cloth` forces the old simulation):

    blender -b --factory-startup --python tools/blender/char_pipeline/cloth_bake.py -- female <outfit> <clip> build/cloth_kin

- Pieces: magic `f_legs_magic`, fancy3 `f_legs_fancy3`, brothel `f_legs_brothel`, farmer `f_waist_farmer` (apron incl.
  bib, straps, chest band, rear panel; above `blend_z` it is the armature skin). Every other piece keeps its armature skin.
- Output format, `CB.load_baked` / `CB.apply_frame` and the render loop above are UNCHANGED. `driver`/`driver_rest` are
  debug only. The bake opens `outfit_<outfit>_rigged.blend` itself and turns the body's MASK off while solving.
- Clips used: Walking, Run_03, Roll_Dodge (one npz each, every integer clip frame; 25-50 s per clip). Each frame is solved
  on its own, so loops close by construction (`seam_cm` in the json is first-vs-last frame, not a defect for a one-shot).
- Per-clip overrides: `kin.clips.<clip>` (Roll_Dodge uses the body's own smoothed weights, `dir: normal`, `max_push` 0.15,
  so the skirt rolls with the body instead of flaring).
- Keys (documented in `_doc_kin`): `leg_max/power/half_width/centre_width/centre_keep` (driver weights, like the f_mage
  robe), `top_body [r0,r1]` (rows under the waistband take the body's weights), `clear` + per-vertex depth (`depth_max`),
  `max_push`, `hang`, `spread`, `relax`, `iters`, `pin_rows/pin_ramp`, `dir` (radial|normal|mix), `skin_iters/skin_relax`
  (skin-normal pass for thigh creases), `rest_relative`, `legs_bottom`, `allow`/`wsmooth` (body weights).
  `farmer.kin_plates` is an unused experiment (rigid hinged plates, `mode: plates`): stiff but it lifts the whole apron
  and bares the underwear in the run; kept for reference only.
- Re-bake whenever the piece mesh, skin rules, fit, body or clip changes. Preview: `anim_test.py ... --cloth=build/cloth_kin`.
- Sprite batch: bake the three clips per outfit into one folder, then use `apply_frame` per frame as above. The brothel belt
  now has body weights (`skin_rules.json`, f_waist_brothel) and the farmer/brothel tops got leather straps and a chest
  band (`fit_rules.json` add_straps / add_band / add_patch, `fit_extras.add_bib` with `any`).

## Round 11 (2026-12-15): owner fixes

- Fit (`fit_rules.json`, re-run `fit_outfit.py` + `skin_outfit.py`, then re-bake): magic and fancy3 skirts `hip_hug`
  (new in `fit_outfit.py`: slim-like pull onto the hips, full above z1 1.04, none below z0 0.86, layers kept at k 0.35);
  corsets skin-tight: fancy3 and brothel tops `slim {inner 0.003, k 0.12}` and chest skin `smooth` 4 (`skin_rules.json`);
  witch hat `brim_cut` (new in `fit_extras.py`: every vertex >8 mm below the fitted brim plane is deleted = hanging ribbon
  gone); brothel skirt raised to `post.d` -0.145 (it alone covers the panties) and belt -0.135; fancy3 skirt -0.178.
- Kin (`cloth_rules.json`): magic/fancy3 `leg_max` 0.75 (the back of the skirt follows the trailing thigh), `max_push`
  0.25, `hang` 0.8 (smaller run flare; feet stay colliders: without them the trailing foot came through the back of the
  skirt); brothel `top_z` 1.125; farmer `leg_max` 0.6, `dir: normal`, `max_push` 0.25 (less barrel); Roll_Dodge for all
  four: body weights, `max_push` 0.06, `hang` 0.5, `pin_rows` 2. The small roll push is what makes the fit gate pass
  (stretch_p995 5.5-6.8, WARN): pushes of 0.15 folded tiny Meshy triangles (p995 10-14, FAIL).
- All 12 npz in `build/cloth_kin/` were re-baked after these changes; any further fit change needs a re-bake.

## Round 12 (2026-12-15)

- `cloth_bake.py` kin: new `cap_power` (push limited to `max_push * t^cap_power`, t = row / last row: an A-line envelope,
  the waistband rows get almost no push). Strong caps (power 1-1.5) let raised knees tear the skirt front open, so the
  rules use a soft cap: magic/fancy3 `leg_max` 0.75, `max_push` 0.4, `cap_power` 0.3, `hang` 0.8, `spread` 16; farmer
  `leg_max` 0.85, `max_push` 0.3, `dir: normal` (apron follows the thighs; no cap). Roll overrides unchanged (push 0.06).
- Trade-off that remains: a long skirt can only hide the trailing foot in Run_03 by reaching back over it (flare); with
  less flare the foot comes through the back of the skirt. The bakes here favour coverage with a moderate flare.
- Brothel unchanged since round 11 (its whim12 pictures are copies of whim11).

## Round 13 (2026-12-15): farmer apron on skin weights only (NOT approved yet)

- The farmer apron is no longer baked: `cloth_rules.json` farmer has `solver: none` and its old block is kept as
  `kin_r12`; the round-12 npz files were renamed `build/cloth_kin/farmer_*.r12_unused`. Render it WITHOUT `--cloth`
  (the sprite batch must not apply a bake to `f_waist_farmer`).
- `skin_rules.json` f_waist_farmer: one skin for bib, straps and panel (torso above 1.05 m, blend 0.15), panel below on
  hips + both thighs equally (`leg_max` 0.85, `power` 0.5, `half_width` 5): stiff, no bunching, connected at the waist.
- Known defect: the panel turns with the AVERAGE of the thighs, so a lifted thigh passes in front of it and the underwear
  shows in the front view of Walking, Run_03 and the roll (whim13_farmer_*). Per-side weights split the panel instead
  (also baring the underwear); the kin bake covered it but made a barrel. A real fix likely needs a second layer (shorts or
  an under-skirt) or a front panel cut into two hinged flaps. To go back to round 12: rename `kin_r12` to `kin`, drop
  `solver`, rename the npz files back, restore `skin_rules.json_before_r13` from the scratchpad.

## Round 14 (2026-12-15): farmer leather shorts under the apron

- New `add_shorts` in `fit_rules.json` f_farmer / f_waist_farmer: `{z0 0.74, z1 1.13, x_max 0.35, out 0.005, lift 0.011, uv_at [0,-0.1,0.9], group "lining"}`.
- `fit_outfit.py`: runs after `push`. It first pushes the apron out to `lift` (11 mm), so the panel stays on top at rest. It then builds a body shell all round at `out` (5 mm) with `fit_extras.add_bib(any=True)`.
- `fit_extras.add_bib`: new `group` option. It puts the new shell verts in that vertex group.
- The "lining" group gets body weights in `skin_outfit` (each leg half follows its own thigh). The apron panel keeps the round-13 averaged-thigh skin.
- Pictures: `build/outfit_review/near/whim14_farmer_*.png` and `whim14_farmer_all.png`.
- Checks: fit_gate_lite WARN with 0 fails; qa_measure 0 FAIL; ANIM OK.
- Known issues:
  - The shell keeps the body's crotch contour.
  - The shorts hem sometimes peeks a little below the panel in side views.
- Backups: scratchpad `*_before_r14`. Undo: restore those files and re-run fit and skin.

## Male whimsical pieces (phase 2, 2026-12-15, state before voxelising)

Pieces: farmer hat, witch hat (+ necklace, 2 rings), brothel ankle boots, fancy3 sandals. No skirts/corsets/aprons/tops for the male.
- Sources: `tools/blender/char_pipeline/male_whim_src.py` copies the approved female split pieces to `art_src/characters/male/working/outfit_{farmer,magic,brothel,fancy3}_split.blend` (f_ -> m_ names). Fit: `fit_outfit.py -- male <outfit>`, then `skin_outfit.py`; results `outfit_<o>_fit.blend`, `outfit_<o>_rigged.blend`, `_fit.json`, `_skin.json`.
- Rules entries: `fit_rules.json` m_farmer, m_magic, m_brothel, m_fancy3; `skin_rules.json` m_ entries; `hair_rules.json` `m_headgear` (on_clearance, on_stretch, on_smooth, on_no_floor). Backups in the session scratchpad with suffixes `_before_male_whim`, `_whim2`, `_whim3`.
- Farmer hat: post rot X -7 (10 deg tilt back vs the first fit).
- Witch hat: scale 1.675, dst z 1.805, post rot [-4,0,50]; `drop_parts` (fit_extras.drop_parts: loose strap parts, fragment boxes, a crown `patch` over the hole they leave, UVs copied from the crown); head_gate top limit 0.23 (per-outfit exception).
- Rings: rigid to the hand (the male rig has no finger bones). Band c = (+-0.892, 0.116, 1.4845), axis follows the finger (slope -0.4), r 0.0105; stone on top (+z, palm-down T-pose = back of the finger). Ring finger = pinky-side neighbour of the middle finger; fingers fuse below x 0.89 in this low-poly hand, so that is as far toward the base as a band fits.
- Sandals: y scale 0.92, shaft_fit clearance 0.002, `drop_parts` with fill_sides 120 closes small holes (UVs from neighbours).
- Hair: fit_hair.py has `on_stretch` (hair turned forward to the temples and lifted to the brim), `on_smooth`, `on_no_floor` (a wide brim's hull floor does not press the nape); all six male styles re-fitted; hair_check over_verts 0 for both hats in all styles.
- Open: witch hat crown patch shows brown band stripes at the back; the ring stone sits beside, not on, the neighbouring finger in some views because the ring finger lies lower than the index/middle.

## Sprite voxels with the skirt cloth (2026-12-16)

- `sprite_vox.py --cloth=kin` (new helper `tools/blender/char_pipeline/cloth_vox.py`): the outfit's cloth piece (cloth_rules.json;
  magic, fancy3, brothel; farmer has `solver: none` and is skipped) is solved by the kin solver AT EVERY SPRITE POSE, on the very
  action voxelised (grip actions `Run_03__1h`, `Stand_and_Drink__1h` too, fractional frames too), then voxelised. The kin solver is
  frame-local, so no npz is needed; `cloth_vox` copies `main_kin`'s rest setup and imports its maths. Checked: positions equal
  the `build/cloth_kin/magic_Run_03_cloth.npz` bake to 0.000 mm at frames 0, 9, 16. Setup ~20 s per process, solve ~0.6 s per pose.
- `--cloth=<dir>` uses cloth_bake npz files instead (clips without one keep the armature skin).
- `--cloth_like=Dead:Roll_Dodge,Sit_and_Drink:Roll_Dodge` (used for all three): these clips take the Roll_Dodge override (body
  weights, push 0.06). With the default rule the sitting skirt flares into a bell showing the red lining (test sheets
  `build/skirt_test/t_def.png` vs `t_roll.png`). Brothel ALSO maps `Shield_Push_Left` and `Heavy_Hammer_Swing` to Roll_Dodge
  (with the default rule its short skirt blew out into a disc when the body folds forward: block frame 1, heavy last frame;
  fixed view `build/outfit_review/near/skirt_vox_brothel_fix.png`); magic and fancy3 keep the default rule there.
- Without `--cloth` the output is byte-identical to before (md5 of fancy + magic legs, Walking 2 poses, old vs new script).
- Jobs: `build/skirtvox_jobs.sh <outfit> stance run raw rend` (same three voxel invocations and render as batch_plan, legs slot
  only, hair none, voxel dir `sprites/b_<outfit>_skirt`, so the outfit's full batch dir `b_<outfit>` stays free for its other
  slots). Layers `assets/rendered/layers/meshy_f_{magic,fancy3,brothel}_legs`. Logs `build/logs/skirtvox/`.
- Run times (one Blender at a time): magic 8 + 18 + 2 + 4.5 min (run, stance, raw, render), fancy3 ~25 min, brothel ~22 min
  + 7 min re-run of block/heavy. Each layer: 272 frames (all 10 anims x 8 directions), one page.
- Contact sheets (body + skirt, game directions 6 and 4, every 2nd frame): `build/outfit_review/near/skirt_vox_<outfit>.png`; anim_test cloth reference
  for the run `skirt_vox_ref_anim_magic_Run_03.png`, voxel run test `skirt_vox_test_magic_run.png`.
- To do: Godot `--import`, `meshy_imports.py`, `--import` again; the outfits' other slots (feet, chest, head, neck, ring, hair,
  common waist from brothel) are not voxelised yet: run the batch for them WITHOUT the legs slot or with `--cloth=kin`
  (batch_plan.py does not pass `--cloth` yet).
