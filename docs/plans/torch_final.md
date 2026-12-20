# Torch: final size (owner approved 2026-12-19)

- Item: 0.081 x 0.075 x 0.706 m (width x depth x length). Grip 0.1766 m above the butt. Flame scales with the head.
- History: original -> x1.25 -> +30% length / +10% width -> +35% length / +10% width -> +15% length (final).
- Held in the LEFT hand, OUT from the body at chest height, flame up (`grip_torch.py`, `torch_upright.py`).
- Audit: Rig.audit 0 faults for stance, walk, run (female long arm, male original). Strict audit: no torch hits. Run side view: flame ~1.5 cm ahead of the nose (tight but clear).
- Files: tools/blender/char_pipeline/{make_torch_item_v2.py, torch_flame.py, items_rules.json}, art_src/characters/items/working/items_sized.blend/.json (backups build/anim_review11/bk).
- NOT yet in game sprites: re-render the torch layers (arms-layer meshy_<s>_arms_torch_*, torch layer, flame layer) in the 2x batch.
