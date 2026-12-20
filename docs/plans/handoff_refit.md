# Handoff: outfit refit to the long-arm FEMALE body (2026-12-19)

Owner decision 2026-12-18 (late): the MALE keeps his ORIGINAL arms. Only the FEMALE uses the long-arm base (x1.24).
Nothing male was refit or rebuilt: male sources, fit rules, fist shape keys stay exactly as they are
(`art_src/characters/male/working/`, `fist_male.npz/json`). The `male/working_longarm/` folder (links + one
unused `outfit_plate_autoplace.json`) is unused and can be deleted. The male rows of `handoff_arms.md` do not apply.

## What was done (female, no commits, shipped art_src outfit sources not touched)
- Outputs go to `art_src/characters/female/working_longarm/` (the `working/` outfit sources are untouched):
  `outfit_<o>_autoplace.json`, `outfit_<o>_fit.blend/.json`, `outfit_<o>_rigged.blend`, `outfit_<o>_skin.json`,
  `preview/` (REST renders), `anim_<o>.json` (REST clip test), for these 16 outfits:
  mage plate common leather chainmail fancy fancy2 fancy3 gypsy desert tailor alchemist magic brothel beggar blacksmith.
  (farmer = belt/hat only: no arm pieces, not refit.) This covers every kept chest piece with sleeves, the gloves
  (common, plate, leather; chainmail gloves/boots reuse the plate pieces) and `f_ring_magic` (rings are below voxel size and are dropped by
  split_rules: nothing to do). The female finger bones need no fist shape keys.
- Class arm variants / the `arms` layer: no separate source. They are built in the batch from the body glb
  (`Rigged_Female_longarm.glb`) with the outfit's `arm_hiders`; they pick the new body + the refit outfit_rigged blends up by the paths below.
- Rule files: with `CP_BODY` set, `cpkit.rules_file()` copies `fit_rules.json` -> `fit_rules_longarm.json` and
  `skin_rules.json` -> `skin_rules_longarm.json` (in `tools/blender/char_pipeline/`) on first use, so auto_place never changes the
  shipped rules. The longarm copy holds the re-solved placement of the 16 outfits plus hand-set rules carried over. (It also
  got `m_*` entries from one aborted male run; ignore them.)
- New fit step (`fit_outfit.py`, only when `CP_BODY` is set and the piece has no `sleeve_fit`): `sleeve_reach` with
  `{"from": 0.28, "extend": L*(1-1/K)}`, i.e. a chest sleeve is stretched along the forearm so its rim follows the
  lengthened wrist (auto_place only scales the upper arm: the rim stopped 3-4 cm short and skin showed
  between sleeve and glove cuff, e.g. plate). Chest pieces with their own `sleeve_fit` are untouched. `EXT["sleeves"]`
  in `extend_rules.json` still wins. Report line `SLEEVES <piece>` in the fit log.
- `extend_rules_longarm.json` (copy of extend_rules.json via `cpkit.rules_file`, read by fit_outfit): `f_tailor` sleeves extend 0.065 and
  `f_beggar` extend 0.095 (these two have a `sleeve_fit` without `end`, so the default rule skips them). Second round fixed them.
- `outfit_check.py` (tools/blender/arm_scale) now reads `working_longarm` when `CP_BODY` is set, extra views `cuffT`
  (top) and `cuffB`, env `OC_HIDE=<substr>` hides pieces (e.g. `_chest_` to see the glove alone).
  `refit_sheet.py` builds the contact sheet.

## Exact commands (female; Blender = A:/Tools/blender/blender.exe, Git Bash)
```
export CP_BODY=longarm
python tools/blender/arm_scale/link_working.py                       # once (links the split sources)
blender -b --factory-startup --python tools/blender/char_pipeline/body_ref.py -- female   # once, done
for o in mage plate common leather chainmail fancy fancy2 fancy3 gypsy desert tailor alchemist magic brothel beggar blacksmith; do
  bash tools/blender/char_pipeline/run_outfit.sh female $o          # auto_place + fit_outfit + skin_outfit + REST render, 5-15 min each
done
# fit + skin only (after changing fit_outfit.py / rules):
blender -b --factory-startup --python tools/blender/char_pipeline/fit_outfit.py -- female <o>
blender -b --factory-startup --python tools/blender/char_pipeline/skin_outfit.py -- female <o>
# stills (use absolute out path):
blender -b --factory-startup --python tools/blender/arm_scale/outfit_check.py -- female <o> old A:/IdleRealm/build/arm_check/refit/stills
python tools/blender/arm_scale/refit_sheet.py build/arm_check/refit/stills build/arm_check/refit/sheet_female.png mage plate ...
```
Driver scripts used: `build/arm_check/refit/run_female.sh`, `finish_female.sh` (redo + stills of all). Times in `times.txt`.

## For the 2x batch (`tools/blender/char_pipeline/batch_2x_plan.py`, not edited, batch not run)
- FEMALE outfit source dir: `art_src/characters/female/working_longarm` (its `W(sex)` returns `.../working`: switch for female only;
  male stays `.../working`). The female base glb (`GLB["female"]`, used by grip_poses / tool_work / head audits) must be
  `art_src/characters/female/working/Rigged_Female_longarm.glb`; `CP_BODY=longarm` must be exported for every female job (cpkit paths),
  male jobs run without it. `grip_poses.py` takes `--body=longarm` for female only.
- Notes: `build/batch_2x/NOTES_longarm_female.txt`. `jobs.txt` itself is generated and unchanged.
- The female animations (chop, mine, pole chop, torch) still need re-solving on the long arm (other agent).

## Result (details and per-outfit lines: build/arm_check/refit_log.txt)
All 16 outfits refit; after two fix rounds no skin between sleeve and glove, sleeves reach the wrist, gloves cover the hands
in rest pose and Combat_Stance (SE, front, 3x cuff crops). Open, cosmetic: ragged tear on the common bracer, thumbs
of fingerless gloves bare (as the original). Re-run order if fit_outfit.py or rules change: fit+skin for all 16 outfits (about 5-8 min each).

## Verification
Stills: `build/arm_check/refit/stills/`, sheet `build/arm_check/refit/sheet_female*.png`, findings `build/arm_check/refit_log.txt`.
