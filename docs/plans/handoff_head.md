# Hand-off: phase 1 HEAD (head raise + 3x head sprite), 2026-12-17

Nothing committed (owner rule). Backups of every edited file: `C:\Users\Rioht\AppData\Local\Temp\claude\s\623231275211\scratchpad\backup_head\`
(rigkit.py, selftest.py, sprite_render.py, hair_rules.json, hero_sprites.gd, test_meshy_look.gd, run_tests.gd, hair_loose_ponytail_rigged.blend).

## 1. Head raise (measured, rigkit, audit)
- `tools/blender/char_pipeline/head_track.py -- <sex>`: per sprite pose (same frames and origin as sprite_vox.py) the Head joint,
  head rotation, face pitch/yaw and head-vs-chest; and the RAISED values (`up`, `joint_up`, `R_up`, `pitch_up`, `yaw_up`).
  Output: `art_src/characters/<sex>/working/sprites/head3/track_b_common.json` (also `build/head/<sex>_track.json`).
- Measured face pitch (mean, deg, - = down): game stance (Stand_and_Drink idle, female) +1 = NOT bowed; Combat_Stance -28.5
  (the clip of face test 2; not used by the game); slash -19, block -27, heavy -25, shoot -22, cast -27, sit -35 (bowed);
  run -4, walk +1, die (falls). Male stance is the RAW Stand_and_Drink over all 213 frames (drink included, one frame -31):
  phase 3 should give the male the idle span like the female (grip_idle).
- Rules `tools/blender/char_pipeline/head_rules.json`: up = min(20, -5 - mean) for anims bowed > 15 deg (slash 14, block/heavy/
  cast/sit/combat_stance 20, shoot 17), male stance floor -10 per frame; per frame never past rigkit's head_pitch limit
  (-40 + 2). The raise is rigkit's new `Pose.nod(up)` (neck 35 %, head 100 %, about the chest side axis).
- Gate: `tools/blender/meshy_anim/selftest.py` PASS with 2 new cases (nod 20 must pass, nod 75 caught);
  `tools/blender/meshy_anim/head_up_audit.py -- <sex>`: HUP RESULT PASS both sexes (no new violation vs the clips' own).
- The raise lives in the head track only (head sprite angle + the body's head holdout). The clips/grip files are NOT re-saved;
  outfit piece layers of the raised anims keep their old-head holdout (see Open 2).

## 2. Head sprite
- `head_vox.py -- <sex>` (rest pose, rigid at the Head joint): bald head (body above `cut_below_joint` 1.2 cm under the joint),
  every manifest head piece, every hair style bare and `_on_<outfit>`; pitches -30,-15,0,15,30; `_torso.npz` (rest torso, no
  arms) as holdout. Out: `working/sprites/head3/*.npz`, `_meta.json`.
- `head_render.py -- <sex>`: sheets `assets/rendered/layers/meshy_<s>_head3_<layer>` (bald, `hair_<style>[_on_<o>]`, `<outfit>`
  head piece), art 4.5 (3x, json art_scale 2.25), anims p0..p4 x 8 rows x 1 frame, exact markers (bald 248, hair 247,
  piece 254, dither 0). Hair/pieces held out by the bald head + rest torso. ~18 s a layer.
- Body: `sprite_render.py --head_track=<track> --suffix=_h3 --layers=body` -> `meshy_<s>_body_h3` (no head, held out by the
  raised bald head) + JSON `head`: per anim/row/frame `[dx, dy, head row, pitch idx, behind]` (behind = arms in front of the
  face by a depth test). Arms/pieces are unchanged (they were already held out by the head).
- Female fringe: `hair_rules.json f_loose_ponytail.face_clear` (brow 0.07, front 0.05, half_width 0.075), refit with
  fit_hair.py (2706 verts cut). hair_check: same results as before the trim on every outfit (pre-existing over/inside counts;
  owner-waived ones included), checked against the backup file.
- Game: `HeroSprites.head3_split` (body -> `_h3`, hair/head piece -> head3 layers, `head3` static toggle), head frames composed
  (sealed markers) into the look as anims `head3_<dir>` (frame = pitch), meta `head3 {scale, track}`; `HeadSprite`
  (`scripts/hero/head_sprite.gd`) is added by `HeroSprites.fit()`: child of the body sprite, scale 1/3, parent material (tints),
  linear+mipmaps, `show_behind_parent` on `behind` frames. `DISK_VERSION` 7. No save change.
  Missing head3 sheets fall back to the old one-sheet look. Test: `--only="head sprite"` (2.9 s).

## 3. Pilot and batch
- Pilot (female common, male common; stance+run) in game: `build/head/shots/pilot_zoom.png` (zoom 2.5), `pilot_crop.png`
  (normal zoom), fit check old-vs-new `build/head/fit_m_stance.png`. Heads sit on the neck, size matches the old sheet.
- Batch: `bash build/head/batch_head.sh` (resumable; log `build/head/batch/batch.log`, steps `*.done`): head_vox + head_render +
  body_h3 (all 10 anims) per sex in 2 lanes, then Godot --import, meshy_imports.py, --import, contact sheet
  `build/head/contact_heads.png` + `build/head/batch/sizes.txt`, then `tools/check.ps1` (log `build/head/batch/check.log`).

## 4. Obsolete (list only, NOT deleted): `build/head/obsolete_list.txt`
87 layers: every `meshy_<s>_hair_*`, every `meshy_<s>_<outfit>_head`, and `meshy_<s>_body` (replaced by `_body_h3`) -
delete only after the owner approves and once nothing names them (HeroLook still builds those names and maps them to head3;
tests `test_meshy_look.gd pieces/stack` check the old hair/head layers exist: switch them first).

## Open
1. Phases 2-4 render new class anims: run `head_track.py --anims=...` for them and render body with `--head_track` (body_h3),
   head layers need nothing new.
2. Raised anims (slash, block, heavy, shoot, cast, sit): piece layers (chest/neck) were held out by the bowed head: a small
   chin-shaped gap in a collar can show the neck. Re-render those anims of the chest/neck layers if seen.
3. The rest-torso holdout is rigid with the head: long hair over a leaning back is cut approximately.
4. Head yaw is quantised to the 8 rows (45 deg), pitch to 15 deg steps.
