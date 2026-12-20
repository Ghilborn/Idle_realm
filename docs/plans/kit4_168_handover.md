# Kit v4 at 1/168: render handover

Last updated: 2026-12-20 21:40 UTC, by run_kit168.sh (H10).

## Goal

Garrett (the owner), 2026-12-20: "Move to 1/168". Every kit v4 building sheet of Idle Realm is re-voxelised on a 1/168
unit lattice (2.5 times finer than the approved 1/66), and the porches, balconies, lean-tos (no forge lean-to) and
jetties join the kit (sheets `addons4_<style>`, approved), with the roof fixes on the branch. To save usage this is
done by ONE render helper, one render at a time, in the order of the checklist below. Owner, 2026-12-20: keep this
document so a new agent can take over and finish with no other context; update it as pieces finish.

## Parallel helpers (added 2026-12-20 19:10 UTC)

Garrett, 2026-12-20: five more render helpers (H2 to H6) work beside the first one (H1), coordinated through this
folder so no entry is rendered twice. Each helper is its own machine (15 GB, 4 CPUs) and runs ONE render at a time.

1. **Set up** (one command, about 15 seconds): `bash /mnt/project-files/idle-realm/kit4-168/fastsetup/setup.sh [repo dir]`
   (default `/home/user/idle_realm`). It fetches the branch and checks out commit f9405f0 (cloning first if the repo is
   missing), unpacks the ready-made Blender 5.3.1 + numpy venv from `fastsetup/bpyenv.tgz` (485 MB, checksum checked)
   to `~/bpyenv`, falls back to pip if the copy does not run, and ends with a line starting `OK:`. Nothing else is needed:
   the runner, the roof id lists (`ids/`) and this checklist are in this shared folder.
2. **Run:** `HELPER=H<n> START=<entry> nohup bash /mnt/project-files/idle-realm/kit4-168/run_kit168.sh <repo dir> > <repo>/build/runner.log 2>&1 &`
   Suggested starts, so the helpers begin far apart: H1 R1b (running), H2 `START=S1`, H3 `START=S4`, H4 `START=R4a`,
   H5 `START=R5b`, H6 `START=R7a`. From its start the runner walks the list (wrapping round) and takes every entry
   that is neither DONE nor claimed, until none is left.
3. **Claiming:** before an entry the runner makes `<entry>/.claim/` (fails if it exists), writes `H<n> <UTC time>` to
   `<entry>/.claim/owner`, waits 20 s (the shared folder can take seconds to sync between machines) and reads it back;
   if another helper's name is there it skips the entry. An entry claimed by the same HELPER name is resumed where it
   stopped (`<entry>/.cmdN.K.done` markers). Never render an entry claimed by someone else.
4. **Status:** each entry's line is `<entry>/status.txt`, written by its owner only; at every update the runner
   rebuilds all checklist rows below from those files (a row lost to a simultaneous edit heals at the next update).
   Logs: `progress_H<n>.log` per helper (`progress.log` holds H1's lines before 19:08 UTC). If you edit this document
   by hand, re-read it just before, keep the edit small, and leave the checklist rows to the runner.
5. **Waiting costs tokens:** while a render runs, wait with single blocking calls (`sleep 540; tail -n 3
   progress_H<n>.log`), post nothing between entries, and report only at the end or on a failure you can't fix.
6. **Failure:** a command failing twice writes `<entry>/FAILED` and stops that helper (roof batches first fall back to
   one piece per process; a piece failing twice alone is listed in `<entry>/SKIPPED` and the entry still finishes). To
   release a claim after fixing the cause: delete `<entry>/FAILED` and the `<entry>/.claim/` folder; the entry's done
   markers stay, so whoever claims it next resumes it. A helper that stops for good releases its claim the same way.
7. **Last one out:** when a runner finds all 20 entries DONE it logs "ALL 20 ENTRIES DONE". The plants (section
   "Plants and fields", rows P1 to P8 with the approval gate P2b) are for the helper that finishes last, after all 20
   kit entries are DONE; the others stop.

Parallel helpers: ready

Fast setup: ready

## Repo and plan

- Repo: https://github.com/ghilborn/idle_realm (private access through the project's GitHub link).
- Branch `claude/project-thread-nrt20q`, at commit **f9405f0** ("Kit v4 at 1/168 ... render split plan for 20 helpers").
  Check out that exact commit: `git fetch origin claude/project-thread-nrt20q && git checkout f9405f0`.
- The plan: `docs/plans/kit4_render_split.md`, section "Round 5 (2026-12-20): the whole kit at 1/168, 20 helpers"
  (the 20 entries R1a ... R7b, S1 ... S6 are the work below). Spec of the kit: `docs/art/building_kit_v4.md`.
- Push nothing, merge nothing, never touch `main`. Change no folder outside `/mnt/project-files/idle-realm/kit4-168/`.

## Setup (about 3 minutes, Linux cloud container, 4 CPUs, 15 GB RAM, no GPU)

    python3.13 -m venv ~/bpyenv && ~/bpyenv/bin/pip install bpy==5.3.1 numpy scipy     # (scipy: the floors, kit4_floor3d)
    ~/bpyenv/bin/python -c "import bpy; print(bpy.app.version_string)"     # 5.3.1

Blender runs as a Python module on the CPU ("HIPEW initialization failed" in the log is harmless). Full quality is the
default (48 samples with fx): never pass `--nofx` or `--samples`, except where an entry's own command has `--nofx`
(chimneys, signs).

**Memory:** a roof piece peaks at about 10.5 GB, everything else under 8 GB. Run ONE render at a time on the machine
(two roof renders at once run out of memory on 15 GB). Timing at 1/168: a roof piece about 40 to 60 s, a wall piece
20 to 40 s; a roof half (64 to 88 pieces) is roughly 50 to 90 minutes; all 20 entries are many hours.

## How to run (the runner script does everything)

    bash /mnt/project-files/idle-realm/kit4-168/run_kit168.sh <repo dir> [entry ...]     # default: all 20, in order

It runs each entry's commands one at a time (exact commands below), retries a failed command once, copies each
command's new files from `assets/rendered/kit4/` into `/mnt/project-files/idle-realm/kit4-168/<entry>/`, and marks
progress so a rerun resumes where it stopped: `<entry>/.cmdN.done` per command, `<entry>/DONE` per entry,
`<entry>/FAILED` on a second failure (the script then stops). Each entry starts from the sheets at f9405f0
(`git checkout -- assets/rendered/kit4`). Progress lines: `progress_<helper>.log` in this folder; full render logs in
`<repo>/build/kit168_<entry>_<N>.log` (local to the machine, lost if it is rebuilt).

In this app a background process is stopped a few minutes after the agent's turn ends, so the agent keeps its turn
open: start the script in the background with its output to a file and poll it with short foreground waits
(`sleep 540; tail -n 5 .../progress.log`) until it finishes.

Roof halves take their piece ids from `ids/<sheet>.<1|2>.txt` in this folder, listed from the sheets at f9405f0
with the same rule as `tools/blender/kit4_ids.py <sheet> 1/2` (every second id, aliases left out). Do not call
`kit4_ids.py` after a render: a half render rewrites `assets/rendered/kit4/<sheet>.json` and the list would be wrong.

## Exact commands per entry

Shorthands (from the plan): `K4_VOXEL=1`, `PY=~/bpyenv/bin/python`, `OUT=assets/rendered/kit4`,
`RS="$PY tools/blender/kit4_roofset.py -- $OUT"`, `W="$PY tools/blender/kit4_walls.py -- $OUT"`,
`SH="ROOF_SL=0.92 ROOF_N=6 ROOF_SHEET=roofs_shallow"`, `G` and `GS` the gable id lists in the plan (also in the script).

| Entry | Command(s) | Writes |
|---|---|---|
| R1a / R1b | `ROOF_SHEET=roofs_steep $RS --cover=slate --only=<ids/roofs_steep.1 or .2>` | roofs_steep* |
| R2a / R2b | `ROOF_SHEET=roofs_steep $RS --cover=clay --only=<ids/roofs_steep_clay.1/.2>` | roofs_steep_clay* |
| R3a / R3b | `ROOF_COVER=thatch ROOF_SHEET=roofs_steep $RS --cover=thatch --only=<ids/roofs_steep_thatch.1/.2>` | roofs_steep_thatch* |
| R4a / R4b | `$SH $RS --cover=slate --only=<ids/roofs_shallow.1/.2>` | roofs_shallow* |
| R5a / R5b | `$SH $RS --cover=clay --only=<ids/roofs_shallow_clay.1/.2>` | roofs_shallow_clay* |
| R6a / R6b | `ROOF_COVER=thatch $SH $RS --cover=thatch --only=<ids/roofs_shallow_thatch.1/.2>` | roofs_shallow_thatch* |
| R7a / R7b | `$SH $RS --cover=log --only=<ids/roofs_shallow_log.1/.2>` | roofs_shallow_log* |
| S1 timber | style(timber); `$W --floors`; `$W --chimneys --nofx`; `$W --signs --nofx` | walls4_timber, gables, addons4_timber, floors4, chimneys4, signs4 |
| S2 log | style(log); `$W --stairs`; `$W --fort --only=$(python3 tools/blender/fort_ids.py town)` | ..., stairs4, fort4 (town half) |
| S3 fieldstone | style(fieldstone); `$W --flat --style=fieldstone`; `$W --fort --only=$(python3 tools/blender/fort_ids.py castle)` | ..., roofs_flat_fieldstone, fort4 (castle half) |
| S4 sandstone | style(sandstone); `$W --flat --style=sandstone` | ... |
| S5 adobe | style(adobe); `$W --flat --style=adobe`; `$W --stairs-l` | ..., stairs4_l |
| S6 castlestone | style(castlestone); `$W --flat --style=castlestone` | ... |

style(s) is four commands: `$W --style=s`; `$RS --style=s --only=$G` (steep gables); `$SH $RS --style=s --only=$GS`
(shallow gables); `$W --addons --style=s`. Each command prints a `saved <sheet>: ...` line when it is done.

## Outputs

`/mnt/project-files/idle-realm/kit4-168/<entry>/`: every `.png` and `.json` the entry wrote in
`assets/rendered/kit4/` (the sheets, their pages `_2`, and the `_glow` and `_shadow` files), plus `MANIFEST.txt`
(file list and sizes) and `saved_lines.txt`. R?a and R?b write the same sheet names with different pieces: the kit
helper joins the halves. S2 and S3 each write half of `fort4`: the kit helper merges those too.

## Checklist

Status: not started / in progress / done (files) / failed (what, where).

| Entry | Status | Notes |
|---|---|---|
| R1a | H1: done 18:42 UTC (65 pieces): roofs_steep.json roofs_steep.png roofs_steep_glow.json roofs_steep_glow.png roofs_steep_shadow.json roofs_steep_shadow.png | started 17:35 UTC, 65 pieces |
| R1b | H1: done 19:11 UTC: roofs_steep.json roofs_steep.png roofs_steep_glow.json roofs_steep_glow.png roofs_steep_shadow.json roofs_steep_shadow.png  | 64 pieces |
| R2a | H1: done 19:36 UTC: roofs_steep_clay.json roofs_steep_clay.png roofs_steep_clay_glow.json roofs_steep_clay_glow.png roofs_steep_clay_shadow.json roofs_steep_clay_shadow.png  | 65 |
| R2b | H1: done 20:07 UTC: roofs_steep_clay.json roofs_steep_clay.png roofs_steep_clay_glow.json roofs_steep_clay_glow.png roofs_steep_clay_shadow.json roofs_steep_clay_shadow.png  | 64 |
| R3a | H1: done 20:57 UTC: roofs_steep_thatch.json roofs_steep_thatch.png roofs_steep_thatch_glow.json roofs_steep_thatch_glow.png roofs_steep_thatch_shadow.json roofs_steep_thatch_shadow.png  | 65 |
| R3b | H3: done 20:42 UTC: roofs_steep_thatch.json roofs_steep_thatch.png roofs_steep_thatch_glow.json roofs_steep_thatch_glow.png roofs_steep_thatch_shadow.json roofs_steep_thatch_shadow.png  | 64 |
| R4a | H4: done 19:41 UTC: roofs_shallow.json roofs_shallow.png roofs_shallow_glow.json roofs_shallow_glow.png roofs_shallow_shadow.json roofs_shallow_shadow.png  | 88 |
| R4b | H4: done 20:15 UTC: roofs_shallow.json roofs_shallow.png roofs_shallow_glow.json roofs_shallow_glow.png roofs_shallow_shadow.json roofs_shallow_shadow.png  | 87 |
| R5a | H4: done 20:44 UTC: roofs_shallow_clay.json roofs_shallow_clay.png roofs_shallow_clay_glow.json roofs_shallow_clay_glow.png roofs_shallow_clay_shadow.json roofs_shallow_clay_shadow.png  | 88 |
| R5b | H5: done 19:49 UTC: roofs_shallow_clay.json roofs_shallow_clay.png roofs_shallow_clay_glow.json roofs_shallow_clay_glow.png roofs_shallow_clay_shadow.json roofs_shallow_clay_shadow.png  | 87 |
| R6a | H8: done 20:29 UTC: roofs_shallow_thatch.json roofs_shallow_thatch.png roofs_shallow_thatch_glow.json roofs_shallow_thatch_glow.png roofs_shallow_thatch_shadow.json roofs_shallow_thatch_shadow.png  | 88 |
| R6b | H11: done 20:38 UTC: roofs_shallow_thatch.json roofs_shallow_thatch.png roofs_shallow_thatch_glow.json roofs_shallow_thatch_glow.png roofs_shallow_thatch_shadow.json roofs_shallow_thatch_shadow.png  | 87 |
| R7a | H6: done 19:40 UTC: roofs_shallow_log.json roofs_shallow_log.png roofs_shallow_log_glow.json roofs_shallow_log_glow.png roofs_shallow_log_shadow.json roofs_shallow_log_shadow.png  | 88 |
| R7b | H6: done 20:17 UTC: roofs_shallow_log.json roofs_shallow_log.png roofs_shallow_log_glow.json roofs_shallow_log_glow.png roofs_shallow_log_shadow.json roofs_shallow_log_shadow.png  | 87 |
| S1 | H2: done 21:00 UTC: addons4_timber.json addons4_timber.png addons4_timber_shadow.json addons4_timber_shadow.png chimneys4.json chimneys4.png floors4.json floors4.png floors4_shadow.json floors4_shadow.png roofs_shallow_gables_timber.json roofs_shallow_gables_timber.png roofs_shallow_gables_timber_shadow.json roofs_shallow_gables_timber_shadow.png roofs_steep_gables_timber.json roofs_steep_gables_timber.png roofs_steep_gables_timber_shadow.json roofs_steep_gables_timber_shadow.png signs4.json signs4.png walls4_timber.json walls4_timber.png walls4_timber_glow.json walls4_timber_glow.png walls4_timber_shadow.json walls4_timber_shadow.png  | |
| S2 | H7: done 21:11 UTC: addons4_log.json addons4_log.png addons4_log_shadow.json addons4_log_shadow.png fort4.json fort4.png fort4_shadow.json fort4_shadow.png roofs_shallow_gables_log.json roofs_shallow_gables_log.png roofs_shallow_gables_log_shadow.json roofs_shallow_gables_log_shadow.png roofs_steep_gables_log.json roofs_steep_gables_log.png roofs_steep_gables_log_shadow.json roofs_steep_gables_log_shadow.png stairs4.json stairs4.png stairs4_shadow.json stairs4_shadow.png walls4_log.json walls4_log.png walls4_log_glow.json walls4_log_glow.png walls4_log_shadow.json walls4_log_shadow.png  | |
| S3 | H5: done 21:01 UTC: addons4_fieldstone.json addons4_fieldstone.png addons4_fieldstone_shadow.json addons4_fieldstone_shadow.png fort4.json fort4.png fort4_shadow.json fort4_shadow.png roofs_flat_fieldstone.json roofs_flat_fieldstone.png roofs_flat_fieldstone_shadow.json roofs_flat_fieldstone_shadow.png roofs_shallow_gables_fieldstone.json roofs_shallow_gables_fieldstone.png roofs_shallow_gables_fieldstone_shadow.json roofs_shallow_gables_fieldstone_shadow.png roofs_steep_gables_fieldstone.json roofs_steep_gables_fieldstone.png roofs_steep_gables_fieldstone_shadow.json roofs_steep_gables_fieldstone_shadow.png walls4_fieldstone.json walls4_fieldstone.png walls4_fieldstone_glow.json walls4_fieldstone_glow.png walls4_fieldstone_shadow.json walls4_fieldstone_shadow.png  | |
| S4 | H3: done 20:07 UTC: addons4_sandstone.json addons4_sandstone.png addons4_sandstone_shadow.json addons4_sandstone_shadow.png roofs_flat_sandstone.json roofs_flat_sandstone.png roofs_flat_sandstone_shadow.json roofs_flat_sandstone_shadow.png roofs_shallow_gables_sandstone.json roofs_shallow_gables_sandstone.png roofs_shallow_gables_sandstone_shadow.json roofs_shallow_gables_sandstone_shadow.png roofs_steep_gables_sandstone.json roofs_steep_gables_sandstone.png roofs_steep_gables_sandstone_shadow.json roofs_steep_gables_sandstone_shadow.png walls4_sandstone.json walls4_sandstone.png walls4_sandstone_glow.json walls4_sandstone_glow.png walls4_sandstone_shadow.json walls4_sandstone_shadow.png  | |
| S5 | H10: done 21:40 UTC: addons4_adobe.json addons4_adobe.png addons4_adobe_shadow.json addons4_adobe_shadow.png roofs_flat_adobe.json roofs_flat_adobe.png roofs_flat_adobe_shadow.json roofs_flat_adobe_shadow.png roofs_shallow_gables_adobe.json roofs_shallow_gables_adobe.png roofs_shallow_gables_adobe_shadow.json roofs_shallow_gables_adobe_shadow.png roofs_steep_gables_adobe.json roofs_steep_gables_adobe.png roofs_steep_gables_adobe_shadow.json roofs_steep_gables_adobe_shadow.png stairs4_l.json stairs4_l.png stairs4_l_shadow.json stairs4_l_shadow.png walls4_adobe.json walls4_adobe.png walls4_adobe_glow.json walls4_adobe_glow.png walls4_adobe_shadow.json walls4_adobe_shadow.png  | |
| S6 | H9: done 20:42 UTC: addons4_castlestone.json addons4_castlestone.png addons4_castlestone_shadow.json addons4_castlestone_shadow.png roofs_flat_castlestone.json roofs_flat_castlestone.png roofs_flat_castlestone_shadow.json roofs_flat_castlestone_shadow.png roofs_shallow_gables_castlestone.json roofs_shallow_gables_castlestone.png roofs_shallow_gables_castlestone_shadow.json roofs_shallow_gables_castlestone_shadow.png roofs_steep_gables_castlestone.json roofs_steep_gables_castlestone.png roofs_steep_gables_castlestone_shadow.json roofs_steep_gables_castlestone_shadow.png walls4_castlestone.json walls4_castlestone.png walls4_castlestone_glow.json walls4_castlestone_glow.png walls4_castlestone_shadow.json walls4_castlestone_shadow.png  | |

## Failures and workarounds

- **Out of memory on the dormers (2026-12-20, R1a).** The container's limit is about 14 GB (a process is killed at
  ~13.96 GB resident; kernel log: `Memory cgroup out of memory: Killed process ... python`). Measured alone, one piece
  per fresh process: `dormer_x` peaks at **12.9 GB** (107 s), `dormer2_x` at 10.5 GB, `hip_eave` at 3.8 GB. In a
  longer process the memory left over from earlier pieces pushed the dormers over the limit: R1a was killed four times
  (whole sheet twice, then a 10-piece batch twice), always on reaching a dormer. Swap could not be added in this
  container. **Workaround (in the runner since 18:14 UTC):** a roof command (`kit4_roofset.py ... --only=...`) runs as
  steps, each a fresh process: every `dormer*` id alone first, then the rest `B=10` ids at a time; step 1 writes the
  sheet, every later step adds `--merge` (the roofset's own option: it loads the sheet already in
  `assets/rendered/kit4/` and adds the new pieces), so the final sheet is the same as one run's. If a batch still fails
  twice, the runner tries its pieces one process each; a piece that fails twice alone is skipped and listed in
  `<entry>/SKIPPED` (the entry is marked "done with pieces SKIPPED"), for the kit helper to fix (it would need less
  memory per piece, for example a machine with more RAM or a leaner voxeliser). Steps are marked
  `<entry>/.cmdN.K.done`; outputs are copied after every step. Wall commands (`kit4_walls.py`) still run whole.
- **R3a (steep thatch), 2026-12-20 20:35 UTC:** the batch holding `rx_*`/`ry_*` thatch pieces ran out of memory twice;
  the runner's fallback rendered those 10 pieces one process each, all fine. R3a finished with all 65 pieces, none
  skipped. Thatch batches are heavier than slate or clay; `B=5` would avoid the two wasted tries.

- **floors4 with one piece (S1, found 2026-12-20 21:15 UTC by the kit thread):** `kit4_floor3d` needs `scipy`, which the
  setup did not install, so four of the five floors failed (`PIECE ERROR ...: No module named 'scipy'`) and only
  `floor_planks` was saved. The kit thread re-rendered all five at 1/168 with scipy:
  `/mnt/project-files/idle-realm/kit4-168/floors_fixed/` (floors4 + floors4_shadow, 5 pieces). Use that folder's
  floors4 in place of S1's. Setup above now installs scipy.

## After the renders

The kit helper (thread "Upgrade Idle Realm building kit") takes the 20 folders, joins the roof halves and the two fort4
halves, installs them into `assets/rendered/kit4/`, writes their import settings
(`python tools/blender/kit_imports.py --v4`), checks them in game, runs the tests (`--only="kit v4"` and the check),
and pushes to the kit branch `claude/project-thread-nrt20q`. Nothing goes to `main`. The render helper only renders and
copies; when everything is done it reports to the project's main chat.

## Plants and fields (added 2026-12-20 by the farm plants thread)

Owner, 2026-12-20: the plant and field models are approved ("app approved") and go into the game "same 1/168 voxel
standard", done by this kit render helper AFTER the 20 kit entries above, tracked here. None of the 1/168 plant sheets
exist yet: nothing below has been rendered at 1/168.

**Source.** Branch `claude/project-thread-2e40ch` (based on the kit branch at 9876bf0), approved state at commit
**1ef7f09**. Get the farm files without leaving the kit commit:
`git fetch origin claude/project-thread-2e40ch && git checkout 1ef7f09 -- tools/blender/farm_geo.py tools/blender/farm_hd.py tools/blender/farm_hd_render.py tools/blender/farm_plants.py tools/blender/farm_plants_render.py tools/blender/farm_plants_board.py tools/blender/farm_board.py`
(new files only; the kit files are untouched by that branch).

- `farm_plants.py`: every plant. `Plant(name, stage, facing).build(context=False)` gives the plant alone as a
  `farm_geo.Batches` (numpy meshes per material, vertex colour attribute "Col" in LINEAR RGB); `Plant.FR` holds the
  fruit of a split plant (see below). `context=True` adds the preview ground; the fields are `Plant("field")` /
  `Plant("desert_field")` with `context=True`. Names and footprints: `PLANTS`; split plants: `SPLIT`.
- `farm_hd.py`: the shared builders (grains, tomato, potato, cotton, trees, hops, vine), `farm_geo.py` the mesh
  helpers. Approved smooth (non-voxel) previews, the look to match: `/mnt/project-files/idle-realm/farm-preview-hd/round4/`
  (6 boards). Re-render them: `~/bpyenv/bin/python tools/blender/farm_plants_render.py -- build/farm/r4 --samples=32 --ss=4`
  then `~/bpyenv/bin/python tools/blender/farm_plants_board.py build/farm/r4 <out dir>`.

**The approved list and views** (one sprite per view):

| Group | Plants | Views |
|---|---|---|
| Fields (ground tiles) | tilled field, desert field | one tile each, the pattern repeats per whole cell (fields go to 100 x 100) |
| Shared young model | `young`: every grass and crop's young stage | 1 direction, 1 tile |
| Shared sapling | `sapling`: apple and peach | 2 directions, 2 x 2 tiles |
| Grasses | wheat, barley, flax, jute, hops | maturing, mature; 1 direction; 1 tile |
| Crops | tomatoes, potatoes, cotton, onions, garlic, grapes | maturing, mature; 1 direction; 1 tile |
| Fruiting plants | apple, peach, banana (banana has its own sapling: `Plant("banana", "young")`, a pup) | grown no fruit, fruit sprite, (grown + fruit for previews); 2 directions (`facing` 0, 1); 2 x 2 tiles; no ground in the model |
| Wild (mature only) | wild berries, nightshade, chanterelle, morel, desert truffle (the chanterelle recoloured), ginseng, silk cocoon, cattail root, skunk cabbage, aloe, blood moss | 1 direction, 1 tile |

Dropped by the owner: mulberry, date palm, prickly pear (the owner has models for the last two), sage (now nightshade).

**Fruit as its own sprite** (`SPLIT`: tomatoes, cotton, hops, grapes, apple, peach, banana): maturing and mature are
ONE plant model; the mature stage is that plant plus a fruit sprite drawn over it on the same anchor. Render the plant
from `Plant(...).build(context=False)` and the fruit from `Plant.FR` with the plant present as a holdout (so only the
fruit the plant leaves in view is drawn); `farm_hd_render.render(..., fruit=...)` does this for the smooth renders. Potatoes,
onions and garlic are not split: their maturing and mature are separate models (potato mature = same shape, yellowed).

**Voxelising at 1/168 (to write).** No plant voxeliser exists yet. The plan: a script `tools/blender/farm_vox168.py`
that, per view, samples every triangle of the Batches (and of `Plant.FR`) into surface points every `P.GV / 2.5` with the
face's "Col" colour, exactly as `kit4_walls.sign_part` does for signs, wraps them as a part with
`.points = [(pts, rgb_linear)]`, voxelises with `kit4_voxel.to_field(own, ctx, own_rects)` (own rect = the plant's
footprint, 1 x 1 or 2 x 2 cells at the origin), and renders through the kit path (`kit3_render`: the same camera, sun,
`KR.win_of`, `KR.trim`, PNG + JSON with the anchor, art scale 2.0) into a sheet `assets/rendered/plants4/<sheet>.png`
with a `.json` index like the kit's. Thin parts (leaf blades, awns, grass) are one voxel thick at 1/168: check they do not
break up; thicken a part (sample both faces offset by GV/2) where they do. The fruit sprite: voxelise the plant as context
(label 2, unseen, casting shadows) and the fruit as the piece. Commands once written (suggested form):

    K4_VOXEL=1 ~/bpyenv/bin/python tools/blender/farm_vox168.py -- assets/rendered/plants4 --sheet=crops   # young, grasses, crops
    K4_VOXEL=1 ~/bpyenv/bin/python tools/blender/farm_vox168.py -- assets/rendered/plants4 --sheet=trees   # sapling, apple, peach, banana (2 facings)
    K4_VOXEL=1 ~/bpyenv/bin/python tools/blender/farm_vox168.py -- assets/rendered/plants4 --sheet=wild    # the 11 wild plants
    K4_VOXEL=1 ~/bpyenv/bin/python tools/blender/farm_vox168.py -- assets/rendered/plants4 --sheet=fields  # the two field tiles

Then `python tools/blender/kit_imports.py` (lossy WebP import settings), sheets <= 4096 px (test "tile sheets"), credits
not needed (all original). Nothing goes into the game before Garrett approves the voxel previews (P2b). Wiring into the game (which tile shows which stage) is the owner's farm work, not this step:
ask the owner before installing more than the sheets.

**Plants are claimed by H1 (Garrett, 2026-12-20 21:05 UTC: an idle helper starts the plants now): other helpers leave every P row alone.** H1 stops at P2b until Garrett approves.

**Final plant sheets: how to render one (any helper; added 2026-12-20 21:35 UTC).** Claims work like the kit
entries: `mkdir plants/claims/<row>` (fails if it exists), write `H<n> <UTC time>` to `plants/claims/<row>/owner`, read
it back after 20 s, skip the row if another name is there. Setup: `bash fastsetup/setup.sh` (repo at f9405f0, bpy,
numpy, scipy), then in the repo:

    git fetch origin claude/project-thread-2e40ch
    git checkout 1ef7f09 -- tools/blender/farm_geo.py tools/blender/farm_hd.py tools/blender/farm_hd_render.py tools/blender/farm_plants.py tools/blender/farm_plants_render.py tools/blender/farm_plants_board.py tools/blender/farm_board.py
    cp /mnt/project-files/idle-realm/kit4-168/plants/code/farm_plants.py /mnt/project-files/idle-realm/kit4-168/plants/code/farm_vox168.py tools/blender/

(`plants/code/farm_plants.py` is 1ef7f09's with the one approved change, the banana trunk `H = 1.55 + 1.33`;
`farm_vox168.py` is the plant voxeliser.) One sheet per command, about 2 to 4 minutes each, memory under 3 GB:

    K4_VOXEL=1 ~/bpyenv/bin/python tools/blender/farm_vox168.py -- build/plants4 --sheet=<crops|trees|wild|fields>

It prints `saved <sheet>: ...`; copy `build/plants4/<sheet>*.png` and `.json` (the sheet, its pages, `<sheet>_shadow`)
to `/mnt/project-files/idle-realm/kit4-168/plants/sheets/`, read them back, and set the row's status. Rows: P3 crops,
P4 trees, P5 wild, P6 fields.

Plant renders: claimable

**Checklist** (rows P1 ... P8; status: not started / in progress / done / failed):

| Step | Status | Notes |
|---|---|---|
| P1 write farm_vox168.py (surface points -> kit4_voxel -> kit3_render) | done 21:30 UTC (H1): a copy is in `plants/farm_vox168.py` (not committed; put it in `tools/blender/`). Tested on wheat and tomatoes: about 20 s a view, memory small | test on one plant first |
| P2 compare one voxel view per group with the approved smooth boards; show the owner | H1: wheat and tomatoes compared with round 4: same shapes and colours, thin parts hold together; rest shown at P2b | wheat, tomato + fruit, apple f0, chanterelle |
| P2b APPROVAL GATE (Garrett, 2026-12-20: "I also want to see voxelized versions of each plant before installing"): save preview boards of EVERY plant, each stage, both directions for the fruit trees, fruit sprites shown, to `/mnt/project-files/idle-realm/kit4-168/plants/previews/`, report them to the main chat, and STOP until Garrett says OK. Nothing is installed (no sheet into `assets/`, no import settings) before his OK | H1, 21:45 UTC: boards saved, WAITING for Garrett's OK. 6 boards in `plants/previews/` (every plant, each stage, both facings for the trees, fruit sprites apart and combined); the 62 voxel views (PNG + JSON, art scale, zoom 1) in `plants/renders/`, made by `K4_VOXEL=1 ~/bpyenv/bin/python tools/blender/farm_vox168.py -- <dir>` (about 10 min for all) and `python3 tools/blender/farm_plants_board.py <dir> <boards>`. Plants are drawn alone (no ground under them) and without their shadow sprites (fx off for the previews). Garrett, 21:25 UTC: "I would like the banana trees 60% taller, keep banana fruit the same": done 21:35 UTC in `tools/blender/farm_plants.py` `banana()`, trunk `H = 1.55 + 1.33` (plant 2.21 -> 3.54 high; the bunch the same size, hung 1.33 higher; the pup unchanged). This one-line change is local and must also go into the farm branch (`claude/project-thread-2e40ch`) before the final sheets. Board 4 and the banana renders re-made; APPROVED by Garrett 21:27 UTC ("Approved, install them") | |
| P3 render sheet crops (young + 5 grasses + 6 crops, fruit sprites apart) | done 21:40 UTC (H1): 23 pieces, 19 shadows | |
| P4 render sheet trees (sapling, banana pup, apple, peach, banana; 2 facings; fruit sprites) | done 21:55 UTC (H1): 16 pieces, 10 shadows | |
| P5 render sheet wild (11 plants) | done 21:57 UTC (H1): 11 pieces, 11 shadows | |
| P6 render sheet fields (tilled, desert; check the tile repeats seamlessly) | done 21:45 UTC (H1): one-cell tiles, checked in a 4 x 4 layout: no seams | |
| P7 import settings, texture size check, `tools/check.ps1` (or check.sh) | for the kit helper: see "P7: what to install" below | |
| P8 report to the main chat with a board | not started | |

**P7: what to install (for the kit helper; Garrett approved the voxel previews 2026-12-20 21:27 UTC, "Approved, install
them", with the banana 60% taller).** All four final sheets are rendered (H1, 2026-12-20 21:57 UTC) and sit in
`/mnt/project-files/idle-realm/kit4-168/plants/sheets/`: `crops`, `trees`, `wild`, `fields`, each `.png` + `.json`, and
`crops_shadow`, `trees_shadow`, `wild_shadow` (the fields have no shadow). Largest sheet 2048 x 478, all one page.

1. **Code into the kit branch:** `tools/blender/farm_geo.py farm_hd.py farm_hd_render.py farm_plants_render.py
   farm_plants_board.py farm_board.py` from commit 1ef7f09 of `claude/project-thread-2e40ch`; then
   `plants/code/farm_plants.py` (1ef7f09's plus the approved banana change: in `banana()`, `H = 1.55` becomes
   `H = 1.55 + 1.33`, plant 2.21 -> 3.54 high, fruit unchanged) and `plants/code/farm_vox168.py` (the voxeliser) into
   `tools/blender/`. The banana change must also reach the farm branch's own `farm_plants.py`.
2. **Sheets:** copy `plants/sheets/*` into `assets/rendered/plants4/` (the folder named in the plan above).
3. **Import settings:** `kit_imports.py` has no flag for that folder yet: add `--plants4` (`KIT_DIR = "plants4"`), run
   `python tools/blender/kit_imports.py --plants4`, then Godot `--import`.
4. **Checks:** texture sizes (test "tile sheets"), `tools/check.sh` (affected). Add `assets/rendered/plants4/` to
   CLAUDE.md's art notes with the re-make command: `K4_VOXEL=1 python tools/blender/farm_vox168.py --
   assets/rendered/plants4 --sheet=<crops|trees|wild|fields>`.
5. **Sheet contents** (piece ids, meta `kind`, `name`, `stage`, `facing`, `cells`, `shadow`): crops = `young`,
   `<grass/crop>_maturing` and `_mature` (wheat, barley, flax, jute, potatoes, onions, garlic), `<name>_plant` and
   `<name>_fruit` for hops, tomatoes, cotton, grapes (the fruit sprite drawn over the plant, each at its own anchor;
   the plant's meta `fruit` names its sprite, the sprite's meta `of` names the plant; maturing = the plant alone,
   mature = plant + fruit); trees = `sapling_f0/_f1`, `banana_pup_f0/_f1`, `<apple|peach|banana>_plant_f0/_f1` and
   `_fruit_f0/_f1` (2 x 2 cells); wild = one id per wild plant; fields = `field`, `desert_field`, one-cell ground tiles
   that repeat seamlessly (checked in a 4 x 4 layout). Shadow sprites `<id>_ground` in `<sheet>_shadow` (multiply).
6. **Not part of this step:** wiring the sprites into the game (which tile shows which stage, farm logic) is the
   owner's farm work; ask Garrett before doing more than installing the sheets.

## Fast setup (2026-12-20)

Fast setup now exists: `fastsetup/setup.sh` and `fastsetup/bpyenv.tgz` in this folder set up a new helper in one
command (see "Parallel helpers", step 1). To refresh the venv copy after a change: `cd ~ && tar -I 'gzip -1' -cf
/tmp/bpyenv.tgz --exclude=__pycache__ --exclude=bpyenv/lib64 --exclude=bpyenv/bin/python --exclude=bpyenv/bin/python3
--exclude=bpyenv/bin/python3.13 bpyenv`, copy it there and write its sha256 to `bpyenv.tgz.sha256` (the archive holds no
symlinks: setup.sh makes the interpreter links).

## PAUSED 2026-12-20 22:02 UTC (Garrett: "Pause") — plants and farming install (P7/P8)

Kit: all 42 sheets at 1/168 installed, committed and pushed (188dffd on claude/project-thread-nrt20q). Nothing on main.

Plants and farming: written but NOT committed, NOT yet parse-checked (working tree of /home/user/idle_realm):
- New: data/farming.json, scripts/economy/farming.gd (Farming), scripts/world/plant_art.gd (PlantArt), scripts/world/farm_view.gd (FarmView),
  assets/rendered/plants4/* (+ .import, set by `python3 tools/blender/kit_imports.py --plants4`, godot --import done), tools/blender/farm_*.py.
- Changed: data/items.json (crops, produce, seeds, sickle), data/gear.json (sickle), data/skills.json (Foraging name, Farming skill),
  scripts/hero/brain.gd (Act.FARM, "Farm", _add_farming, seed town-run pull), scripts/hero/hero.gd (farm var, _farm_work, sickle held,
  "farming" priority 25), scripts/hero/orders.gd (farming career fit, available with land), scripts/ui/hud.gd (Farming slider, career open),
  scripts/core/archetypes.gd, scripts/economy/economy.gd (general_store stop + Farming.shop_visit, seeds kept/not sold),
  scripts/core/save_game.gd ("farm" key), scripts/world/world_map.gd (farm_changed), scripts/main.gd, tools/blender/kit_imports.py (--plants4).
Next steps, in order:
1. Parse check: `/home/user/godot --headless --path . --script res://tests/run_tests.gd -- --only=foraging` (fix any script errors).
2. Write tests/test_farming.gd (data; plant/grow/harvest with Farming.now_override; 2x2 trees don't overlap; General Store buys sickle+seeds;
   seeds kept when banking; save/restore) and add _run lines in tests/run_tests.gd next to the land tests.
3. Stage-1 reply to Garrett (seed prices and drop chances are in data/farming.json).
4. Foraging rewrite to the 12 plants of the plan (data/foraging.json, ForageView sprites from plants4/wild, prickly pear = flora:prickly_pear_b,
   cave plants ginseng/silk_cocoon/blood_moss, blood moss fibre roll); update tests/test_foraging.gd and run_tests.gd references.
5. Full check (`GODOT=/home/user/godot JOBS=3 TIMEOUT=4800 bash tools/check.sh`), screenshots, then merge to origin main only if all good.

## For the next agent (2026-12-20 22:05 UTC)

Branch: `claude/farming-plants-handover` (from `claude/project-thread-nrt20q`, which holds the kit install, 188dffd). Main is untouched.
The owner's plan for farming and foraging: `docs/plans/gathering-crafting-system-v8.md` (sections Foraging, Farming, roll tables).
Owner decisions: prickly pear and date palm use placeholder art from existing assets (`assets/rendered/desert_flora` frames);
ignore irrigated oasis and orchard plots; fruit trees go anywhere on the hero's land, 2x2 cells each; seeds come from the
General Store and from random drops when harvesting (rates and prices in `data/farming.json`, owner may tune).
Merge to origin main only once the full check passes (apart from the 3 known failures on main: village farmhouses, baker oven,
startup extra city), the game starts cleanly and in-game screenshots look right.

Tested: the kit sheets (kit v4 / tile sheet tests passed, kit4_city shows no missing pieces); plants4 sheets import.
Untested: all farming code (not even parse-checked) and nothing of foraging is started. Steps 1-5 of the PAUSED section above remain.

## Resumed 2026-12-20 (same thread, branch claude/farming-plants-handover)

- Farming tested: tests/test_farming.gd (6 tests, all pass); trees use the f0/f1 shape variants (PlantArt picks by cell);
  `--house=log_cabin --farm=1|trees|desert` for pictures.
- Foraging done: data/foraging.json holds the plan's 12 plants (biome "cave" = dungeon floors, made levels only);
  Blood Moss fibre rolls (`fibre`), voxel sprites + ground shadows (kit shadow shader) in ForageView/FarmView;
  prickly pear and date palm use desert flora frames at full size. `--forage=<id>` for pictures. Tests updated.
- Known failing on main and here: village farmhouses (settlement layout test), baker oven, startup extra city.
- Next: full check (`GODOT=/home/user/godot JOBS=3 TIMEOUT=4800 bash tools/check.sh`), pictures, merge to origin/main.
- Full check 2026-12-20: all 378 tests ran (77 rerun in one process after an out-of-memory kill); failures only the known
  three (village farmhouses, baker oven, startup extra city); the add-on test no longer asks for a forge lean-to (owner
  removed it). Boots cleanly. Merged to origin/main (fast-forward).
