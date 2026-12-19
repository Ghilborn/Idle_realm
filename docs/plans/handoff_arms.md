# Handoff: longer hero arms (owner 2026-12-18, fingertips at mid-thigh)

## Done (no commits; nothing in reference_art, data, scripts, tests, assets/rendered touched)
- New base glbs (all 17 clips intact, originals untouched): `art_src/characters/male/working/Rigged_Male_longarm.glb` (x1.15), `art_src/characters/female/working/Rigged_Female_longarm.glb` (x1.24). Made by `tools/blender/arm_scale/arm_scale.py -- <male|female> [--k= --kh=]`.
- Method: shoulder joint fixed; upper arm and forearm stretched along their axes by k (same thickness); hand + fingers uniform x(1+(k-1)/2) = 1.075 (m) / 1.12 (f) about the wrist (hand about half the factor). Mesh = linear blend of the per-bone maps with the skin weights (no seam/gap at shoulder, elbow, wrist). Bones: head/tail moved, roll kept.
- Result (true mesh fingertip, arm hanging): male 0.358 H vs mid-thigh 0.348 H (+1.85 cm), female 0.417 H vs 0.406 (+1.96 cm). Was 0.407 (m) / 0.485 (f) H.
- Anim check: exported clips equal the originals (quat diff <= 0.005, scale 1, no shear). `selftest.py` PASS both.
- Switch: `CP_BODY=longarm` env for char_pipeline (`cpkit.paths`: working -> `working_longarm/`, `body_glb`), `--body=longarm` for `grip_poses.py` / `grip_poses_x.py`, env `CP_BODY` also for `tool_work.py`, `head_up_audit.py`; helper `meshy_anim/bodies.py`. Default (nothing set) unchanged. Backups: `tools/blender/meshy_anim/bk/*.orig_arms`.
- `python tools/blender/arm_scale/link_working.py` makes `working_longarm/` (hard links of splits, hair, head rules). `body_ref.py` was run once for both sexes with CP_BODY=longarm (works; `working_longarm/body_ref.blend`).
- Scripts: verify.py, closeups.py, clip_audit.py, collide.py, clipshot.py, anim_dump.py, outfit_check.py (all under tools/blender/arm_scale/). Pictures: build/arm_check/v1 (before/after), audit, outfit. Log: build/arm_check/review_log.txt.

## Clips on the new arms (raw Meshy clips, hands/forearms vs body, and Rig.audit vs the original)
- Combat_Stance, Archery_Shot_1, mage_soell_cast_3, Dead: no new fault. Walking, Right_Hand_Sword_Slash: no new fault (the grip carry / slash re-solve the arms).
- Run_03 (raw and 1h grip f0-1): elbow_down -17..-19 deg raw (f3-9 L, f13-19 R), 1h f0-1 -12 vs -10.5 before. Fix: raise the carry elbow (`carry(bend=` +0.05) or relax the retime blend window.
- Heavy_Hammer_Swing: male hand into thigh f32, f40 (38 cm metric, was 3); female forearm into body f6,8,10,38 (10 cm, was 7), right arm_twist 96 deg f26. Fix: this clip keeps its own arms: move the hands out ~8 cm (chop_out style) or use the two-hand chop clip.
- Sit_and_Drink: forearm into thigh 5-7 cm (was 1-2) over most frames (both sexes). Fix: re-solve the seated hands 4 cm higher / out, or shorten the wrist target by the 5 cm.
- Shield_Push_Left: female f18 hand 3.8 cm into body (was 2.9). Fix: `--shield_clear=1`.
- grip_poses check (1h,pole,bow,shield on Walking/Run_03/Combat_Stance), longarm vs default: same PASS/FAIL set except female pole Combat_Stance now PASS; only Run_03 elbow_down slightly worse (above). Pole solve picks shorter-sep hands; re-run the pole review anyway.
- Note: the penetration metric (collide.py) has false positives where the hand crosses the chest (old numbers 30-40 cm in Walking/slash): only differences vs the original are listed.

## Outfit fit
- Pieces are fitted to the body mesh: with the old pieces on the new body the forearm/hand skin shows between sleeve end and glove, fingers poke out of gloves (outfit/s_*.png row 2). Stretching the pieces with the same bone maps (`outfit_check.py ... new_stretch`) is nearly clean for the male Platemail tunic and mostly clean for the female Mage, so a refit should be quick.
- Affected: every chest piece with sleeves (chest_<outfit> for all outfits: alchemist, beggar, blacksmith, chainmail, common, desert, fancy, fancy2, gypsy, leather, mage, plate, tailor; female also fancy3/brothel/magic via skin weights), every hands_<outfit>.L/.R, ring_magic.L/.R; and the shirt/arms layer. The male fist shape keys (fist_L/R, `char_pipeline/fist_shape.py`) must be rebuilt on the new body. Legs/feet/head/hair unaffected.
- Refit in the batch (per sex, per outfit; env makes everything read/write working_longarm):
  ```
  export CP_BODY=longarm
  python tools/blender/arm_scale/link_working.py
  for sx in female male; do blender -b --factory-startup --python tools/blender/char_pipeline/body_ref.py -- $sx; done
  for o in <outfits>; do bash tools/blender/char_pipeline/run_outfit.sh <sx> $o; done   # auto_place + fit_outfit + skin_outfit + rest render
  ```
  then grips: `grip_poses.py -- <glb> <out> ... --body=longarm` and `batch_2x_plan.py` needs GLB / working paths switched (not edited; one line: use `bodies.resolve` and `working_longarm`).
- Not done (owner scope): animations re-solved for chop/mine/pole/torch.
