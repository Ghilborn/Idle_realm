# Mining and chopping swing (approved by the owner 2026-12-19)

One clip for both: diagonal side slash with a torso coil, one frame of contact, rebound, pull back.
30 frames at 24 fps, contact on frame 16. Right hand holds the pickaxe or wood axe, left hand holds the torch.

- Script: `tools/blender/meshy_anim/swing_work.py -- <female|male> <check|render> <pick|axe>`
  (female with `CP_BODY=longarm`).
- Inputs: `art_src/characters/anim/swing/*_tp.blend` (torch pose), approved GIFs beside them.
- Not yet: game sprites, `data/hero_anim.json`, the 2x batch (`batch_2x_plan.py` still reads the old chop),
  a version without a torch, the battle axe.
- The wall face in the preview is turned 47 degrees to the hero's front-left; in game the hero has to face the
  target at that angle.
- Known: male right hand stays open (no finger bones); male upper arm 0.6 cm into the chest on frame 3 (within 1.3 cm).
