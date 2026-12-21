# Hand-off: phases 2-4 (class outfit layers, male weapons, fishing), started 2026-12-17 ~07:35 GMT-7

ONE resumable chain: `bash build/classes_chain/run_all.sh` (log `build/classes_chain/chain.log`, per-job logs `logs/`, failures `failures.txt`,
summary `final.txt` + file `CHAIN_DONE` at the end). Restart = same command (every job has a skip test; grip/weapon steps use `build/male_chain/done_*`).
Order (3 Blender max): A female, B male weapons, A male, C fishing female then male, imports (Godot --import, meshy_imports.py, --import), `tools/audit_meshy_layers.py` (audit.txt).
Nothing committed, no source or existing layer overwritten (all new names). New tools (new files): `tools/blender/char_pipeline/sprite_vox_x.py`
(= sprite_vox + male fist shape keys from `<clip>__<cls>__fist` actions + fishing-rod droop `--bend=`), `tools/blender/meshy_anim/grip_poses_x.py`
(= grip_poses + keys the male fists into `<clip>__<cls>__fist`; made by `build/classes_chain/make_patched.py`).

## Jobs, poses, hours, MB (estimates, low confidence +-50%; real MB in final.txt)
| step | jobs | poses (all units) | est. wall h (3 lanes) | est. MB imported |
|---|---|---|---|---|
| A female: chest/hands/ring + class arms, bow/shield/pole/book | 180 | 1876 | 2.7 | 5.9 |
| B male weapons: male 1h grips (fist keys) + 12 1h items; class grips + bow, quiver, shield x2, bardiche, quarterstaff, spellbook | ~45 | ~600 | 2.0 | 3 |
| A male: same as A female | 164 | 1742 | 2.5 | 5.6 |
| C fishing female: 6 anims, all outfits (non-head layers), body_h3, arms, rod | 42 | 1088 | 1.8 | 6.3 |
| C fishing male | 42 | 1024 | 1.7 | 5.4 |
| total | | | about 11 h (machine about 26 h) | about 26 |

## Names (for wiring)
- Class layers (A): sheets `meshy_<s>_<game>_<slot>_<cls>` (e.g. `meshy_f_plate_chest_bow`) and class arms `meshy_<s>_arms_<cls>` (cls = bow, shield, pole, book).
  Anim names are PLAIN inside a class sheet (stance, run, shoot | stance, run, block, slash | stance, run, slash | stance, cast), item layers as before.
  Pole class arms use the BARDICHE grip (quarterstaff item layer was made with its own grip: small hand mismatch, owner to see).
  Shield class: the Viterbi shield fix of grip_poses is on by default; the audit lines of the male shield are in `build/male_chain/ga_shield.log` (grep "solid on").
  Body, legs, feet, waist, hair, head are shared with the 1h set (same clips): no new sheets. Cast/shoot/block heads: body_h3 JSON of the raw clip applies.
- Male weapons (B): `meshy_m_<item>` (19 items) like the female (stance 8, run 16, slash 12; bow/quiver shoot 12; shields block 8; spellbook cast 10).
- Fishing (C): sheets with suffix `_fish`: `meshy_<s>_<game>_<slot>_fish` (feet, legs, chest, waist, hands, neck, ring of every kept outfit), `meshy_<s>_arms_fish`,
  `meshy_<s>_body_h3_fish` (head-less, JSON `head` from `working/sprites/head3/track_fish.json`, no raise), rod `meshy_<s>_fishing_rod_fish` (droops with the approved bend).
  Anims: fish (cast, 12 once), fish_wait 12 loop, fish_nibble 8 loop, fish_fight 8 loop, fish_hoist 8 once, fish_carry 16 loop. Hair and head pieces: the head3 sheets
  (no new render). The whole non-head body is rendered because the fishing poses lean and dip (legs/waist would not match a stance body). Line, bobber and fish are not rendered.
  Mining excluded.

## Known gaps (leftovers)
- Male outfit 1h layers (stance/run/slash) still come from the raw clips: now that the male 1h grip files exist (`grip_idle_1h.blend`, `grip_1h.blend`), re-render
  male 1h chest/hands/arms with them if the owner wants the idle span (no drink) and closed fists; not part of this chain.
- Male hands/gloves pieces do not close with the fist shape key (the key moves the body only).
- Skirt cloth (kin) is not applied to class/fishing renders (same as the 1h batch).
- Ring (magic outfit) is rendered per class and for fishing with the arms' poses.
- Fish rod bend values are re-built from the approved key table (`fish_prep.py`), not read from the original solve.
