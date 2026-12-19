# Animation branch: hero bodies and animations

Branch `animation-work`. This is the hand-off for working on the male and female hero animations.

## Bodies (`reference_art/animation_bodies/`)
- `Rigged Male with Animations.glb`: the male body (original arms). **The male keeps these arms.**
- `Rigged Female with Animations.glb`: the original female body.
- `Rigged_Female_longarm.glb`: the female body with longer arms (x1.24, hands x1.12). **The female uses this one.**
Both are Meshy rigged bodies with `mixamorig` bone names. They are Meshy output; check your Meshy plan terms before anything here is redistributed further.

## Code (Blender 5.x, Python)
- `tools/blender/meshy_anim/`: pose/clip tools. `rigkit.py` (`Rig.audit` quality gate), `strict_audit.py` + `bodyproxy.py` (zero-tolerance no-clipping audit; <=1.3 cm is skin-overlap noise), `tool_work.py` (overhead chop solver), `grip_poses*.py` (weapon grips), `retime.py`, `bow_hold.py`, `heavy_work.py`, `fish_work.py`, `retarget_lib.py`, `make_gif.py`, `selftest.py`.
- `tools/blender/char_pipeline/`: voxel sprite pipeline (`sprite_vox*.py`, `sprite_render.py`, `batch_2x_plan.py`).
- `tools/blender/arm_scale/`: long-arm female body maker and checks.
- Start with `docs/plans/handoff_d0.md`, `docs/plans/anim_review2.md`, `docs/plans/handoff_arms.md`, `docs/plans/handoff_refit.md`, `docs/plans/animation_libraries.md`, and `docs/animation/review_index.md` (every clip with its audit result).
- Skill-style rules: never pose bones by bone axes (glTF axes are arbitrary); use `rigkit.py`. Run `blender -b --python tools/blender/meshy_anim/selftest.py` after changing rigkit.

## Owner rules
- STRICT: arms, hands and weapons never pass through body, head or legs in any frame.
- Chop, pickaxe, bash and pole-weapon heavy share overhead-chop style clips. No stab clip (dagger and spear use slash).
- Pole chops: right hand 20% up the shaft, left about 50% (70% is out of reach); flare elbows wide, lean the torso a little.
- Torch: held out from the body in the left hand, flame up, chest height.
- Start/end pop is fixed by retiming the clips and a code blend (`data/hero_anim.json`).

## Status (2026-12-19)
- Pass (owner-approved): stance, walk, run, slash, shoot (longer hold at full draw), cast, torch (30% longer than the first version), die, sit/drink, block (approved visually; audit still reports violations).
- Open: chop, mine and pole chops fail the strict audit (the shoulder joint sits 19 cm behind the chest front, so elbows end up inside the torso with hands on the centre line: needs elbows flared wide); heavy (male arms 5-6.5 cm into trunk); fishing was reworked (passes strict audit, owner to judge).
- Quaternius free packs (CC0) have no bow or fishing clip and few usable clips: see `docs/plans/animation_libraries.md`.

## Weapon models (`reference_art/animation_weapons/`)
- `Weapons and Tools.glb`: the Meshy source model set (bardiche, spear, battle axe, wood axe, pickaxe, sword, bow, shields, staffs, torch and more, one glb).
- `voxel_models/*.npz`: the voxelised weapons used for the sprites (bardiche, spear, battle_axe, wood_axe, pickaxe, and the rest). `items_sized.json` holds the sizes used when the weapons are placed in the hands. The sized Blender file (`items_sized.blend`, 80 MB) is not in the repo; rebuild it with `tools/blender/char_pipeline/make_torch_item_v2.py` and the item scripts, or ask for it.
