# One animation per weapon and tool (owner, 2026-12-19)

| weapon / tool | game sheet anim | source clip |
|---|---|---|
| sword, dagger, mace, spear, battle axe | `slash` | `Right_Hand_Sword_Slash` (grip scripts) |
| wood axe; pickaxe with a torch | `swing` | `meshy_anim/swing_work.py` |
| pickaxe without a torch | `chop_2h` | `anim_rebuild/chop_2h.py` |
| smith hammer (never a weapon) | `hammer` | `anim_rebuild/smith_hammer.py` (the at-anvil motion, no anvil or log) |
| bardiche, quarterstaff, magic staff | `heavy_2h` | `anim_rebuild/heavy_2h.py` |
| bow | `shoot` | `anim_rebuild/bow_fire.py` (lowered, on the left) |
| spell focus (its own, also while casting spells) | `focus` | `anim_rebuild/spell_focus.py` (orb above the palm) |
| wand | `cast` | `mage_soell_cast_3` |
| fishing rod | `fish*`; `stance`/`walk`/`run` in the plain 1h grip; `fish_carry` is the run with the rod | `working/fish_grip.blend` |

The game reads this from `data/hero_anim.json` (`weapon_anim`, `weapon_anim_torch`, `cast_anim`), with
`attack_fallback` for sheets rendered before the new anims. Battle axe slash and smith hammer hammering replaced the
first table (owner, 2026-12-19).

## Batch sources
Baked source clips: `art_src/characters/anim/<name>/<sex>_<name>.blend + .json`, turned into grip files by
`tools/blender/char_pipeline/clip_bake.py` (stage B of `batch_2x_plan.py`).

The bow string (a 1-voxel line) and the nocked arrow are part of the `bow` weapon layer's shoot frames
(`char_pipeline/bow_parts.py`). Not in the sprites: the focus aura, the rod line (the game draws it).

Female shield class: stance, walk, run and block come from the approved `art_src/characters/anim/shield/female_shield_pose.blend`.

The `chop_2h` and `heavy_2h` sources are generated (2026-12-19; `anim_rebuild/core.py` needs scipy in Blender's Python,
1.18.1 installed). `clip_bake.py` corrects what the game bodies need (`char_pipeline/clip_fix.py`: male `heavy_2h` and
`hammer` arms moved out of the torso, `focus` feet kept on the floor). Check the baked clips with `clip_check.py`,
compare by eye with `clip_gifs.py` (GIFs in `build/anim_new/check/`).

Female fishing is re-solved on the long arm: `art_src/characters/anim/fish/female_fish.blend` (+ `female_fish_bend.json`).
