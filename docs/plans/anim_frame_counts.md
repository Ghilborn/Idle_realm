# Frames per animation (owner, 2026-12-19)

Percent of the full source animation (same playback length, minimum 6). Comparisons: `build/anim_frames_707530/`.

| animation | level | frames |
|---|---|---|
| fish carry | original | 20 |
| bow_fire | 70% | 32 |
| fish cast | 70% | 11 |
| fish hoist | 70% | 8 |
| slash | 60% | 22 |
| swing | 60% | 18 |
| chop_2h | 60% | 18 |
| heavy_2h | 60% | 23 |
| die | 50% | 36 |
| walk / run | 50% | 13 / 10 |
| torch walk / run | 50% | 13 / 10 |
| shield block | 50% | 29 |
| cast | 50% | 40 |
| spell focus | 50% | 40 (may reuse cast, open) |
| hammering | 50% | 14 |
| fish nibble | 50% | 7 |
| fish wait | 30% | 11 |
| fish fight | 30% | 6 |
| stance / torch stance | 20% | 10 / 10 |
| sit and drink | removed | - |

Applied 2026-12-19 to `data/hero_anim.json` "frames" (read by `batch_2x_plan.py`; `bow_fire` = `shoot`, hammering =
`hammer`, spell focus = `focus`, its own clip). The batch is planned, not run: no sheet has these counts yet. Sit and
drink: removed from the game and the batch; seated work and townsfolk seats use the standing pose. The old `chop` and
`heavy` clips are no longer rendered. Arms (2026-12-20): two arm layers, `meshy_<s>_arm_l` / `meshy_<s>_arm_r`. A worn chest is split by skin weights into
torso, `<piece>_arm_l` and `<piece>_arm_r`; its arm layer holds sleeve, lining and the skin that shows, and replaces
the bare arm. Gloves and ring split the same way. The game draws the near arm last (`HeroLook.arm_order`, per direction).
One-arm poses (`char_pipeline/offhand.py`), over the normal stance/walk/run/slash clips: torch = LEFT (also composed over
the focus cast), spell book = LEFT (palm up), spell focus = RIGHT (palm up). The spell focus is a right-hand item in every
animation (owner 2026-12-20), so torch and focus can be held together; its cast is the plain right-hand `focus` clip.
Sheets end `_torch_{move,fight,cast,work}`, `_palm_{move,fight}`, `_focus_{move,fight}`.

## Approved

- 2026-12-19 female shield block (stance/walk/run too): `art_src/characters/anim/shield/female_shield_pose.blend` (+ scripts, gif). Not yet rendered into game sheets.

- Bow fire, lowered pose on the left (owner 2026-12-19): build/anim_new/bow_left/bow.gif; source A:/IdleRealm_anim/tools/blender/anim_rebuild/bow_fire.py (uncommitted).
- 2026-12-19 owner approved the baked swing (mining), chop_2h, bow_fire and focus cast motion (build/anim_new/check). Spell focus glow effect: asked to be more noticeable.
- 2026-12-19 owner approved the spell focus glow at its 40% size (data/spell_aura.json).
- 2026-12-20 approved by owner (build/anim_new/gifs4): spell focus in the RIGHT hand only (walk and cast; never left), torch left; gloves hidden behind the arm; one-hand left-arm fix; fishing (male and female) previews with no floor.
- 2026-12-20 owner chose torch flame option C (flat 6-frame flame strip + sparks + glow, scripts/hero/torch_flame.gd, data/torch_flame_anchors.json). Wired and checked on the new female art. The shipped OLD male torch puts the flame mid-stick: owner said skip (old art is being replaced); re-run tools/torch_flame_anchors.py and check the flame when the new male art is installed.
