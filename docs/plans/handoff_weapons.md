# LAYER NAMES (owner 2026-12-16): weapon layers carry the sex prefix like the outfit layers:
#   meshy_f_<item> (female), meshy_m_<item> (male, not made yet). The old unprefixed meshy_<item> files are
#   removed from assets/rendered/layers (backup: scratchpad weapons_backup/unprefixed). WIRING: the pilot reference
#   `meshy_sword` (HeroSprites.WEAPON_ANIM etc.) must become `meshy_f_sword`.
# Female layers present: 1h meshy_f_{sword,dagger,battle_axe,mace,wand,smith_hammer,pickaxe,wood_axe,fishing_rod,
#   spear,magic_staff,spell_focus} (anims stance 8, run 16, slash 12). In production (chain run_fclasses.sh):
#   bow class meshy_f_bow + meshy_f_quiver (stance 8, run 16, shoot 12); shield class meshy_f_plate_shield,
#   meshy_f_wooden_shield (stance 8, run 16, block 8, slash 12; the right-hand weapon is the 1h layer);
#   pole class meshy_f_bardiche, meshy_f_quarterstaff (stance 8, run 16, slash 12); book meshy_f_spellbook
#   (stance 8, cast 10 only). Item layers use PLAIN anim names (the item belongs to one class); the class arms
#   layers, when made, use suffixed names (stance_pole ...). Walk is not drawn (town: nothing in hand).
# Male plate shield (note only): hold_check 2026-12-16 FAIL 8 frames 5.9 cm in Shield_Push_Left (raw clip), was PASS
#   before the +20% size: re-check in the male shield grip (grip_poses audit) before male shield sprites.

# Hand-off: weapon sprites for the Meshy heroes (started 2026-12-16 17:17 GMT-7)

Plan: docs/plans/weapons_plan.md (owner accepted its recommendations). Art only; wiring is another agent's job.

## Phase 1 (done 17:07-17:16)
- Stale: vox/*.npz of spear (2.31 m, now 2.632), quarterstaff (1.81 -> 2.166), magic_staff (1.707 -> 2.049),
  plate_shield (0.658 -> 0.781 tall, female scale 0.812). Other 15 matched items_rules/items_sized.
- held_female/male.{blend,json} were from 12-12 (before the 12-14 sizes): re-made for all 19 items (hold_items.py
  needs an explicit --items= list: the default reads the `_review_pass1` key and crashes; run the two sexes ONE AFTER
  THE OTHER, they share preview/_hold_tmp file names). Previews: items/working/preview/hold_<sex>_<item>.png.
- hold_check --tag=_1216: female spear/quarterstaff PASS, magic_staff FAIL 5 frames 5.5 cm (was 4 frames 5.6 cm),
  plate_shield FAIL 5 frames 1.1 cm (was 3, 1.0 cm); male spear/quarterstaff PASS, magic_staff FAIL 1 (0.9 cm, cast),
  plate_shield FAIL 8 frames 5.9 cm (was PASS; bigger shield, Shield_Push_Left) -> re-check in the male shield grip.
- Female in-hand voxel shots (build/outfit_review/items_in_hand/) were already made from the new sizes (measured:
  spear 2.627, staff 2.051, quarterstaff 2.165, shield 0.791): kept. Male: male_hold_4_1216.png (mesh, raw clips).
- Backups: C:/Users/Rioht/AppData/Local/Temp/claude/s/623231275211/scratchpad/weapons_backup/ (old npz, held_*, hold_check finals, meshy_sword layer).

## Phase 2: female 1h weapon layers (now meshy_f_<item>, see LAYER NAMES) (stance 8, run 16, slash 12 = 36 poses)
Finding: grip_1h.blend / grip_idle_1h.blend hold ONLY the sword's item actions. New grip files (same body pose,
the 1h arm pose does not depend on the item):
- grip_1h_weapons.blend (all 12, angle 65, Run_03 + slash): short items PASS. Spear and magic staff go through the
  thighs in the run at 65 deg (6/5 frames) -> grip_1h_long_run.blend (angle 130: PASS);
  slash -> grip_1h_long_slash.blend (angle 72; clip frame 16 still touches hip/thigh, the 12-frame sprite samples
  14.5 and 17.5, not 16).
- grip_idle_1h_weapons.blend (stance, 10 short items, 65). spell_focus clips the right thigh in the stance at 30, 65
  and 100 deg: the chain tries 150, 180, 0, 120 (grip_idle_1h_focus.blend; chosen angle in build/weapons_chain/done_grip_idle_focus).
- grip_idle_1h_long.blend: spear 65 (tip forward-down, clear of the floor), magic staff 140 (head up-forward; at 65 the
  head pointed at the floor). OWNER TO SEE: these carry angles.
Voxel sets (female/working/sprites/): w1h_short (9 items), w1h_long (spear, magic_staff), w1h_focus (spell_focus).
Chain: build/weapons_chain/run_f1h.sh (3 lanes, resumable by done_<step> files, logs in build/weapons_chain/),
then Godot --import, meshy_imports.py, --import (skipped if another Godot runs).
meshy_sword.* is overwritten by the new render (old pilot sheet backed up).
Not made (release-1 stand-ins, game falls back): walk (town: nothing in hand), heavy/mine/chop, cast, stab, bash, fish.

## Next
- Check: build/weapons_chain/chain.log; sheets assets/rendered/layers/meshy_<item>.{png,json}; pilot_shots.sh <layers> <weapon>.
- Resume a failed lane: `bash build/weapons_chain/run_f1h.sh` (done steps skipped).
- Other female classes, same pattern: grip_poses.py check --classes=<cls> --clips=Run_03,<attack> --keep=<attack>
  --items=<cls>:<items> --save=$WF/grip_<cls>_weapons.blend (+ stills Stand_and_Drink -> grip_idle_<cls>_weapons.blend),
  then sprite_vox.py -- female common --hair=none --cls=<cls> --slots=<items> --items=<items> --out=w<cls> ...,
  sprite_render.py --src=w<cls> --layers=<items> --anims=stance_<cls>... (bow: --held=quiver; book: stance+cast only).
- Male: no 1h grip at all; layer names meshy_<item> are sex-less: male needs a prefix (e.g. meshy_m_<item>) and a
  code change in the wiring, decide before rendering.

## Result (chain 17:17-17:29 GMT-7, 12 min wall in 3 lanes)
- Done: meshy_{sword,dagger,battle_axe,mace,wand,smith_hammer,pickaxe,wood_axe,fishing_rod,spear,magic_staff,spell_focus}
  .png/.json in assets/rendered/layers (stance 8, run 16, slash 12; art_scale 0.75; no masks, so items are not tinted). Size 6 MB PNG in all
  (spear 1.4 MB, magic staff 1.1 MB, fishing rod 0.9 MB, wand 0.07 MB).
- Measured: vox about 2.5-6 s a pose per set, render about 1 s per layer-pose. A class of about 4 items: about 10 min.
- spell_focus stance: no angle is clean (150/180/0/120 tried). Angle 100 was used: the orb touches the right thigh in
  the stance (about 50 body vertices in the audit). Needs a different idle hold (e.g. raised hand) -> owner.
- Import: done afterwards (--import, meshy_imports set 11 changed to WebP 0.75, --import again; exit 0). Command for later sheets:
  C:/Godot/Godot_v4.7.2-stable_win64_console.exe --headless --path A:/IdleRealm --import ; python tools/blender/char_pipeline/meshy_imports.py ; (same --import again)

## Female classes chain (started 17:3x GMT-7): build/weapons_chain/run_fclasses.sh
Lanes: bow then book | shield | pole (bardiche, quarterstaff: one grip per item, the pole solve uses items[0]).
Grip files (female/working): grip_idle_<cls>_w.blend + grip_<cls>_w.blend (bow, shield, book),
grip_idle_pole_<item>.blend + grip_pole_<item>.blend. Voxel sets sprites/w{bow,book,shield,pole_bardiche,pole_quarterstaff}.
Each class renders arms + items into build/weapons_chain/out_<set> (the class arms are for the contact picture only),
then prefix_layers.py moves the items into assets/rendered/layers as meshy_f_<item>; contact pictures
build/outfit_review/items_in_hand/f_<cls>_layers_contact.png (arm-less body + class arms + item); import at the end.
Log: build/weapons_chain/chain_classes.log; resume: `bash build/weapons_chain/run_fclasses.sh`.
Male next: grip_1h for the male glb (fist keys), then the same chains with `male` and prefix m.

## Female classes result (chain 17:32-17:50 GMT-7, 18 min)
- Made: meshy_f_bow, meshy_f_quiver (stance 8, run 16, shoot 12), meshy_f_plate_shield, meshy_f_wooden_shield
  (stance 8, run 16, block 8, slash 12), meshy_f_bardiche, meshy_f_quarterstaff (stance 8, run 16, slash 12),
  meshy_f_spellbook (stance 8, cast 10). Pictures: build/outfit_review/items_in_hand/f_<cls>_layers_contact.png.
- Audit: bow, book, pole stance/run PASS; pole slash: clip frame 16 only (not sampled by the 12-frame sprite).
  SHIELD block and slash FAIL: plate shield through the head (Shield_Push_Left, 34 frames) and through the left thigh
  (slash, 21 frames); wooden shield through the left forearm and arm. These are the clip's own arms (--keep) with the
  shield on the forearm; it needs a shield-specific fix (turn the shield on the forearm per frame, or re-pose the
  left arm) -> owner / create_body_animation. Stance and run of the shields pass.
- IMPORT NOT RUN (other Godot processes were running at 17:50, another agent's tests). Before wiring, run with no
  other Godot active: C:/Godot/Godot_v4.7.2-stable_win64_console.exe --headless --path A:/IdleRealm --import ;
  python tools/blender/char_pipeline/meshy_imports.py ; then --import again. This also covers the 12 renamed 1h layers
  (their old .import files were removed with the rename).

## Female shield fix (2026-12-16, started 18:15 GMT-7; owner "Yes do the shield fixes")
- Cause: in the --keep clips (block = Shield_Push_Left, slash) the left hand kept the clip's own empty-fist turn, so the
  strapped shield lay flat through the head (block) / into the left thigh (slash).
- Fix in tools/blender/meshy_anim/grip_poses.py (backup scratchpad shield_fix_backup/): for a --keep clip with a
  forearm-held item, the left wrist is straightened (shield along the forearm) and the forearm turned (10 deg steps,
  inside the audit's twist limits) per frame, chosen over the whole clip at once (Viterbi: `shield_plan`; costs =
  penetration of ALL shields into trunk/legs/head/other arm + `--shield_smooth` 0.006/deg turn between frames +
  `--shield_up` 0.4 x how flat the shield lies). Arms, legs, trunk stay the clip's own. `--shield_keep=0` = old behaviour.
- Rounds: 1 greedy per frame (head/thigh gone, but flips frame to frame); 2 Viterbi (smooth, but a flat "tray" shield in
  the guard frames); 3 + upright cost. Logs build/weapons_chain/sh_fix{1,2,3}.log, stills build/sh_fix{2,3}/.
- Re-render chain: build/weapons_chain/run_fshield_fix.sh (vox run/block/slash with grip_shield_w.blend, render,
  prefix into assets/rendered/layers, contact pictures f_shield_fix_contact.png (class arms) and
  f_shield_fix_game_arms.png (the game's meshy_f_arms)). Old layers backed up in scratchpad shield_fix_backup/layers.
- Round 3 result (grip_shield_w3.blend copied to grip_shield_w.blend; old file backed up): Run_03, Walking PASS; block:
  head and thigh gone, left: plate 1 frame (f26, 38 upper-arm verts), wooden 5 frames f26-36 (upper arm, up to 136 verts:
  the shield's rim at the bent elbow); slash: plate f10 (89 verts left thigh), wooden f14 (36 upper-arm verts).
  Two guard-out frames of the block (f08, f32: arm raised out to the side) keep the shield flat (upright hits the limits).
  The sword (not rendered in this class) touches the right thigh f24-25 of the block: the clip's own arm.
- Chain started 21:06 GMT-7: `bash build/weapons_chain/run_fshield_fix.sh` (resumable, log shield_fix_chain.log).
- Chain done 21:06-21:12 GMT-7 (vox 4 min, render 2.5 min): meshy_f_plate_shield / meshy_f_wooden_shield .png/.json
  re-made in assets/rendered/layers (stance 8, run 16, block 8, slash 12); old ones in scratchpad shield_fix_backup/layers.
  Pictures: build/outfit_review/items_in_hand/f_shield_fix_contact.png (class arms), f_shield_fix_game_arms.png (game
  meshy_f_arms), f_shield_fix_arms_compare.png (pairs: class arms | game arms), stills build/sh_fix3/sheet_*.png.
- Arms: block and slash use the clip's own arms in both layers (only the left hand's turn differs): fine. Stance and
  run: the game's 1h arms do not hold the shield (the shield class carries the left arm out/bent); the shield then sits
  beside the hand, not on the forearm. The class arms layer already exists from this chain
  (build/weapons_chain/out_wshield/meshy_f_arms.*, 44 poses, 0.69 MB PNG, about 0.2 MB as WebP 0.75): an arms_shield
  layer costs no render, only a copy with suffixed anim names (stance_shield ...) and wiring. Outfit chest/hands per class
  (sleeves over the shield arm) are the real cost: 23 outfits x (chest, hands) x 24 poses (stance+run) -> owner.
- IMPORT NOT RUN (Godot running at 21:13). Run when no godot.exe: Godot --headless --path A:/IdleRealm --import ;
  python tools/blender/char_pipeline/meshy_imports.py ; Godot --import again.

## 2026-12-17 wand extra anims + torch (both sexes)
- `meshy_{f,m}_wand` now also has walk, die, block, heavy, shoot, cast, sit (extra page `meshy_<s>_wand_wt.png`, merged by tools/merge_anims.py suffix `wt`; old wand files backed up in scratchpad torch_bk/f|m).
- NEW `meshy_{f,m}_torch`: stance run slash walk die block heavy shoot cast sit (no mine: falls back to heavy/slash). Model: `tools/blender/char_pipeline/make_torch_item.py` (adds `torch` to items_sized.blend/json + items_rules.json hold L, angle 85 in the grips: horizontal-forward carry, 65-100 tested; 120+ clips the thigh). Grips: grip_idle_1h_wt.blend / grip_1h_wt.blend (both items, keep clips). Left hand shows the body's own pose (not re-closed).
- Chain: `bash build/torch/run_wt.sh` (resumable, ~14 min); mock-up build/torch/torch_mock.png. Wiring: gear.json torch `"meshy": "torch"`; test `tools stay in hand` now accepts a layer ending in torch.
- Left: look at both in game (hand/flame alignment in walk/die/sit not reviewed).
