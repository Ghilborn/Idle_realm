# Clip-fix agent hand-off (2026-12-19)
Done: step 0 (char_pipeline/{clip_check,clip_gifs,clip_fix}.py, GIFs build/anim_new/check/*.gif; all strict body hits PASS),
step 1 (bow_parts.py: string, arrow, tongs), step 2 (arm_l/arm_r; order ... hair, arm_r, arm_l, hands ...), step 3 (female
fishing art_src/characters/anim/fish/), off-hand arm (char_pipeline/offhand.py, GIFs build/anim_new/off/*_walk.gif, wired in
batch_2x_plan.py; jobs.txt regenerated, 206 machine h / 69 h wall, body cache not counted). Docs: anim_frame_counts, weapon_anims.
Left: owner review of GIFs. Not in plan: sleeves/gloves on the off arm; full batch not started; female outfit not rendered.
Runners: build/anim_new/{bake.sh,run_fix.sh,offhand.sh}.

## 2026-12-20: owner's fixes (done, not committed)
- Spell focus is RIGHT hand everywhere (cast unmirrored; palm-up pose on the right arm); torch and spell book are LEFT.
- Shoulder skin: caused by the bare arm layer drawing over the chest. Chest is now split into torso + `_arm_l` / `_arm_r`
  layers that carry their own skin (sprite_vox*.py, sprite_render.py, HeroLook). Check: build/anim_new/skin/skin_check.py
  (counts.txt): male 0 px, female 43-63 px per pose set, at the neck/collar edge.
- Fishing previews without floor (fish_work.py, FISH_GRIP=<grip blend>).
- Previews: build/anim_new/gifs4/. Scripts: build/anim_new/sleeve/{run3.sh,compose4.py,fishprev.sh}.
  Estimate 236.7 h machine, 78.9 h on 3 lanes (body cache not counted).
- Dark holes at cuffs: glove layers printed over the arm. sprite_render.py now holds gloves out by the arm skin
  (check: build/anim_new/skin/holes.{sh,py}). A thin dark edge can remain where a hand passes behind a thick coat.
- Free left arm in 1h grip clips: tools/blender/char_pipeline/arm_clear.py (run by the batch's 1h grip jobs); strict check
  passes for the left arm. Male idle RIGHT upper arm reads 1.4 cm (limit 1.3), not changed. Plan: 238.2 h, 79.4 h on 3 lanes.
