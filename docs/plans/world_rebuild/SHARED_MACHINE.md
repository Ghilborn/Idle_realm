# Several helpers on one cloud machine

Read this after `HELPER.md`; it holds where the two differ. Every command and time below was run on 2026-12-26 (four cores, no graphics card, one helper alone). With others at work expect up to double.

## The folder
- Yours is `/home/user/trees/<name>`, a git worktree. Skip `HELPER.md` "Start": nothing to clone, fetch or install. All kinds of files are there. `~/w3cloud` holds Godot, and Python with Blender 5.3.1, numpy, scipy and Pillow (`~/w3cloud/venv/bin/python`).
- Use absolute paths: each shell call starts in another folder. `cd /home/user/trees/<name> && ...`
- `w3` works on the folder you stand in and keeps its own saves and settings (`build/xdg`).
- First thing: `export PYTHONDONTWRITEBYTECODE=1` (else a tracked `tools/blender/__pycache__` file changes) and `eval "$(w3 env)"` for the tools that want `$GODOT` and `$BLENDER`.
- `git status --short` before `w3 push`. After a trial: `git checkout -q -- assets data project.godot tools/blender`.
- Another task's temporary files may lie in `/tmp`: use `/tmp/<your task>/`. `/tmp/kit` and `/tmp/crowd` are the tools' defaults (`OUT=`, `TMPDIR=` change them).

- `w3 test` may end with "exit -6 ... CHECK FAILED" although every test passed: Godot stumbles while closing. Go by the line "N passed, 0 failed" and say so.

## Rules of the round (coordinator)
- **No work past version 5 of any piece without the owner's feedback or approval** (the hard rule in `HELPER.md`): number the versions, a piece started again keeps its count, stop at v5 at the latest and show it.
- Before you begin, look whether the thing was already started: `git log --all --oneline -i --grep=WORD`, `handover/parked/`, `w3 show TASK`. The handover is not complete. Say in your report what you reused.
- One task, one sample. Look at it close up beside the owner's own models before you hand it over, and give an honest score out of 10 against a finished $100 game. At most two rounds of polish. No films.
- You don't talk to the owner and you don't start helpers. A question for him goes into your report.
- Push only with `w3 push` (branch `world3d`), and only what the brief lets you push. The repository is public: no names, addresses or personal paths.
- Run the tests of what you changed, not the whole suite. Say plainly what you didn't test.
- Buildings and their rooms belong to the building agent on the owner's PC: leave them alone. Their final light may be baked by any helper who claims a task of stage 6: `BAKING.md`, one bake at a time on a machine.
- Pictures for the owner: 1080x1920, saved in `/mnt/project-files/world3d/review/<task>/`.

## Long jobs
`heavy CMD` lets one heavy job run at a time (bakes, tests, pictures: each takes all cores). Start in the background, wait with ONE call (tool timeout 600000):
```bash
(time heavy bash /tmp/S2-xx/job.sh) >/tmp/S2-xx/job.log 2>&1 & waitfor $! /tmp/S2-xx/job.log 20
```
`waitfor PID LOG [LINES]` waits 9.5 minutes at most and says FINISHED or STILL RUNNING; then call it again. Put many steps into one job script. No polling, no reports in between, and don't end your turn while a job runs.

## Times
| What | Command | Time |
|---|---|---|
| First import in a new worktree | `w3 import` | 4 min, once |
| Import after new or changed files | `w3 import` (only takes what changed; nothing quicker is needed), then `git checkout -q -- project.godot` | 10 s |
| Tests by words | `w3 test houses` (5), `w3 test trees` (8) | 33 s, 49 s |
| House gate | `python3 tools/world3d/check_house.py house --seeds=7,9` (seven worlds: 82 s); sheet in `build/world3d/houses/` | 30 to 80 s |
| Kit pieces: model, bake, import | `bash tools/world3d/kit/make.sh --only=sandstone_window` | 13 s for 3 |
| Then always | `w3 godot --headless --script res://tools/world3d/kit_numbers.gd` (houses are melted from `numbers.res`, not from the glb) | 7 s |
| A tree / all bushes | `~/w3cloud/venv/bin/python tools/world3d/pieces/trees_town.py -- --only=tr_oak_a` / `.../bushes_town.py` | 21 s / 1 s |
| A townsperson | `bash tools/world3d/crowd.sh -j 1 m_farmer` (log in `/tmp/crowd`), then import | 80 s |

- `--only` takes the beginning of a name. A tree's leaves: `leaves_town.py` first, then `trees_town.py`. Bushes and flower beds are only in `bushes_town.py`; an unknown name in `trees_town.py` prints nothing and is no error.
- Rebuilding an unchanged tree or person gives the same bytes. Kit bakes differ a little each time: commit only the pieces you meant to change.
- `w3 blender X.py -- ARGS` takes a script only. With a .blend: `"$BLENDER" -b FILE.blend --python X.py -- ARGS`.
- `w3 test trees` also runs "open cities: planting blocks islands and trees". It FAILED here on an unchanged tree ("a prop stands on an island"), so it isn't yours; compare before you blame your work.
- Lines like "Unicode parsing error ... NUL" and "ObjectDB instances were leaked" mean nothing.

## Pictures (look at every one yourself)
1. **The running game**, with triangles and draws. 1080x1920 at Medium: 70 to 110 s, each further hour or place about 40 s; `SIZE=720x1280`: 60 s for the first.
```bash
bash tools/world3d/shot_game.sh /tmp/x/a.png --seed=1 --cell=-511,146 --hour=14,22      # a_h14.png, a_h22.png
bash tools/world3d/shot_game.sh /tmp/x/a.png --cell=-511,146/-222,252                    # a_c1.png, a_c2.png: log village, thick grove
bash tools/world3d/shot_game.sh /tmp/x/a.png --start=sid45 --outside=corner --hole=0 --sharp=1    # a house of the home city from its corner
```
   Options stand at the top of the script. The numbers to hold: **180,000 triangles, 120 draws at Medium** (`--step=2`, the default), HUD off, default zoom, day AND night, 1080x1920. The HUD adds about 65 draws. The log village has 107,000 and 70; the grove 192,000 to 198,000 and 74 to 81, over the limit today. Always compare with a picture of the same place before your change.
   - The hero opens a hole in houses and crowns before him: for a picture of a house use `--hole=0`, or `--hero=0`.
   - `--sharp=1` for pictures to show; Medium itself draws at 0.8 of the size. If the log stops after "everything stands", `--sharp=1` hangs (seen from 27 December on, after the machine was started again): leave it out. "NOT READY" in the SHOT line: raise `LIMIT`.
   - Don't use the game's own `--shot=`: on this slow machine the quality watch lowers the picture's scale after 20 s.
2. **Kit houses alone**, whole or in rows: `SIZE=1080x1920 OUT=/tmp/x bash tools/world3d/kit/sheet.sh house:sandstone/house:14 models:sandstone_window:12` (40 s for one, 90 s for three). Needs a planned world once per folder: `w3 godot --headless --script res://tools/world3d/kit/ids.gd -- --seed=1` (25 s). More kinds of shots: top of `sheet.gd`.
3. **Trees and bushes alone** (40 s): `xvfb-run -a -s "-screen 0 2048x2048x24" "$GODOT" --path . --audio-driver Dummy --resolution 1080x1620 res://tools/world3d/pieces/trees_look.tscn -- --shot=/tmp/x/t --looks=day,night --view=one --only=Hedge` (`--view=sixty` prints the cost).
4. **The approved tavern** to hold beside your work: `w3 shot a --set=tavern_hearth --open=1 --hour=22` gives `/tmp/a.png`, 720x1280 (28 s).
5. **Side by side with labels**, 1080x1920, under a second: `~/w3cloud/venv/bin/python tools/world3d/strip.py out.jpg "Before=a.png" "After=b.png@0.2,0.3,0.7,0.6" --cols=2 --title="..."` (@: only that part of the picture).

Blocky look: add `--voxel=0.0625` to any of them (kit sheet: a third part, `house:log/house:14:0.0625`).

## What to read, by area
**Hedges, S2-29** (finished and approved on 27 December; kept as an example)**.** Read `handover/parked/hedges/README.md`, then its `hedges_town.py` and `hedges_3d.gd` (short); of `trees_look.gd` only `_close`. Skip the rest of `trees_town.py` and `leaf.gdshader`.
- Start: `tar xzf docs/plans/world_rebuild/handover/parked/hedges/new_files.tgz && git apply docs/plans/world_rebuild/handover/parked/hedges/tracked.patch` (applies cleanly), then `w3 import`. Leave out `show_in_game_probe.*` (only for pictures, never pushed).
- `hedges_town.py`: `solid` (shape), `skin` (twigs), `hedge` (one piece, two levels) with the maker of `trees_town.py`, writes four `tr_bush_hedge*` pieces and `hedges_town.json`. `Hedges3D.plan(cells)` gives each cell a straight, corner or end piece; gate gaps come from `Fences3D`.
- Open: nothing in the game asks for a hedge. `SettlementLayout.fence` holds `{cells, style: "fence"|"hedge"}` for towns, but no 3D layer reads it. Fences go this way: `Fences3D.plan` puts rows into an item's `data.pieces`, and `piece_layer.gd` draws them (line 264; callers: `land.gd`, `pois.gd`).

**Kit houses, sandstone sample, S2-39.** Read `old_pieces.py` from `make` to its end, `log_house.py` (its top, `own`, `emit`, `footing`, `window`) and the notes of `w3 show S2-39`. Skip `tavern_kit.py`, `plan.gd`, `insides.py`; of `houses.py` read only the top, `write_kit` and `main`; of `kit_house.gd` only `of_logs`, `lived_in` and `corner_of`.
- The way of a piece: `houses.py` makes the list and kit.json, `old_pieces.dress()` replaces every piece whose style is in `STYLES` (timber, fieldstone, log), `_make()` sends each to a maker by style, `bake_piece.py` bakes, `KitHouse` melts them into one house. `stand.gd` places pieces for `sheet.sh` only.
- **The pattern is the log house**: its own file of makers (`log_house.py`), its own sculpted faces (`sculpt/log_faces.py` with `clay.py` to `kit_log_*.png`, listed under `own` in kit.json), called from `old_pieces.py` where it says `style == 'log'`. Fieldstone is the lighter way: only branches in `old_pieces.py` (`stony(style)`, `laid`, `quoins`, `straw`).
- `bash tools/world3d/kit/make.sh --style=sandstone --only=sandstone_` switches the new look on for one style (tried with one wall, 16 s; `--only` also takes several names with commas). It rewrites the whole style's rows in kit.json, so bake the whole style before you judge a house, and clay roofs (their names begin with `clay`) with it. Add the style to `STYLES` once it is approved.
- `old_house.py` only makes one whole house from the old kit's shapes, to judge proportions: `w3 blender tools/world3d/kit/old_house.py -- --plain --house=sandstone/1-45` (67 s, 66,000 triangles, a .blend in `build/world3d/kit`, not a kit piece).
- Today's sandstone to beat: seed 1, `--start=sid45 --outside=corner`, and `house:sandstone/house:14`.

**Townsfolk, S2-13.** Closed: the bodies of all 43 looks are in (`b601f7e7`) and approved; the owner dropped all further work on them.
