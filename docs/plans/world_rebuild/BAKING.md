# Baking the buildings: all a helper needs

You give finished, approved buildings their final light. Read this page once; you need no other. (`HELPER.md` holds the general rules of the project; what matters here is repeated.)

**What a bake is.** A building is a Python script that draws a house in Blender. The bake works out how lamps, fire, sky and sun light every wall and floor, stores that in three small pictures, and saves the house as a model. The phone then only has to show it.

**What you do not do.** The owner approved each building as it is. You change no shape, no furniture, no colour, no lamp. If something looks wrong, you say so on the board (part 6).

## 1. The whole job in five lines

```bash
python tools/world3d/bake.py setup                              # once: is everything here?
python tools/world3d/bake.py batch --as NAME --count 4          # IN THE BACKGROUND. Claims and bakes four buildings, then ends by itself
                                                                # look at build/bake/<building>.jpg, one picture for each building
python tools/world3d/bake.py finish S6-045 S6-046 --looked "..." # opens them for towns, checks, tests, pushes, marks the tasks done
python tools/world3d/bake.py batch --as NAME --count 4          # the next ones, until it says NOTHING BAKED
```

`NAME` is yours alone: 2 to 12 letters, no spaces (`bake-1`). In the cloud write `python3`, or `~/w3cloud/venv/bin/python` if Pillow is missing.

## 2. Start

**In the cloud** (every helper has a machine of their own, so all may bake at once):

```bash
git clone -q --depth 1 --filter=blob:none --sparse -b world3d https://github.com/Ghilborn/idle_realm realm && cd realm
git sparse-checkout set docs/plans/world_rebuild tools/world3d
tools/world3d/cloud/setup.sh art            # models, Godot, Blender, picture taking: some minutes
eval "$(w3 env)"; export PYTHONDONTWRITEBYTECODE=1
export PATH="$HOME/w3cloud/venv/bin:$PATH"  # a Python with Pillow
python tools/world3d/bake.py setup          # must end with SETUP OK
```

Run the last three lines again in every new shell, or put them in front of each command.

**On a PC of your own:** a git worktree or clone of `world3d`, Blender 5.3, Godot 4.7.2, a Python with Pillow. Set `BLENDER` and `GODOT` if they are not where `bake.py` looks. Import the project once (`"$GODOT" --headless --path . --import`), then `setup`.

**Not on the owner's PC:** the building agent bakes there already. One bake at a time on a machine; `bake.py` refuses a second one. Two helpers in one cloud session share its machine and gain nothing.

## 3. Claim and mark done: the board

The board is `BOARD.md`, made from the branch `world3d` on GitHub, so everybody sees each claim within seconds. Stage 6 is the baking: one task for each building, `S6-001` to `S6-107`.

`bake.py batch` claims for you, one building at a time, just before it bakes it, and writes a note when it is baked. `bake.py finish` marks done. By hand you only need:

| You want | Command (in the cloud `w3` in place of `W3_SHARED=1 python docs/plans/world_rebuild/board.py`) |
|---|---|
| See what is open | `w3 next --stage 6` |
| See who has what | `w3 list --stage 6` |
| Claim one | `w3 claim S6-045 --as NAME` (refused: somebody has it, take another) |
| Say something about it | `w3 note S6-045 "..."` |
| Mark it done by hand (only if `finish` pushed and then lost the board) | `w3 done S6-045 --commit HASH --proof "what was run and what it printed"` |
| Give it back | `w3 release S6-045 --why "what is done, what is left"` |
| Something only the building agent or the owner can settle | `w3 block S6-045 --why "..."` |

**Rules**
- No bake without a claim, no claim that you will not bake. At most six at once, all of stage 6.
- A building is done when its files are on GitHub **and** its task says done. `finish` does both, in that order.
- Before you stop: `finish` what is baked, `release` what is not. Never leave a claim behind.
- Never edit `BOARD.md` or `board_state.json`. They change only through these commands.

## 4. Wait without using anything

A bake takes 12 to 14 minutes for each side on a PC with eight cores, and up to an hour on four cores. A building "from the front only" has one side, the others two. **Nobody looks at a running bake.** The batch is its own alarm clock: it ends when all its buildings are baked, and also at the first trouble, on a bake that failed, or on one that hangs for three hours. Until then there is nothing to see.

1. **Best: a background command.** Start the batch with your tool's own background switch (in Claude Code: the Bash tool with `run_in_background: true`; not `nohup`, not `&`). End your turn. The system wakes you when the command ends. Waiting costs no tokens at all.
2. **If your machine falls asleep when you end your turn, or nothing wakes you:** start the batch in the background and wait with one silent call that lasts as long as your tool allows, then call it again:
   `python tools/world3d/bake.py wait --minutes 9` (tool timeout 600000). Where a call may last longer, use `--minutes 30`. It prints one line. Do nothing between two calls.

Not allowed: looking at logs in between, `sleep 60` loops, a scheduled check every few minutes, a report to anybody while it runs, a second helper to watch the first.

**Fewer words, more buildings:** `--count 4` wakes you once for four buildings; 6 is the most. Read the end of the batch's output and the sheets, never whole logs. Look at two sheets in one message. Do not read the building scripts.

## 5. Look, then finish

`build/bake/<building>.jpg` shows the approved picture on the left, and on the right what was baked: outside by day, ground floor at night, upstairs at night, and Blender's own night picture. Look at every sheet. It is right when:

- the house, its rooms and its furniture are the ones of the approved picture (the camera and the surroundings differ, that is fine);
- by day the windows are dark and the walls lit by the sun; a fire may burn (the approved picture shows lit windows by day: that was only its preview);
- at night the lamps light their rooms warm; nothing glows without a lamp, no room is all black (a corner or a dark roof space may be); a whole piece of wall, the walls by the stairs above all, must not be black where the piece beside it is lit;
- no black or white patches, no stripes, no stains on walls and roof, no thin lines of light along the edges, no missing wall, roof or furniture;
- outside at night the house is dark except windows, lanterns and what they light.

The test scene's hero and guests may stand in the picture; they are not part of the house.

Then `finish`, with what you saw in your own words. It does, in this order: opens the building for towns (`waits` off in its script and its data; the hero's homes `home_*` stay shut), runs the gate, runs the building tests, puts the files on GitHub, marks the task done. It takes two to ten minutes: give the call a timeout of 600000, or run it in the background like the batch. If one step fails, it stops there and says so. Run it again after the repair; what is on GitHub already is not sent twice.

### Where the final light is saved

| File | What it is | In git |
|---|---|---|
| `assets/world3d/sets/<building>/<building>_front.glb` (and `_back`) | the house as a model | yes |
| `..._front_a.png` | the light of fire and lamps | yes |
| `..._front_b.png` | sky, sun and what the sun throws back | yes |
| `..._front_m.png` | the same for the mirrored house | yes |
| `..._front.json` | brightness and the light for people who walk in it | yes |
| the `.import` file beside each | how Godot takes it in; **without them the pictures come out wrong** | yes |
| `data/world3d/sets/<building>.json` | rooms, lamps, stations, `waits` | yes |
| `tools/world3d/sets/<building>.py` | the script; only its line with `waits` changes | yes |
| `docs/plans/world_rebuild/buildings/<building>.jpg` | the approved picture, there already | leave it |
| `build/...` | everything on the way | never |

The pictures are worked out at 1536 pixels and stored at 1024; `build_set.py` does that. `finish` pushes exactly these files and nothing else, as one commit on top of the newest `world3d` ("Final light: archer_corner, archer_hall"). About 8 MB for a building with one side, 16 MB with two. Never push to `main`, never force a push, open no pull request. No names, mail addresses or personal paths in commits or notes: the repository is public.

### Lamps only: the 34 two-storey houses finished before the evening of 31 December

Their walls by the stairs are black at night; everything else is right. `dance_hall` is done, the other 33 are open on the board again (their note begins with "Lamps only"). `batch` knows them (`LAMPS_AGAIN` in `bake.py`) and bakes only their lamps (`build_set.py --lamps`): half the time. Their shape and their daylight stay as they are. The log says which it was:

- `LAMPS ONLY: the house is as it was`: as meant.
- `LAMPS ONLY NOT POSSIBLE, everything is baked: ...`: the house did not come out in the same shape, or not in the same places of the light picture. Then it bakes the whole house by itself; only slower. If that happens to your first three, `note` it.

Look at the two night pictures: the stairs lit like the wall beside them, no hard shadow edge across a wall upstairs, no strips on the floor; by day as before. `--whole` after `batch` bakes the whole house all the same.

The smooth clay floor of the three taverns (`tavern_gable`, `tavern_hearth`, `tavern_corner`) is made from their `.glb`; `batch` makes it again by itself and `finish` takes it along (`*_joined.res`).

## 6. When something goes wrong

The batch stops at trouble and says what. After a repair: `python tools/world3d/bake.py batch --as NAME --task S6-045` bakes that one again. Baking a building again is always safe.

| You see | Because | Do |
|---|---|---|
| `REFUSED: a bake runs on this machine already` | One at a time | Wait for it. If none runs, end the left-over Blender that you started yourself |
| `BAKE POOR`, light picture 28 to 34 % in use | The gate wants 35 | Nothing. It looks the same; 31 to 34 % was accepted on 30 December |
| Under 28 % in use | One huge surface takes all the room | `block` it, say the number: the script has to change |
| `stopped after 180 minutes`, or Blender vanished without a word | Out of memory, or something heavy ran beside it | Close other programs, bake again. 16 GB of memory is enough for one bake |
| `Godot could not import it` | Godot stumbles at times, or a file from before is in the way | It was tried twice. Run `"$GODOT" --headless --path . --import` alone and read its errors; if they name another file, mend or restore that (`git checkout -- <file>`), then bake again |
| `MAX_MESH_SURFACES` | A part with more than 256 tints | `one_surface.py` mends it inside the bake; if it still comes, `block` |
| `NOT CLEANED` | The step that takes room light off the outside found nothing to work on | Bake again; twice the same: look at the sheet. If it is dark at night from outside, `note` that, and `block` it: the building agent finishes it |
| Orange specks or lines on roof or gable at night | The same step was skipped | Only the open pits (`open_pit`, `pit_lane`, `pit_sunken`) go without it: their fire burns outside |
| `NO SUN IN THE ROOMS` | The step that gives rooms their daylight failed | Read `build/world3d/<building>/room_sun.log`, bake again |
| Windows glow by day | A lamp of the windows' group is marked `always` | Mended for all buildings on 31 December (`setkit/core.py`). Seen again: `update`, bake again |
| Walls by the stairs, or boards under them, are black at night beside a lamp | Until 31 December, evening, the upstairs part's own stair stood in its lining of boards round the stairs while the ground floor's lamps shone | Mended in `tools/world3d/bake_set.py`. `update`, then bake again |
| Upstairs at night: a hard shadow edge across a wall, with nothing to throw it | The roof lay across the lamps' way; in the game it is off | Mended in the same place. `update`, then bake again |
| Black strips on the upstairs floor | The ground floor's walls reach a little over the upper floor | Mended in the same place. `update`, then bake again |
| Black patches where two walls cross | Two faces in the same plane | Compare with the approved picture. There too: leave it. New: `block` |
| One bright dot of a few pixels at an outer corner of the opened house | Floor light at the cut edge (`farmhouse_yard` has one) | Leave it, name it in `--looked` |
| All black, or one flat colour | An `.import` file is missing or wrong, or Godot had not taken the picture in | Delete the building's `.import` files, bake again |
| `the gate says: ...` in the batch's last lines | A rule the building has never broken before | Look at that spot in the sheet. Looks right: say so in `--looked`. `finish` asks the gate again without the bake; if it still refuses, `block` with the line |
| `FAIL critic ... no warm against cool` (or contrast, focus, empty, repeat) | A measure of taste on one night picture, not a fault of the light; `castle_stepped` has it | Compare with the approved picture. As approved: go on, `finish` does not ask for it |
| Gate lines about barrels, booths, triangles of the garden tavern, shelf or throne light of the castles | The owner approved them like that | Nothing; `KNOWN` in `bake.py` names them |
| `a picture from the game is missing` | No graphics driver, or the test scene was too slow | `build/bake/log/<building>_day.log`. In the cloud: `tools/world3d/cloud/setup.sh art` again |
| `lacks ..._back.glb` | The building has two sides and only one was baked | Bake it again: `bake.py batch --as NAME --task S6-...` bakes both |
| `TESTS FAILED` | Your building, or something others pushed | The log names the test and the building. Not yours: `update`, `finish` again. Still there: `note` it and tell the coordinator; nothing was pushed |
| `the kit's numbers are fresh` fails | Somebody changed pieces of the building kit | `update`. Still there: tell the coordinator |
| `Somebody changed these on GitHub since you fetched` | The building's script was mended meanwhile | `update`, then bake it again: your light is of the old one |
| The merge of `update` stops | You have changes of your own | `git status`; put back what you did not mean to change |
| Furniture missing, `No such file ... .glb` | Not everything was fetched | `tools/world3d/cloud/setup.sh art`, then `setup` |
| The board does not answer | No connection, or no right to push | `git fetch origin world3d`; write access to the repository is needed |
| Lines like `Unicode parsing error ... NUL`, `ObjectDB instances were leaked`, `RID allocations` | Godot's own noise | Nothing |

Three tries at the same trouble are enough. Then `block` with what you saw and what you tried, and go on with the next building.

A fault in a script that many buildings share (`tools/world3d/setkit/`, `bake_set.py`, `build_set.py`) is the building agent's: `block` and tell the coordinator. Buildings that are baked already would have to be baked again.

## 7. For the coordinator

- **Who.** One helper for each cloud machine, `art` kind, at most seven at once. A light model is enough: the work is five commands and looking at pictures. The building agent bakes on the owner's PC, as `buildings`, from the same list and by the same rules.
- **How many.** `board.py list --stage 6 --state open`. Four cores: reckon with an hour for a building with one side until the first helper has measured it (their note on the board says the minutes).
- **Since 31 December, 15:00:** the building agent finishes the six buildings it holds and then bakes no more, on the owner's word. All other open buildings are the helpers'.
- **Start one helper first.** When its first `finish` has gone through, start the others. The first bake in the cloud is the real test: the building agent has tried the steps on the owner's PC only. That a fresh copy of the branch holds every file a building needs was tried with four buildings (their data came out the same to the letter).
- **No polling here either.** A helper reports at the end. Look at the board when one reports, not in between.
- **Left behind:** `board.py stale --hours 8` shows claims without a word for that long; ask, then `release`.
- **Faults:** blocked tasks go to the building agent through the owner. Don't change scripts of buildings.
- **All 107 buildings have their light** (1 January 2027). This page is for baking one again.
- **Last:** `S6-108`, the last look, the whole test suite, a walk through a town: nobody has done it yet. It was meant for the building agent, who bakes no more since 31 December; now it is the new coordinator's first job, unless the owner says otherwise.
- **"Lamps only" in the cloud** mostly answers "not possible, base lies elsewhere" for a house baked on the PC, and bakes the whole house: 30 to 45 minutes for two sides.
- **The sheet shows the front only.** Look at the back at night too: the test scene with `--side=N`.
- **Batches in the cloud:** a background command there ends after two hours. Three houses with two sides are the most for one batch.
- **The black board under the top step,** seen from the back at night, is no fault (the owner, 31 December: "That's fine, leave it").
- **Not tested by a bake:** the running town and the phone. That comes at the very end, by the owner's word.
