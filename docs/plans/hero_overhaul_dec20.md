# Hero overhaul: hand-over for the rendering agent (rewritten 2026-12-20, late)

**If you were handed this file and told "finish it":** this file alone tells you what is left and how to do it. Do
section 0 step by step; sections 1-8 hold the details each step points to. Read `CLAUDE.md` for the project rules.

## What is left (the whole job)

| Area | Done | Left |
|---|---|---|
| Animations | all made and approved by the owner (section 3); frame counts set in `data/hero_anim.json` | nothing to animate: every clip is rendered into each layer by the batch |
| Female outfits | plate pieces rendered as a trial (in `build/batch_2x/layers/female`, not in the game) | the other kept female pieces (section 2.2), every class and pose sheet the batch makes |
| Male outfits | none rendered | every kept male piece, incl. the Blacksmith Apron |
| Weapons and tools | female sword, pickaxe, spell focus, torch rendered in the trial | all 20 items (section 4) for both sexes, in their one animation each |
| Game | wiring done (`HeroLook`, `HeroSprites`, `data/hero_anim.json`, torch flame, focus aura) | install the sheets, imports, restore and update the 14 removed tests, push |

## The order of work

1. Read usage; owner rules: no new production past 96% weekly, pause at 98%, hand-over note before stopping.
2. Fix the batch (section 0 steps 1 and 4): piece list, skirt cloth flag, battle-axe turn. Rerun
   `python tools/blender/char_pipeline/batch_2x_plan.py` and check `build/batch_2x/stems_check.txt` has no MISSING SOURCE.
3. Render one outfit per sex as a check first. Example pickers: `build/batch_2x/outfit_jobs.py` (female plate, the trial)
   and `build/batch_2x/male_plate_jobs.py` (male plate, 81 jobs, not run): copy one, change its tag regex to the outfit,
   run `python build/batch_2x/<picker>.py`, then `JOBS=build/batch_2x/<its jobs file> bash build/batch_2x/run.sh` with
   `run_in_background`. Do section 0 step 5 on the result and show the owner (pictures, not GIFs from blends).
4. Then the whole batch: `bash build/batch_2x/run.sh` with `run_in_background` (all 5 stages, 3 Blender lanes; about 238
   machine hours = about 79 h on 3 lanes before the armour slowdown; it skips every finished job, so it resumes after a stop
   or a crash). Check in with `sleep 1800` (section 7). Failures: `build/batch_2x/failures.txt`, log `chain.log`.
5. After the batch: `python build/batch_2x/finalize.py` (names item sheets per sex), then section 0 step 5 on every outfit.
6. Install for the game: `python build/anim_new/ingame1/install.py on build/batch_2x/layers/female`, then the same with
   `.../layers/male`; do NOT run `off` (that puts the old sheets back). Note: install.py was written for the one-outfit
   trial; read it before relying on it for both sexes. Then `Godot --import`, `python tools/blender/char_pipeline/meshy_imports.py`,
   `Godot --import` again (lossy WebP 0.75). Fix `meshy_f_body.json` if still missing (section 1).
7. Tests: the owner had 14 failing tests removed from `tests/run_tests.gd` in commit `3b7a7c6` (their test files are still
   there); see them with `git show 3b7a7c6 -- tests/run_tests.gd`. Put them back, update them to the new art, then
   `tools/check.ps1 -Full`.
8. Commit in chunks (no file over 100 MB; never commit `art_src/`, `build/` or Mixamo clips), push to origin/main as a
   fast-forward only, and report to the owner with pictures of each outfit in the game.
9. Townsfolk use the same bodies and pieces (`docs/plans/settlement_8dir.md`): ask the owner before starting that part.

This replaces the earlier version of this file. Every path, date and count below was opened or listed on 2026-12-20
unless it says **unverified**. Where this file and an older plan disagree, this file wins; where this file and the
owner's own documents disagree, the owner's documents win:

1. `Outfit pieces keep and label review.md` (repo root, owner, Dec 18): which outfit pieces exist in the game (Keep = Yes),
   their labels and hue rules.
2. `docs/plans/anim_frame_counts.md`: the owner's frame table and the list of approved animations.
3. `docs/plans/weapon_anims.md`: one animation per weapon or tool (one stale line, see section 4).

All source art lives on this PC only (`art_src/`, `build/`, `reference_art/characters/Meshy` are git-ignored on purpose).

## 0. How to get each outfit exactly as the owner wants it (follow in order)

1. **Pieces = the owner's keep list only.** Render the 103 Keep = Yes pieces in `docs/plans/hero_overhaul_approved_pieces.md`,
   with the owner's labels and hue rules. First make `docs/plans/piece_manifest.json` match it (section 2.2: add the male
   Blacksmith Apron and the female Pants, remove the 4 pieces marked No), then rerun
   `python tools/blender/char_pipeline/batch_2x_plan.py`.
2. **Sources = the fitted rigged blends, nothing else.** Female `art_src/characters/female/working_longarm/outfit_<o>_rigged.blend`
   with `CP_BODY=longarm`; male `art_src/characters/male/working/outfit_<o>_rigged.blend` (section 2.1). Clips from
   `art_src/characters/anim/` (section 3), items from `items_sized.blend` (section 4).
3. **Render ONLY through the planner's jobs** (`build/batch_2x/run.sh` on the regenerated `jobs.txt`, or the matching
   lines of it for one outfit). Do not write your own voxel or render script: the jobs carry steps a hand-made script
   leaves out, and without them the sprites are wrong, not just the previews: the clip fixes for the male arms
   (`clip_bake.py` / `clip_fix.py`), the free left arm (`arm_clear.py`), the torch / book / focus arm poses (`offhand.py`),
   bow string and arrow (`bow_parts.py`), rod droop (`fish_bend.json`), the sleeve and glove split
   (`sprite_vox*.py`, `sprite_render.py`) and the long-arm switch.
4. **Three things the planner does NOT do yet; add them before rendering the outfits they touch:**
   - skirts of magic, fancy3, brothel: `--cloth=kin` + `--cloth_like=...` on their legs voxel jobs (section 2.4), or the
     skirt renders stiff with the leg pushing through the front;
   - battle axe: the half turn of the head (section 4), or the blade faces backwards;
   - female farmer waist (her "Blacksmith Apron"): leave it WITHOUT `--cloth` (section 2.3).
5. **After each outfit, before showing the owner:** run `build/anim_new/skin/skin_check.py` (skin showing under sleeves
   and collars) and `build/anim_new/skin/holes.py` (dark cuff holes) on the new sheets; run `tools/blender/seal_markers.py -- <layers dir> <layer ...>` on
   them (not part of the batch; CLAUDE.md "People"); look at every direction of run, walk, slash and the roll-like clips,
   back views enlarged; male Blacksmith Apron: run and roll first (section 2.3).
6. **Judge looks in the game or from the finished sheets, never from a rigged-blend playback.** A playback has no skirt
   cloth, no clip fixes, no weapons in hand, no sleeve split, no dye colours (the game tints the colour-zone markers by the
   hue rules), no head at 3x (the game draws head, hair and hat apart), and no torch flame, focus glow or fishing line (the
   game draws those). Try finished sheets in the game with `python build/anim_new/ingame1/install.py on <sheet folder>`,
   then `off`.
7. **Anything not covered here: ask the owner** rather than guess (the owner's documents win, see the list above).

## 1. Goal and state

Replace the old hero art with the Meshy rigged bodies: outfit pieces, weapons, tools, torch, spell focus and fishing as
8-direction voxel sprite layers at **2x**, for the male and female hero (townsfolk use the same bodies and pieces later).

- All animations are owner-approved (section 3). Do not redo them.
- One female outfit was rendered as a trial on 2026-12-20: plate (chest, gloves, legs, boots, waist, helm) plus body, bare
  hair, sword, pickaxe, torch and focus. 96 jobs, 0 failed, 4 h 32 min on 3 lanes. Sheets: `build/batch_2x/layers/female/`
  (not installed in the game). Try them in game: `python build/anim_new/ingame1/install.py on`, and always `off` after.
- Nothing else is rendered. The full job list exists (`build/batch_2x/jobs.txt`, 2356 jobs, about 238 machine hours,
  about 79 h on 3 lanes; written 2026-12-20 20:47 from the current planner) but it needs the fixes in section 6 first.
- origin/main = `3b7a7c6` (pushed 2026-12-20). In that push the owner had 14 failing tests removed from
  `tests/run_tests.gd` (12 hero-look tests and 2 settlement tests); the test files themselves are still there.
- Game blocker: `assets/rendered/layers/meshy_f_body.json` is missing (its .png exists), so the female hero falls back to the
  old base. A copy from 2026-12-16 14:57 is at `build/backup_layers_before_snap/meshy_f_body.json` (one minute older than
  the png: **unverified** whether it matches).

## 2. Outfits: where the fitted pieces are

### 2.1 One source folder per sex (this is what the batch reads)

| Sex | Fitted + rigged outfit blends | Body | Switch |
|---|---|---|---|
| Female | `art_src/characters/female/working_longarm/outfit_<outfit>_rigged.blend` | `art_src/characters/female/working/Rigged_Female_longarm.glb` (arms x1.24) | `export CP_BODY=longarm` on every female job |
| Male | `art_src/characters/male/working/outfit_<outfit>_rigged.blend` | `reference_art/characters/Meshy/Outputs/Male Hero/Rigged Male with Animations.glb` (original arms) | no `CP_BODY` |

Set in `tools/blender/char_pipeline/batch_2x_plan.py` lines 23-27 and `W(sex)` (line 101). The female plate trial read
`working_longarm`.

- Each outfit has `outfit_<o>_split.blend` (pieces cut from the Meshy model), `_fit.blend` (fitted to the body),
  `_rigged.blend` (fitted + skin weights + the rig and clips: **the one to use**), `_skin.json` (lists every rigged piece),
  `_fit.json` (fit measurements).
- Female `working_longarm` = the refit of 2026-12-18/19 (sleeves stretched to the long wrist, no skin between sleeve and
  glove). 16 outfits: alchemist beggar blacksmith brothel chainmail common desert fancy fancy2 fancy3 gypsy leather mage
  magic plate tailor. Write-up `docs/plans/handoff_refit.md`, log `build/arm_check/refit_log.txt`. Farmer is not refit
  yet (section 2.3).
- Male `working`: 17 outfits, the 13 normal ones (2026-12-14/15) plus the whimsical farmer, magic, brothel, fancy3
  (2026-12-15, section 2.5).
- **Do not use:** `art_src/characters/female/working/outfit_*` (the pre-refit short-arm fits);
  `art_src/characters/male/working_longarm/` (unused: the owner kept the male's original arms); the Meshy `.glb` files under
  `reference_art/` or `art_src/*/source/` (raw sources, not fitted).
- Piece names inside a blend: `<f|m>_<slot>_<outfit>`, gloves and boots as `.L` / `.R`. Game layer:
  `meshy_<f|m>_<game name>_<slot>`.
- Fit rules: female `tools/blender/char_pipeline/{fit,skin,extend}_rules_longarm.json`; male `fit_rules.json`,
  `skin_rules.json`. Commands: `bash tools/blender/char_pipeline/run_outfit.sh <sex> <outfit>` (female with `CP_BODY=longarm`).

### 2.2 Which pieces to render

The list is the owner's keep list, 103 rows with Keep = Yes, written out per piece with its source piece and rigged status
in `docs/plans/hero_overhaul_approved_pieces.md`. Every one of the 103 source pieces is listed in its outfit's
`_skin.json` (checked 2026-12-20).

The batch planner reads `docs/plans/piece_manifest.json` (2026-12-15), which is NOT the same list. Fix it before the batch:

| Piece | Keep list (owner) | piece_manifest.json | Do |
|---|---|---|---|
| `meshy_m_blacksmith_waist` (Blacksmith Apron) | Yes | missing | add: male, waist, source outfit blacksmith, piece `m_waist_blacksmith` |
| `meshy_f_common_legs` (Pants) | Yes | missing | add: female, legs, source outfit common, piece `f_legs_common` |
| `meshy_f_fancy3_head` | No | present | remove |
| `meshy_f_fancy_legs` | No | present | remove |
| `meshy_f_desert_waist` | No | present | remove |
| `meshy_m_beggar_head` | No | present | remove |

Then rerun `python tools/blender/char_pipeline/batch_2x_plan.py` (rewrites `jobs.txt`, `jobs_summary.txt`,
`stems_check.txt`). Note: `stems_check.txt` also lists stems that are fine (the planner ignores each item's `sexes`).

### 2.3 Aprons

- **Male Blacksmith Apron** = `m_waist_blacksmith` in `art_src/characters/male/working/outfit_blacksmith_rigged.blend`
  (2026-12-15 05:05; rig `rig_m` with the clips). Hand-set rules: `m_blacksmith` in `fit_rules.json` (trim_box, squash,
  mirror) and `skin_rules.json`. Owner, Dec 18: "The male blacksmith apron exists, find it and make sure it is added."
  Item `outfit_blacksmith_waist` in `data/gear.json`. Not rendered. **Unverified:** how it moves; the female apron once
  stretched between the legs in Run frames 3-4 and drummed in the roll (`docs/plans/outfit_fitting_research.md` line 338),
  so check run and roll first.
- **Female "Blacksmith Apron"** = the farmer waist mesh `f_waist_farmer` (keep list line 84 labels it "Blacksmith
  Apron"; `data/gear.json` line 122, female only). The female blacksmith outfit's own apron is not kept. It is not refit
  to the long arm yet: the batch job `prep_female_farmer` (planner line 399) runs `run_outfit.sh female farmer` with
  `CP_BODY=longarm` first. Render it WITHOUT the cloth solve (`cloth_rules.json` farmer `solver: none`): skin weights
  plus leather shorts underneath (`docs/plans/handoff_cloth.md` rounds 13-14).

### 2.4 Skirts without skin showing (magic, fancy3, brothel)

- Pieces `f_legs_magic`, `f_legs_fancy3`, `f_legs_brothel` in the `working_longarm` rigged blends (the round-11 owner
  fixes, `hip_hug` for magic and fancy3, are in `fit_rules_longarm.json`).
- What hides the skin is the kin cloth solve applied at every sprite pose while voxelising, not anything in the blend:
  `sprite_vox.py ... --cloth=kin --cloth_like=Dead:Roll_Dodge,Sit_and_Drink:Roll_Dodge`; brothel also
  `Shield_Push_Left:Roll_Dodge,Heavy_Hammer_Swing:Roll_Dodge`. Code `tools/blender/char_pipeline/cloth_vox.py`, rules
  `cloth_rules.json`, write-up `docs/plans/handoff_cloth.md` ("Sprite voxels with the skirt cloth", 2026-12-16).
  Worked example: `build/skirtvox_jobs.sh <outfit> stance run raw rend` (legs slot only, voxels in `sprites/b_<outfit>_skirt`).
- **`batch_2x_plan.py` does not pass `--cloth`.** Add it to the legs-slot voxel jobs of these three outfits (or voxelise their
  legs apart as in `skirtvox_jobs.sh`), or the skirts render without the solve and show skin.
- The shipped 1x layers `assets/rendered/layers/meshy_f_{magic,fancy3,brothel}_legs*` (2026-12-16) were made this way on
  the old short-arm body: compare against them, do not use them as sources.
- **Previews too.** Playing a clip on `outfit_<o>_rigged.blend` shows the skirt on its skin weights only: the front leg
  pushes straight out through the skirt and the hem hangs stiff. That is NOT the fitted skirt; the cloth solve is never
  saved in the blend. Any preview of these three skirts (Workbench or EEVEE, e.g. `tools/blender/char_pipeline/preview_outfits.py`,
  which has no cloth step) must run the kin solve on each frame before rendering it: `cloth_vox.py` does it per pose (the same
  code `sprite_vox.py --cloth=kin` calls; see `docs/plans/handoff_cloth.md` "Sprite voxels with the skirt cloth"). Reference
  for how the run should look: `build/anim_new/magic_run/female_magic_run.gif` (made from the shipped 1x sheets above).

### 2.5 Male whimsical pieces

`art_src/characters/male/working/outfit_{farmer,magic,brothel,fancy3}_rigged.blend` (2026-12-15), made from the female
pieces by `male_whim_src.py`: farmer hat, wizard hat, necklace, rings, ankle boots, sandals. No male skirts, tops or aprons
from these outfits. Kept by the owner: Farmer Hat, Wizard Hat, Ring, Amulet, Sandals, Shoes.

### 2.6 Body parts and layers

Layer order, back to front: body, legs, feet, waist, chest (torso), head/helm, hair, arm_r, arm_l, hands (gloves), weapon;
the game draws the near arm last per direction (`HeroLook.arm_order`).
- Bodies are bald; hair is its own layer, hair under hats separate. Body voxels cached in `build/body_cache`.
- A worn chest is split by skin weights into torso + `<piece>_arm_l` + `<piece>_arm_r`; the arm layer carries sleeve,
  lining and visible skin and replaces the bare arm (fixed skin at the back of the left shoulder). Check every covering
  piece with `build/anim_new/skin/skin_check.py` (male 0 px, female 43-63 px at the collar edge on plate).
- Gloves and rings split the same way; `sprite_render.py` holds gloves out by the arm skin (fixed dark cuff holes; check
  `build/anim_new/skin/holes.py`). Chainmail gloves and boots reuse the plate pieces; male chainmail girdle reuses the plate
  waist.
- Strict owner rule: arms and weapons never clip through the body (gate `strict_audit.py`, 1.3 cm). Known: male idle right
  upper arm 1.4 cm, left as is.

## 3. Animations

### 3.1 Clip sources (the batch reads exactly these; checked in `jobs.txt`)

| Game anim | Used by | Source | Date |
|---|---|---|---|
| `stance`, `walk`, `run`, `slash`, `block`, `cast`, `die` | everything; slash: sword, dagger, mace, spear, battle axe; cast: wand | Meshy clips in each sex's body glb (`Stand_and_Drink`, `Walking`, `Run_03`, `Right_Hand_Sword_Slash`, `Shield_Push_Left`, `mage_soell_cast_3`, `Dead`), posed per weapon class by `meshy_anim/grip_poses.py` (female) / `grip_poses_x.py` (male) | from the glb |
| `swing` (mining) | pickaxe while a torch is held | `art_src/characters/anim/swing/<sex>_swing.blend` + `.json` | 12-19 19:32 / 19:38 |
| `swing` (wood chop) | wood axe | `art_src/characters/anim/swing_axe/<sex>_swing_axe.blend` + `.json` | 12-19 19:32 / 19:38 |
| `chop_2h` | pickaxe without a torch | `art_src/characters/anim/chop_2h/<sex>_chop_2h.blend` + `.json` | 12-19 19:59 / 20:12 |
| `heavy_2h` | bardiche, quarterstaff, magic staff | `art_src/characters/anim/heavy_2h/<sex>_heavy_2h.blend` + `.json` | 12-19 20:08 / 20:28 |
| `hammer` (hammering at the anvil, no anvil or log drawn; tongs in the other hand) | smith hammer only, never a weapon | `art_src/characters/anim/hammer/<sex>_hammer.blend` + `.json` | 12-19 21:37 / 21:39 |
| `shoot` (bow fire, lowered, bow on the hero's left) | bow | `art_src/characters/anim/bow_fire/<sex>_bow_fire.blend` + `.json`, `<sex>_bow_adj.json` | 12-19 19:27 |
| `focus` (orb above the RIGHT palm) | spell focus, also when casting | `art_src/characters/anim/focus/<sex>_focus.blend` + `.json` | 12-19 19:32 / 19:38 |
| `fish`, `fish_wait`, `fish_nibble`, `fish_fight`, `fish_hoist`, `fish_carry` | fishing rod | `art_src/characters/anim/fish/<sex>_fish.blend` + `<sex>_fish_bend.json` (rod droop) | female 12-20 02:07, male 12-20 01:46 |
| female shield stance/walk/run/block | shield class (female) | `art_src/characters/anim/shield/female_shield_pose.blend` | 12-19 17:53 |

- The swing, swing_axe and chop_2h blends are three different files (checked by md5).
- Corrections made at bake time, not stored in the blends: `char_pipeline/clip_fix.py` (male `heavy_2h` and `hammer` arms
  out of the torso, `focus` feet on the floor), run by `clip_bake.py` (stage B).
- The approved fishing previews (`build/anim_new/gifs4/fishing_*.gif`) were made from these same `fish` blends.
- `art_src/characters/anim/` is the only source. Older work folders (`build/anim_review3..6`, `build/anim_new/baked`,
  `A:/IdleRealm_anim`) are history. The planner still defines `CHOPA` / `PCHOPA` (the old chop and pole chop in
  `build/anim_review3`) but no job uses them: the owner removed the old chop (2026-12-19).
- `docs/plans/weapon_anims.md` names `working/fish_grip.blend` for fishing: stale, the source is the `fish` folder above.

### 3.2 Owner approvals (from the owner's messages)

2026-12-19: renames bow_fire, chop_2h, heavy_2h, old chop removed (19:34); the mining swing kept for mining and wood
chopping (20:22); one animation per weapon, pickaxe without a torch uses chop_2h (20:23); smith hammer only hammers,
battle axe slashes (20:52); "Yes all approved" (22:11). 2026-12-20: shield (00:53); baked swing, swing_axe, chop_2h,
heavy_2h, bardiche, quarterstaff, bow, hammer, focus GIFs approved except the focus glow (04:47); "Yes all pass" for the
right-hand focus, torch walks, left-arm fix and floorless fishing (18:06).

### 3.3 Frames per direction (owner, `data/hero_anim.json` "frames"; checked)

stance 10, walk 13, run 10, slash 22, swing 18, chop_2h 18, heavy_2h 23, die 36, block 29, cast 40, focus 40, hammer 14,
shoot 32, fish 11, fish_hoist 8, fish_nibble 7, fish_wait 11, fish_fight 6, fish_carry 20. Sit and drink are removed.
The owner said: do not cut frames further (a tool `tools/cut_frames.py` exists; not to be used).

## 4. Weapons, tools and held items

- Models: `art_src/characters/items/working/items_sized.blend` (+ `items_sized.json`, 2026-12-19 08:30), read by
  `sprite_vox.py`. 20 items: sword, dagger, battle_axe, spear, mace, quarterstaff, magic_staff, plate_shield,
  wooden_shield, bardiche, bow, quiver, wand, spell_focus, spellbook, smith_hammer, pickaxe, wood_axe, fishing_rod, torch.
  Hold rules: `tools/blender/char_pipeline/items_rules.json`. Bow string, arrow and tongs: `char_pipeline/bow_parts.py`.
- Game weapon -> anim (`data/hero_anim.json` `weapon_anim`, checked): sword, dagger, mace, spear, battle_axe -> slash;
  wood_axe -> swing; pickaxe -> chop_2h (`weapon_anim_torch`: pickaxe -> swing); smith_hammer -> hammer; bardiche,
  quarterstaff, magic_staff -> heavy_2h; bow -> shoot; spell_focus -> focus; wand -> cast; fishing_rod -> fish.
- **The `weapon_anim` table has more names than there are weapons. There is ONE sword, ONE mage staff and NO harpoon to
  make:**
  - `sword` and `meshy_sword`: one sword. `meshy_sword` is the old name of its sprite sheet from the first sprite trial;
    the line is redundant (the game strips `meshy_`, `meshy_f_`, `meshy_m_` and finds `sword`, `hero_sprites.gd`
    `_weapon_entry`).
  - `mage_staff` and `magic_staff`: one staff. `mage_staff` is the item ("Mage Staff" in recipes, shops, combat; old sheet
    `mage_staff.png`); `magic_staff` is its Meshy model and new sheets `meshy_<s>_magic_staff` (`data/gear.json`
    `"meshy": "magic_staff"`, also for the Glacial and Emberheart staffs). Render it once, as `magic_staff`.
  - `draugr_harpoon`: the beach monster's weapon (`throw` anim), not hero art. Leave it alone.
  The 20 models in `items_sized.blend` listed above are the complete list of hero weapons and tools to render.
- Torch: the owner's model at the approved size 0.706 m (checked in `items_sized.json`), LEFT hand only, so the main hand
  keeps its weapon. Spell book LEFT, palm up. Spell focus RIGHT hand in every animation, never left. One-arm poses:
  `char_pipeline/offhand.py` (sheet suffixes `_torch_{move,fight,cast,work}`, `_palm_{move,fight}`, `_focus_{move,fight}`).
- Torch flame: owner option C, drawn by the game (`scripts/hero/torch_flame.gd`, `data/torch_flame.json`,
  `data/torch_flame_anchors.json` from `tools/torch_flame_anchors.py`; strip `assets/rendered/fx/torch_flame.png`).
  Re-run the anchor tool after new torch sheets are installed. Spell focus aura: `scripts/hero/spell_aura.gd`, 40% size.
- **Battle axe: open.** The owner saw it backwards (2026-12-19 22:03). The fix (head turned half a turn on the haft) was made
  only in the preview script `build/anim_new/weapons/axe.py`; `items_rules.json` (08:30 that day, `hold_turn.flip` 0) and
  the batch were not changed. Before rendering the battle axe, check that its big blade leads the slash, and carry the
  half turn into the batch if not.

## 5. Voxel and render standard (owner)

Voxels at 1/168 u (hero 1.65 u), one palette per material, texture + zone tint. Per pose: pose -> voxelise that pose
(`sprite_vox.py` female, `sprite_vox_x.py` male) -> render the voxels (`sprite_render.py`, Cycles 16 samples, 8
directions, light from the upper left) -> pack -> lossy WebP 0.75; json `"scale": 2`; sheets at most 4096 px.
Colour markers (alpha): 254 main dye, 253 second dye, 252 leather, 248 skin, 247 hair, 249 flame; run `seal_markers.py`
after new sheets. Previews simple: Workbench, small, 2 views, no floor or props. Look at every GIF (enlarge back views)
before the owner does; a second agent reviews each new piece or weapon.

## 6. Before starting the batch (in order)

1. Read usage; pause at 98% weekly, no new work past 96% (owner rule).
2. Fix `piece_manifest.json` (section 2.2) and add `--cloth` for the three skirts (section 2.4); rerun the planner.
3. Check the battle axe (section 4) and the male Blacksmith Apron in run and roll (section 2.3).
4. Render one outfit at a time (the plate trial took 4.5 h; armour runs about 1.5x the estimate). Suggested next: male
   plate. After each: `skin_check.py`, `holes.py`, then show the owner.
5. Fix `meshy_f_body.json` (section 1) before any in-game test.

## 7. Running long work (owner preference)

Start every render with `run_in_background`, write a short hand-off note, then stop: no polling. Subagents and render
agents sleep with a plain background `sleep 900` (a zero-token timer), read the log once when they wake, and sleep again
if it is not finished; batch runs over about an hour use `sleep 1800`. Report once at the end. The coordinator gives a
GMT-7 ETA with a one-shot timer at ETA + 15 minutes. Machine: 16 GB RAM, 3 render lanes (owner's choice). The batch is
resumable: `build/batch_2x/run.sh` skips finished jobs.

## 8. Known numbers

- Size: the female plate loadout is 79-81 MB imported vs 12.3 MB old (`docs/plans/female_plate_size_net.md`). The owner has
  not approved cuts.
- Plate pieces took about 42 s per pose.
- `build/batch_2x/layers/female` holds the trial; `install.py on|off` swaps it in and out.
