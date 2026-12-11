# Wendigo crouch: slam v1 (approved 2026-12-10)

Frozen copy of the rig with stance, one-claw lunge and the forward two-hand slam (rear feet planted, body and front paws
lunge ~62 voxels, no hop). Movement is `wendigo_crouch_run1/` (crawl5), not this file's `run`.

Render: `blender -b --python tools/blender/desert_boss/wendigo_crouch_slam1/rig_wendigo_crouch_slam1.py -- anim slam <abs out dir>`
(also `anim stance`, `anim lunge`; `FRAMES=2,3` renders only those frames). GIF: `make_gif.py -- <dir> 8 out.gif 130 p34,side slam`.
Needs `build/mockups/wendigo_crouch_grid/wendigo_crouch_vox.npz` (git-ignored; made by `voxelise_wendigo_crouch.py`).
