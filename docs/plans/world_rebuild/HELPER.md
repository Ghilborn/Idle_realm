# One task in the cloud: all you need

**Your task is called S6-something, or you were told to bake buildings: read `BAKING.md` in place of this page.**

You do one task of the world rebuild and hand it over. Read this page and your task. Nothing else, unless the task names it.

**The project.** Idle Realm is an idle game for the phone, made in Godot 4.7.2. Its world is being rebuilt from flat pictures into real 3D with light worked out beforehand. The game's rules, saves and heroes stay. The new view lives in `scripts/world3d/`, its art tools in `tools/world3d/`, its art in `assets/world3d/`.

**What the owner has decided** (do not ask again, do not work round it)
- One bright warm light per picture, cool darkness round it, painterly and realistic; it must run on a phone.
- Town buildings are finished sets, all approved by the owner and lit beforehand: change no shape, furniture, colour or lamp of them without the owner's word. The 3D kit builds only where no set fits, and the desert's clay and sandstone houses.
- Outdoors looks like the previous building kit (kit v3, `tools/blender/kit3_*.py`, `docs/art/building_kit_v3.md`), now as real geometry: stones, slates and boards modelled, no painted joints. One paving only: the existing game's. Tree leaves can be seen one by one.
- **Samples first** (`w3 guide 6.6`): make one, look at it at phone size beside the tavern, and it goes to the owner. Nothing spreads before the owner's yes.
- Every new thing must look right smooth and blocky (`--voxel=0.0625`): a slider in the settings chooses.
- The owner's own models come first (`MODELS.md` lists them), scripts second. The old pictures are for comparing, never used as art.
- Only the branch `world3d` is pushed, never `main`, never by force. No pull requests.
- The repository is public: no names, mail addresses or paths of people in files or commits.
- New art goes on GitHub only after the owner's yes to its picture. A refused piece is never used again.
- **No polling while something renders, bakes, imports or tests** (owner, 2026-12-30: "have them set zero token timers at 15 minute intervals for normal rendering and 30 minute for batch rendering"): start it in the background with a file that says it is done, wait silently 15 minutes (a batch: 30), look once. Print summaries, never whole logs.

**Hard rule of the owner (2026-12-27): "no work past v5 without getting my feedback or approval".**
- Number the versions of every piece from v1: each time you remake or change its look and judge it again, that is a new version. The number stands in your board note, in the picture's file name and in your report.
- A piece that is started again, or taken over from somebody else, keeps its count.
- Stop at v5 at the latest and show what you have, with its honest score. Go on only after the owner's feedback or yes. A yes is still needed before anything spreads, however early the version.

## Start

The repository has to be attached to your session with write access: `Ghilborn/Idle_realm`. Your task is a name like S2-07; its kind stands in its line `fetch:`.

```bash
git clone -q --depth 1 --filter=blob:none --sparse -b world3d https://github.com/Ghilborn/idle_realm realm && cd realm
git sparse-checkout set docs/plans/world_rebuild tools/world3d
tools/world3d/cloud/setup.sh KIND            # and paths, if the task's fetch line has some
w3 claim S2-07 --as NAME                     # prints the whole task; REFUSED means somebody has it: stop and say so
```

| Kind | What you get | Download | Ready after |
|---|---|---|---|
| `plan` | plan and tools | 7 MB | 1 s |
| `code` | scripts, data, tests, new 3D art, Godot | 190 MB | 20 s |
| `map` | and the old ground, props, effects | 225 MB | 30 s |
| `art` | code, the lab's people, Blender, picture taking | 720 MB, of it 430 for Blender | 75 s |
| `people` | code, all outfits, picture taking | 640 MB | 4.5 min |
| `game` | everything the game runs with | 1.5 GB and 78 MB for Godot | 7 min |

Measured on 2026-12-25 on four cores; picture taking needs a graphics driver on top the first time (about a minute).

Before you know the kind: run it with `plan`, then `w3 show S2-07`. A file you miss later: `setup.sh KIND path/to/it`.

## Work

- `w3` alone lists its commands. `w3 guide 6.1 8.1` prints only those sections of the guide, `w3 set NAME` a building's row, `w3 test world3d` runs tests, `w3 shot a --set=tavern_hearth --open=1 --hour=22` takes a picture (`/tmp/a.png`): look at your pictures yourself.
- **Furnishing a building or making a piece: look in `docs/plans/world_rebuild/assets/INTERIOR.md` first** (`python3 tools/world3d/asset_list.py --find "bed"`). Take what is there, recoloured or resized. Only when nothing fits: name what you looked at, make one sample, and after the owner's yes give it a row in `assets/interior.csv`; the test `asset list` fails until it has one.
- Change only the files under `owns:`. Another file that must change: a small change, named in your proof. A step that turns out wrong: do it the way that works and say so with `w3 note`.
- `check.ps1 -Only "a,b"` in a task means `w3 test a,b`. `check_set.py`, `build_set.py` and the like: `python3 tools/world3d/...` after `eval "$(w3 env)"`.
- New tests: a file `tests/test_w3_<area>.gd` with `func cases() -> Array` returning `["world3d: what it shows", function]` rows. They are found by themselves; leave `run_tests.gd` alone.
- Long work (bakes, imports) goes into one script that can be stopped and started again. Wait for it; do not look every few seconds.
- `w3 note S2-07 "..."` once an hour, and when something matters to others.
- A "fresh reviewer" in a task: start one if you can (it sees only the pictures, `reference_art` and `w3 guide 6.1 6.2 6.5 6.6`, and is asked: would this stand in a finished $100 game?), else leave the pictures and say so; the coordinator has them reviewed.

## Hand over

1. Every check of the task has run. Keep what it printed.
2. `w3 push S2-07 "what was done"`: commits, puts your work on top of the newest `world3d`, pushes. It refuses files the task does not own.
3. `w3 done S2-07 --proof "commands and their results; what you could not check; files outside owns"`.
4. Pictures for the review go to `/mnt/project-files/world3d/review/S2-07/` if that folder can be reached.
5. Report in a few lines: done or not, what is missing, anything only the owner can decide.

You cannot finish: `w3 push` what is sound, then `w3 release S2-07 --why "what is done, what is left"`, or `w3 block` when it waits for something. Never leave a task claimed. A part is approved and up, the rest is not: `w3 part S2-07 --commit HASH --words "the owner's yes" --left "what is still to do"`.

**For the coordinator.** At most seven helpers. Each has a machine of their own, so several may bake at once. After each `done`: the whole test suite, a fresh reviewer for pictures, `w3 redo` if it does not hold. `BOARD.md` and `board_state.json` are only ever changed through `w3`.
