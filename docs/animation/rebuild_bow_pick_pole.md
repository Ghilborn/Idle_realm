# Rebuilt bow, pickaxe and bardiche animations (2026-12-19)

Branch `animation-rebuild` (off `animation-work`). Three clips, each in two new versions, on both hero bodies
(female = `Rigged_Female_longarm.glb`, male = `Rigged Male with Animations.glb`):

| clip | from scratch | library-based (KayKit, CC0) | current (for comparison) |
|---|---|---|---|
| bow shot | `bow_scratch` (46 f, 1.9 s, once) | `bow_lib` (62 f, 2.6 s, once) | `bow_current` = the body's own `Archery_Shot_1` (bow placed in the left hand); game sheet `shoot` |
| pickaxe mining | `mine_scratch` (30 f, 1.25 s, loop) | `mine_lib` (30 f, 1.25 s, loop) | game sheet `mine` only: no mining or chop clip is in the body .glb files (`Meshy_chop` is built by `meshy_anim/tool_work.py`, which needs `items_sized.blend`, not on the branch) |
| bardiche chop | `pole_scratch` (34 f, 1.42 s, once) | `pole_lib` (37 f, 1.54 s, once) | `pole_current` = the body's own `Heavy_Hammer_Swing` (the game's bardiche `heavy`), bardiche laid through both hands by `pole_current.py`; game sheet `heavy` |

All at 24 fps. The exported bodies with every new clip are in `reference_art/animation_bodies/rebuild/` (`female.glb`,
`male.glb`: the body and only the new clips), with the weapons' per-frame placement in `<sex>_<clip>.json` (Blender space,
Z up, the hero faces -Y). The comparison viewer is `tools/anim_viewer/`. Build its data with
`export_viewer.py -- <clips dir> tools/anim_viewer/data` (bodies with the clips, weapons, prop tracks), `sprites_current.py`
(the game sheets), then `viewer_pack.py tools/anim_viewer/data` (turns each .glb into a .gltf.json for hosts that only serve
text types; the viewer repacks it in memory), and open `index.html` from a local web server. The data is not committed.

## How they were made

Code: `tools/blender/anim_rebuild/` (Blender 5.3 Python; runs as `blender -b --python <script> -- <female|male> <out dir> [check|sheet]`,
or with the `bpy` 5.3.1 module from PyPI as `python <script> -- ...`).

- Everything poses through `meshy_anim/rigkit.py` (world rotations on the rest pose, two-bone IK with a pole, never bone
  axes). Quality gates on every frame: `Rig.audit` (joint limits, hinges, feet, balance, hands in the body) and
  `strict_audit` (arm, hand and weapon vertices inside the trunk, head or legs on the posed mesh; up to 1.3 cm is skin noise).
- `core.py`: the two-hand shaft solver used by the pickaxe and the bardiche. Per frame it searches the weapon's position,
  a small turn of the shaft, both palms' roll about the shaft and both elbow poles (scipy Powell), so that both hands sit on
  their grip points, wrists and forearms stay in comfortable ranges, elbows hang down and out, the forearms do not cross,
  and arms and weapon stay out of the body (bodyproxy signed distances). A prior keeps the designed path, a smoothness term
  the previous frame. `Track` interpolates keys with monotone cubic tangents and supports holds and impacts (a blow arrives
  at full speed and stops dead, no overshoot into the target).
- Weapons are the game's voxel models (`reference_art/animation_weapons/voxel_models/*.npz`), so sizes and grip points
  match the sprites. The bow's baked string is removed and replaced by a live string (two segments to the nock) and a real
  arrow that is nocked, drawn and loosed.
- `kaykit.py`: retargets KayKit clips without importing them into Blender (`gltf_anim.py` samples the glTF directly, so
  every node keeps its author's frame). The trunk, head and legs come over by world-rotation deltas through rest frames
  built from limb directions; the source's weapon path (its handslot) is mapped from its shoulders to ours by the arm-length
  ratio and becomes the prior for our own arm solvers. KayKit's chibi proportions put its hands in other places than ours,
  so the arms are always re-solved.

## Research behind the scratch versions

- **Bow** (shot cycle): side-on stance, feet a shoulder width apart across the target line, head turned to the target the
  whole time; three-finger hook on the string; set-up (bow arm rises to the line while the string hand pre-draws, push-pull);
  draw with the back (shoulder blade toward the spine, elbow behind and in line with the arrow); anchor under the jaw at
  the corner of the mouth; a long still hold; release by relaxing the fingers so the string hand slides back along the jaw
  while the bow hand pushes through and the bow tips forward in the relaxed hand; follow-through hold; bow down to ready.
  Bow arm: elbow rotated down and out (string clearance). Sources: Human Kinetics "Establish perfect archery form" and
  "A well-defined shot sequence"; Mississippi State Extension P3249 archery guide.
- **Pickaxe**: stance with one foot forward, knees soft, back straight; the lower hand stays at the butt, the upper hand
  slides up the handle as the pick is lifted (leverage) and down to meet the lower hand on the way down (speed); the pick
  rises over the shoulder, a short cocked hold, then a fast accelerating arc in which the trunk folds and the knees drop;
  the point lands at full speed in the rock (rock placed from the impact pose), a small settle, then the pick is levered
  free. Sources: Wonkee Donkee "How should you use a pick axe", Gear Patrol "How to swing an axe" (hand slide, guillotine
  arc, let the tool fall).
- **Bardiche**: owner's grip (right hand 20 % up from the butt, left hand about half way), left foot forward. The lead
  hand is the one nearer the head, so the weapon is lifted over the LEFT shoulder (the same side the KayKit two-hand chop
  uses); the blow is a lever: the lead hand drives the head down and forward while the rear hand pulls the butt back past
  the right hip, the trunk uncoils and folds, the knees drop, and the lead hand slides down the shaft toward the rear
  hand through the blow (as on an axe), which also keeps it within reach. The butt passes outside the right hip, never
  through the body. Sources: Brian Price, review of medieval poleaxe technique (medievalists.net), axe hand-slide as above.

## Library used

- **KayKit Character Animations 1.1** by Kay Lousberg (CC0 1.0, <https://kaylousberg.com>), Rig_Medium clips
  `Ranged_Bow_Draw`, `Ranged_Bow_Aiming_Idle`, `Ranged_Bow_Release` (CombatRanged), `Pickaxing` (Tools),
  `Melee_2H_Attack_Chop` (CombatMelee). Read from a public GitHub mirror of the CC0 files
  (github.com/GeorgeQLe/assets-kaykit-3d-characters, `assets/kaykit/character-animations-1.1/`). The raw KayKit files are
  not committed; only our retargeted and reworked clips are (CC0 allows it; credit in CREDITS.md).
- Also checked: Quaternius Universal Animation Library (CC0; the free Standard set has no bow, pick or polearm clip),
  KayKit Adventurers 1.0 (CC0; crossbow, no bow). Mixamo was not used (account needed, raw clips may not be redistributed).

## Owner feedback applied (2026-12-19)

- Bow (scratch): the string hand rests relaxed by the right thigh at ready and comes up to the string in the set-up, so the
  draw elbow no longer points up at the start; the string is only drawn once the fingers are on it.
- Pickaxe (scratch): a higher windup (pick head well behind the head, trunk coiled back 30 deg and leaning back) with a held
  top, then a swing keyed to start slowly and speed up all the way into the rock.
- Bardiche (scratch): a higher windup over the left shoulder with a harder coil (37 deg) and lean back, then a deeper fold
  (44 deg) and a fuller uncoil through the blow.
- The male mesh is fuller than his body proxy, so his clips use wider clearance margins.

## Review rounds on the scratch clips (2026-12-19, second-agent frame review)

`review_render.py` renders every frame from four views (or `--quick=1`: two views, small frames) plus a motion table
(weapon-head and hand speeds, elbow heights, hand gap); a separate reviewer agent critiqued the sheets in three rounds.
Iteration runs use `ANIM_FAST=1` (looser solve, no strict mesh check) on the female body; the final runs use the full
check on both bodies. The bardiche is solved with `ANIM_LOOSE=1` (the looser solve keeps its wrists straighter).

- Pickaxe: the lift is slow-in / slow-out with a rebound off the rock and a held top, the hands sit above the right ear at
  the top, the hands drop and the hips hinge before the head whips through; head speed over the blow is about
  1, 2, 6, 9, 12, 16 m/s into the rock. The solve starts at the held top, so the loop seam has no jump at the impact.
- Bardiche: both hands stay on their 20 % / 50 % points for the whole clip; guard across the sternum (face clear); loaded
  ~55 deg back over the left shoulder beside the head with a 40 deg coil; the arms extend through the blow; impact with
  the lead hand well out in front and the butt hand outside the right hip; blade speed about 2, 4, 7, 10, 12, 18, 18 m/s
  to a dead stop; a 14-frame eased recovery. The solve starts at the held windup.
- Bow: set-up (hand hooks the string) separate from the draw, a creeping hold, a snap release past the ear, no second
  arrow, an eased return. Still open: the draw elbow rises to its anchor height during the set-up (f8-10).

## Results

See `rebuild_results.md` (written by `tools/blender/anim_rebuild/report.py` from the clips' audit summaries).
